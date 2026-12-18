import { useState } from 'react'
import { ArrowRight, LocateFixed, Phone } from 'lucide-react'
import { distanceKm, groupsFor, INCIDENTS, offersFor, RESOURCE_NAMES, type Lang } from './data'
import { stillNeeded, type Resource } from './engine'
import { timeAgo, useOffers } from './useRelief'
import './relief.css'

const copy = {
  en: {
    title: 'Winter incidents near you',
    heroAlt: 'Thajiwas glacier above Sonamarg under winter cloud', kangriAlt: 'A kangri, the Kashmiri fire pot, holding embers',
    lede: 'Pick an incident near you and pledge blankets, hot meals or a warm bed. The relief hub matches every pledge to the people who need it most.',
    locate: 'Sort by distance from me', locating: 'Finding you…', located: 'Sorted by distance from you',
    denied: 'Location is off. Incidents are sorted by urgency instead.',
    needed: 'Still needed', covered: 'Supplies arranged for now',
    give: 'Give supplies', km: (n: number) => `${n} km away`,
    severe: 'Urgent',
    needHelp: 'Need help yourself?', ask: 'Ask for help',
    danger: 'Someone hurt, trapped or missing? Call 112.',
    drill: 'Fictional relief drill: places are real, incidents, people and numbers are not.',
  },
  hi: {
    title: 'आपके पास की सर्दी की घटनाएँ',
    heroAlt: 'सर्द बादलों के नीचे सोनमर्ग के ऊपर थाजीवास ग्लेशियर', kangriAlt: 'अंगारों से भरी कश्मीरी कांगड़ी',
    lede: 'अपने पास की कोई घटना चुनें और कंबल, गर्म खाना या गर्म बिस्तर देने का वादा करें। राहत केंद्र हर वादे को सबसे ज़रूरतमंद लोगों तक पहुँचाता है।',
    locate: 'मुझसे दूरी के हिसाब से दिखाएँ', locating: 'आपकी जगह ढूँढ रहे हैं…', located: 'आपसे दूरी के हिसाब से',
    denied: 'लोकेशन बंद है। घटनाएँ ज़रूरत के हिसाब से दिखाई जा रही हैं।',
    needed: 'अभी चाहिए', covered: 'फ़िलहाल सामान का इंतज़ाम है',
    give: 'सामान दें', km: (n: number) => `${n} किमी दूर`,
    severe: 'तुरंत',
    needHelp: 'आपको ख़ुद मदद चाहिए?', ask: 'मदद माँगें',
    danger: 'कोई घायल, फँसा या लापता है? 112 पर कॉल करें।',
    drill: 'काल्पनिक राहत अभ्यास: जगहें असली हैं, घटनाएँ, लोग और आँकड़े नहीं।',
  },
}

type Where = { lat: number; lon: number } | null

export default function Landing({ lang }: { lang: Lang }) {
  const t = copy[lang]
  const offers = useOffers()
  const [where, setWhere] = useState<Where>(null)
  const [state, setState] = useState<'idle' | 'busy' | 'done' | 'denied'>('idle')

  const locate = () => {
    if (!('geolocation' in navigator)) { setState('denied'); return }
    setState('busy')
    navigator.geolocation.getCurrentPosition(
      (p) => { setWhere({ lat: p.coords.latitude, lon: p.coords.longitude }); setState('done') },
      () => setState('denied'),
      { maximumAge: 600_000, timeout: 10_000 },
    )
  }

  const rows = INCIDENTS.map((inc) => {
    const need = stillNeeded(groupsFor(inc.id), offersFor(inc.id, offers))
    const open = Object.values(need).reduce((s, n) => s + (n ?? 0), 0)
    return { inc, need, open, km: where ? Math.round(distanceKm(where, inc)) : null }
  }).sort((a, b) => (a.km !== null && b.km !== null ? a.km - b.km : Number(b.inc.severity === 'severe') - Number(a.inc.severity === 'severe') || b.open - a.open))

  return (
    <div className="rl-page rl-landing" lang={lang}>
      <section className="rl-intro" aria-labelledby="rl-title">
        <img className="rl-hero" src="/valley.jpg" width={1600} height={1067} alt={t.heroAlt} fetchPriority="high" />
        <div className="rl-intro-words">
        <h1 id="rl-title">{t.title}</h1>
        <p className="rl-lede">{t.lede}</p>
        <button type="button" className="rl-btn rl-btn--quiet" onClick={locate} disabled={state === 'busy'} aria-describedby="rl-locate-note">
          <LocateFixed size={20} aria-hidden="true" />{state === 'busy' ? t.locating : t.locate}
        </button>
        <p id="rl-locate-note" className="rl-note" role="status">{state === 'done' ? t.located : state === 'denied' ? t.denied : ''}</p>
        </div>
      </section>

      <ol className="rl-incidents">
        {rows.map(({ inc, need, km }) => (
          <li key={inc.id} className="rl-incident">
            <img src={inc.photo.src} alt={inc.photo.alt[lang]} width={640} height={480} loading="lazy" decoding="async" style={{ objectPosition: inc.photo.pos }} />
            <div className="rl-incident-body">
              <p className="rl-meta">
                {inc.severity === 'severe' && <span className="rl-flag">{t.severe}</span>}
                <span>{inc.place[lang]}</span><span>{timeAgo(inc.startedAt, lang)}</span>{km !== null && <span>{t.km(km)}</span>}
              </p>
              <h2><a href={`#incident/${inc.id}`}>{inc.title[lang]}</a></h2>
              <p className="rl-summary">{inc.summary[lang]}</p>
              <div className="rl-needs">
                <h3>{t.needed}</h3>
                {Object.keys(need).length ? (
                  <ul>{(Object.entries(need) as [Resource, number][]).map(([r, n]) => <li key={r}><strong>{n}</strong> {RESOURCE_NAMES[r][lang]}</li>)}</ul>
                ) : <p>{t.covered}</p>}
              </div>
              <a className="rl-btn" href={`#incident/${inc.id}`}>{t.give}<ArrowRight size={20} aria-hidden="true" /></a>
            </div>
          </li>
        ))}
      </ol>

      <section className="rl-ask" aria-labelledby="rl-ask-title">
        <img className="rl-ask-photo" src="/photos/kangri-a-pot-filled-with-hot-embers.jpg" width={900} height={1200} alt={t.kangriAlt} loading="lazy" decoding="async" />
        <div className="rl-ask-words">
        <h2 id="rl-ask-title">{t.needHelp}</h2>
        <a className="rl-btn rl-btn--light" href="#request">{t.ask}<ArrowRight size={20} aria-hidden="true" /></a>
        <p className="rl-danger"><Phone size={18} aria-hidden="true" />{t.danger}</p>
        <p className="rl-drill">{t.drill}</p>
        </div>
      </section>
    </div>
  )
}
