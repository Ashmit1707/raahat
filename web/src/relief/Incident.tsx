import WinterGuide from '../brand/WinterGuide'
import { shared, enqueue, offerBody } from './shared'
import { createElement, useEffect, useState, type FormEvent } from 'react'
import { Layers, Soup, Bed, ArrowLeft, MapPin, Minus, Plus } from 'lucide-react'
import { addOffer, loadPlan, villageName, groupsFor, allIncidents, offersFor, RESOURCE_NAMES, type Lang } from './data'
import { stillNeeded, type Offer, type Resource } from './engine'
import { incidentIdFromHash, timeAgo, useOffers } from './useRelief'
import './relief.css'

const PLACES = ['Sonamarg', 'Gund', 'Kangan', 'Srinagar', 'Ganderbal', 'Kullan', 'Wayil', 'Baltal']
const icons = { blankets: Layers, meals: Soup, shelter: Bed }
const RESOURCES: Resource[] = ['blankets', 'meals', 'shelter']

function requestedResource() {
  return RESOURCES.find(r => r === window.location.hash.split('/')[2]) ?? null
}

const copy = {
  en: {
    back: 'All incidents', missing: 'This incident is not in the drill.',
    happening: 'What is happening', needed: 'Still needed', covered: 'Supplies are arranged for now. Pledges are still welcome as backup.',
    pledgeTitle: 'Contribute to this incident', what: 'What can you give?', open: (n: number) => `${n} still needed`, enough: 'Covered',
    howMany: 'How many?', fewer: 'One fewer', more: 'One more',
    unit: { blankets: 'blankets', meals: 'meals', shelter: 'beds' } as Record<Resource, string>,
    who: 'Fictional name or shop', whoHint: 'Shown to the coordinator only.',
    from: 'Where are the supplies now?',
    submit: 'Pledge to this incident',
    error: 'Add your name or shop so the hub knows who is coming.',
    doneTitle: 'Thank you. Your pledge is in.',
    doneText: (q: number, r: string) => `${q} ${r}. The coordinator will add them to the next distribution plan.`,
    bring: 'Relief hub', another: 'Pledge something else', all: 'See other incidents',
    local: 'Saved on this device only, as part of the drill.',
  },
  hi: {
    back: 'सभी घटनाएँ', missing: 'यह घटना अभ्यास में नहीं है।',
    happening: 'क्या हो रहा है', needed: 'अभी चाहिए', covered: 'फ़िलहाल सामान का इंतज़ाम है। बैकअप के लिए वादे अब भी स्वागत हैं।',
    pledgeTitle: 'इस घटना के लिए योगदान', what: 'आप क्या दे सकते हैं?', open: (n: number) => `${n} और चाहिए`, enough: 'पूरा',
    howMany: 'कितने?', fewer: 'एक कम', more: 'एक ज़्यादा',
    unit: { blankets: 'कंबल', meals: 'खाने', shelter: 'बिस्तर' } as Record<Resource, string>,
    who: 'काल्पनिक नाम या दुकान', whoHint: 'सिर्फ़ समन्वयक को दिखेगा।',
    from: 'सामान अभी कहाँ है?',
    submit: 'इस घटना के लिए वादा करें',
    error: 'अपना नाम या दुकान लिखें ताकि केंद्र जाने कि कौन आ रहा है।',
    doneTitle: 'धन्यवाद। आपका वादा दर्ज हो गया।',
    doneText: (q: number, r: string) => `${q} ${r}। समन्वयक इन्हें अगली वितरण योजना में जोड़ेंगे।`,
    bring: 'राहत केंद्र', another: 'कुछ और दें', all: 'दूसरी घटनाएँ देखें',
    local: 'अभ्यास के तौर पर सिर्फ़ इसी डिवाइस पर सहेजा गया।',
  },
}

export default function IncidentPage({ lang }: { lang: Lang }) {
  const t = copy[lang]
  const [id, setId] = useState(incidentIdFromHash)
  const offers = useOffers()
  const inc = allIncidents().find((i) => i.id === id)
  const [resource, setResource] = useState<Resource | null>(requestedResource)
  const [qty, setQty] = useState<number | ''>(1)
  const [who, setWho] = useState('')
  const [from, setFrom] = useState('')
  const [sending,setSending] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState<Offer | null>(null)

  useEffect(() => {
    if (done) document.getElementById('rl-pledge-title')?.focus()
  }, [done])

  useEffect(() => {
    const onHash = () => { if (!incidentIdFromHash()) return; setId(incidentIdFromHash()); setDone(null); setResource(requestedResource()); setQty(1); setWho(''); setFrom(''); setError(''); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  if (!inc) return <div className="rl-page"><a className="rl-back" href="#home"><ArrowLeft size={18} aria-hidden="true" />{t.back}</a><p>{t.missing}</p></div>

  const need = stillNeeded(groupsFor(inc.id), offersFor(inc.id, offers), loadPlan(inc.id))
  const hi = lang === 'hi'
  const chosen = resource ?? RESOURCES.find(r => need[r]) ?? 'blankets'
  const shortfall = need[chosen] ?? 0
  const applied = Math.min(shortfall, Number(qty))
  const backup = Number(qty) - applied
  const incidentVillage = inc.place.en.split(',')[0]
  const place = from || (PLACES.includes(incidentVillage) ? incidentVillage : PLACES[0])
  const shelter = (done?.resource ?? chosen) === 'shelter'
  const followUp = shelter
    ? (hi ? 'समन्वयक के साथ ठहरने की जगह और उपलब्ध बिस्तरों की पुष्टि करें।' : 'Confirm the shelter location and available beds with the coordinator.')
    : (hi ? 'समन्वयक की मंज़ूरी के बाद सामान राहत केंद्र पहुँचाएँ।' : 'Once the coordinator approves the plan, bring supplies to the relief hub.')

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (sending || !qty) return
    if (!who.trim()) { setError(t.error); return }
    setError('')
    try {
      if (shared) {
        setSending(true)
        const offer = {id:crypto.randomUUID(),incidentId:inc.id,from:who.trim(),place,resource:chosen,qty}
        await enqueue('offers',offer.id,offerBody(offer))
        setDone({...offer,status:'active',source:'public'})
      } else setDone(addOffer({ incidentId: inc.id, from: who.trim(), place, resource: chosen, qty }))
    } catch { setError(lang === 'hi' ? 'सहेजा नहीं गया' : 'Could not save on this device') } finally { setSending(false) }
  }

  return (
    <div className="rl-page rl-incident-page" lang={lang}>
      <a className="rl-back" href="#home"><ArrowLeft size={18} aria-hidden="true" />{t.back}</a>
      <header className="rl-head">
        <img src={inc.photo.src} alt={inc.photo.alt[lang]} width={1200} height={700} style={{ objectPosition: inc.photo.pos, viewTransitionName: 'photo-' + inc.id }} />
        <p className="rl-meta">{inc.severity === 'severe' && <span className="rl-flag">{lang === 'hi' ? 'तुरंत' : 'Urgent'}</span>}<span>{inc.place[lang]}</span><span>{timeAgo(inc.startedAt, lang)}</span></p>
        <h1>{inc.title[lang]}</h1>
      </header>

      <div className="rl-split">
        <section aria-labelledby="rl-what">
          <h2 id="rl-what">{t.happening}</h2>
          <p className="rl-summary">{inc.summary[lang]}</p>
          {!Object.keys(need).length && !done && <p className="rl-note">{t.covered}</p>}
          <div className="rl-hub">
            <h3><MapPin size={20} aria-hidden="true" />{t.bring}</h3>
            <p><strong>{inc.hub.name[lang]}</strong></p>
            <p>{inc.hub.address[lang]}</p>
            <p>{inc.hub.hours[lang]}</p>
          </div>
        </section>

        <section className="rl-pledge" aria-labelledby="rl-pledge-title">
          <h2 id="rl-pledge-title" tabIndex={-1}>{done ? (hi ? 'आपका योगदान' : 'Your pledge') : t.pledgeTitle}</h2>
          {done ? (
            <div className="rl-done" role="status">
              <WinterGuide thanks />
              <h3>{shared ? (lang==='hi'?'वादा सहेजा गया':'Pledge saved') : t.doneTitle}</h3>
              <p>{shared ? done.qty+' '+RESOURCE_NAMES[done.resource][lang] : t.doneText(done.qty, RESOURCE_NAMES[done.resource][lang])}</p>
              <p>{followUp}</p>
              <p><strong>{t.bring}:</strong> {inc.hub.name[lang]}, {inc.hub.address[lang]}. {inc.hub.hours[lang]}.</p>
              <p className="rl-note">{shared ? (lang==='hi'?'ऊपर स्थिति जाँचें।':'Check receipt status above.') : t.local}</p>
              <div className="rl-actions">
                <button type="button" className="rl-btn" onClick={() => { setDone(null); setResource(null); setQty(1) }}>{t.another}</button>
                <a className="rl-btn rl-btn--quiet" href="#home">{t.all}</a>
              </div>
            </div>
          ) : (
            <form onSubmit={submit} onFocus={() => setResource(chosen)}>
              <fieldset className="rl-choices">
                <legend>{t.what}</legend>
                {RESOURCES.map((r) => (
                  <label key={r} className={chosen === r ? 'is-on' : ''}>
                    <input type="radio" name="resource" checked={chosen === r} onChange={() => { setResource(r); setQty(1) }} />
                    {createElement(icons[r], {size:20, "aria-hidden": true})}
                    <span>{RESOURCE_NAMES[r][lang]}</span>
                    <em>{need[r] ? t.open(need[r]!) : t.enough}</em>
                  </label>
                ))}
              </fieldset>
              <div className="rl-field">
                <span id="rl-qty-label">{t.howMany}</span>
                <div className="rl-stepper" role="group" aria-labelledby="rl-qty-label">
                  <button type="button" onClick={() => setQty(Math.max(1, Number(qty) - 1))} aria-label={t.fewer}><Minus size={20} aria-hidden="true" /></button>
                  <input type="number" inputMode="numeric" min={1} max={500} required value={qty} aria-labelledby="rl-qty-label"
                    onChange={(e) => setQty(e.target.value === '' ? '' : Number(e.target.value))} />
                  <button type="button" onClick={() => setQty(Math.min(500, Number(qty) + 1))} aria-label={t.more}><Plus size={20} aria-hidden="true" /></button>
                  <span key={chosen} className="rl-unit">{t.unit[chosen]}</span>
                </div>
              </div>
              <div className="pledge-impact" aria-live="polite" aria-atomic="true">
                {qty && Number(qty) > 0 && Number(qty) <= 500 && Number.isInteger(Number(qty)) ? <>
                  {shortfall > 0 && <>
                    <p>{hi ? 'आपके वादे से पूरी होने वाली ज़रूरत' : 'Your share of the remaining need'}</p>
                    <strong>{applied} / {shortfall} {RESOURCE_NAMES[chosen][lang]}</strong>
                    <div aria-hidden="true"><span style={{ transform: 'scaleX(' + applied / shortfall + ')' }} /></div>
                    <p>{applied === shortfall ? (hi ? 'इससे बची हुई ज़रूरत पूरी हो जाएगी।' : 'This would cover the remaining need.')
                      : (shortfall - applied) + (hi ? ' और चाहिए होंगे।' : ' would still be needed.')}</p>
                  </>}
                  {backup > 0 && <p>{hi ? backup + ' अतिरिक्त रखे जाएँगे।' : 'For backup · ' + backup + ' ' + RESOURCE_NAMES[chosen][lang]}</p>}
                </> : <p>{hi ? '1 से 500 तक की पूर्ण संख्या भरें।' : 'Enter a whole number from 1 to 500.'}</p>}
              </div>
              <label className="rl-field">
                <span>{shared ? (lang==='hi'?'दुकान या उपनाम':'Shop or alias') : t.who}</span>
                <input maxLength={60} value={who} onChange={(e) => setWho(e.target.value)} autoComplete="off" aria-describedby="rl-who-hint" aria-invalid={Boolean(error)} />
                <small id="rl-who-hint">{t.whoHint}</small>
              </label>
              <label className="rl-field">
                <span>{shelter ? (hi ? 'आश्रय कहाँ है?' : 'Where is the shelter?') : t.from}</span>
                <select value={place} onChange={(e) => setFrom(e.target.value)}>{PLACES.map((p) => <option key={p} value={p}>{villageName(p, lang)}</option>)}</select>
              </label>
              {error && <p className="rl-error" role="alert">{error}</p>}
              <p className="rl-note">{hi ? 'समन्वयक इस घटना के लिए आपके योगदान को ज़रूरत के अनुसार बाँटेंगे।' : 'The local coordinator matches your pledge to groups affected by this incident.'}</p>
              <button disabled={sending} type="submit" className="rl-btn rl-btn--wide">{t.submit}</button>
              {!shared && <p className="rl-note">{t.local}</p>}
            </form>
          )}
        </section>
      </div>
    </div>
  )
}
