import { useEffect, useState } from 'react'
import { ArrowRight, Check, PhoneIncoming, Play, RotateCcw, TriangleAlert, X } from 'lucide-react'
import { callsFor, cancelOffer, GROUP_LABELS, groupsFor, INCIDENTS, loadPlan, offersFor, resetDrill, RESOURCE_NAMES, savePlan, STORE_EVENT, type Lang } from './data'
import { planDistribution, validatePlan, type Allocation } from './engine'
import { useOffers } from './useRelief'
import './relief.css'

const copy = {
  en: {
    title: 'Coordinator board', sim: 'Drill data on this device. No messages are sent.',
    incidents: 'Incidents',
    calls: 'Distress calls', callsSum: (c: number, p: number) => `${c} calls, about ${p} people affected`,
    groups: 'Who needs what',
    offers: 'Contributions', offersSum: (n: number) => `${n} active pledges`, cancel: 'Mark cancelled', cancelled: 'Cancelled', fromPublic: 'New pledge',
    plan: 'Distribution', run: 'Run distribution', rerun: 'Re-run distribution',
    notRun: 'No plan yet. Running the distribution matches pledges to needs: most exposed people first, warmth before food, nearby suppliers first.',
    approve: 'Approve plan', deliver: 'Mark delivered', proposed: 'Proposed', approved: 'Approved', delivered: 'Delivered',
    shortTitle: 'Still short', shortNone: 'Every need in this incident is covered.',
    stale: (n: number) => `${n} planned line${n === 1 ? '' : 's'} lost a cancelled pledge. Re-run the distribution.`,
    changed: 'New pledges can cover part of the shortage. Re-run the distribution.',
    valid: 'Plan checked: no supplier over-promised, no group over-supplied.',
    reset: 'Reset drill', handover: 'Open handover check',
  },
  hi: {
    title: 'समन्वयक बोर्ड', sim: 'इसी डिवाइस पर अभ्यास का डेटा। कोई संदेश नहीं भेजा जाता।',
    incidents: 'घटनाएँ',
    calls: 'मदद की कॉल', callsSum: (c: number, p: number) => `${c} कॉल, करीब ${p} लोग प्रभावित`,
    groups: 'किसे क्या चाहिए',
    offers: 'योगदान', offersSum: (n: number) => `${n} सक्रिय वादे`, cancel: 'रद्द दर्ज करें', cancelled: 'रद्द', fromPublic: 'नया वादा',
    plan: 'वितरण', run: 'वितरण चलाएँ', rerun: 'वितरण दोबारा चलाएँ',
    notRun: 'अभी कोई योजना नहीं। वितरण चलाने पर वादे ज़रूरतों से मिलाए जाते हैं: सबसे ज़्यादा ठंड में फँसे लोग पहले, खाने से पहले गर्माहट, पास के सप्लायर पहले।',
    approve: 'योजना मंज़ूर करें', deliver: 'पहुँचा दिया', proposed: 'प्रस्तावित', approved: 'मंज़ूर', delivered: 'पहुँचाया',
    shortTitle: 'अब भी कमी', shortNone: 'इस घटना की हर ज़रूरत पूरी है।',
    stale: (n: number) => `${n} योजना-पंक्तियों का वादा रद्द हुआ। वितरण दोबारा चलाएँ।`,
    changed: 'नए वादे कमी का कुछ हिस्सा पूरा कर सकते हैं। वितरण दोबारा चलाएँ।',
    valid: 'योजना जाँची गई: किसी सप्लायर से ज़्यादा नहीं लिया, किसी समूह को ज़्यादा नहीं दिया।',
    reset: 'अभ्यास रीसेट करें', handover: 'हैंडओवर जाँच खोलें',
  },
}

export default function Board({ lang }: { lang: Lang }) {
  const t = copy[lang]
  const offers = useOffers()
  const [id, setId] = useState(INCIDENTS[0].id)
  const [plan, setPlan] = useState<Allocation[] | null>(() => loadPlan(INCIDENTS[0].id))

  useEffect(() => {
    const refresh = () => setPlan(loadPlan(id))
    refresh()
    window.addEventListener(STORE_EVENT, refresh)
    return () => window.removeEventListener(STORE_EVENT, refresh)
  }, [id])

  const inc = INCIDENTS.find((i) => i.id === id)!
  const groups = groupsFor(id)
  const mine = offersFor(id, offers)
  const calls = callsFor(id)
  const active = mine.filter((o) => o.status === 'active')
  const offerOf = (oid: string) => mine.find((o) => o.id === oid)
  const stale = (plan ?? []).filter((a) => a.status !== 'delivered' && offerOf(a.offerId)?.status === 'cancelled')
  const live = (plan ?? []).filter((a) => !stale.includes(a))
  const shortages = plan ? groups.flatMap((g) => (Object.entries(g.needs) as [keyof typeof g.needs, number][]).map(([r, n]) => {
    const got = live.filter((a) => a.groupId === g.id && a.resource === r).reduce((s, a) => s + a.qty, 0)
    return { g, r, qty: n - got }
  })).filter((s) => s.qty > 0) : []
  const problems = plan ? validatePlan(groups, mine, live) : []
  const spare = (r: string) => active.filter((o) => o.resource === r).reduce((s, o) => s + o.qty, 0) - live.filter((a) => a.resource === r && offerOf(a.offerId)?.status === 'active').reduce((s, a) => s + a.qty, 0)
  const canCover = shortages.some((s) => spare(s.r) > 0)

  const save = (next: Allocation[] | null) => { setPlan(next); savePlan(id, next) }
  const run = () => save(planDistribution(groups, mine, plan ?? []).allocations)
  const approveAll = () => save(live.map((a) => (a.status === 'proposed' ? { ...a, status: 'approved' } : a)))
  const deliver = (aid: string) => save(live.map((a) => (a.id === aid ? { ...a, status: 'delivered' } : a)))
  const status = { proposed: t.proposed, approved: t.approved, delivered: t.delivered }
  const openNeed = (iid: string) => {
    const p = loadPlan(iid)
    return p === null ? null : groupsFor(iid).reduce((s, g) => s + Object.entries(g.needs).reduce((x, [r, n]) => x + Math.max(0, (n ?? 0) - p.filter((a) => a.groupId === g.id && a.resource === r).reduce((y, a) => y + a.qty, 0)), 0), 0)
  }

  return (
    <div className="rl-page rl-board" lang={lang}>
      <header className="rl-board-head">
        <h1>{t.title}</h1>
        <p className="rl-note">{t.sim}</p>
      </header>

      <nav className="rl-tabs" aria-label={t.incidents}>
        {INCIDENTS.map((i) => {
          const n = openNeed(i.id)
          return (
            <button key={i.id} type="button" aria-pressed={i.id === id} onClick={() => setId(i.id)}>
              <span>{i.title[lang]}</span>
              <small>{i.place[lang]}{n ? ` · ${n} ${lang === 'hi' ? 'कमी' : 'short'}` : ''}</small>
            </button>
          )
        })}
      </nav>

      <div className="rl-board-grid">
        <section className="rl-panel" aria-labelledby="rl-calls">
          <h2 id="rl-calls"><PhoneIncoming size={22} aria-hidden="true" />{t.calls}</h2>
          <p className="rl-panel-sum">{t.callsSum(calls.length, groups.reduce((s, g) => s + g.people, 0))}</p>
          <ol className="rl-calls">
            {calls.map((c) => <li key={c.at + c.summary.en}><span className="rl-time">{c.at} · {c.language[lang]}</span><p>{c.summary[lang]}</p></li>)}
          </ol>
          <h3>{t.groups}</h3>
          <ul className="rl-groups">
            {groups.map((g) => (
              <li key={g.id}><span>{GROUP_LABELS[g.id][lang]}</span>
                <span className="rl-chips">{Object.entries(g.needs).map(([r, n]) => <em key={r}>{n} {RESOURCE_NAMES[r as keyof typeof RESOURCE_NAMES][lang]}</em>)}</span></li>
            ))}
          </ul>
        </section>

        <section className="rl-panel" aria-labelledby="rl-offers">
          <h2 id="rl-offers">{t.offers}</h2>
          <p className="rl-panel-sum">{t.offersSum(active.length)}</p>
          <ul className="rl-offers">
            {mine.map((o) => (
              <li key={o.id} className={o.status === 'cancelled' ? 'is-off' : ''}>
                <div><strong>{o.qty} {RESOURCE_NAMES[o.resource][lang]}</strong><span>{o.from} · {o.place}</span></div>
                {o.source === 'public' && o.status === 'active' && <em className="rl-tag">{t.fromPublic}</em>}
                {o.status === 'cancelled' ? <em className="rl-tag rl-tag--off">{t.cancelled}</em> : (
                  <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" onClick={() => cancelOffer(o.id)}><X size={16} aria-hidden="true" />{t.cancel}</button>
                )}
              </li>
            ))}
          </ul>
          <a className="rl-text-link" href={`#incident/${id}`}>{inc.hub.name[lang]}<ArrowRight size={16} aria-hidden="true" /></a>
        </section>

        <section className="rl-panel rl-panel--plan" aria-labelledby="rl-plan">
          <h2 id="rl-plan">{t.plan}</h2>
          {stale.length > 0 && <p className="rl-alert" role="alert"><TriangleAlert size={20} aria-hidden="true" />{t.stale(stale.length)}</p>}
          {plan && !stale.length && canCover && <p className="rl-alert" role="status"><TriangleAlert size={20} aria-hidden="true" />{t.changed}</p>}
          <button type="button" className="rl-btn rl-btn--wide" onClick={run}><Play size={20} aria-hidden="true" />{plan ? t.rerun : t.run}</button>
          {!plan ? <p className="rl-note">{t.notRun}</p> : (
            <>
              <ul className="rl-lines">
                {live.map((a) => (
                  <li key={a.id} className={`is-${a.status}`}>
                    <strong>{a.qty} {RESOURCE_NAMES[a.resource][lang]}</strong>
                    <span>{offerOf(a.offerId)?.from} → {GROUP_LABELS[a.groupId][lang]}</span>
                    <span className="rl-line-end">
                      <em className="rl-tag">{status[a.status]}</em>
                      {a.status === 'approved' && <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" onClick={() => deliver(a.id)}><Check size={16} aria-hidden="true" />{t.deliver}</button>}
                    </span>
                  </li>
                ))}
              </ul>
              {live.some((a) => a.status === 'proposed') && <button type="button" className="rl-btn rl-btn--wide" onClick={approveAll}><Check size={20} aria-hidden="true" />{t.approve}</button>}
              <h3>{t.shortTitle}</h3>
              {shortages.length ? (
                <ul className="rl-short">{shortages.map((s) => <li key={s.g.id + s.r}><strong>{s.qty} {RESOURCE_NAMES[s.r as keyof typeof RESOURCE_NAMES][lang]}</strong> · {GROUP_LABELS[s.g.id][lang]}</li>)}</ul>
              ) : <p className="rl-ok"><Check size={18} aria-hidden="true" />{t.shortNone}</p>}
              {!problems.length && <p className="rl-note">{t.valid}</p>}
            </>
          )}
        </section>
      </div>

      <div className="rl-actions rl-board-foot">
        <a className="rl-btn rl-btn--quiet" href="#handover">{t.handover}</a>
        <button type="button" className="rl-btn rl-btn--quiet" onClick={resetDrill}><RotateCcw size={18} aria-hidden="true" />{t.reset}</button>
      </div>
    </div>
  )
}
