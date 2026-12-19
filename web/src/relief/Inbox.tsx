import { useState } from 'react'
import { Intake, useIntake } from './Intake'
import { inbox, INCIDENTS, moveReport, preview, publish, RESOURCE_NAMES, type Lang } from './data'
import { timeAgo } from './useRelief'
import type { Resource } from './engine'

export default function Inbox({lang, select}: {lang: Lang; select: (id:string) => void}) {
  const { drafts, urgent } = inbox()
  const { rows, refresh, unavailable } = useIntake()
  const [error, setError] = useState(false)
  const [hubs, setHubs] = useState<Record<string,string>>({})
  const hi = lang === 'hi'
  async function attempt(action: () => void | Promise<void>) {
    try { await action(); setError(false) } catch { setError(true) }
  }
  return <details className="rl-inbox">
    <summary>{hi ? 'कॉल और SMS' : 'Calls & SMS'}
      <small>{rows.filter(r => r.status !== 'approved').length} {hi ? 'समीक्षा के लिए' : 'to review'} · {drafts.length} {hi ? 'ड्राफ़्ट' : 'drafts'} · {urgent.length + rows.filter(r => r.status === 'urgent').length} {hi ? 'आपात रेफ़रल' : 'emergency referrals'}</small>
    </summary>
    {unavailable && <p role="alert">{hi ? 'कॉल और SMS उपलब्ध नहीं हैं।' : 'Call and SMS records unavailable.'}</p>}
    {rows.map(row => <Intake key={row.id+':'+row.revision} row={row} hi={hi} refresh={refresh} />)}
    {urgent.map(r => <div key={r.id} className="rl-referral">
      <strong>{hi ? '112/108 के लिए · रैंकिंग से बाहर' : '112/108 referral · Excluded from distribution'}</strong>
      <p>{r.summary[lang]}</p>
    </div>)}
    {error && <p role="alert">{hi ? 'सहेजा नहीं गया। फिर कोशिश करें।' : 'Could not save. Try again.'}</p>}
    {drafts.map((d,index) => {
      const hub = hubs[d.id] || INCIDENTS[0].id
      const inc = preview(d,hub)
      return <details key={d.id} className="rl-draft">
        <summary>{index+1}. {inc.title[lang]}
          <small>{d.reports.length} {hi ? 'कॉल' : 'calls'} · {d.people} {hi ? 'लोग' : 'people'}</small>
          <span className="rl-chips">{Object.entries(d.needs).map(([r,n]) => <em key={r}>{n} {RESOURCE_NAMES[r as Resource][lang]}</em>)}</span>
        </summary>
        <ul className="rl-calls">{d.reports.map(r => <li key={r.id}>
          <small>{r.language[lang]} · {timeAgo(r.at,lang)}</small>
          <p>{r.summary[lang]}</p>
          {(drafts.length > 1 || d.reports.length > 1) && <label className="rl-field">{hi ? 'कॉल ले जाएँ' : 'Move call to'}
            <select value={d.id} onChange={e => attempt(() => moveReport(r.id,e.target.value))}>
              {drafts.map((other,i) => <option key={other.id} value={other.id}>{i+1}. {preview(other,hub).title[lang]}</option>)}
              {d.reports.length > 1 && <option value="">{hi ? 'अलग ड्राफ़्ट' : 'Separate draft'}</option>}
            </select>
          </label>}
        </li>)}</ul>
        <label className="rl-field">{hi ? 'राहत केंद्र' : 'Drop-off hub'}
          <select value={hub} onChange={e => setHubs({...hubs,[d.id]:e.target.value})}>
            {INCIDENTS.map(i => <option key={i.id} value={i.id}>{i.hub.name[lang]}</option>)}
          </select>
        </label>
        <div className="rl-hub"><small>{hi ? 'सार्वजनिक पूर्वावलोकन' : 'Public preview'}</small>
          <strong>{inc.title[lang]}</strong>{inc.place[lang]}<p>{inc.summary[lang]}</p>
          {Object.entries(d.needs).map(([r,n]) => <span key={r}>{n} {RESOURCE_NAMES[r as Resource][lang]}</span>)}
        </div>
        <button className="rl-btn" onClick={e => {
          const panel = e.currentTarget.closest('details.rl-inbox')
          attempt(async () => { await publish(d,hub); select(d.id); panel?.removeAttribute('open') })
        }}>{hi ? 'घटना प्रकाशित करें' : 'Publish incident'}</button>
      </details>
    })}
  </details>
}
