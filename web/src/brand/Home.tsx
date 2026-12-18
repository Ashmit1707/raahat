import { useEffect, useState } from 'react'
import { Check, ChevronDown, Copy, FlaskConical, LifeBuoy, MapPin, PackagePlus, Snowflake, TriangleAlert, Undo2, Wind } from 'lucide-react'
import Panorama from './Panorama'
import { HeroWordmark } from './Wordmark'
import './home.css'

type Lang = 'en' | 'hi'

const copy = {
  en: {
    sim: 'Simulation. People, situations and numbers here are fictional. Nothing is sent.',
    lede: 'Ask for help, or send what you can spare. Volunteers at the Sonamarg relief hub match the two.',
    request: 'Request help',
    offer: 'Offer supplies',
    place: 'Sonamarg',
    feels: 'Feels like −11°C',
    snowing: 'Snowing since 4 am',
    wind: 'Wind 18 km/h from the north-west',
    needsTitle: 'Needed in Sonamarg today',
    needsMeta: (n: number) => `${n} open requests`,
    urgent: 'Urgent',
    pledge: 'I can bring this',
    pledged: 'Demo pledge saved. The simulated drop-off deadline is 6 pm.',
    undo: 'Undo',
    pledgedLive: (item: string) => `Pledge saved for ${item}.`,
    undoneLive: (item: string) => `Pledge removed for ${item}.`,
    other: 'Have something else? Offer supplies',
    ago: (m: number) => (m < 60 ? `${m} min ago` : `${Math.round(m / 60)} hr ago`),
    hubTitle: 'Sonamarg relief hub',
    hubAddress: 'Community hall, main market, next to the taxi stand',
    hubHours: 'Open 8 am to 8 pm. The warm room stays open all night.',
    hubHas: ['Warm room with 40 beds', 'Phone charging', 'Tea all day, hot meals at 1 pm and 7 pm'],
    helpline: 'Hub helpline',
    helplineNote: 'placeholder number',
    directions: 'How to get there',
    steps: ['From the taxi stand, walk toward the main market.', 'Pass the row of shops with green shutters.', 'The hall is the two-storey building with the amber flag.'],
    copyAddress: 'Copy address',
    copied: 'Copied',
    roadsTitle: 'Roads this morning',
    roadsMeta: 'Updated 7:40 am',
    volunteer: 'Working a shift at the hub?',
    dashboard: 'Hub dashboard',
    handover: 'Shift handover',
  },
  hi: {
    sim: 'अभ्यास मोड। यहाँ के लोग, स्थितियाँ और आँकड़े काल्पनिक हैं। कुछ भी भेजा नहीं जाता।',
    lede: 'मदद माँगें, या जो दे सकते हैं वह भेजें। सोनमर्ग राहत केंद्र के स्वयंसेवक दोनों को आपस में जोड़ते हैं।',
    request: 'मदद माँगें',
    offer: 'सामान दें',
    place: 'सोनमर्ग',
    feels: 'महसूस −11°C',
    snowing: 'सुबह 4 बजे से बर्फ़बारी',
    wind: 'उत्तर-पश्चिम से 18 किमी/घंटा हवा',
    needsTitle: 'आज सोनमर्ग में ज़रूरत',
    needsMeta: (n: number) => `${n} खुली माँगें`,
    urgent: 'तुरंत',
    pledge: 'देने का वादा करें',
    pledged: 'अभ्यास का वादा दर्ज है। काल्पनिक समय सीमा शाम 6 बजे है।',
    undo: 'वापस लें',
    pledgedLive: (item: string) => `${item} का वादा दर्ज हुआ।`,
    undoneLive: (item: string) => `${item} का वादा हटाया गया।`,
    other: 'कुछ और देना है? सामान दें',
    ago: (m: number) => (m < 60 ? `${m} मिनट पहले` : `${Math.round(m / 60)} घंटे पहले`),
    hubTitle: 'सोनमर्ग राहत केंद्र',
    hubAddress: 'सामुदायिक भवन, मुख्य बाज़ार, टैक्सी स्टैंड के पास',
    hubHours: 'सुबह 8 से रात 8 बजे तक। गर्म कमरा पूरी रात खुला रहता है।',
    hubHas: ['40 बिस्तरों वाला गर्म कमरा', 'फ़ोन चार्जिंग', 'दिन भर चाय, दोपहर 1 और शाम 7 बजे गर्म खाना'],
    helpline: 'केंद्र हेल्पलाइन',
    helplineNote: 'काल्पनिक नंबर',
    directions: 'कैसे पहुँचें',
    steps: ['टैक्सी स्टैंड से मुख्य बाज़ार की ओर चलें।', 'हरे शटर वाली दुकानों की कतार पार करें।', 'पीले-नारंगी झंडे वाली दो-मंज़िला इमारत ही भवन है।'],
    copyAddress: 'पता कॉपी करें',
    copied: 'कॉपी हो गया',
    roadsTitle: 'आज सुबह सड़कें',
    roadsMeta: 'सुबह 7:40 बजे की जानकारी',
    volunteer: 'केंद्र पर शिफ़्ट कर रहे हैं?',
    dashboard: 'केंद्र डैशबोर्ड',
    handover: 'शिफ़्ट हैंडओवर',
  },
}

const needs = [
  { id: 'blankets', qty: 6, ago: 40, urgent: true,
    en: { item: 'blankets', where: 'Ward 2, behind the taxi stand', who: 'Family of five, two of them over 70' },
    hi: { item: 'कंबल', where: 'वार्ड 2, टैक्सी स्टैंड के पीछे', who: 'पाँच लोगों का परिवार, दो की उम्र 70 से ऊपर' } },
  { id: 'meals', qty: 14, ago: 75, urgent: true,
    en: { item: 'hot meals', where: 'Gagangir truck halt', who: 'Drivers stuck since the pass closed' },
    hi: { item: 'गर्म खाना', where: 'गगनगीर ट्रक पड़ाव', who: 'दर्रा बंद होने से फँसे ड्राइवर' } },
  { id: 'boots', qty: 3, ago: 120, urgent: false,
    en: { item: 'pairs of children’s snow boots', where: 'Sarbal village', who: 'Sizes 28, 31 and 33' },
    hi: { item: 'जोड़ी बच्चों के बर्फ़ वाले जूते', where: 'सरबल गाँव', who: 'साइज़ 28, 31 और 33' } },
  { id: 'heater', qty: 1, ago: 180, urgent: false,
    en: { item: 'gas heater', where: 'Relief hub warm room', who: 'The current one cuts out at night' },
    hi: { item: 'गैस हीटर', where: 'राहत केंद्र का गर्म कमरा', who: 'अभी वाला रात में बंद हो जाता है' } },
]

const roads = [
  { tone: 'amber', en: { road: 'Srinagar to Sonamarg (NH1)', status: 'Open, one lane', note: 'Carry chains after Kangan' }, hi: { road: 'श्रीनगर से सोनमर्ग (NH1)', status: 'खुली, एक लेन', note: 'कंगन के बाद चेन साथ रखें' } },
  { tone: 'danger', en: { road: 'Sonamarg to Zojila pass', status: 'Closed', note: 'Snow clearance under way. No reopening time yet.' }, hi: { road: 'सोनमर्ग से ज़ोजिला दर्रा', status: 'बंद', note: 'बर्फ़ हटाई जा रही है। खुलने का समय अभी तय नहीं।' } },
  { tone: 'danger', en: { road: 'Thajiwas glacier track', status: 'Keep off', note: 'Avalanche risk on the east slope' }, hi: { road: 'थाजीवास ग्लेशियर रास्ता', status: 'न जाएँ', note: 'पूर्वी ढलान पर हिमस्खलन का ख़तरा' } },
] as const

const STORE = 'raahat.home.pledges'

function loadPledges(): string[] {
  try {
    const v = JSON.parse(localStorage.getItem(STORE) ?? '[]')
    return Array.isArray(v) ? v.filter((x) => typeof x === 'string') : []
  } catch {
    return []
  }
}

async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    const el = document.createElement('textarea')
    el.value = text
    el.setAttribute('readonly', '')
    el.style.position = 'fixed'
    el.style.opacity = '0'
    document.body.appendChild(el)
    el.select()
    try {
      return document.execCommand('copy')
    } catch {
      return false
    } finally {
      el.remove()
    }
  }
}

export default function Home({ lang }: { lang: Lang }) {
  const t = copy[lang]
  const [pledges, setPledges] = useState<string[]>(loadPledges)
  const [live, setLive] = useState('')
  const [showSteps, setShowSteps] = useState(false)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    try { localStorage.setItem(STORE, JSON.stringify(pledges)) } catch { /* private mode */ }
  }, [pledges])

  useEffect(() => {
    if (!copied) return
    const id = window.setTimeout(() => setCopied(false), 2000)
    return () => window.clearTimeout(id)
  }, [copied])

  const toggle = (id: string, label: string) => {
    const on = pledges.includes(id)
    setPledges(on ? pledges.filter((p) => p !== id) : [...pledges, id])
    setLive(on ? t.undoneLive(label) : t.pledgedLive(label))
  }

  const onCopy = async () => {
    if (await copyText(`${t.hubTitle}, ${t.hubAddress}, ${t.place}`)) setCopied(true)
  }

  return (
    <div className="rh-home" lang={lang}>
      <section className="rh-hero" aria-labelledby="rh-hero-title">
        <div className="rh-hero-copy">
          <p className="rh-sim"><FlaskConical aria-hidden="true" size={18} />{t.sim}</p>
          <h1 id="rh-hero-title" className="rh-hero-mark"><HeroWordmark lang={lang} /></h1>
          <p className="rh-lede">{t.lede}</p>
          <div className="rh-actions">
            <a className="rh-btn rh-btn--amber" href="#request"><LifeBuoy aria-hidden="true" size={22} />{t.request}</a>
            <a className="rh-btn rh-btn--pine" href="#offer"><PackagePlus aria-hidden="true" size={22} />{t.offer}</a>
          </div>
        </div>
        <div className="rh-reading">
          <p className="rh-reading-place"><MapPin aria-hidden="true" size={18} />{t.place}</p>
          <p className="rh-temp">−6°C</p>
          <ul className="rh-reading-list">
            <li>{t.feels}</li>
            <li><Snowflake aria-hidden="true" size={16} />{t.snowing}</li>
            <li><Wind aria-hidden="true" size={16} />{t.wind}</li>
          </ul>
        </div>
        <div className="rh-scene"><Panorama lang={lang} /></div>
      </section>

      <section className="rh-band" aria-labelledby="rh-needs-title">
        <header className="rh-band-head">
          <h2 id="rh-needs-title">{t.needsTitle}</h2>
          <p>{t.needsMeta(needs.length)}</p>
        </header>
        <ul className="rh-needs">
          {needs.map((n) => {
            const c = n[lang]
            const on = pledges.includes(n.id)
            const label = `${n.qty} ${c.item}`
            return (
              <li key={n.id} className={`rh-need${on ? ' is-pledged' : ''}`}>
                <span className="rh-need-qty">{n.qty}</span>
                <div className="rh-need-body">
                  <p className="rh-need-item">{c.item}</p>
                  <p className="rh-need-where"><MapPin aria-hidden="true" size={15} />{c.where}</p>
                  <p className="rh-need-who">
                    {n.urgent && <span className="rh-urgent"><TriangleAlert aria-hidden="true" size={15} />{t.urgent}</span>}
                    {c.who}. <span className="rh-ago">{t.ago(n.ago)}</span>
                  </p>
                  {on && <p className="rh-need-note">{t.pledged}</p>}
                </div>
                <button type="button" className={`rh-pledge${on ? ' is-on' : ''}`} aria-pressed={on} onClick={() => toggle(n.id, label)}>
                  {on ? <><Undo2 aria-hidden="true" size={18} />{t.undo}<span className="sr-only">: {label}</span></> : <><Check aria-hidden="true" size={18} />{t.pledge}<span className="sr-only">: {label}</span></>}
                </button>
              </li>
            )
          })}
        </ul>
        <p className="sr-only" aria-live="polite">{live}</p>
        <a className="rh-more" href="#offer"><PackagePlus aria-hidden="true" size={18} />{t.other}</a>
      </section>

      <div className="rh-info">
        <section className="rh-hub" aria-labelledby="rh-hub-title">
          <h2 id="rh-hub-title">{t.hubTitle}</h2>
          <p className="rh-hub-address"><MapPin aria-hidden="true" size={18} />{t.hubAddress}</p>
          <p className="rh-hub-hours">{t.hubHours}</p>
          <ul className="rh-hub-has">{t.hubHas.map((h) => <li key={h}>{h}</li>)}</ul>
          <p className="rh-hub-line">{t.helpline} <strong>0194 000 0000</strong> <span>({t.helplineNote})</span></p>
          <div className="rh-hub-actions">
            <button type="button" className="rh-ghost" aria-expanded={showSteps} aria-controls="rh-steps" onClick={() => setShowSteps((v) => !v)}>
              {t.directions}<ChevronDown aria-hidden="true" size={18} className="rh-chev" />
            </button>
            <button type="button" className="rh-ghost" onClick={onCopy}>
              {copied ? <Check aria-hidden="true" size={18} /> : <Copy aria-hidden="true" size={18} />}
              <span aria-live="polite">{copied ? t.copied : t.copyAddress}</span>
            </button>
          </div>
          <ol id="rh-steps" className="rh-steps" hidden={!showSteps}>
            {t.steps.map((s) => <li key={s}>{s}</li>)}
          </ol>
        </section>

        <section className="rh-roads" aria-labelledby="rh-roads-title">
          <header className="rh-band-head">
            <h2 id="rh-roads-title">{t.roadsTitle}</h2>
            <p>{t.roadsMeta}</p>
          </header>
          <ul>
            {roads.map((r) => {
              const c = r[lang]
              return (
                <li key={r.en.road} className="rh-road">
                  <p className="rh-road-name">{c.road}</p>
                  <p className={`rh-status rh-status--${r.tone}`}>
                    {r.tone === 'danger' ? <TriangleAlert aria-hidden="true" size={16} /> : <TriangleAlert aria-hidden="true" size={16} className="rh-dim" />}
                    {c.status}
                  </p>
                  <p className="rh-road-note">{c.note}</p>
                </li>
              )
            })}
          </ul>
        </section>
      </div>

      <footer className="rh-foot">
        <p>{t.volunteer}</p>
        <nav aria-label={t.volunteer}>
          <a href="#dashboard">{t.dashboard}</a>
          <a href="#handover">{t.handover}</a>
        </nav>
      </footer>
    </div>
  )
}
