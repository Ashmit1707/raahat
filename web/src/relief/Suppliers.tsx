import { Search } from 'lucide-react'
import { useState } from 'react'
import { INCIDENTS, RESOURCE_NAMES, type Incident, type Lang } from './data'
import type { Resource } from './engine'
import { api, staffValue } from './shared'

interface Lead {
  id:string; name:string; area?:string; url?:string; contact?:string; source:string
  distance_km:number; travel_seconds:number|null
}

export default function Suppliers({incident,resource,qty,lang}:{incident:Incident;resource:Resource;qty:number;lang:Lang}) {
  const t = (en:string,hi:string) => lang==='hi'?hi:en
  const [rows,setRows] = useState<Lead[]>()
  const [busy,setBusy] = useState<'search'|'save'|null>(null)
  const [error,setError] = useState<'search'|'save'|null>(null)
  const [warnings,warn] = useState<string[]>([])
  const [scope,setScope] = useState({live:false,simulation:false,radius:0})
  const [saved,setSaved] = useState(false)
  const [id] = useState(()=>crypto.randomUUID())
  const [receipt] = useState(()=>crypto.randomUUID())
  const hub = INCIDENTS.find(i=>i.hub.name.en===incident.hub.name.en) ?? incident
  const livePlaces = staffValue('livePlaces') === true
  const limit = Math.min(qty,999)
  const key = resource==='shelter'?'heated_shelter':resource

  async function search() {
    setBusy('search'); setError(null); setRows(undefined)
    try {
      const data = await api('providers/discover',{disaster_id:incident.id,resources:[key],
        location:{latitude:hub.lat,longitude:hub.lon}})
      setRows(data.groups[key].providers)
      setScope({live:data.live,simulation:data.simulation,radius:data.groups[key].radius_km})
      warn(data.warnings)
    } catch { setError('search') } finally { setBusy(null) }
  }

  async function confirmSupply(form:HTMLFormElement) {
    const fields = new FormData(form)
    setBusy('save'); setError(null)
    try {
      await api('coordinator/offers/confirm',{id,receipt,incidentId:incident.id,resource,
        supplier:fields.get('supplier'),place:fields.get('place'),qty:Number(fields.get('qty'))})
      setSaved(true)
      window.dispatchEvent(new Event('relief-refresh'))
    } catch { setError('save') } finally { setBusy(null) }
  }

  if (saved) return <p role="status">{t('Supply recorded. Re-run distribution.','सामान दर्ज हुआ। वितरण फिर चलाएँ।')}</p>
  return <div className="supplier-options">
    <p>{t('Check leads near','आसपास के संपर्क देखें')} {incident.hub.name[lang]}</p>
    <p className="rl-note">{livePlaces ? t('Includes saved listings. AWS charges may apply.', 'स्थानीय सूची भी शामिल है। AWS शुल्क लग सकता है।') : t('Saved listings only. Live Amazon Location search is off.', 'केवल स्थानीय सूची। Amazon Location खोज बंद है।')}</p>
    <div className="rl-actions">
      <button type="button" className="rl-btn rl-btn--small" disabled={!!busy} onClick={search}>
        <Search size={16} aria-hidden="true" />
        {busy === 'search' ? t('Checking…','खोज रहे हैं…') : livePlaces ? t('Search Amazon Location','Amazon Location पर खोजें') : t('Check supplier directory','आपूर्तिकर्ता सूची देखें')}
      </button>

    </div>
    {error === 'search' && <p role="alert">{t('Directory unavailable. Retry or record a verified pledge below.','सूची उपलब्ध नहीं है। फिर कोशिश करें या पुष्ट वादा दर्ज करें।')}</p>}
    {rows && <div className="supplier-results">
      <strong role="status">{scope.simulation ? t('Simulated listings','अभ्यास सूची') : scope.live ? t('Directory and Amazon Location','स्थानीय सूची और Amazon Location') : t('Saved directory','स्थानीय सूची')} · {scope.radius} {t('km','किमी')}</strong>
      {warnings.includes('places_unavailable') && <p role="alert">{t('Amazon search incomplete. Available listings are shown.','अमेज़न खोज अधूरी है। उपलब्ध परिणाम दिखाए गए हैं।')}</p>}
      {warnings.includes('routes_incomplete') && <p>{t('Some driving times are unavailable.','कुछ यात्रा समय उपलब्ध नहीं हैं।')}</p>}
      {!!rows.length && <p>{t('Unconfirmed leads. Approximate straight-line distances to areas. Check stock, heating and road access.',
        'अपुष्ट जानकारी। क्षेत्र तक अनुमानित सीधी दूरी। स्टॉक, हीटिंग और सड़क की स्थिति जाँचें।')}</p>}
      {!rows.length && <p>{t('No matches in this search area. Enter a supplier you have verified.','कोई परिणाम नहीं मिला।')}</p>}
      {rows.map(p=><div key={p.id} className="supplier-lead">
        <strong>{p.name}</strong> · {p.source==='amazon' ? 'Amazon Location' : p.area || t('Directory','सूची')} · ≈ {p.distance_km.toFixed(1)} {t('km','किमी')}
        {p.travel_seconds!=null && <span> · {Math.ceil(p.travel_seconds/60)} {t('min','मिनट')}</span>}
        {p.contact && <p>{p.contact}</p>}
        {p.url && <a className="rl-text-link" href={p.url} target="_blank" rel="noreferrer">{t('Listing and contact ↗','सूची और संपर्क ↗')}</a>}
      </div>)}
    </div>}
    <details>
        <summary>{t('Record confirmed supply','पुष्ट आपूर्ति दर्ज करें')}</summary>
        <form className="supplier-form" onSubmit={e=>{e.preventDefault(); void confirmSupply(e.currentTarget)}}>
          <label className="rl-field">{t('Supplier or reference','आपूर्तिकर्ता या संदर्भ')}<input name="supplier" required maxLength={60}/></label>
          <label className="rl-field">{t('Pickup town','सामान लेने का कस्बा')}<input name="place" required maxLength={60}/></label>
          <label className="rl-field">{t('Quantity','मात्रा')} · {RESOURCE_NAMES[resource][lang]}<input type="number" name="qty" min={1} max={limit} defaultValue={limit} required/></label>
          <label><input type="checkbox" required/> {t('I verified this commitment','मैंने इस वादे की पुष्टि की है')}</label>
          {error === 'save' && <p role="alert">{t('Could not save. Check the details and retry.','सहेजा नहीं गया। विवरण जाँचें और फिर कोशिश करें।')}</p>}
          <button disabled={!!busy} className="rl-btn">{t('Add pledge','वादा दर्ज करें')}</button>
        </form>
    </details>
  </div>
}
