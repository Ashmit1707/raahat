import { shared } from './shared'
import { useState } from 'react'
import { ArrowRight, LocateFixed, Phone } from 'lucide-react'
import { distanceKm, loadPlan, groupsFor, allIncidents, offersFor, RESOURCE_NAMES, type Lang } from './data'
import { stillNeeded, type Resource } from './engine'
import { timeAgo, useOffers } from './useRelief'
import './relief.css'

const credits = [["Thajiwas Glacier, Sonamarg, Kashmir", "Dr. Partha Sarathi Sahana", "CC BY 2.0", "https://www.flickr.com/photos/124018523@N04/14106304593", "https://creativecommons.org/licenses/by/2.0/"],
  ["Sonamarg 4", "Harshruti", "CC BY-SA 4.0", "https://commons.wikimedia.org/w/index.php?curid=49809050", "https://creativecommons.org/licenses/by-sa/4.0/"],
  ["Sonamarg (Kashmir) 03", "Gannu03", "CC BY-SA 4.0", "https://commons.wikimedia.org/w/index.php?curid=163952510", "https://creativecommons.org/licenses/by-sa/4.0/"],
  ["Zoji La - Jammu And Kasmir", "Anwaraj", "CC BY-SA 3.0", "https://commons.wikimedia.org/wiki/Special:Redirect/page/25912925", "https://creativecommons.org/licenses/by-sa/3.0/"],
  ["Kangri, a pot filled with hot embers, on a table in Kashmir", "Kanchan Verma", "CC0", "https://wordpress.org/photos/photo/12865c285d/", "https://creativecommons.org/publicdomain/zero/1.0/"],
  ["On way to Sonamarg - Sindh river", "Ankur Panchbudhe", "CC BY-SA 2.0", "https://www.flickr.com/photos/28747587@N00/15538784147", "https://creativecommons.org/licenses/by-sa/2.0/"]]

const copy = {
  en: {
    title: 'Winter incidents near you',
    kangriAlt: 'A kangri, the Kashmiri fire pot, holding embers',
    lede: 'Choose an incident to offer blankets, meals or shelter.',
    locate: 'Sort by distance', locating: 'Finding you…', located: 'Sorted by distance from you',
    denied: 'Location is off. Incidents are sorted by urgency instead.',
    needed: 'Still needed', covered: 'All requested supplies are pledged.',
    give: 'Offer help', km: (n: number) => `${n} km away`,
    severe: 'Urgent',
    needHelp: 'Need help yourself?', ask: 'Ask for help',
    danger: 'Someone hurt, trapped or missing? Call 112 or 108.',
    drill: 'Fictional relief drill: places are real, incidents, people and numbers are not.',
  },
  hi: {
    title: 'आपके पास की सर्दी की घटनाएँ',
    kangriAlt: 'अंगारों से भरी कश्मीरी कांगड़ी',
    lede: 'कंबल, गर्म खाना या गर्म बिस्तर देने का वादा करें।',
    locate: 'दूरी से क्रम दें', locating: 'आपकी जगह ढूँढ रहे हैं…', located: 'आपसे दूरी के हिसाब से',
    denied: 'लोकेशन बंद है। घटनाएँ ज़रूरत के हिसाब से दिखाई जा रही हैं।',
    needed: 'अभी चाहिए', covered: 'फ़िलहाल सामान का इंतज़ाम है',
    give: 'सामान दें', km: (n: number) => `${n} किमी दूर`,
    severe: 'तुरंत',
    needHelp: 'आपको ख़ुद मदद चाहिए?', ask: 'मदद माँगें',
    danger: 'कोई घायल, फँसा या लापता है? 112 या 108 पर कॉल करें।',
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

  const rows = allIncidents().map((inc) => {
    const need = stillNeeded(groupsFor(inc.id), offersFor(inc.id, offers), loadPlan(inc.id))
    const open = Object.values(need).reduce((s, n) => s + (n ?? 0), 0)
    return { inc, need, open, km: where ? Math.round(distanceKm(where, inc)) : null }
  }).sort((a, b) => (a.km !== null && b.km !== null ? a.km - b.km : Number(!!b.open) - Number(!!a.open) || Number(b.inc.severity === 'severe') - Number(a.inc.severity === 'severe') || b.open - a.open))

  return (
    <div className="rl-page rl-landing" lang={lang}>
      <section className="rl-intro" aria-labelledby="rl-title">
        <div className="rl-intro-words">
          <h1 id="rl-title">{t.title}</h1>
          <p className="rl-lede">{t.lede}</p>
        </div>
        <div className="rl-report">
          <a href="#request"><Phone size={18} />{lang === 'hi' ? 'कॉल या SMS से घटना की सूचना दें' : 'Report an incident by call or SMS'}<ArrowRight size={18} /></a>
          <p>{lang === 'hi' ? 'इस अभ्यास में समन्वयक एक ही घटना की रिपोर्ट जोड़कर ज़रूरत के अनुसार मदद बाँटते हैं।' : 'In this drill, local coordinators group related reports and distribute donations by need.'}</p>
        </div>
      </section>
      <div className="rl-sort">
        <span>{lang === 'hi' ? 'राहत अभ्यास' : 'Relief drill'} · {rows.length} {lang === 'hi' ? 'घटनाएँ' : rows.length === 1 ? 'incident' : 'incidents'}</span>
        <button type="button" className="rl-btn rl-btn--quiet" onClick={locate} disabled={state === 'busy'} aria-describedby="rl-locate-note">
          <LocateFixed size={20} aria-hidden="true" />{state === 'busy' ? t.locating : t.locate}
        </button>
      </div>
        <p id="rl-locate-note" className="rl-note" role="status">{state === 'done' ? t.located : state === 'denied' ? t.denied : ''}</p>

      {shared && !rows.length && <p role="status">{lang==='hi'?'घटनाओं की सूची उपलब्ध नहीं है।':'Incident list unavailable.'}</p>}
      <ol className="rl-incidents">
        {rows.map(({ inc, need, km, open }) => (
          <li key={inc.id} className="rl-incident" data-covered={!open}>
            <img src={inc.photo.src} alt={inc.photo.alt[lang]} width={640} height={480} loading="lazy" decoding="async" style={{ objectPosition: inc.photo.pos }} />
            <div className="rl-incident-body">
              <p className="rl-meta">
                {inc.severity === 'severe' && open > 0 && <span className="rl-flag">{t.severe}</span>}
                <span>{inc.place[lang]}</span><span>{timeAgo(inc.startedAt, lang)}</span>{km !== null && <span>{t.km(km)}</span>}
              </p>
              <h2><a href={`#incident/${inc.id}`}>{inc.title[lang]}</a></h2>

              <div className="rl-needs" data-covered={!open}>
                <h3>{t.needed}</h3>
                {Object.keys(need).length ? (
                  <ul>{(Object.entries(need) as [Resource, number][]).map(([r, n]) => <li key={r}><strong>{n}</strong> {RESOURCE_NAMES[r][lang]}</li>)}</ul>
                ) : <p>{t.covered} {lang === 'hi' ? 'दूसरी घटनाओं में मदद करें।' : 'Other incidents may still need help.'}</p>}
              </div>
              <a className={open ? "rl-btn" : "rl-btn rl-btn--quiet"} href={`#incident/${inc.id}`}>{open ? t.give : lang === 'hi' ? 'विवरण देखें' : 'View incident'}<ArrowRight size={20} aria-hidden="true" /></a>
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
        <details className="rl-credits">
          <summary>{lang === 'hi' ? 'तस्वीरों का श्रेय' : 'Photo credits'}</summary>
          {credits.map(([title,creator,license,url,licenseUrl]) => <p key={url}>
            <a href={url}>{title}</a> · {creator} · <a href={licenseUrl}>{license}</a>
          </p>)}
        </details>
        </div>
      </section>
    </div>
  )
}
