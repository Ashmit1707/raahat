import { useState } from 'react'
import { INCIDENTS, type Incident, type Lang } from './data'
import type { Resource } from './engine'
import { api } from './shared'

interface Lead {
  id:string; name:string; area?:string; url?:string; contact?:string; source:string
  distance_km:number; travel_seconds:number|null
}

export default function Suppliers({incident,resource,qty,lang}:{incident:Incident;resource:Resource;qty:number;lang:Lang}) {
  const t = (en:string,hi:string) => lang==='hi'?hi:en
  const [rows,setRows] = useState<Lead[]>()
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState(false)
  const [warnings,warn] = useState<string[]>([])
  const [scope,setScope] = useState({live:false,radius:0})
  const [saved,setSaved] = useState(false)
  const [id] = useState(()=>crypto.randomUUID())
  const [receipt] = useState(()=>crypto.randomUUID())
  const hub = INCIDENTS.find(i=>i.hub.name.en===incident.hub.name.en)!
  const key = resource==='shelter'?'heated_shelter':resource

  async function search() {
    setBusy(true); setError(false); setRows(undefined)
    try {
      const data = await api('providers/discover',{disaster_id:incident.id,resources:[key],
        location:{latitude:hub.lat,longitude:hub.lon}})
      setRows(data.groups[key].providers)
      setScope({live:data.live,radius:data.groups[key].radius_km})
      warn(data.warnings)
    } catch { setError(true) } finally { setBusy(false) }
  }

  async function confirmSupply(form:HTMLFormElement) {
    const fields = new FormData(form)
    setBusy(true); setError(false)
    try {
      await api('coordinator/offers/confirm',{id,receipt,incidentId:incident.id,resource,
        supplier:fields.get('supplier'),place:fields.get('place'),qty:Number(fields.get('qty'))})
      setSaved(true)
      window.dispatchEvent(new Event('relief-refresh'))
    } catch { setError(true) } finally { setBusy(false) }
  }

  if (saved) return <p role="status">{t('Supply recorded. Re-run distribution.','सामान दर्ज हुआ। वितरण फिर चलाएँ।')}</p>
  return <div className="rl-edit">
    <button className="rl-btn" disabled={busy} onClick={search}>{busy?t('Working…','कृपया प्रतीक्षा करें…'):t('Find suppliers','आपूर्तिकर्ता खोजें')}</button>
    {error && <p role="alert">{t('Could not connect. Retry.','कनेक्शन विफल। फिर कोशिश करें।')}</p>}
    {rows && <div className="rl-panel" style={{gridColumn:'1 / -1'}}>
      <strong>{hub.hub.name[lang]}</strong>
      <p role="status">{scope.live ? 'Amazon Location' : t('Local directory','स्थानीय सूची')} · {scope.radius} {t('km','किमी')}</p>
      {warnings.includes('places_unavailable') && <p role="alert">{t('Amazon search incomplete. Available listings are shown.','अमेज़न खोज अधूरी है। उपलब्ध परिणाम दिखाए गए हैं।')}</p>}
      {warnings.includes('routes_incomplete') && <p>{t('Some driving times are unavailable.','कुछ यात्रा समय उपलब्ध नहीं हैं।')}</p>}
      <p>{t('Unconfirmed leads. Approximate straight-line distances to areas. Check stock, heating and road access.',
        'अपुष्ट जानकारी। क्षेत्र तक अनुमानित सीधी दूरी। स्टॉक, हीटिंग और सड़क की स्थिति जाँचें।')}</p>
      {!rows.length && <p>{t('No listings returned.','कोई परिणाम नहीं मिला।')}</p>}
      {rows.map(p=><div key={p.id}>
        <strong>{p.name}</strong> · {p.source==='amazon' ? 'Amazon Location' : p.area} · ≈ {p.distance_km.toFixed(1)} {t('km','किमी')}
        {p.travel_seconds!=null && <span> · {Math.ceil(p.travel_seconds/60)} {t('min','मिनट')}</span>}
        {p.contact && <p>{p.contact}</p>}
        {p.url && <a className="rl-text-link" href={p.url} target="_blank" rel="noreferrer">{t('Listing and contact ↗','सूची और संपर्क ↗')}</a>}
      </div>)}
      <details>
        <summary>{t('Record confirmed supply','पुष्ट आपूर्ति दर्ज करें')}</summary>
        <form className="rl-panel" onSubmit={e=>{e.preventDefault(); void confirmSupply(e.currentTarget)}}>
          <label className="rl-field">{t('Supplier or reference','आपूर्तिकर्ता या संदर्भ')}<input name="supplier" required maxLength={60}/></label>
          <label className="rl-field">{t('Pickup town','सामान लेने का कस्बा')}<input name="place" required maxLength={60}/></label>
          <label className="rl-field">{t('Quantity','मात्रा')}<input type="number" name="qty" min={1} max={qty} defaultValue={qty} required/></label>
          <label><input type="checkbox" required/> {t('I verified this commitment','मैंने इस वादे की पुष्टि की है')}</label>
          <button disabled={busy} className="rl-btn">{t('Add pledge','वादा दर्ज करें')}</button>
        </form>
      </details>
    </div>}
  </div>
}
