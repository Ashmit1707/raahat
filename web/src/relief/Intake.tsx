import { useCallback, useEffect, useRef, useState } from 'react'
import { Copy, Phone } from 'lucide-react'
import { api, staffValue } from './shared'
import { RESOURCE_NAMES } from './data'
import type { Resource } from './engine'

type Facts = {
  location: string | null; landmark: string | null; kind: string | null
  lifeThreat: boolean | null; people: number | null; vulnerable: number | null
  exposure: string | null; needs: Partial<Record<Resource, number | null>>
}
type Row = {
  id: string; revision: number; at: string; source: 'sms' | 'voice'; lang: 'en' | 'hi'
  transcript: string; summary: {en?:string; hi?:string}; facts: Facts
  phone?: string; expires?: number; simulated?: boolean
  vulnerableQuote?: string | null
  reportId?: string
  status: 'active' | 'urgent' | 'incomplete' | 'pending' | 'approved' | 'approving'
}
const path = 'coordinator/intake'
const resources: Resource[] = ['blankets','meals','shelter']

export function useIntake() {
  const enabled = !!staffValue('intakeEnabled')
  const [rows, setRows] = useState<Row[]>([])
  const [unavailable, setUnavailable] = useState(false)
  const sequence = useRef(0)
  const refresh = useCallback(async () => {
    const id = ++sequence.current
    try {
      const result = await api(path)
      if (id === sequence.current) { setRows(result); setUnavailable(false) }
    } catch {
      if (id === sequence.current) { setRows([]); setUnavailable(true) }
    }
  }, [])
  useEffect(() => {
    if (!enabled) return
    const poll = () => { if (!document.hidden) void refresh() }
    poll()
    const timer = setInterval(poll, 5000)
    document.addEventListener('visibilitychange', poll)
    window.addEventListener('relief-reset', poll)
    return () => {
      sequence.current++
      clearInterval(timer)
      document.removeEventListener('visibilitychange', poll)
      window.removeEventListener('relief-reset', poll)
    }
  }, [enabled, refresh])
  return { rows: enabled ? rows : [], unavailable, refresh }
}

function Callback({phone, expires, hi}: {phone:string; expires:number; hi:boolean}) {
  const [now, setNow] = useState(Date.now)
  const [copy, setCopy] = useState<'idle'|'done'|'failed'>('idle')
  const deadline = expires * 1000
  useEffect(() => {
    const remaining = deadline - Date.now()
    if (remaining <= 0) return
    const timer = setTimeout(() => setNow(Date.now()), (remaining - 1) % 60000 + 1)
    return () => clearTimeout(timer)
  }, [deadline, now])
  useEffect(() => {
    if (copy === 'idle') return
    const timer = setTimeout(() => setCopy('idle'), 4000)
    return () => clearTimeout(timer)
  }, [copy])
  const minutes = Math.ceil((deadline - Date.now()) / 60000)
  if (minutes <= 0 || !/^\+[1-9]\d{1,14}$/.test(phone)) return null
  const hours = Math.floor(minutes / 60)
  async function copyNumber() {
    if (Date.now() >= deadline) return
    try {
      await navigator.clipboard.writeText(phone)
      setCopy('done')
    } catch { setCopy('failed') }
  }
  return <div className="rl-callback">
    <div>
      <small>{hi ? 'निजी संपर्क' : 'Private callback'} · {hi
        ? `${hours} घंटे ${minutes % 60} मिनट शेष`
        : `Expires in ${hours}h ${minutes % 60}m`}</small>
      <strong dir="ltr">{phone}</strong>
    </div>
    <div className="rl-actions">
      <a className="rl-btn rl-btn--small" href={'tel:'+phone}
        onClick={event => { if (Date.now() >= deadline) event.preventDefault() }}>
        <Phone size={18} aria-hidden="true" />{hi ? 'कॉल करें' : 'Call back'}
      </a>
      <button type="button" className="rl-btn rl-btn--small rl-btn--light" onClick={copyNumber}>
        <Copy size={18} aria-hidden="true" />
        <span aria-live="polite">{copy === 'done' ? (hi ? 'कॉपी हो गया' : 'Copied') : (hi ? 'नंबर कॉपी करें' : 'Copy number')}</span>
      </button>
    </div>
    {copy === 'failed' && <span role="alert">{hi ? 'नंबर चुनकर कॉपी करें।' : 'Select the number and copy it manually.'}</span>}
  </div>
}

export function Intake({row, hi, refresh, onApproved}: {row:Row; hi:boolean; refresh:()=>Promise<void>; onApproved:(id:string)=>void}) {
  const [f, set] = useState(row.facts)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const t = (en:string, hindi:string) => hi ? hindi : en
  const labels = {
    location:t('Village','गाँव'), landmark:t('Landmark','निशानी'), kind:t('Situation','स्थिति'),
    lifeThreat:t('Immediate danger','तत्काल ख़तरा'), people:t('People','लोग'),
    vulnerable:t('Children and elderly','बच्चे और बुज़ुर्ग'), exposure:t('Exposure','आश्रय की स्थिति'),
    needs:t('Requested supplies','ज़रूरी सामग्री')
  }
  const status = {active:t('In progress','जारी'), urgent:t('Emergency','आपातकाल'), incomplete:t('Incomplete','अधूरा'),
    pending:t('Ready for review','समीक्षा के लिए तैयार'), approved:t('Approved','स्वीकृत'), approving:t('Approving','स्वीकृति जारी')}
  const editable = ['pending','incomplete','urgent'].includes(row.status)
  const star = <b className="rl-required" aria-hidden="true">*</b>
  const required = (label:string) => <span>{label} {star}</span>
  const validCount = (n:number|null|undefined, min=1) =>
    n != null && Number.isInteger(n) && n >= min && n <= 999
  const invalid = {
    location: !['Gund','Kangan','Sonamarg'].includes(f.location?.trim() || ''),
    kind: !f.kind, lifeThreat: f.lifeThreat === null, exposure: !f.exposure,
    people: !validCount(f.people),
    vulnerable: !validCount(f.vulnerable,0) || (f.vulnerable ?? 0) > (f.people ?? 999),
    needs: !Object.keys(f.needs).length
  }
  const missing = (Object.keys(invalid) as (keyof typeof invalid)[]).filter(k => invalid[k]).map(k => labels[k])
  const quantity = (r:Resource) => RESOURCE_NAMES[r][hi?'hi':'en'] + t(' quantity',' की मात्रा')
  for (const r of resources) if (r in f.needs && !validCount(f.needs[r])) missing.push(quantity(r))
  const urgent = f.lifeThreat || row.status === 'urgent'
  async function save(action:'review'|'approve') {
    setBusy(true)
    try {
      await api(path+'/'+row.id+'/'+action, {revision:row.revision, facts:f})
      if (action === 'approve') onApproved(row.id)
      window.dispatchEvent(new Event('relief-refresh'))
      await refresh()
    } catch { setError(true) } finally { setBusy(false) }
  }
  function choice(key:'kind'|'lifeThreat'|'exposure', options:Record<string,string>) {
    return <label className="rl-field">{required(labels[key])}
      <select required aria-invalid={invalid[key]} value={String(f[key] ?? '')} onChange={e => {
        const v = e.target.value
        set({...f, [key]: v === '' ? null : key === 'lifeThreat' ? v === 'true' : v})
      }}>
        <option value="">{t('Unknown','अज्ञात')}</option>
        {Object.entries(options).map(([value,label]) => <option key={value} value={value}>{label}</option>)}
      </select>
    </label>
  }
  return <details className={'rl-draft rl-intake'+(urgent ? ' rl-referral' : '')}>
    <summary>{row.simulated && t('Demo · ','डेमो · ')}{row.source === 'sms' ? 'SMS' : t('Call','कॉल')} · {row.facts.location || t('Location unknown','स्थान अज्ञात')} · {status[row.status]}
      <small>{row.lang === 'hi' ? 'हिंदी' : 'English'} · {new Date(row.at).toLocaleString(hi?'hi-IN':'en-IN')}</small>
    </summary>
    {urgent && <strong>{t('Refer to 112/108 immediately. Excluded from allocation.','तुरंत 112/108 पर भेजें। वितरण से बाहर।')}</strong>}
    {row.phone && row.expires && <Callback phone={row.phone} expires={row.expires} hi={hi} />}
    <details open className="rl-source"><summary>{row.source === 'sms' ? t('Original SMS','मूल SMS') : t('Call transcript','कॉल की बातचीत')}</summary>
      <p style={{whiteSpace:'pre-wrap'}}>{row.transcript || t('No transcript','बातचीत दर्ज नहीं हुई')}</p>
    </details>
    {row.summary.en && <section>
      <strong>{t('Initial summary','शुरुआती सारांश')}</strong>
      <p lang="en">{row.summary.en}</p><p lang="hi">{row.summary.hi}</p>
    </section>}
    <fieldset disabled={busy || ['active','approved','approving'].includes(row.status)}>
      <legend>{t('Report details','रिपोर्ट का विवरण')}</legend>
      <small>{star} {t('Required for approval. Check the original message. Save edits to keep an incomplete report.','स्वीकृति के लिए ज़रूरी। मूल संदेश से मिलाएँ। अधूरी रिपोर्ट के लिए बदलाव सहेजें।')}</small>
      <div className="rl-intake-grid">
        <label className="rl-field">{required(labels.location)}
          <input required aria-invalid={invalid.location} maxLength={250} value={f.location ?? ''} onChange={e => set({...f,location:e.target.value || null})}/>
          {invalid.location && <small className="rl-required">{t('Enter Gund, Kangan or Sonamarg only if confirmed.','पुष्टि होने पर ही Gund, Kangan या Sonamarg लिखें।')}</small>}
        </label>
        <label className="rl-field">{labels.landmark} {t('(optional)','(वैकल्पिक)')}
          <input maxLength={250} value={f.landmark ?? ''} onChange={e => set({...f,landmark:e.target.value || null})}/>
        </label>
        {choice('kind',{road:t('Road blocked','सड़क बंद'),roof:t('Roof damage','छत क्षतिग्रस्त'),power:t('Power outage','बिजली गुल'),avalanche:t('Avalanche','हिमस्खलन'),other:t('Other','अन्य')})}
        {choice('lifeThreat',{true:t('Yes','हाँ'),false:t('No','नहीं')})}
        {choice('exposure',{heated:t('Heated','हीटिंग के साथ'),unheated:t('Unheated','बिना हीटिंग'),outdoors:t('Outdoors','खुले में')})}
        {(['people','vulnerable'] as const).map(key => <label key={key} className="rl-field">{required(labels[key])}
          <input required aria-invalid={invalid[key]} type="number" min={key==='people'?1:0} max={999} value={f[key] ?? ''}
            onChange={e => set({...f,[key]:e.target.value ? Number(e.target.value) : null})}/>
          {invalid[key] && <small className="rl-required">{key === 'people'
            ? t('Enter a whole number from 1 to 999.','1 से 999 तक पूर्ण संख्या लिखें।')
            : t('Enter a whole count up to the total people. Use 0 only if confirmed.','कुल लोगों तक की पूर्ण संख्या लिखें। पुष्टि होने पर ही 0 लिखें।')}</small>}
          {key === 'vulnerable' && f.vulnerable !== null && <small>
            {row.vulnerableQuote && row.facts.vulnerable === f.vulnerable
              ? <>{t('Source','स्रोत')} · <q>{row.vulnerableQuote}</q></>
              : t('Verify this count with the transcript or caller.','इस संख्या की पुष्टि बातचीत या कॉल करने वाले से करें।')}
          </small>}
        </label>)}
      </div>
      <strong>{required(labels.needs)}</strong>
      <small className={invalid.needs ? 'rl-required' : undefined}>{t('Select at least one item. Enter a whole quantity from 1 to 999 for each.','कम से कम एक वस्तु चुनें। हर वस्तु की मात्रा 1 से 999 तक पूर्ण संख्या में लिखें।')}</small>
      <div className="rl-intake-grid">{resources.map(r => <div key={r}>
        <label><input type="checkbox" checked={r in f.needs} onChange={e => {
          const needs = {...f.needs}
          if (e.target.checked) needs[r] = null
          else delete needs[r]
          set({...f,needs})
        }}/> {RESOURCE_NAMES[r][hi?'hi':'en']}</label>
        {r in f.needs && <label className="rl-field">{required(t('Quantity','मात्रा'))}
          <input required aria-label={quantity(r)} aria-invalid={!validCount(f.needs[r])} type="number" min={1} max={999} value={f.needs[r] ?? ''}
            onChange={e => set({...f,needs:{...f.needs,[r]:e.target.value ? Number(e.target.value) : null}})}/>
        </label>}
      </div>)}</div>
      {editable && <p role="status" className={urgent || missing.length ? 'rl-required' : undefined}>
        {f.lifeThreat === true ? t('Emergency reports cannot be approved. Refer to 112/108.','आपात रिपोर्ट स्वीकृत नहीं हो सकती। 112/108 पर संपर्क करें।')
          : row.status === 'urgent' ? t('If the emergency flag was incorrect, verify safety and save the correction first.','अगर आपात संकेत गलत था, तो सुरक्षा की पुष्टि करके पहले सुधार सहेजें।')
          : missing.length ? <>{t('Complete or correct before approval','स्वीकृति से पहले भरें या सुधारें')} · {missing.join(', ')}</>
          : t('Ready to approve. Approval saves your edits.','स्वीकृति के लिए तैयार। स्वीकृति के साथ बदलाव सहेजे जाएँगे।')}
      </p>}
      {error && <p role="alert">{t('Could not save. Check values and reload.','सहेजा नहीं गया। विवरण जाँचें और पुनः लोड करें।')}</p>}
      {editable && <div className="rl-intake-grid">
        <button className="rl-btn rl-btn--quiet" onClick={() => save('review')}>{t('Save edits','बदलाव सहेजें')}</button>
        <button className="rl-btn" disabled={!!missing.length || !!urgent} onClick={() => save('approve')}>{t('Approve report','रिपोर्ट स्वीकारें')}</button>
      </div>}
    </fieldset>
  </details>
}
