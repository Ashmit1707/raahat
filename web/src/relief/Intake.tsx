import { useCallback, useEffect, useRef, useState } from 'react'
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
    return () => {
      sequence.current++
      clearInterval(timer)
      document.removeEventListener('visibilitychange', poll)
    }
  }, [enabled, refresh])
  return { rows: enabled ? rows : [], unavailable, refresh }
}

export function Intake({row, hi, refresh}: {row:Row; hi:boolean; refresh:()=>Promise<void>}) {
  const [f, set] = useState(row.facts)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(false)
  const t = (en:string, hindi:string) => hi ? hindi : en
  const labels = {
    location:t('Village','गाँव'), landmark:t('Landmark','निशानी'), kind:t('Situation','स्थिति'),
    lifeThreat:t('Immediate danger','तत्काल ख़तरा'), people:t('People','लोग'),
    vulnerable:t('Children and elderly','बच्चे और बुज़ुर्ग'), exposure:t('Exposure','आश्रय की स्थिति'),
    needs:t('Supply quantities','सामग्री की मात्रा')
  }
  const status = {active:t('In progress','जारी'), urgent:t('Emergency','आपातकाल'), incomplete:t('Incomplete','अधूरा'),
    pending:t('Ready for review','समीक्षा के लिए तैयार'), approved:t('Approved','स्वीकृत'), approving:t('Approving','स्वीकृति जारी')}
  const missing = [
    !['Gund','Kangan','Sonamarg'].includes(f.location || '') && t('Village (Gund, Kangan or Sonamarg)','गाँव (Gund, Kangan या Sonamarg)'),
    !f.kind && labels.kind, f.lifeThreat === null && labels.lifeThreat, !f.people && labels.people,
    !f.exposure && labels.exposure, (f.vulnerable === null || f.vulnerable > (f.people ?? 999)) && labels.vulnerable,
    (!Object.keys(f.needs).length || Object.values(f.needs).some(n => !n || n < 1 || n > 999)) && labels.needs
  ].filter(Boolean)
  const urgent = f.lifeThreat || row.status === 'urgent'
  async function save(action:'review'|'approve') {
    setBusy(true)
    try {
      await api(path+'/'+row.id+'/'+action, {revision:row.revision, facts:f})
      window.dispatchEvent(new Event('relief-refresh'))
      await refresh()
    } catch { setError(true) } finally { setBusy(false) }
  }
  function choice(key:'kind'|'lifeThreat'|'exposure', options:Record<string,string>) {
    return <label className="rl-field">{labels[key]}
      <select value={String(f[key] ?? '')} onChange={e => {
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
    {row.phone && row.expires && Date.now() < row.expires*1000 && <p>{t('Private callback','निजी संपर्क')} · {row.phone}</p>}
    <p lang="en">{row.summary.en}</p><p lang="hi">{row.summary.hi}</p>
    <details><summary>{t('Original transcript or SMS','मूल बातचीत या SMS')}</summary>
      <p style={{whiteSpace:'pre-wrap'}}>{row.transcript || t('No transcript','बातचीत दर्ज नहीं हुई')}</p>
    </details>
    <fieldset disabled={busy || ['active','approved','approving'].includes(row.status)}>
      <div className="rl-intake-grid">
        {(['location','landmark'] as const).map(key => <label key={key} className="rl-field">{labels[key]}
          <input maxLength={250} value={f[key] ?? ''} onChange={e => set({...f,[key]:e.target.value || null})}/>
        </label>)}
        {choice('kind',{road:t('Road blocked','सड़क बंद'),roof:t('Roof damage','छत क्षतिग्रस्त'),power:t('Power outage','बिजली गुल'),avalanche:t('Avalanche','हिमस्खलन'),other:t('Other','अन्य')})}
        {choice('lifeThreat',{true:t('Yes','हाँ'),false:t('No','नहीं')})}
        {choice('exposure',{heated:t('Heated','हीटिंग के साथ'),unheated:t('Unheated','बिना हीटिंग'),outdoors:t('Outdoors','खुले में')})}
        {(['people','vulnerable'] as const).map(key => <label key={key} className="rl-field">{labels[key]}
          <input type="number" min={key==='people'?1:0} max={999} value={f[key] ?? ''}
            onChange={e => set({...f,[key]:e.target.value ? Number(e.target.value) : null})}/>
        </label>)}
      </div>
      <div className="rl-intake-grid">{resources.map(r => <div key={r}>
        <label><input type="checkbox" checked={r in f.needs} onChange={e => {
          const needs = {...f.needs}
          if (e.target.checked) needs[r] = null
          else delete needs[r]
          set({...f,needs})
        }}/> {RESOURCE_NAMES[r][hi?'hi':'en']}</label>
        {r in f.needs && <label className="rl-field">{t('Quantity','मात्रा')}
          <input type="number" min={1} max={999} value={f.needs[r] ?? ''}
            onChange={e => set({...f,needs:{...f.needs,[r]:e.target.value ? Number(e.target.value) : null}})}/>
        </label>}
      </div>)}</div>
      {!!missing.length && <p>{t('Check','जाँचें')} · {missing.join(', ')}</p>}
      {error && <p role="alert">{t('Could not save. Check values and reload.','सहेजा नहीं गया। विवरण जाँचें और पुनः लोड करें।')}</p>}
      {['pending','incomplete','urgent'].includes(row.status) && <div className="rl-intake-grid">
        <button className="rl-btn rl-btn--quiet" onClick={() => save('review')}>{t('Save edits','बदलाव सहेजें')}</button>
        <button className="rl-btn" disabled={!!missing.length || !!urgent} onClick={() => save('approve')}>{t('Approve report','रिपोर्ट स्वीकारें')}</button>
      </div>}
    </fieldset>
  </details>
}
