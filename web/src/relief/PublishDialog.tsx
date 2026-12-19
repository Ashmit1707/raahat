import { useEffect, useRef, useState } from 'react'
import { INCIDENTS, preview, publish, RESOURCE_NAMES, type IncidentDetails, type Lang } from './data'
import { subjects, type Draft } from './reports'
import type { Resource } from './engine'

const resources: Resource[] = ['blankets', 'meals', 'shelter']

export default function PublishDialog({ draft, hub, lang, close, onPublished }: {
  draft: Draft; hub: string; lang: Lang; close: () => void; onPublished: () => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const hi = lang === 'hi'
  const t = (en: string, hindi: string) => hi ? hindi : en
  const initial = preview(draft, hub)
  const groups = subjects(draft.reports)
  const [hubId, setHub] = useState(hub)
  const [title, setTitle] = useState(initial.title[lang])
  const [location, setLocation] = useState(initial.place[lang])
  const [summary, setSummary] = useState(initial.summary[lang])
  const [severity, setSeverity] = useState(initial.severity)
  const [lat, setLat] = useState(String(initial.lat))
  const [lon, setLon] = useState(String(initial.lon))
  const [needs, setNeeds] = useState(groups.map(r => ({ ...r.needs })))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(false)
  useEffect(() => { dialog.current?.showModal() }, [])
  const total = (r: Resource) => needs.reduce((sum, n) => sum + (n[r] ?? 0), 0)
  function changeTotal(r: Resource, value: number) {
    if (!Number.isSafeInteger(value) || value < 0 || value > 9999) return
    const weights = groups.map(g => g.needs[r] ?? 0)
    const sum = weights.reduce((a, b) => a + b, 0)
    let assigned = 0
    const amounts = weights.map((_, i) => {
      if (!sum) return i === 0 ? value : 0
      const next = Math.round(value * weights.slice(0, i + 1).reduce((a, b) => a + b, 0) / sum)
      const amount = next - assigned
      assigned = next
      return amount
    })
    setNeeds(previous => previous.map((n, i) => ({ ...n, [r]: amounts[i] })))
  }
  const text = (value: string, original: { en: string; hi: string }) =>
    value.trim() === original[lang] ? original : { en: value.trim(), hi: value.trim() }
  async function confirm(e: React.FormEvent) {
    e.preventDefault()
    if (saving || !resources.some(r => total(r) > 0)) return
    setSaving(true)
    setError(false)
    const details: IncidentDetails = {
      title: text(title, initial.title), location: text(location, initial.place),
      summary: text(summary, preview(draft, hubId).summary), severity, lat: Number(lat), lon: Number(lon), groupNeeds: needs.map(row => Object.fromEntries(Object.entries(row).filter(([,n]) => n > 0)))
    }
    try { await publish(draft, hubId, details); onPublished() }
    catch { setError(true); setSaving(false) }
  }
  return <dialog ref={dialog} className="rl-publish-dialog" aria-labelledby="rl-publish-title"
    onCancel={e => { e.preventDefault(); if (!saving) close() }}>
    <form onSubmit={confirm}>
      <h2 id="rl-publish-title">{t('Review and publish incident','घटना की समीक्षा और प्रकाशन')}</h2>
      <p>{draft.reports.length} {t('reports','रिपोर्ट')} · {draft.people} {t('people reported. Verify the details before donors can see them.','लोग। प्रकाशन से पहले जानकारी जाँचें।')}</p>
      <label className="rl-field">{t('Incident title','घटना का शीर्षक')}
        <input required maxLength={120} value={title} onChange={e => setTitle(e.target.value)} /></label>
      <label className="rl-field">{t('Incident location','घटना का स्थान')}
        <input required maxLength={120} value={location} onChange={e => setLocation(e.target.value)} /></label>
      <div className="rl-publish-grid">
        <label className="rl-field">{t('Latitude','अक्षांश')}<input required type="number" step="any" min="-90" max="90" value={lat} onChange={e => setLat(e.target.value)} /></label>
        <label className="rl-field">{t('Longitude','देशांतर')}<input required type="number" step="any" min="-180" max="180" value={lon} onChange={e => setLon(e.target.value)} /></label>
      </div>
      <label className="rl-field">{t('Relief hub','राहत केंद्र')}
        <select value={hubId} onChange={e => {
          const next = e.target.value
          if (summary === preview(draft, hubId).summary[lang]) setSummary(preview(draft, next).summary[lang])
          setHub(next)
        }}>{INCIDENTS.map(i => <option key={i.id} value={i.id}>{i.hub.name[lang]}</option>)}</select></label>
      <label className="rl-field">{t('Public description','सार्वजनिक विवरण')}
        <textarea required maxLength={500} rows={3} value={summary} onChange={e => setSummary(e.target.value)} /></label>
      <label className="rl-field">{t('Urgency','प्राथमिकता')}
        <select value={severity} onChange={e => setSeverity(e.target.value as IncidentDetails['severity'])}>
          <option value="serious">{t('Serious','गंभीर')}</option><option value="severe">{t('Urgent','तुरंत')}</option>
        </select></label>
      <h3>{t('Confirmed total needs','पुष्ट कुल ज़रूरतें')}</h3>
      <div className="rl-publish-grid">
        {resources.map(r => <label className="rl-field" key={r}>{RESOURCE_NAMES[r][lang]}
          <input aria-label={RESOURCE_NAMES[r][lang]} required type="number" min={0} max={9999} value={total(r)}
            onChange={e => changeTotal(r, Number(e.target.value))} />
          <small>{t('Reported','रिपोर्ट में')}: {draft.needs[r] ?? 0}</small></label>)}
      </div>
      <h3>{t('Needs by group','समूह की ज़रूरतें')}</h3>
      <p className="rl-note">{t('Totals are apportioned using reported needs. Adjust the group quantities below before publishing; these are used for distribution.','कुल मात्रा रिपोर्ट की ज़रूरतों के आधार पर बाँटी गई है। वितरण से पहले समूह की मात्रा जाँचें।')}</p>
      {groups.map((g, i) => <fieldset className="rl-publish-group" key={g.subject}>
        <legend>{t('Group','समूह')} {i + 1} · {g.village} · {g.people} {t('people','लोग')}</legend>
        <div className="rl-publish-grid">{resources.map(r => <label className="rl-field" key={r}>{RESOURCE_NAMES[r][lang]}
          <input required type="number" min={0} max={9999} value={needs[i][r] ?? 0} onChange={e => {
            const n = Number(e.target.value)
            if (Number.isSafeInteger(n) && n >= 0 && n <= 9999) setNeeds(old => old.map((row,j) => j === i ? {...row,[r]:n} : row))
          }} /></label>)}</div>
      </fieldset>)}
      {error && <p role="alert" className="rl-error">{t('Could not publish. The reports may have changed. Close and reopen to review again.','प्रकाशन नहीं हुआ। फिर खोलकर रिपोर्ट जाँचें।')}</p>}
      <div className="rl-actions rl-publish-actions">
        <button type="button" disabled={saving} className="rl-btn rl-btn--quiet" onClick={close}>{t('Cancel','रद्द करें')}</button>
        <button type="submit" disabled={saving || !resources.some(r => total(r)>0)} className="rl-btn">{saving ? t('Publishing…','प्रकाशित हो रहा है…') : t('Confirm and publish','पुष्टि करें और प्रकाशित करें')}</button>
      </div>
    </form>
  </dialog>
}
