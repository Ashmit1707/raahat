import { Fragment, useEffect, useState } from 'react'
import { Intake, useIntake } from './Intake'
import PublishDialog from './PublishDialog'
import Summary from './Summary'
import type { Draft } from './reports'
import { inbox, INCIDENTS, moveReport, preview, RESOURCE_NAMES, type Lang } from './data'
import { km, RADIUS_KM, WINDOW_H } from './reports'
import { timeAgo } from './useRelief'
import type { Resource } from './engine'

export default function Inbox({lang, select}: {lang: Lang; select: (id:string) => void}) {
  const { drafts, urgent } = inbox()
  const { rows, refresh, unavailable } = useIntake()
  const [approved, setApproved] = useState('')
  const confirmed = rows.find(r => r.id === approved && r.status === 'approved')
  const grouped = confirmed && drafts.some(d => d.reports.some(r => r.id === confirmed.reportId))
  useEffect(() => {
    if (!grouped) return
    document.getElementById('confirmation-'+approved)?.focus()
    setApproved('')
  }, [approved, grouped])
  const [error, setError] = useState(false)
  const [review, setReview] = useState<{draft: Draft; hub: string} | null>(null)
  const [opened, setOpened] = useState<string[]>([])
  const hi = lang === 'hi'
  async function attempt(action: () => void | Promise<void>) {
    try { await action(); setError(false) } catch { setError(true) }
  }
  return <><details className="rl-inbox">
    <summary>{hi ? 'कॉल और SMS' : 'Calls & SMS'}
      <small>{rows.filter(r => r.status !== 'approved').length} {hi ? 'समीक्षा के लिए' : 'to review'} · {drafts.length} {hi ? 'ड्राफ़्ट' : 'drafts'} · {urgent.length + rows.filter(r => r.status === 'urgent').length} {hi ? 'आपात रेफ़रल' : 'emergency referrals'}</small>
    </summary>
    {unavailable && <p role="alert">{hi ? 'कॉल और SMS उपलब्ध नहीं हैं।' : 'Call and SMS records unavailable.'}</p>}
    {rows.map(row => {
      const draft = row.reportId && drafts.find(d => d.reports.some(r => r.id === row.reportId))
      return <Fragment key={row.id}>
        <Intake key={row.revision} row={row} hi={hi} refresh={refresh} onApproved={setApproved} />
        {row.status === 'approved' && (draft || row.id === approved) &&
          <div className="rl-confirmation" tabIndex={-1} id={'confirmation-'+row.id}>
            <strong role="status">{hi ? 'रिपोर्ट स्वीकृत' : 'Report approved'}
              {draft && <> · {preview(draft, INCIDENTS[0].id).title[lang]}</>}
            </strong>
            {draft && <button type="button" className="rl-text-link" onClick={() => {
              const panel = document.getElementById('group-'+draft.id) as HTMLDetailsElement
              panel.open = true
              panel.querySelector('summary')?.focus({preventScroll:true})
              panel.scrollIntoView({block:'start'})
            }}>{hi ? 'समूह की घटना देखें' : 'View grouped incident'}</button>}
          </div>}
      </Fragment>
    })}
    <p>{hi ? `एक ही तरह की रिपोर्ट ${RADIUS_KM} किमी और ${WINDOW_H} घंटे के भीतर एक साथ रखी जाती हैं। समूह और केंद्र जाँचें, फिर दानदाताओं के लिए घटना प्रकाशित करें।` : `Raahat groups similar reports within ${RADIUS_KM} km and ${WINDOW_H} hours. Check each group and its drop-off hub before publishing the incident for donors.`}</p>
    {!drafts.length && !rows.length && <p>{hi ? 'समीक्षा के लिए कोई नई रिपोर्ट नहीं है।' : 'No new reports to review.'}</p>}
    {urgent.map(r => <div key={r.id} className="rl-referral">
      <strong>{hi ? '112/108 के लिए · रैंकिंग से बाहर' : '112/108 referral · Excluded from distribution'}</strong>
      <p>{r.summary[lang]}</p>
    </div>)}
    {error && <p role="alert">{hi ? 'सहेजा नहीं गया। फिर कोशिश करें।' : 'Could not save. Try again.'}</p>}
    {drafts.map((d,index) => {
      const nearest = INCIDENTS.reduce((a,b) => km(a,d) <= km(b,d) ? a : b)
      const hub = nearest.id
      const inc = preview(d,hub)
      return <details key={d.id} className="rl-draft" onToggle={e => { if (e.currentTarget.open && !opened.includes(d.id)) setOpened([...opened,d.id]) }}>
        <summary>{index+1}. {inc.title[lang]}
          <small>{d.reports.length} {hi ? 'रिपोर्ट' : d.reports.length === 1 ? 'report' : 'reports'} · {d.people} {hi ? 'लोग' : 'people'}</small>
          <span className="rl-chips">{Object.entries(d.needs).map(([r,n]) => <em key={r}>{n} {RESOURCE_NAMES[r as Resource][lang]}</em>)}</span>
        </summary>
        {opened.includes(d.id) && <Summary draft={d} lang={lang} />}
        <ul className="rl-calls">{d.reports.map(r => <li key={r.id}>
          <small>{r.language[lang]} · {timeAgo(r.at,lang)}</small>
          <p>{r.summary[lang]}</p>
          <small>{Object.entries(r.needs).map(([key,n]) => n + ' ' + RESOURCE_NAMES[key as Resource][lang]).join(' · ')}</small>
          {(drafts.length > 1 || d.reports.length > 1) && <label className="rl-field">{hi ? 'रिपोर्ट इस घटना में रखें' : 'Assign report to incident'}
            <select value={d.id} onChange={e => attempt(() => moveReport(r.id,e.target.value))}>
              {drafts.map((other,i) => <option key={other.id} value={other.id}>{i+1}. {preview(other,hub).title[lang]}</option>)}
              {d.reports.length > 1 && <option value="">{hi ? 'अलग ड्राफ़्ट' : 'Separate draft'}</option>}
            </select>
          </label>}
        </li>)}</ul>
        <button className="rl-btn" onClick={() => setReview({draft:d,hub})}>
          {hi ? 'घटना बनाएँ' : 'Create incident'}
        </button>
      </details>
    })}
  </details>
    {review && <PublishDialog draft={review.draft} hub={review.hub} lang={lang}
      close={() => setReview(null)} onPublished={() => { select(review.draft.id); setReview(null) }} />}
  </>
}
