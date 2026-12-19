import { useEffect, useRef, useState } from 'react'
import { LocateFixed } from 'lucide-react'
import { Map as MapView, Marker, LngLatBounds, NavigationControl, type StyleSpecification } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { Incident, Lang } from './data'
import './incident-map.css'

const key = import.meta.env.VITE_AMAZON_MAPS_KEY
const region = import.meta.env.VITE_AMAZON_MAPS_REGION || 'ap-south-1'
const amazon = key && `https://maps.geo.${region}.amazonaws.com/v2/styles/Standard/descriptor?key=${encodeURIComponent(key)}&color-scheme=Light`
const streets: StyleSpecification = {
  version: 8,
  sources: { osm: {
    type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, maxzoom: 19,
    attribution: '© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap contributors</a>',
  } },
  layers: [{ id: 'streets', type: 'raster', source: 'osm', paint: { 'raster-saturation': -.38 } }],
}

type Props = { incidents: Incident[]; current: Incident; select: (id:string) => void; lang: Lang }

export default function IncidentMap({incidents, current, select, lang}: Props) {
  const hi = lang === 'hi'
  const container = useRef<HTMLDivElement>(null)
  const view = useRef<MapView | null>(null)
  const [failed, setFailed] = useState(false)
  const [fallback, setFallback] = useState(false)
  const [retry, setRetry] = useState(0)
  // The board polls regularly. Only fit again when locations change.
  const locations = JSON.stringify(incidents.map(i => [i.lon, i.lat]))
  const fit = () => {
    const bounds = new LngLatBounds()
    for (const point of JSON.parse(locations)) bounds.extend(point)
    // Pins sit above their point and the zoom buttons take the top right, so leave room for both.
    view.current?.fitBounds(bounds, {padding:{top:64, bottom:28, left:64, right:112}, maxZoom:12, duration:0})
  }

  useEffect(() => {
    let map: MapView
    try {
      map = new MapView({
        container:container.current!, style:amazon || streets, center:[75.08,34.28], zoom:9,
        scrollZoom:false, dragRotate:false, pitchWithRotate:false, attributionControl:{compact:false},
      })
    } catch { setFailed(true); return }
    view.current = map
    map.addControl(new NavigationControl({showCompass:false}), 'top-right')
    let usingAmazon = Boolean(amazon)
    map.on('error', () => {
      if (usingAmazon) {
        usingAmazon = false
        setFallback(true)
        map.setStyle(streets, {diff:false})
      } else setFailed(true)
    })
    return () => { view.current = null; map.remove() }
  }, [retry])

  useEffect(fit, [locations, retry])
  useEffect(() => {
    const map = view.current
    if (!map) return
    const resize = new ResizeObserver(() => { map.resize(); fit() })
    resize.observe(container.current!)
    return () => resize.disconnect()
  }, [locations, retry])

  useEffect(() => {
    const map = view.current
    if (!map) return
    const groups = new Map<string, Incident[]>()
    for (const i of incidents) {
      const position = i.lon + ',' + i.lat
      groups.set(position, [...(groups.get(position) ?? []), i])
    }
    const markers = Array.from(groups.values(), group => {
      const index = group.findIndex(i => i.id === current.id)
      const first = group[0]
      const pin = document.createElement('button')
      pin.type = 'button'
      pin.className = 'incident-pin'
      pin.textContent = group.length > 1 ? String(group.length) : first.place[lang].split(',')[0]
      pin.title = group.map(i => i.title[lang]).join(' · ')
      pin.setAttribute('aria-label', pin.title)
      pin.setAttribute('aria-pressed', String(index >= 0))
      pin.onclick = () => select(group[(index + 1) % group.length].id)
      return new Marker({element:pin, anchor:'bottom'}).setLngLat([first.lon, first.lat]).addTo(map)
    })
    return () => markers.forEach(m => m.remove())
  }, [incidents, current.id, lang, select, retry])

  useEffect(() => {
    const map = view.current
    const point: [number,number] = [current.lon, current.lat]
    if (map && !map.getBounds().contains(point)) map.panTo(point, {duration:350})
  }, [current.id,current.lat,current.lon])

  return <section className="incident-map" aria-label={hi ? 'घटना मानचित्र' : 'Incident map'}>
    <div ref={container} className="incident-canvas" />
    <div className="incident-caption">
      <div>
        <strong>{current.title[lang]}</strong>
        <p className="rl-note">{hi ? 'राहत केंद्र' : 'Relief hub'} · {current.hub.name[lang]}</p>
      </div>
      <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" onClick={fit}>
        <LocateFixed size={16} />{hi ? 'सभी दिखाएँ' : 'Fit all'}
      </button>
    </div>
    {fallback && !failed && <p className="rl-note">{hi ? 'Amazon मानचित्र उपलब्ध नहीं है। OpenStreetMap दिख रहा है।' : 'Amazon map unavailable. Showing OpenStreetMap.'}</p>}
    {failed && <p role="status">{hi ? 'मानचित्र अधूरा है। नीचे सूची का उपयोग करें।' : 'Map unavailable or incomplete. Use the incident list below.'}
      <button className="rl-text-link" onClick={() => { setFailed(false); setFallback(false); setRetry(n=>n+1) }}>{hi ? 'फिर कोशिश करें' : 'Retry'}</button></p>}
  </section>
}
