import { api, ready, shared, staffValue } from './shared'
import Suppliers from './Suppliers'
import Inbox from './Inbox'
import { lazy, Suspense, useEffect, useState } from 'react'
import { Map as MapIcon, Check, Pencil, PhoneIncoming, Play, RotateCcw, Trash2, TriangleAlert, X } from 'lucide-react'
import { INCIDENTS, villageName, callsFor, cancelOffer, groupLabel, groupsFor, allIncidents, loadPlan, offersFor, resetDrill, RESOURCE_NAMES, savePlan, type Lang } from './data'
import { stillNeeded, planDistribution, validatePlan, type Allocation } from './engine'
import { explain, holds, type Advice } from './advice'
import { useOffers, timeAgo } from './useRelief'
import './relief.css'

const IncidentMap = lazy(() => import('./IncidentMap'))

const copy = {
  en: {
    title: 'Coordinator board', sim: 'Drill data on this device. No messages are sent.',
    incidents: 'Incidents',
    calls: 'Incident reports', callsSum: (c: number, p: number) => `${c} ${c === 1 ? "report" : "reports"} · about ${p} people affected`,
    groups: 'Who needs what',
    offers: 'Contributions', offersSum: (n: number) => `${n} active pledge${n === 1 ? '' : 's'}`, cancel: 'Cancel pledge', cancelled: 'Cancelled', fromPublic: 'Community pledge',
    plan: 'Distribution', run: 'Run distribution', rerun: 'Re-run distribution',
    notRun: 'Match this incident’s pledges to groups most exposed to the cold first. Review the proposed amounts before approving.',
    approve: 'Approve plan', deliver: 'Mark delivered', proposed: 'Proposed', approved: 'Approved', delivered: 'Delivered',
    shortTitle: 'Still short', shortNone: 'This plan covers all reported needs.',
    stale: (n: number) => `${n} planned line${n === 1 ? '' : 's'} lost a cancelled pledge. Re-run the distribution.`,
    changed: 'New pledges can cover part of the shortage. Re-run the distribution.',
    valid: 'Plan checked: no supplier over-promised, no group over-supplied.',
    reset: 'Reset demo data', handover: 'Open handover check',
    edit: 'Edit', doneEdit: 'Done', edited: 'edited', amount: 'Amount', supplier: 'From', recipient: 'To', remove: 'Remove line',
    problems: 'Fix the highlighted amounts before approving.',
    over: (from: string, used: number, qty: number) => `${from} would give ${used}, but pledged only ${qty}.`,
    extra: (who: string, got: number, need: number, r: string) => `${who} would get ${got} ${r}, but needs ${need}.`,
  },
  hi: {
    title: 'समन्वयक बोर्ड', sim: 'इसी डिवाइस पर अभ्यास का डेटा। कोई संदेश नहीं भेजा जाता।',
    incidents: 'घटनाएँ',
    calls: 'घटना की रिपोर्ट', callsSum: (c: number, p: number) => `${c} रिपोर्ट, करीब ${p} लोग प्रभावित`,
    groups: 'किसे क्या चाहिए',
    offers: 'योगदान', offersSum: (n: number) => `${n} सक्रिय वादे`, cancel: 'वादा रद्द करें', cancelled: 'रद्द', fromPublic: 'समुदाय का योगदान',
    plan: 'वितरण', run: 'वितरण चलाएँ', rerun: 'वितरण दोबारा चलाएँ',
    notRun: 'इस घटना के वादे समूहों से मिलाएँ, सबसे ज़्यादा ठंड में फँसे लोग पहले। मंज़ूरी से पहले मात्रा जाँचें।',
    approve: 'योजना मंज़ूर करें', deliver: 'पहुँचा दिया', proposed: 'प्रस्तावित', approved: 'मंज़ूर', delivered: 'पहुँचाया',
    shortTitle: 'अब भी कमी', shortNone: 'इस योजना में सभी ज़रूरतें शामिल हैं।',
    stale: (n: number) => `${n} योजना-पंक्तियों का वादा रद्द हुआ। वितरण दोबारा चलाएँ।`,
    changed: 'नए वादे कमी का कुछ हिस्सा पूरा कर सकते हैं। वितरण दोबारा चलाएँ।',
    valid: 'योजना जाँची गई: किसी सप्लायर से ज़्यादा नहीं लिया, किसी समूह को ज़्यादा नहीं दिया।',
    reset: 'डेमो डेटा रीसेट करें', handover: 'हैंडओवर जाँच खोलें',
    edit: 'बदलें', doneEdit: 'हो गया', edited: 'बदला गया', amount: 'मात्रा', supplier: 'कहाँ से', recipient: 'किसे', remove: 'पंक्ति हटाएँ',
    problems: 'मंज़ूरी से पहले इन्हें ठीक करें:',
    over: (from: string, used: number, qty: number) => `${from} से ${used} लिए जा रहे हैं, पर वादा सिर्फ़ ${qty} का है।`,
    extra: (who: string, got: number, need: number, r: string) => `${who} को ${got} ${r} मिल रहे हैं, पर ज़रूरत ${need} की है।`,
  },
}

export default function Board({ lang }: { lang: Lang }) {
  const t = copy[lang]
  const offers = useOffers(true)
  const incidents = !shared || ready() ? allIncidents() : INCIDENTS
  const [selected, setId] = useState(incidents[0].id)
  const inc = incidents.find(i => i.id === selected) ?? incidents[0]
  const id = inc.id
  const [showMap, setShowMap] = useState(false)
  const [panel, setPanel] = useState<'offers' | 'plan' | 'calls'>('offers')
  const [failed, setFailed] = useState(false)
  // useOffers refreshes the board on local writes and cross-tab storage events.
  const plan = loadPlan(id)
  const [saving, setSaving] = useState(false)
  const [editing, setEditing] = useState('')
  const [latest, setLatest] = useState<Advice | null>(null)

  useEffect(() => {
    setEditing('')
    const tabs = document.querySelector<HTMLElement>('.rl-tabs')
    const current = tabs?.querySelector<HTMLElement>('[aria-pressed="true"]')
    if (tabs && current) tabs.scrollLeft = current.offsetLeft - tabs.offsetLeft
  }, [id])

  if (shared && !ready()) return <p role="status">{lang==='hi'?'बोर्ड से जुड़ रहे हैं…':'Connecting to the board…'}</p>
  const groups = groupsFor(id)
  const mine = offersFor(id, offers)
  const calls = callsFor(id)
  const offerOf = (oid: string) => mine.find((o) => o.id === oid)
  const stale = (plan ?? []).filter((a) => a.status !== 'delivered' && offerOf(a.offerId)?.status === 'cancelled')
  const live = (plan ?? []).filter((a) => !stale.includes(a))
  const advice = latest?.id === id && holds(latest, live) ? latest : null
  const nameOf = (about: string) => offerOf(about)?.from ?? groupLabel(about, lang)
  // Delivery belongs to a recipient. A single pledge may supply several groups.
  const contributions = mine.map(offer => {
    const lines = live.filter(line => line.offerId === offer.id)
    const quantity = (status: Allocation['status']) =>
      lines.reduce((sum, line) => sum + (line.status === status ? line.qty : 0), 0)
    const delivered = quantity('delivered')
    const pending = lines.filter(line => line.status === 'approved')
    const proposed = quantity('proposed')
    const unassigned = offer.qty - delivered - quantity('approved') - proposed
    return { offer, delivered, pending, proposed, unassigned, fulfilled: delivered === offer.qty }
  })
  const remaining = stillNeeded(groups, mine, plan)
  const donorNames = new Set(contributions
    .filter(c => c.offer.status === 'active' || c.delivered > 0)
    .map(c => c.offer.from.trim().toLowerCase()).filter(Boolean))
  const fulfilledCount = contributions.filter(c => c.fulfilled).length
  const outstanding = contributions.filter(c => !c.fulfilled && c.offer.status === 'active')
  const shortages = plan ? groups.flatMap((g) => (Object.entries(g.needs) as [keyof typeof g.needs, number][]).map(([r, n]) => {
    const got = live.filter((a) => a.groupId === g.id && a.resource === r).reduce((s, a) => s + a.qty, 0)
    return { g, r, qty: n - got }
  })).filter((s) => s.qty > 0) : []
  const problems = plan ? validatePlan(groups, mine, live) : []
  function issuesFor(line: Allocation) {
    const messages: string[] = []
    const offer = offerOf(line.offerId)
    const used = live.filter(a => a.offerId === line.offerId).reduce((n,a) => n+a.qty,0)
    if (offer && used > offer.qty) messages.push(t.over(offer.from, used, offer.qty))
    const need = groups.find(g => g.id === line.groupId)?.needs[line.resource] ?? 0
    const got = live.filter(a => a.groupId === line.groupId && a.resource === line.resource).reduce((n,a) => n+a.qty,0)
    if (got > need) messages.push(t.extra(groupLabel(line.groupId, lang), got, need, RESOURCE_NAMES[line.resource][lang]))
    return messages
  }
  const spare = (r: string) => outstanding.some(c => c.offer.resource === r && c.unassigned > 0)
  const canCover = shortages.some((s) => spare(s.r))

  const save = async (next: Allocation[] | null) => {
    if (saving) return
    setSaving(true)
    try {
      await savePlan(id, next)
      setFailed(false)
    } catch {
      setFailed(true)
    } finally {
      setSaving(false)
    }
  }
  const cancel = async (offerId: string, description: string) => {
    if (saving || !window.confirm(description)) return
    setSaving(true)
    try {
      await cancelOffer(offerId)
      setEditing('')
      setFailed(false)
    } catch {
      setFailed(true)
    } finally {
      setSaving(false)
    }
  }
  const complete = live.length > 0 && !shortages.length && !problems.length && live.every(a => a.status === 'delivered')
  const run = async () => {
    setEditing('')
    if (!shared) return save(planDistribution(groups, mine, plan ?? []).allocations)
    if (saving) return
    setSaving(true)
    try {
      const next = await api('coordinator/suggest/' + id, {}) as Omit<Advice, 'id'>
      await savePlan(id, next.lines, next.version)
      setLatest({ ...next, id })
      setFailed(false)
    } catch {
      setFailed(true)
      window.dispatchEvent(new Event('relief-refresh'))
    } finally {
      setSaving(false)
    }
  }
  const approveAll = () => {
    setEditing('')
    return save(live.map(a => a.status === 'proposed' ? { ...a, status: 'approved' } : a))
  }
  const deliver = (aid: string) => {
    if (problems.length || saving) return
    setEditing('')
    return save(live.map(a => a.id === aid && a.status === 'approved' ? { ...a, status: 'delivered' } : a))
  }
  // A coordinator edit makes the line manual (kept on re-runs) and sends it back for approval.
  const change = (aid: string, patch: Partial<Allocation>) => save(live.map((a) => (a.id === aid ? { ...a, ...patch, manual: true, status: 'proposed' } : a)))
  const remove = (aid: string) => { setEditing(''); save(live.filter((a) => a.id !== aid)) }
  const status = { proposed: t.proposed, approved: t.approved, delivered: t.delivered }
  const hi = lang === "hi"
  const incidentStatus = (iid: string) => {
    const p = loadPlan(iid)
    if (!p) return hi ? 'योजना बनाएँ' : 'No plan yet'
    const lines = p.filter(a => a.status === 'delivered' || offers.some(o => o.id === a.offerId && o.status === 'active'))
    const short = groupsFor(iid).some(g => Object.entries(g.needs).some(([r, n]) =>
      n > lines.filter(a => a.groupId === g.id && a.resource === r).reduce((sum, a) => sum + a.qty, 0)))
    if (short) return t.shortTitle
    if (lines.some(a => a.status === 'proposed')) return hi ? 'मंज़ूरी बाकी' : 'Awaiting approval'
    if (lines.some(a => a.status === 'approved')) return hi ? 'डिलीवरी बाकी' : 'Awaiting delivery'
    return t.delivered
  }

  return (
    <div className="rl-page rl-board" lang={lang}>
      <header className="rl-board-head">
        <div className="board-toolbar">
          <h1>{t.title}</h1>
          <button type="button" aria-expanded={showMap} className="rl-btn rl-btn--small" onClick={() => setShowMap(open => !open)}>
            <MapIcon size={18} aria-hidden="true" />
            {showMap ? (hi ? 'नक्शा छिपाएँ' : 'Hide map') : (hi ? 'घटना मानचित्र' : 'Incident map')}
          </button>
        </div>

        {!shared && <p className="rl-note">{t.sim}</p>}
      </header>

      {showMap && <Suspense fallback={<p role="status">{hi ? 'नक्शा खुल रहा है…' : 'Loading incident map…'}</p>}>
        <IncidentMap incidents={incidents} current={inc} select={setId} lang={lang} />
      </Suspense>}
      <Inbox lang={lang} select={next => {
        setId(next)
        setPanel('offers')
        requestAnimationFrame(() => document.getElementById('workspace-title')?.focus())
      }} />
      {failed && <p role="alert">{lang === 'hi' ? 'सहेजा नहीं गया' : 'Could not save changes'}</p>}
      <div className="board-layout">
      <label className="incident-picker">
        {t.incidents}
        <select value={id} onChange={e => setId(e.target.value)}>
          {incidents.map(i => <option key={i.id} value={i.id}>{i.title[lang]}</option>)}
        </select>
      </label>
      <nav className="rl-tabs" aria-label={t.incidents}>
        <h2>{t.incidents} · {incidents.length}</h2>
        {incidents.map((i) => {
          return (
            <button key={i.id} type="button" aria-pressed={i.id === id} onClick={() => setId(i.id)}>
              <img src={i.photo.src} width="52" height="52" alt="" />
              <span>{i.title[lang]}</span>
              <small>{i.place[lang].split(',')[0]} · {incidentStatus(i.id)}</small>
            </button>
          )
        })}
      </nav>

      <div className="workspace" key={id}>
        <div className="workspace-header">
          <h2 id="workspace-title" tabIndex={-1} role="status">{inc.title[lang]}</h2>
          <a href={`#incident/${id}`}>{hi ? 'योगदान पेज देखें' : 'View donor page'}</a>
        </div>
        <p className="rl-note">{inc.hub.name[lang]} · {incidentStatus(id)}</p>
        <div className="coverage">
          <h3>{hi ? 'ज़रूरत के मुकाबले वादे' : 'Pledged against need'}</h3>
          <span>{donorNames.size} {hi ? 'दाता नाम' : donorNames.size === 1 ? 'donor name' : 'donor names'}</span>
          <ul>
            {(['blankets','meals','shelter'] as const).map(r => {
              const total = groups.reduce((n,g) => n + (g.needs[r] ?? 0), 0)
              const covered = total - (remaining[r] ?? 0)
              return <li key={r}>
                <span>{RESOURCE_NAMES[r][lang]}</span>
                <strong>{total ? covered + ' / ' + total : hi ? 'ज़रूरत नहीं' : 'None needed'}</strong>
                <progress aria-label={RESOURCE_NAMES[r][lang]} max={total || 1} value={covered} />
              </li>
            })}
          </ul>
        </div>
        <nav className="work-switch" aria-label={hi ? 'घटना का काम' : 'Incident tasks'}>
          {(['offers','plan','calls'] as const).map(key =>
            <button key={key} aria-pressed={panel === key} onClick={() => setPanel(key)}>
              {key === 'offers' ? (hi ? 'योगदान' : 'Pledges') + ' (' + mine.length + ')' :
               key === 'plan' ? t.plan : hi ? 'रिपोर्ट' : 'Reports'}
            </button>)}
        </nav>
      <div className="rl-board-grid" data-panel={panel}>
        <section className="rl-panel" aria-labelledby="rl-calls">
          <h2 id="rl-calls"><PhoneIncoming size={22} aria-hidden="true" />{t.calls}</h2>
          <p className="rl-panel-sum">{t.callsSum(calls.length, groups.reduce((s, g) => s + g.people, 0))}</p>
          <details key={id}>
            <summary>{hi ? 'कॉल और SMS देखें' : 'Read calls and texts'}</summary>
          <ol className="rl-calls">
            {calls.map((c, index) => <li key={c.at + index}><span className="rl-time">{c.at.includes('T') ? timeAgo(c.at, lang) : c.at} · {c.language[lang]}</span><p>{c.summary[lang]}</p></li>)}
          </ol>
          </details>
          <h3>{t.groups}</h3>
          <ul className="rl-groups">
            {groups.map((g) => (
              <li key={g.id}><span>{groupLabel(g.id, lang)}</span>
                <span className="rl-chips">{Object.entries(g.needs).map(([r, n]) => <em key={r}>{n} {RESOURCE_NAMES[r as keyof typeof RESOURCE_NAMES][lang]}</em>)}</span></li>
            ))}
          </ul>
        </section>

        <section className="rl-panel" aria-labelledby="rl-offers">
          <h2 id="rl-offers">{t.offers}</h2>
          <p className="rl-panel-sum" role="status">
            {t.offersSum(outstanding.length)} · {fulfilledCount} {hi ? 'पूरे हुए' : 'fulfilled'}
            {mine.length > outstanding.length + fulfilledCount &&
              ` · ${mine.length - outstanding.length - fulfilledCount} ${t.cancelled}`}
          </p>
          {!outstanding.length && (!plan || shortages.length > 0) && <p className="rl-note">
            {hi ? 'नई मदद की प्रतीक्षा है। कमी देखने के लिए वितरण खोलें।' : 'Waiting for pledges. Open Distribution to check shortages.'}
          </p>}
          {outstanding.length > 0 && !problems.length && <p className="rl-note">
            {!plan ? (hi ? 'पहले वितरण चलाएँ, फिर योजना मंज़ूर करें।' : 'Run distribution and approve the plan before confirming deliveries.')
              : live.some(a => a.status === 'approved')
                ? (hi ? 'समूह से पुष्टि के बाद ही डिलीवरी दर्ज करें।' : 'Confirm each handoff only after the group receives it.')
                : live.some(a => a.status === 'proposed')
                  ? (hi ? 'डिलीवरी से पहले योजना मंज़ूर करें।' : 'Approve the plan before confirming deliveries.')
                  : canCover ? (hi ? 'उपलब्ध मदद बाँटने के लिए वितरण दोबारा चलाएँ।' : 'Re-run distribution to assign available supplies.')
                  : (hi ? 'बची हुई मदद बैकअप के लिए उपलब्ध है।' : 'Unassigned supplies are available as backup.')}
          </p>}
          <ul className="rl-offers">
            {contributions.map(({offer: o, delivered, fulfilled, pending, proposed, unassigned}) => {
              const cancelled = o.status === 'cancelled'
              const remaining = o.qty - delivered
              const resource = RESOURCE_NAMES[o.resource][lang]
              const label = fulfilled ? (hi ? 'पूरा हुआ' : 'Fulfilled')
                : cancelled ? (delivered ? (hi ? 'शेष रद्द' : 'Remainder cancelled') : t.cancelled)
                : delivered ? (hi ? 'आंशिक डिलीवरी' : 'Partly delivered')
                : pending.length ? (hi ? 'डिलीवरी बाकी' : 'Awaiting delivery')
                : proposed ? (hi ? 'मंज़ूरी बाकी' : 'Awaiting approval')
                : (hi ? 'उपलब्ध' : 'Available')
              return (
                <li key={o.id} className="rl-contribution" data-fulfilled={fulfilled}>
                  <span className="donor-initial" aria-hidden="true">{o.from.trim().charAt(0).toUpperCase()}</span>
                  <div>
                    <strong>{o.qty} {resource}</strong>
                    <span>{o.from} · {villageName(o.place,lang)}{o.source === 'public' && ' · ' + t.fromPublic}</span>
                  </div>
                  <em className={cancelled && !fulfilled ? 'rl-tag rl-tag--off' : 'rl-tag'}>{label}</em>
                  <p className="rl-note">
                    {hi ? `${o.qty} में से ${delivered} पहुँचाए` : `${delivered} of ${o.qty} delivered`}
                    {!fulfilled && (cancelled ? ` · ${remaining} ${hi ? 'रद्द' : 'cancelled'}`
                      : <>
                        {proposed > 0 && ` · ${proposed} ${hi ? 'प्रस्तावित' : 'proposed'}`}
                        {unassigned > 0 && ` · ${unassigned} ${hi ? 'उपलब्ध' : 'unassigned'}`}
                      </>)}
                  </p>
                  {pending.map(a => (
                    <button key={a.id} type="button" className="rl-btn rl-btn--small"
                      disabled={saving || problems.length > 0} onClick={() => deliver(a.id)}>
                      <Check size={16} aria-hidden="true" />
                      {hi ? 'डिलीवरी दर्ज करें' : 'Confirm delivery'} · {a.qty} {resource} → {groupLabel(a.groupId,lang)}
                    </button>
                  ))}
                  {!fulfilled && !cancelled && <button type="button" className="rl-cancel" disabled={saving}
                    onClick={() => cancel(o.id, hi
                      ? `${o.from} के शेष ${remaining} ${resource} रद्द करें? दर्ज डिलीवरी बनी रहेंगी।`
                      : `Cancel ${remaining} ${resource} from ${o.from}? Confirmed deliveries will be kept.`)}>
                    <X size={14} aria-hidden="true" />
                    {delivered ? (hi ? `शेष ${remaining} रद्द करें` : `Cancel remaining ${remaining}`) : t.cancel}
                  </button>}
                </li>
              )
            })}
          </ul>
          <p className="rl-note">{hi ? 'राहत केंद्र' : 'Relief hub'} · {inc.hub.name[lang]}</p>
        </section>

        <section className="rl-panel rl-panel--plan" aria-labelledby="rl-plan">
          <h2 id="rl-plan" tabIndex={-1}>{t.plan} · {inc.place[lang].split(',')[0]}</h2>
          {plan && live.length > 0 && !complete && <p className="rl-note">{live.some(a => a.status === 'proposed')
            ? (hi ? 'राशि और समूह जाँचें, फिर योजना मंज़ूर करें।' : 'Check each quantity and recipient, then approve the plan.')
            : live.some(a => a.status === 'approved')
              ? (hi ? 'समूह से मिलने की पुष्टि के बाद ही डिलीवरी दर्ज करें।' : 'Mark each delivery once the group confirms receipt.')
              : (hi ? 'सभी तय डिलीवरी पूरी हुईं।' : 'All planned deliveries confirmed.')}</p>}
          {!complete && stale.length > 0 && <p className="rl-alert" role="alert"><TriangleAlert size={20} aria-hidden="true" />{t.stale(stale.length)}</p>}
          {plan && !problems.length && !stale.length && canCover && <p className="rl-alert" role="status"><TriangleAlert size={20} aria-hidden="true" />{t.changed}</p>}
          {!complete && <button type="button" className="rl-btn rl-btn--wide" disabled={saving} onClick={run}><Play size={20} aria-hidden="true" />{plan ? t.rerun : t.run}</button>}
          {!plan ? <p className="rl-note">{t.notRun}</p> : (
            <>
              {advice?.celsius != null && <p className="rl-note">{hi ? 'अगले 12 घंटे में राहत केंद्र पर न्यूनतम तापमान' : 'Lowest forecast at the hub in the next 12 hours'}: {String(Math.round(advice.celsius)).replace('-', '−')} °C · <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo</a></p>}
              {advice?.assumed.map(text => <p className="rl-note" key={text}>{explain(text, lang, nameOf)}</p>)}
              {advice?.alerts.map(a => <p className="rl-alert" role="alert" key={a.about + a.text}><TriangleAlert size={20} aria-hidden="true" />{nameOf(a.about)}: {explain(a.text, lang)}</p>)}
              <ul className="rl-lines">
                {live.map((a) => (
                  <li key={a.id} className={`is-${a.status}`}>
                    <strong>{a.qty} {RESOURCE_NAMES[a.resource][lang]}</strong>
                    <span>{offerOf(a.offerId)?.from} → {groupLabel(a.groupId, lang)}</span>
                    <span className="rl-line-end">
                      <em className="rl-tag" key={a.status}>{status[a.status]}{a.manual ? ` · ${t.edited}` : ''}</em>
                      {a.status === 'approved' && <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" disabled={saving || problems.length > 0} onClick={() => deliver(a.id)}><Check size={16} aria-hidden="true" />{t.deliver}</button>}
                      {a.status !== 'delivered' && <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" aria-expanded={editing === a.id} onClick={() => setEditing(editing === a.id ? '' : a.id)}><Pencil size={16} aria-hidden="true" />{editing === a.id ? t.doneEdit : t.edit}</button>}
                    </span>
                    {a.status !== 'delivered' && advice?.reasons[a.id] && <small className="rl-why">{[advice.reasons[a.id], ...(advice.notes[a.id] ?? [])].map(text => explain(text, lang)).join(' · ')}</small>}
                    {problems.length > 0 && <div className="rl-line-errors">
                      {issuesFor(a).map(message => <p className="rl-error" key={message}>{message}</p>)}
                    </div>}
                    {editing === a.id && a.status !== 'delivered' && (
                      <div className="rl-edit">
                        <label className="rl-field"><span>{t.amount}</span>
                          <input type="number" inputMode="numeric" min={1} value={a.qty} onChange={(e) => change(a.id, { qty: Math.max(1, Math.floor(Number(e.target.value) || 1)) })} />
                        </label>
                        <label className="rl-field"><span>{t.supplier}</span>
                          <select value={a.offerId} onChange={(e) => change(a.id, { offerId: e.target.value })}>
                            {outstanding.filter(c => c.offer.resource === a.resource).map(({offer: o, delivered}) =>
                              <option key={o.id} value={o.id}>{o.from} · {villageName(o.place,lang)} ({o.qty - delivered})</option>)}
                          </select>
                        </label>
                        <label className="rl-field"><span>{t.recipient}</span>
                          <select value={a.groupId} onChange={(e) => change(a.id, { groupId: e.target.value })}>
                            {groups.filter((g) => (g.needs[a.resource] ?? 0) > 0).map((g) => <option key={g.id} value={g.id}>{groupLabel(g.id, lang)}</option>)}
                          </select>
                        </label>
                        <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" onClick={() => remove(a.id)}><Trash2 size={16} aria-hidden="true" />{t.remove}</button>
                      </div>
                    )}
                  </li>
                ))}
              </ul>
              {problems.length > 0 && <div className="rl-alert" role="alert"><TriangleAlert size={20} aria-hidden="true" /><div><p>{t.problems}</p></div></div>}
              {live.some((a) => a.status === 'proposed') && <button type="button" className="rl-btn rl-btn--wide" onClick={approveAll} disabled={saving || problems.length > 0}><Check size={20} aria-hidden="true" />{t.approve}</button>}
              {shortages.length > 0 && <h3>{t.shortTitle}</h3>}
              {shortages.length ? (
                <ul className="rl-short">
                  {Object.keys(RESOURCE_NAMES).map(name => {
                    const resource = name as keyof typeof RESOURCE_NAMES
                    const gaps = shortages.filter(s => s.r === resource)
                    if (!gaps.length) return null
                    const total = gaps.reduce((n,s) => n + s.qty, 0)
                    const qty = Math.min(total, remaining[resource] ?? 0)
                    return <li key={resource}>
                      <strong>{total} {RESOURCE_NAMES[resource][lang]}</strong>
                      <p className="rl-note">{gaps.map(s => groupLabel(s.g.id,lang) + ' · ' + s.qty).join(' / ')}</p>
                      {shared && qty > 0 && <Suppliers key={id + resource + qty} lang={lang} incident={inc} resource={resource} qty={qty} />}
                    </li>
                  })}
                </ul>
              ) : !problems.length && <p className="rl-ok"><Check size={18} aria-hidden="true" />{complete ? (hi ? 'सभी ज़रूरतों की डिलीवरी पूरी हुई।' : 'All requested supplies delivered.') : t.shortNone}</p>}
              {live.length > 0 && !complete && !problems.length && <p className="rl-note">{t.valid}</p>}
            </>
          )}
        </section>
      </div>

      </div>
      </div>
      <div className="rl-actions rl-board-foot">
        {!shared && <a className="rl-btn rl-btn--quiet" href="#handover">{t.handover}</a>}
        {(!shared || staffValue('canResetDemo') === true) &&
          <button type="button" className="rl-btn rl-btn--quiet" onClick={async () => {
            if (shared && !window.confirm(lang === 'hi'
              ? 'सभी के लिए साझा रिपोर्ट, प्रकाशित घटनाएँ, दान और वितरण योजनाएँ हटाएँ? कॉल और SMS के विवरण सुरक्षित रहेंगे और स्वीकृत रिपोर्ट फिर से समीक्षा के लिए खुलेंगी।'
              : 'Clear shared reports, published incidents, pledges and distribution plans for everyone? Calls and SMS will keep their saved details and return to review if approved.')) return
            try {
              await resetDrill()
              setId(incidents[0].id)
              setEditing('')
              setFailed(false)
              window.dispatchEvent(new Event('relief-reset'))
            } catch { setFailed(true) }
          }}><RotateCcw size={18} aria-hidden="true" />{t.reset}</button>}
      </div>
    </div>
  )
}
