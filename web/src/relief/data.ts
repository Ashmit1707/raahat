import * as initial from './initial.ts'
import { shared, staffValue, publicRows, update } from './shared.ts'
import { groupReports, subjects, type Draft, type Kind, type Report } from './reports.ts'
import { SEED_REPORTS as sourceReports } from './seedReports.ts'
import type { Allocation, Group, Offer, Resource } from './engine'

export type Lang = 'en' | 'hi'
export type Text = Record<Lang, string>

export interface Incident {
  id: string
  title: Text
  place: Text
  summary: Text
  startedAt: string // ISO time, used for "2 h ago"
  lat: number
  lon: number
  hub: { name: Text; address: Text; hours: Text }
  photo: { src: string; alt: Text; pos: string }
  severity: 'severe' | 'serious'
}

export interface Call {
  incidentId: string
  at: string
  language: Text
  summary: Text
  people: number
}

const hoursAgo = (h: number) => new Date(Date.now() - h * 3600_000).toISOString()

export const INCIDENTS: Incident[] = [
  {
    id: 'sonamarg-avalanche',
    title: { en: 'Avalanche blocks NH1 above Sonamarg', hi: 'सोनमर्ग के ऊपर हिमस्खलन से NH1 बंद' },
    place: { en: 'Sonamarg, Ganderbal', hi: 'सोनमर्ग, गांदरबल' },
    summary: {
      en: 'Snow slid across the highway at 4 am. Stranded vehicles and unheated rooms need winter supplies.',
      hi: 'सुबह 4 बजे हाईवे पर बर्फ़ खिसक आई। फँसी गाड़ियों और बिना हीटिंग वाले कमरों के लिए राहत सामग्री चाहिए।',
    },
    startedAt: hoursAgo(3),
    lat: 34.3036, lon: 75.2933,
    hub: {
      name: { en: 'Sonamarg community hall', hi: 'सोनमर्ग सामुदायिक भवन' },
      address: { en: 'Main market, next to the taxi stand', hi: 'मुख्य बाज़ार, टैक्सी स्टैंड के पास' },
      hours: { en: 'Open 8 am – 8 pm', hi: 'सुबह 8 – रात 8 बजे तक खुला' },
    },
    photo: { src: '/photos/zoji-la-jammu-and-kasmir.jpg', pos: '62% 50%', alt: { en: 'Vehicles queued on a snowbound mountain road', hi: 'बर्फ़ से घिरी पहाड़ी सड़क पर कतार में गाड़ियाँ' } },
    severity: 'severe',
  },
  {
    id: 'gund-power',
    title: { en: 'Snow brings down power lines in Gund', hi: 'गुंड में बर्फ़ से बिजली की लाइनें गिरीं' },
    place: { en: 'Gund, Ganderbal', hi: 'गुंड, गांदरबल' },
    summary: {
      en: 'About twenty homes have had no power since last night. Families are cooking on wood and running short of blankets.',
      hi: 'कल रात से करीब बीस घरों में बिजली नहीं है। परिवार लकड़ी पर खाना बना रहे हैं और कंबल कम पड़ रहे हैं।',
    },
    startedAt: hoursAgo(11),
    lat: 34.2586, lon: 75.0655,
    hub: {
      name: { en: 'Gund panchayat ghar', hi: 'गुंड पंचायत घर' },
      address: { en: 'Beside the bridge on NH1', hi: 'NH1 पर पुल के पास' },
      hours: { en: 'Open 9 am – 6 pm', hi: 'सुबह 9 – शाम 6 बजे तक खुला' },
    },
    photo: { src: '/photos/sonamarg-kashmir-03.jpg', pos: '30% 70%', alt: { en: 'Snowfields and pine forest in the valley above Gund', hi: 'गुंड के ऊपर घाटी में बर्फ़ के मैदान और देवदार' } },
    severity: 'serious',
  },
  {
    id: 'kangan-roof',
    title: { en: 'Roof gives way under snow in Kangan', hi: 'कंगन में बर्फ़ के बोझ से छत गिरी' },
    place: { en: 'Kangan, Ganderbal', hi: 'कंगन, गांदरबल' },
    summary: {
      en: 'A house roof collapsed overnight. No one is hurt, but five people need a warm place to sleep for a few nights.',
      hi: 'रात में एक घर की छत गिर गई। कोई घायल नहीं है, पर पाँच लोगों को कुछ रातों के लिए सोने की गर्म जगह चाहिए।',
    },
    startedAt: hoursAgo(6),
    lat: 34.2627, lon: 74.9056,
    hub: {
      name: { en: 'Kangan boys\' school', hi: 'कंगन बॉयज़ स्कूल' },
      address: { en: 'Main road, near the bus stand', hi: 'मुख्य सड़क, बस स्टैंड के पास' },
      hours: { en: 'Open 8 am – 7 pm', hi: 'सुबह 8 – शाम 7 बजे तक खुला' },
    },
    photo: { src: '/photos/on-way-to-sonamarg-sindh-river.jpg', pos: '40% 60%', alt: { en: 'The Sindh river beside the road near Kangan', hi: 'कंगन के पास सड़क के साथ बहती सिंध नदी' } },
    severity: 'serious',
  },
]

export const GROUPS: Group[] = import.meta.env?.VITE_SHARED === '1' ? [] : initial.GROUPS
export const SEED_OFFERS: Offer[] = import.meta.env?.VITE_SHARED === '1' ? [] : initial.SEED_OFFERS
export const CALLS: Call[] = import.meta.env?.VITE_SHARED === '1' ? [] : initial.CALLS
export const GROUP_LABELS: Record<string, Text> = import.meta.env?.VITE_SHARED === '1' ? {} : initial.GROUP_LABELS
const baseline = () => staffValue('baseline') as {
  groups:Group[]; offers:Offer[]; calls:Call[]; labels:Record<string,Text>; reports:Report[]
} | undefined

// ---- local store ----
const OFFERS_KEY = 'raahat.relief.offers'
const PLAN_KEY = 'raahat.relief.plans'
export const STORE_EVENT = 'raahat-relief-change'

function read<T>(key: string, fallback: T): T {
  try {
    if (shared) return (staffValue(key) as T) ?? fallback
    const raw = localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : fallback
  } catch {
    return fallback
  }
}
function write(key: string, value: unknown) {
  if (shared) return update(key.split('.').pop()!,value)
  localStorage.setItem(key, JSON.stringify(value))
  try { window.dispatchEvent(new Event(STORE_EVENT)) } catch { /* not in a browser */ }
}

/** Seed offers with any local changes (cancellations) applied, then offers made on this device. */
export function loadOffers(): Offer[] {
  if (shared && publicRows()) return []
  const saved = read<{ added: Offer[]; cancelled: string[] }>(OFFERS_KEY, { added: [], cancelled: [] })
  return [...(baseline()?.offers ?? SEED_OFFERS), ...saved.added].map((o) => (saved.cancelled.includes(o.id) ? { ...o, status: 'cancelled' as const } : o))
}

export function addOffer(offer: Omit<Offer, 'id' | 'status' | 'source'>): Offer {
  const saved = read<{ added: Offer[]; cancelled: string[] }>(OFFERS_KEY, { added: [], cancelled: [] })
  const made: Offer = { ...offer, id: `pub-${Date.now().toString(36)}`, status: 'active', source: 'public' }
  write(OFFERS_KEY, { ...saved, added: [...saved.added, made] })
  return made
}

export function cancelOffer(id: string) {
  if (shared) return update('cancel',id)
  const saved = read<{ added: Offer[]; cancelled: string[] }>(OFFERS_KEY, { added: [], cancelled: [] })
  if (!saved.cancelled.includes(id)) write(OFFERS_KEY, { ...saved, cancelled: [...saved.cancelled, id] })
}

export function loadPlan(incidentId: string): Allocation[] | null {
  return read<Record<string, Allocation[]>>(PLAN_KEY, {})[incidentId] ?? null
}

export function savePlan(incidentId: string, allocations: Allocation[] | null, version?: number) {
  if (shared) return update('plans',allocations,incidentId,version)
  const all = read<Record<string, Allocation[]>>(PLAN_KEY, {})
  if (allocations) all[incidentId] = allocations
  else delete all[incidentId]
  write(PLAN_KEY, all)
}

export function resetDrill() {
  if (shared) return update('reset',null)
  for (const key of [OFFERS_KEY, PLAN_KEY, REPORTS, PINS, PUBLISHED]) localStorage.removeItem(key)
  try { window.dispatchEvent(new Event(STORE_EVENT)) } catch { /* ignore */ }
}

export function offersFor(incidentId: string, offers = loadOffers()) { return offers.filter((o) => o.incidentId === incidentId) }
export function distanceKm(a: { lat: number; lon: number }, b: { lat: number; lon: number }) {
  const rad = Math.PI / 180
  const dLat = (b.lat - a.lat) * rad
  const dLon = (b.lon - a.lon) * rad
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(h))
}

export const RESOURCE_NAMES: Record<Resource, Text> = {
  blankets: { en: 'blankets', hi: 'कंबल' },
  meals: { en: 'hot meals', hi: 'गर्म खाने' },
  shelter: { en: 'warm beds', hi: 'गर्म बिस्तर' },
}

const REPORTS = 'raahat.relief.reports'
const PINS = 'raahat.relief.pins'
const PUBLISHED = 'raahat.relief.published'
export type IncidentDetails = {
  title: Text
  location: Text
  summary: Text
  lat: number
  lon: number
  severity: Incident['severity']
  groupNeeds: Partial<Record<Resource, number>>[]
}
type Publication = { draft: Draft; hubId: string; details?: IncidentDetails }
const publications = () => read<Record<string, Publication>>(PUBLISHED, {})
const pins = () => read<Record<string, string>>(PINS, {})

export const kinds: Record<Kind, Text> = {
  avalanche: { en: 'Avalanche', hi: 'हिमस्खलन' },
  road: { en: 'Road closure', hi: 'सड़क बंद' },
  power: { en: 'Power outage', hi: 'बिजली गुल' },
  roof: { en: 'Roof collapse', hi: 'छत गिरी' },
  other: { en: 'Winter relief', hi: 'सर्दी में राहत' },
}
const hindi: Record<string,string> = { Srinagar:'श्रीनगर', Ganderbal:'गांदरबल', Sonamarg:'सोनमर्ग', Gund:'गुंड', Kangan:'कंगन', Kullan:'कुल्लन', Wayil:'वायिल', Baltal:'बालटाल' }
export const villageName = (v: string, lang: Lang) => lang === 'hi' ? hindi[v] ?? v : v

export function submitReport(report: Report, another = false) {
  const saved = read<Report[]>(REPORTS, [])
  if (report.lifeThreat) throw new Error('Emergency')
  // Same rule as subject() in the API. This copy stays on the device.
  const several = saved.some(r => r.caller === report.caller && r.village === report.village && r.subject === r.id)
  const subject = !report.caller ? report.subject : another || several ? report.id : report.caller + ':' + report.village
  if (!saved.some(r => r.id === report.id)) write(REPORTS, [...saved, { ...report, subject }])
}

export function inbox() {
  const used = new Set(Object.values(publications()).flatMap(p => p.draft.reports.map(r => r.id)))
  const local = import.meta.env?.VITE_SHARED === '1' ? [] : sourceReports
  const reports = [...(baseline()?.reports ?? local), ...read<Report[]>(REPORTS, [])]
  return groupReports(reports.filter(r => !used.has(r.id)), pins())
}

// Keep the remaining members together even when moving the report that named the draft.
export function moveReport(id: string, destination: string) {
  const { drafts } = inbox()
  const source = drafts.find(d => d.reports.some(r => r.id === id))
  if (!source || (destination && !drafts.some(d => d.id === destination))) return
  const remaining = source.reports.filter(r => r.id !== id)
  const next = pins()
  const own = 'd-' + id
  const taken = publications()[own] || drafts.some(d => d.id === own && d !== source)
  const target = destination || (taken ? 'split-' + crypto.randomUUID() : own)
  if (remaining.length && source.id === target) {
    const free = remaining.map(r => 'd-' + r.id).find(key => !publications()[key] && !drafts.some(d => d.id === key))
    const key = free ?? 'split-' + crypto.randomUUID()
    for (const r of remaining) next[r.id] = key
  } else {
    for (const r of remaining) next[r.id] = source.id
  }
  next[id] = target
  return write(PINS, next)
}

export function preview(d: Draft, hubId: string, details?: Omit<IncidentDetails, "groupNeeds">): Incident {
  const hub = INCIDENTS.find(i => i.id === hubId)!
  const hi = villageName(d.village, 'hi')
  return {
    id: d.id,
    title: details?.title ?? { en: kinds[d.kind].en + ' in ' + d.village, hi: hi + ' में ' + kinds[d.kind].hi },
    place: details?.location ?? { en: d.village + ', Ganderbal', hi: hi + ', गांदरबल' },
    summary: details?.summary ?? { en: 'Bring pledged supplies to ' + hub.hub.name.en + '.', hi: 'तय सामान ' + hub.hub.name.hi + ' पहुँचाएँ।' },
    startedAt: d.reports[0].at, lat: details?.lat ?? +d.lat.toFixed(2), lon: details?.lon ?? +d.lon.toFixed(2),
    hub: hub.hub, severity: details?.severity ?? 'serious',
    photo: { src: '/photos/sonamarg-4.jpg', pos: 'center', alt: { en: 'Sonamarg valley', hi: 'सोनमर्ग घाटी' } },
  }
}

export function publish(draft: Draft, hubId: string, details?: IncidentDetails) {
  const current = inbox().drafts.find(d => d.id === draft.id)
  if (!current || current.reports.map(r => r.id).join() !== draft.reports.map(r => r.id).join()
    || !INCIDENTS.some(i => i.id === hubId) || publications()[draft.id]) throw new Error('Invalid draft')
  return write(PUBLISHED, { ...publications(), [draft.id]: { draft: current, hubId, details } })
}

export function allIncidents() {
  const rows = shared && publicRows()
  if (rows) return [...INCIDENTS.filter(i => rows[i.id]), ...Object.entries(rows).flatMap(([id,r]) =>
    r.hubId ? [preview({id,kind:r.kind,village:r.village,lat:r.lat,lon:r.lon,people:0,needs:r.needs,
      reports:[{at:r.at} as Report]}, r.hubId, r.details)] : [])]
  return [...INCIDENTS, ...Object.values(publications()).map(p => preview(p.draft, p.hubId, p.details))]
}
export function callsFor(id: string): Call[] {
  const entry = publications()[id]
  return entry ? entry.draft.reports.map(({at, language, summary, people}) => ({ incidentId:id, at, language, summary, people }))
    : (baseline()?.calls ?? CALLS).filter(c => c.incidentId === id)
}
export function groupsFor(id: string): Group[] {
  const row = shared && publicRows()?.[id]
  if (row) return [{id,incidentId:id,needs:row.needs,vulnerable:0,people:0,place:'',exposure:'heated'}]
  const entry = publications()[id]
  return entry ? subjects(entry.draft.reports).map((r,i) => ({
    id: id + ':' + (i+1), incidentId:id, place:r.village, needs:entry.details?.groupNeeds[i] ?? r.needs,
    people:r.people, vulnerable:r.vulnerable, exposure:r.exposure,
  })) : (baseline()?.groups ?? GROUPS).filter(g => g.incidentId === id)
}
export function groupLabel(id: string, lang: Lang) {
  return (baseline()?.labels ?? GROUP_LABELS)[id]?.[lang] ?? (lang === 'hi' ? 'समूह ' : 'Group ') + id.split(':')[1]
}
