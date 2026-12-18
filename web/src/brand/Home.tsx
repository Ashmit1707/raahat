import { useEffect, useState } from 'react'
import { Check, ChevronDown, Copy, LifeBuoy, MapPin, PackagePlus, Snowflake, Thermometer, TriangleAlert, Undo2, Wind } from 'lucide-react'


import { loadStep, publicNeeds, STEP_KEY, type Step } from '../operations/planDemo'
import './home.css'

type Lang = 'en' | 'hi'

const copy = {
  en: {
    title: 'Winter relief in Sonamarg', lede: 'Find shelter, request essentials or share supplies with the local relief hub.', simulation: 'Fictional relief drill · simulated conditions and requests',
    request: 'Need help',
    offer: 'Offer help',
    place: 'Sonamarg',
    feels: 'Feels like −11°C',
    snowing: 'Snowing since 4 am',
    wind: 'Wind 18 km/h from the north-west',
    needsTitle: 'Needed in Sonamarg today',
    needsMeta: (n: number) => (n === 1 ? '1 item still needed' : `${n} items still needed`),
    needsNone: 'Nothing is needed right now. Every request has supplies arranged.',
    pledge: 'I can bring this',
    pledged: 'Demo pledge saved. The simulated drop-off deadline is 6 pm.',
    undo: 'Undo',
    pledgedLive: (item: string) => `Pledge saved for ${item}.`,
    undoneLive: (item: string) => `Pledge removed for ${item}.`,
    other: 'Have something else? Offer supplies',
    hubTitle: 'Sonamarg relief hub',
    hubAddress: 'Community hall, main market, next to the taxi stand',
    hubHours: 'Open 8 am to 8 pm. The warm room stays open all night.',
    hubHas: ['Warm room with 40 beds', 'Phone charging', 'Tea all day, hot meals at 1 pm and 7 pm'],
    directions: 'How to get there',
    steps: ['From the taxi stand, walk toward the main market.', 'Pass the row of shops with green shutters.', 'The hall is the two-storey building with the amber flag.'],
    copyAddress: 'Copy address',
    copied: 'Copied',
    roadsTitle: 'Roads this morning',
    roadsMeta: 'Updated 7:40 am',
  },
  hi: {
    title: 'सोनमर्ग में सर्दियों की राहत', lede: 'आश्रय पाएँ, ज़रूरी सामान माँगें या स्थानीय राहत केंद्र को सामान दें।', simulation: 'काल्पनिक राहत अभ्यास · मौसम और माँग के आँकड़े काल्पनिक हैं',
    request: 'मदद चाहिए',
    offer: 'मदद दें',
    place: 'सोनमर्ग',
    feels: 'महसूस −11°C',
    snowing: 'सुबह 4 बजे से बर्फ़बारी',
    wind: 'उत्तर-पश्चिम से 18 किमी/घंटा हवा',
    needsTitle: 'आज सोनमर्ग में ज़रूरत',
    needsMeta: (n: number) => (n === 1 ? '1 चीज़ अभी चाहिए' : `${n} चीज़ें अभी चाहिए`),
    needsNone: 'अभी किसी चीज़ की ज़रूरत नहीं है। हर माँग के लिए सामान का इंतज़ाम हो चुका है।',
    pledge: 'देने का वादा करें',
    pledged: 'अभ्यास का वादा दर्ज है। काल्पनिक समय सीमा शाम 6 बजे है।',
    undo: 'वापस लें',
    pledgedLive: (item: string) => `${item} का वादा दर्ज हुआ।`,
    undoneLive: (item: string) => `${item} का वादा हटाया गया।`,
    other: 'कुछ और देना है? सामान दें',
    hubTitle: 'सोनमर्ग राहत केंद्र',
    hubAddress: 'सामुदायिक भवन, मुख्य बाज़ार, टैक्सी स्टैंड के पास',
    hubHours: 'सुबह 8 से रात 8 बजे तक। गर्म कमरा पूरी रात खुला रहता है।',
    hubHas: ['40 बिस्तरों वाला गर्म कमरा', 'फ़ोन चार्जिंग', 'दिन भर चाय, दोपहर 1 और शाम 7 बजे गर्म खाना'],
    directions: 'कैसे पहुँचें',
    steps: ['टैक्सी स्टैंड से मुख्य बाज़ार की ओर चलें।', 'हरे शटर वाली दुकानों की कतार पार करें।', 'पीले-नारंगी झंडे वाली दो-मंज़िला इमारत ही भवन है।'],
    copyAddress: 'पता कॉपी करें',
    copied: 'कॉपी हो गया',
    roadsTitle: 'आज सुबह सड़कें',
    roadsMeta: 'सुबह 7:40 बजे की जानकारी',
  },
}

const resourceNames = {
  blankets: { en: 'blankets', hi: 'कंबल' },
} as const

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
  const [step, setStep] = useState<Step>(loadStep)
  const needs = publicNeeds(step)

  useEffect(() => {
    try { localStorage.setItem(STORE, JSON.stringify(pledges)) } catch { /* private mode */ }
  }, [pledges])

  // Follow the coordinator drill when it runs in another tab.
  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.key === STEP_KEY || event.key === null) setStep(loadStep())
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [])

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
        <img className="rh-hero-photo" src="/valley.jpg" alt="" />
        <div className="rh-hero-copy">
          <h1 id="rh-hero-title" className="rh-hero-mark">{t.title}</h1>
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
            <li><Thermometer aria-hidden="true" size={16} />{t.feels}</li>
            <li><Snowflake aria-hidden="true" size={16} />{t.snowing}</li>
            <li><Wind aria-hidden="true" size={16} />{t.wind}</li>
          </ul>
        </div>

      </section>

      <p className="rh-simulation">{t.simulation}</p>
      <section className="rh-band" aria-labelledby="rh-needs-title">
        <header className="rh-band-head">
          <h2 id="rh-needs-title">{t.needsTitle}</h2>
          {needs.length > 0 && <p>{t.needsMeta(needs.length)}</p>}
        </header>
        {needs.length === 0 && <p className="rh-needs-none"><Check aria-hidden="true" size={18} />{t.needsNone}</p>}
        <ul className="rh-needs">
          {needs.map((n) => {
            const c = resourceNames[n.id][lang]
            const on = pledges.includes(n.id)
            const label = `${n.qty} ${c}`
            return (
              <li key={n.id} className={`rh-need${on ? ' is-pledged' : ''}`}>
                <span className="rh-need-qty">{n.qty}</span>
                <div className="rh-need-body">
                  <p className="rh-need-item">{c}</p>
                  <p className="rh-need-where"><MapPin aria-hidden="true" size={15} />{t.hubTitle}</p>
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

      <footer className="rh-foot"><small className="rh-photo-credit"><a href="https://www.flickr.com/photos/124018523@N04/14106304593">Thajiwas Glacier, Sonamarg, Kashmir</a> by Dr. Partha Sarathi Sahana, <a href="https://creativecommons.org/licenses/by/2.0/">CC BY 2.0</a></small></footer>
    </div>
  )
}
