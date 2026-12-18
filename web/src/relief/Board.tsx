import { ready, shared } from './shared'
import Suppliers from './Suppliers'
import Inbox from './Inbox'
import { useEffect, useState } from 'react'
import { ArrowRight, Check, Pencil, PhoneIncoming, Play, RotateCcw, Trash2, TriangleAlert, X } from 'lucide-react'
import { INCIDENTS, villageName, callsFor, cancelOffer, groupLabel, groupsFor, allIncidents, loadPlan, offersFor, resetDrill, RESOURCE_NAMES, savePlan, type Lang } from './data'
import { planDistribution, validatePlan, type Allocation } from './engine'
import { useOffers, timeAgo } from './useRelief'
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
    edit: 'Edit', doneEdit: 'Done', edited: 'edited', amount: 'Amount', supplier: 'From', recipient: 'To', remove: 'Remove line',
    problems: 'Fix the highlighted amounts before approving.',
    over: (from: string, used: number, qty: number) => `${from} would give ${used}, but pledged only ${qty}.`,
    extra: (who: string, got: number, need: number, r: string) => `${who} would get ${got} ${r}, but needs ${need}.`,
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
  const [failed, setFailed] = useState(false)
  // useOffers refreshes the board on local writes and cross-tab storage events.
  const plan = loadPlan(id)
  const [editing, setEditing] = useState('')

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
  const active = mine.filter((o) => o.status === 'active')
  const offerOf = (oid: string) => mine.find((o) => o.id === oid)
  const stale = (plan ?? []).filter((a) => a.status !== 'delivered' && offerOf(a.offerId)?.status === 'cancelled')
  const live = (plan ?? []).filter((a) => !stale.includes(a))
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
  const spare = (r: string) => active.filter((o) => o.resource === r).reduce((s, o) => s + o.qty, 0) - live.filter((a) => a.resource === r && offerOf(a.offerId)?.status === 'active').reduce((s, a) => s + a.qty, 0)
  const canCover = shortages.some((s) => spare(s.r) > 0)

  const save = async (next: Allocation[] | null) => { try { await savePlan(id, next); setFailed(false) } catch { setFailed(true) } }
  const run = () => save(planDistribution(groups, mine, plan ?? []).allocations)
  const approveAll = () => save(live.map((a) => (a.status === 'proposed' ? { ...a, status: 'approved' } : a)))
  const deliver = (aid: string) => save(live.map((a) => (a.id === aid ? { ...a, status: 'delivered' } : a)))
  // A coordinator edit makes the line manual (kept on re-runs) and sends it back for approval.
  const change = (aid: string, patch: Partial<Allocation>) => save(live.map((a) => (a.id === aid ? { ...a, ...patch, manual: true, status: 'proposed' } : a)))
  const remove = (aid: string) => { setEditing(''); save(live.filter((a) => a.id !== aid)) }
  const status = { proposed: t.proposed, approved: t.approved, delivered: t.delivered }
  const openNeed = (iid: string) => {
    const p = loadPlan(iid)
    return p === null ? null : groupsFor(iid).reduce((s, g) => s + Object.entries(g.needs).reduce((x, [r, n]) => x + Math.max(0, (n ?? 0) - p.filter((a) => (a.status === 'delivered' || offers.some(o => o.id === a.offerId && o.status === 'active')) && a.groupId === g.id && a.resource === r).reduce((y, a) => y + a.qty, 0)), 0), 0)
  }

  return (
    <div className="rl-page rl-board" lang={lang}>
      <header className="rl-board-head">
        <h1>{t.title}</h1>
        {!shared && <p className="rl-note">{t.sim}</p>}
      </header>

      <Inbox lang={lang} select={setId} />
      {failed && <p role="alert">{lang === 'hi' ? 'सहेजा नहीं गया' : 'Could not save changes'}</p>}
      <nav className="rl-tabs" aria-label={t.incidents}>
        {incidents.map((i) => {
          const n = openNeed(i.id)
          return (
            <button key={i.id} type="button" aria-pressed={i.id === id} onClick={() => setId(i.id)}>
              <span>{i.title[lang]}</span>
              <small>{i.place[lang]}{n ? ` · ${n} ${lang === 'hi' ? 'कमी' : 'short'}` : ''}</small>
            </button>
          )
        })}
      </nav>

      <h2 className="rl-current" role="status">{inc.title[lang]}</h2>
      <div className="rl-board-grid">
        <section className="rl-panel" aria-labelledby="rl-calls">
          <h2 id="rl-calls"><PhoneIncoming size={22} aria-hidden="true" />{t.calls}</h2>
          <p className="rl-panel-sum">{t.callsSum(calls.length, groups.reduce((s, g) => s + g.people, 0))}</p>
          <ol className="rl-calls">
            {calls.map((c) => <li key={c.at + c.summary.en}><span className="rl-time">{c.at.includes('T') ? timeAgo(c.at, lang) : c.at} · {c.language[lang]}</span><p>{c.summary[lang]}</p></li>)}
          </ol>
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
          <p className="rl-panel-sum">{t.offersSum(active.length)}</p>
          <ul className="rl-offers">
            {mine.map((o) => (
              <li key={o.id} className={o.status === 'cancelled' ? 'is-off' : ''}>
                <div><strong>{o.qty} {RESOURCE_NAMES[o.resource][lang]}</strong><span>{o.from} · {villageName(o.place,lang)}</span></div>
                {o.source === 'public' && o.status === 'active' && <em className="rl-tag">{t.fromPublic}</em>}
                {o.status === 'cancelled' ? <em className="rl-tag rl-tag--off">{t.cancelled}</em> : (
                  <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" onClick={async () => { try { await cancelOffer(o.id); setFailed(false) } catch { setFailed(true) } }}><X size={16} aria-hidden="true" />{t.cancel}</button>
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
                    <span>{offerOf(a.offerId)?.from} → {groupLabel(a.groupId, lang)}</span>
                    <span className="rl-line-end">
                      <em className="rl-tag">{status[a.status]}{a.manual ? ` · ${t.edited}` : ''}</em>
                      {a.status === 'approved' && <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" onClick={() => deliver(a.id)}><Check size={16} aria-hidden="true" />{t.deliver}</button>}
                      {a.status !== 'delivered' && <button type="button" className="rl-btn rl-btn--small rl-btn--quiet" aria-expanded={editing === a.id} onClick={() => setEditing(editing === a.id ? '' : a.id)}><Pencil size={16} aria-hidden="true" />{editing === a.id ? t.doneEdit : t.edit}</button>}
                    </span>
                    {problems.length > 0 && <div className="rl-line-errors">
                      {issuesFor(a).map(message => <p className="rl-error" key={message}>{message}</p>)}
                    </div>}
                    {editing === a.id && (
                      <div className="rl-edit">
                        <label className="rl-field"><span>{t.amount}</span>
                          <input type="number" inputMode="numeric" min={1} value={a.qty} onChange={(e) => change(a.id, { qty: Math.max(1, Math.floor(Number(e.target.value) || 1)) })} />
                        </label>
                        <label className="rl-field"><span>{t.supplier}</span>
                          <select value={a.offerId} onChange={(e) => change(a.id, { offerId: e.target.value })}>
                            {active.filter((o) => o.resource === a.resource).map((o) => <option key={o.id} value={o.id}>{o.from} · {villageName(o.place,lang)} ({o.qty})</option>)}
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
              {live.some((a) => a.status === 'proposed') && <button type="button" className="rl-btn rl-btn--wide" onClick={approveAll} disabled={problems.length > 0}><Check size={20} aria-hidden="true" />{t.approve}</button>}
              <h3>{t.shortTitle}</h3>
              {shortages.length ? (
                <ul className="rl-short">{shortages.map((s) => <li key={s.g.id + s.r}><strong>{s.qty} {RESOURCE_NAMES[s.r as keyof typeof RESOURCE_NAMES][lang]}</strong> · {groupLabel(s.g.id, lang)}
                  {shared && <Suppliers key={id+s.g.id+s.r+s.qty} lang={lang} incident={inc} resource={s.r as keyof typeof RESOURCE_NAMES} qty={s.qty}/>}</li>)}</ul>
              ) : <p className="rl-ok"><Check size={18} aria-hidden="true" />{t.shortNone}</p>}
              {!problems.length && <p className="rl-note">{t.valid}</p>}
            </>
          )}
        </section>
      </div>

      <div className="rl-actions rl-board-foot">
        {!shared && <a className="rl-btn rl-btn--quiet" href="#handover">{t.handover}</a>}
        <button type="button" className="rl-btn rl-btn--quiet" onClick={async () => { if (shared && !window.confirm(lang==='hi'?'सभी अनुरोध और योजनाएँ हटाएँ?':'Clear all shared requests, offers and plans?')) return; try { await resetDrill(); setId(incidents[0].id); setEditing(''); setFailed(false) } catch { setFailed(true) } }}><RotateCcw size={18} aria-hidden="true" />{shared ? (lang==='hi'?'सत्र रीसेट करें':'Reset session') : t.reset}</button>
      </div>
    </div>
  )
}
