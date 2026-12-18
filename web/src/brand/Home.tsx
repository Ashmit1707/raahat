import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, Copy, Phone, Undo2 } from 'lucide-react'
import { loadStep, publicNeeds, STEP_KEY, type Step } from '../operations/planDemo'
import './home.css'

type Lang = 'en' | 'hi'
type Resource = 'blankets' | 'meals' | 'heated_shelter'
type Section = 'needed' | 'hub' | 'how'

// The hub's daily notice, set as a stack of tabbed folders. Every word on this page is fictional drill data.
const copy = {
  en: {
    name: 'Raahat',
    nameSub: 'Winter relief in Sonamarg',
    lede: 'It is −6°C and snowing. Ask for blankets, a hot meal or a warm bed, or bring them to the relief hub.',
    tabs: { needHelp: 'Need help', offer: 'Offer help', needed: 'Needed today', how: 'How it works', hub: 'The hub' },
    askNow: 'Ask for help',
    askNote: 'Takes a minute. Works without signal; it saves on your phone until it can send.',
    danger: 'Someone hurt, trapped or missing? Call 112 now.',
    drill: 'Fictional relief drill. Places are real, people and numbers are not.',
    neededTitle: 'Needed',
    neededLede: 'What the Sonamarg hub is still short of today, updated as offers arrive or fall through.',
    stillNeeded: (n: number) => `${n} still needed`,
    covered: 'Covered for today',
    coveredText: 'Every request for this has an offer arranged. Please do not bring more yet.',
    shortText: 'Bring them to the community hall before 6 pm, or tell us what you can bring.',
    names: { blankets: 'Blankets', meals: 'Hot meals', heated_shelter: 'Warm beds' } as Record<Resource, string>,
    pledge: 'I can bring these', pledged: 'Pledge noted. Drop-off before 6 pm.', undo: 'Undo pledge',
    other: 'Offer something else',
    hubTitle: 'Sonamarg relief hub',
    address: ['Community hall, main market', 'Next to the taxi stand, Sonamarg'],
    hours: [['Hall', '8 am – 8 pm'], ['Warm room', 'All night, 40 beds'], ['Hot meals', '1 pm and 7 pm']],
    roadsTitle: 'Roads at 7:40 am',
    roads: [['Srinagar – Sonamarg (NH1)', 'Open, one lane. Chains after Kangan.', 'ok'], ['Sonamarg – Zojila', 'Closed. Snow clearance under way.', 'shut'], ['Thajiwas glacier track', 'Keep off. Avalanche risk.', 'shut']] as const,
    findIt: 'Green shutters, amber flag, two storeys.',
    copyAddress: 'Copy the address', copied: 'Address copied',
    phone: 'Hub phone (drill): 01942 000 000',
    howTitle: 'How it works',
    back: 'Previous step', forward: 'Next step',
    moments: [
      ['You ask', 'Call, text or use this page. Say how many people, where, and what you need. Danger to life goes to 112 first.', 'zoji'],
      ['Neighbours offer', 'Shops, dhabas, hotels and families post what they can spare: twenty meals, ten blankets, a heated room.', 'kangri'],
      ['The hub plans', 'A coordinator matches offers to needs, coldest and most at risk first, and approves the plan.', 'valley'],
      ['Handover at the hall', 'Supplies meet at the hub. You show a four-digit code and say how many arrived.', 'thajiwas'],
      ['If an offer falls through', 'The plan moves spare stock across and this page shows exactly what is still missing.', 'sindh'],
    ] as const,
    signoff: 'Stay warm.',
    message: 'Raahat means relief. It is a shared notice for neighbours in a snowed-in valley: what is needed, where to bring it, and who is still waiting.',
    contact: ['Relief hub, main market', 'Sonamarg, Ganderbal', 'Emergencies: 112', 'Ambulance: 108'],
    creditsTitle: 'Photographs',
  },
  hi: {
    name: 'राहत',
    nameSub: 'सोनमर्ग में सर्दियों की राहत',
    lede: '−6°C है और बर्फ़ गिर रही है। कंबल, गर्म खाना या गर्म बिस्तर माँगें, या राहत केंद्र तक पहुँचाएँ।',
    tabs: { needHelp: 'मदद चाहिए', offer: 'मदद दें', needed: 'आज की ज़रूरत', how: 'कैसे काम करता है', hub: 'राहत केंद्र' },
    askNow: 'मदद माँगें',
    askNote: 'एक मिनट लगता है। नेटवर्क न हो तो भी चलता है; भेजे जाने तक फ़ोन पर सहेजा रहता है।',
    danger: 'कोई घायल, फँसा या लापता है? अभी 112 पर कॉल करें।',
    drill: 'काल्पनिक राहत अभ्यास। जगहें असली हैं, लोग और आँकड़े नहीं।',
    neededTitle: 'ज़रूरत',
    neededLede: 'सोनमर्ग केंद्र में आज किस चीज़ की कमी है, पेशकश आने या रद्द होने पर बदलता रहता है।',
    stillNeeded: (n: number) => `${n} और चाहिए`,
    covered: 'आज के लिए पूरा',
    coveredText: 'इसकी हर माँग के लिए इंतज़ाम हो चुका है। अभी और न लाएँ।',
    shortText: 'शाम 6 बजे से पहले सामुदायिक भवन पहुँचाएँ, या बताएँ कि आप क्या ला सकते हैं।',
    names: { blankets: 'कंबल', meals: 'गर्म खाना', heated_shelter: 'गर्म बिस्तर' } as Record<Resource, string>,
    pledge: 'मैं ला सकता/सकती हूँ', pledged: 'वादा दर्ज। शाम 6 बजे से पहले पहुँचाएँ।', undo: 'वादा वापस लें',
    other: 'कुछ और दें',
    hubTitle: 'सोनमर्ग राहत केंद्र',
    address: ['सामुदायिक भवन, मुख्य बाज़ार', 'टैक्सी स्टैंड के पास, सोनमर्ग'],
    hours: [['भवन', 'सुबह 8 – रात 8'], ['गर्म कमरा', 'पूरी रात, 40 बिस्तर'], ['गर्म खाना', 'दोपहर 1 और शाम 7']],
    roadsTitle: 'सुबह 7:40 बजे सड़कें',
    roads: [['श्रीनगर – सोनमर्ग (NH1)', 'खुली, एक लेन। कंगन के बाद चेन लगाएँ।', 'ok'], ['सोनमर्ग – ज़ोजिला', 'बंद। बर्फ़ हटाई जा रही है।', 'shut'], ['थाजीवास ग्लेशियर रास्ता', 'न जाएँ। हिमस्खलन का ख़तरा।', 'shut']] as const,
    findIt: 'हरे शटर, पीला-नारंगी झंडा, दो मंज़िला इमारत।',
    copyAddress: 'पता कॉपी करें', copied: 'पता कॉपी हो गया',
    phone: 'केंद्र का फ़ोन (अभ्यास): 01942 000 000',
    howTitle: 'कैसे काम करता है',
    back: 'पिछला चरण', forward: 'अगला चरण',
    moments: [
      ['आप माँगते हैं', 'कॉल करें, मैसेज करें या यह पेज इस्तेमाल करें। कितने लोग, कहाँ और क्या चाहिए, बताएँ। जान का ख़तरा हो तो पहले 112।', 'zoji'],
      ['पड़ोसी पेशकश करते हैं', 'दुकानें, ढाबे, होटल और परिवार बताते हैं कि वे क्या दे सकते हैं: बीस खाने, दस कंबल, एक गर्म कमरा।', 'kangri'],
      ['केंद्र योजना बनाता है', 'समन्वयक सबसे ठंड में और सबसे ज़्यादा जोखिम वालों को पहले रखकर पेशकश और ज़रूरत मिलाता है, फिर मंज़ूरी देता है।', 'valley'],
      ['भवन में सौंपना', 'सामान केंद्र पर मिलता है। आप चार अंकों का कोड दिखाते हैं और बताते हैं कितना पहुँचा।', 'thajiwas'],
      ['पेशकश रद्द हो जाए तो', 'योजना बचा हुआ सामान आगे बढ़ाती है और यह पेज बताता है कि अभी ठीक कितना बाकी है।', 'sindh'],
    ] as const,
    signoff: 'गर्म रहें।',
    message: 'राहत का मतलब है सुकून। यह बर्फ़ में घिरी घाटी के पड़ोसियों का साझा नोटिस है: क्या चाहिए, कहाँ पहुँचाना है और कौन अब भी इंतज़ार में है।',
    contact: ['राहत केंद्र, मुख्य बाज़ार', 'सोनमर्ग, गांदरबल', 'आपात स्थिति: 112', 'एम्बुलेंस: 108'],
    creditsTitle: 'तस्वीरें',
  },
}

const photos = {
  zoji: { src: '/photos/zoji-la-jammu-and-kasmir.jpg', w: 1200, h: 674, pos: '62% 50%', alt: { en: 'Cars queued on a snowbound mountain road below sheer rock at Zoji La', hi: 'ज़ोजी ला पर बर्फ़ से घिरी पहाड़ी सड़क पर कतार में गाड़ियाँ' } },
  kangri: { src: '/photos/kangri-a-pot-filled-with-hot-embers.jpg', w: 900, h: 1200, pos: '50% 60%', alt: { en: 'A wicker kangri fire pot holding glowing embers', hi: 'अंगारों से भरी बेंत की कांगड़ी' } },
  valley: { src: '/photos/sonamarg-kashmir-03.jpg', w: 1200, h: 801, pos: '60% 50%', alt: { en: 'Snowfields and pine forest below the peaks at Sonamarg', hi: 'सोनमर्ग में चोटियों के नीचे बर्फ़ के मैदान और देवदार' } },
  thajiwas: { src: '/valley.jpg', w: 1600, h: 1067, pos: '40% 50%', alt: { en: 'Thajiwas glacier above Sonamarg under grey winter cloud', hi: 'सर्द बादलों के नीचे सोनमर्ग के ऊपर थाजीवास ग्लेशियर' } },
  sindh: { src: '/photos/on-way-to-sonamarg-sindh-river.jpg', w: 1024, h: 576, pos: '40% 60%', alt: { en: 'The Sindh river running beside the road to Sonamarg', hi: 'सोनमर्ग की सड़क के साथ बहती सिंध नदी' } },
  hub: { src: '/photos/sonamarg-4.jpg', w: 1200, h: 900, pos: '55% 40%', alt: { en: 'Snow peak in cloud above the rooftops of Sonamarg', hi: 'सोनमर्ग की छतों के ऊपर बादलों में बर्फ़ीली चोटी' } },
} as const

const credits = [
  ['Thajiwas Glacier, Sonamarg, Kashmir', 'Dr. Partha Sarathi Sahana', 'CC BY 2.0', 'https://www.flickr.com/photos/124018523@N04/14106304593'],
  ['Sonamarg 4', 'Harshruti', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/w/index.php?curid=49809050'],
  ['Sonamarg (Kashmir) 03', 'Gannu03', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/w/index.php?curid=163952510'],
  ['Zoji La – Jammu And Kasmir', 'Anwaraj', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/Special:Redirect/page/25912925'],
  ['Kangri, a pot filled with hot embers', 'Kanchan Verma', 'CC0', 'https://wordpress.org/photos/photo/12865c285d/'],
  ['On way to Sonamarg – Sindh river', 'Ankur Panchbudhe', 'CC BY-SA 2.0', 'https://www.flickr.com/photos/28747587@N00/15538784147'],
] as const

const RESOURCES: Resource[] = ['blankets', 'meals', 'heated_shelter']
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
    return false
  }
}

export default function Home({ lang }: { lang: Lang }) {
  const t = copy[lang]
  const root = useRef<HTMLDivElement>(null)
  const row = useRef<HTMLOListElement>(null)
  const [pledges, setPledges] = useState<string[]>(loadPledges)
  const [step, setStep] = useState<Step>(loadStep)
  const [copied, setCopied] = useState(false)
  const [progress, setProgress] = useState(0)
  const short = new Map(publicNeeds(step).map((n) => [n.id as Resource, n.qty]))
  const firstShort = RESOURCES.find((r) => (short.get(r) ?? 0) > 0)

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

  // Entrances: parts of each section rise in once. Content is visible if this never runs.
  useEffect(() => {
    // Anything at or above the fold line is revealed, so a jump (folder tab, anchor, restore) never skips a heading.
    const el = root.current
    if (!el) return
    el.classList.add('rh-motion')
    let pending = Array.from(el.querySelectorAll<HTMLElement>('[data-rise]'))
    let frame = 0
    const check = () => {
      frame = 0
      const line = window.innerHeight
      pending = pending.filter((n) => {
        if (n.getBoundingClientRect().top < line) { n.classList.add('is-in'); return false }
        return true
      })
      if (!pending.length) window.removeEventListener('scroll', onScroll)
    }
    const onScroll = () => { if (!frame) frame = requestAnimationFrame(check) }
    window.addEventListener('scroll', onScroll, { passive: true })
    window.addEventListener('resize', onScroll)
    check()
    return () => {
      window.removeEventListener('scroll', onScroll)
      window.removeEventListener('resize', onScroll)
      if (frame) cancelAnimationFrame(frame)
    }
  }, [])

  useEffect(() => {
    if (!copied) return
    const id = window.setTimeout(() => setCopied(false), 2000)
    return () => window.clearTimeout(id)
  }, [copied])

  const jump = (id: Section) => document.getElementById(`rh-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  const toggle = (id: string) => setPledges((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]))
  const onRow = () => {
    const r = row.current
    if (!r) return
    const max = r.scrollWidth - r.clientWidth
    setProgress(max > 0 ? r.scrollLeft / max : 0)
  }
  const nudge = (dir: 1 | -1) => row.current?.scrollBy({ left: dir * (row.current.clientWidth * 0.8), behavior: 'smooth' })

  return (
    <div className="rh-home" lang={lang} ref={root}>
      <section className="rh-hero" aria-labelledby="rh-name">
        <div className="rh-hero-words">
          <h1 id="rh-name" className="rh-name">{t.name}<span className="rh-name-sub">{t.nameSub}</span></h1>
          <p className="rh-lede">{t.lede}</p>
        </div>
        <nav className="rh-folders" aria-label={t.name}>
          <button type="button" className="rh-folder rh-folder--hub" onClick={() => jump('hub')}><span className="rh-tab">{t.tabs.hub}</span></button>
          <button type="button" className="rh-folder rh-folder--how" onClick={() => jump('how')}><span className="rh-tab">{t.tabs.how}</span></button>
          <button type="button" className="rh-folder rh-folder--needed" onClick={() => jump('needed')}><span className="rh-tab">{t.tabs.needed}</span></button>
          <a className="rh-folder rh-folder--offer" href="#offer"><span className="rh-tab">{t.tabs.offer}</span></a>
          <div className="rh-folder rh-folder--front">
            <span className="rh-tab" aria-hidden="true">{t.tabs.needHelp}</span>
            <a className="rh-btn" href="#request">{t.askNow}<ArrowRight aria-hidden="true" size={20} /></a>
            <p className="rh-front-note">{t.askNote}</p>
            <p className="rh-front-danger"><Phone aria-hidden="true" size={18} />{t.danger}</p>
          </div>
        </nav>
      </section>

      <section id="rh-needed" className="rh-needed" aria-labelledby="rh-needed-title">
        <div className="rh-column">
          <h2 id="rh-needed-title" className="rh-giant" data-rise>{t.neededTitle}</h2>
          <p className="rh-section-lede" data-rise>{t.neededLede}</p>
          <div className="rh-bars">
            {RESOURCES.map((r) => {
              const qty = short.get(r) ?? 0
              const on = pledges.includes(r)
              return (
                <details key={`${r}-${firstShort ?? 'none'}`} className={`rh-bar${qty > 0 ? ' is-short' : ''}`} open={r === (firstShort ?? 'blankets')} data-rise>
                  <summary>
                    <span className="rh-bar-name">{t.names[r]}</span>
                    <span className="rh-bar-qty">{qty > 0 ? t.stillNeeded(qty) : t.covered}</span>
                  </summary>
                  <div className="rh-bar-panel">
                    <p>{qty > 0 ? t.shortText : t.coveredText}</p>
                    <p className="rh-bar-where">{t.hubTitle}</p>
                    {qty > 0 && (
                      <button type="button" className={`rh-btn rh-btn--quiet${on ? ' is-on' : ''}`} aria-pressed={on} onClick={() => toggle(r)}>
                        {on ? <><Undo2 aria-hidden="true" size={18} />{t.undo}</> : <><Check aria-hidden="true" size={18} />{t.pledge}</>}
                      </button>
                    )}
                    {on && qty > 0 && <p role="status" className="rh-bar-note">{t.pledged}</p>}
                  </div>
                </details>
              )
            })}
          </div>
          <a className="rh-text-link" href="#offer" data-rise>{t.other}<ArrowRight aria-hidden="true" size={18} /></a>
        </div>
      </section>

      <section id="rh-hub" className="rh-hub" aria-labelledby="rh-hub-title">
        <img className="rh-hub-photo" src={photos.hub.src} width={photos.hub.w} height={photos.hub.h} alt={photos.hub.alt[lang]} loading="lazy" decoding="async" style={{ objectPosition: photos.hub.pos }} />
        <div className="rh-card" data-rise>
          <h2 id="rh-hub-title">{t.hubTitle}</h2>
          <address className="rh-card-address">{t.address.map((l) => <span key={l}>{l}</span>)}</address>
          <p className="rh-card-find">{t.findIt}</p>
          <dl className="rh-rows">
            {t.hours.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}
          </dl>
          <h3 className="rh-card-sub">{t.roadsTitle}</h3>
          <ul className="rh-roads">
            {t.roads.map(([road, status, tone]) => (
              <li key={road} className={`rh-road rh-road--${tone}`}><span className="rh-road-name">{road}</span><span>{status}</span></li>
            ))}
          </ul>
          <p className="rh-card-phone">{t.phone}</p>
          <button type="button" className="rh-btn rh-btn--card" onClick={async () => { if (await copyText(`${t.hubTitle}, ${t.address.join(', ')}`)) setCopied(true) }}>
            {copied ? <Check aria-hidden="true" size={20} /> : <Copy aria-hidden="true" size={20} />}
            <span aria-live="polite">{copied ? t.copied : t.copyAddress}</span>
          </button>
        </div>
      </section>

      <section id="rh-how" className="rh-how" aria-labelledby="rh-how-title">
        <div className="rh-how-head">
          <h2 id="rh-how-title" data-rise>{t.howTitle}</h2>
          <div className="rh-how-buttons">
            <button type="button" className="rh-square" onClick={() => nudge(-1)} aria-label={t.back}><ArrowLeft aria-hidden="true" size={22} /></button>
            <button type="button" className="rh-square" onClick={() => nudge(1)} aria-label={t.forward}><ArrowRight aria-hidden="true" size={22} /></button>
          </div>
        </div>
        <div className="rh-progress" aria-hidden="true"><span style={{ transform: `scaleX(${Math.max(0.2, progress)})` }} /></div>
        <ol className="rh-moments" ref={row} onScroll={onRow} tabIndex={0} aria-labelledby="rh-how-title">
          {t.moments.map(([title, text, pic], i) => {
            const p = photos[pic]
            return (
              <li key={title} className={`rh-moment rh-moment--${i % 3}`} data-rise>
                <h3>{title}</h3>
                <p>{text}</p>
                <img src={p.src} width={p.w} height={p.h} alt={p.alt[lang]} loading="lazy" decoding="async" style={{ objectPosition: p.pos }} />
              </li>
            )
          })}
        </ol>
      </section>

      <footer className="rh-foot">
        <div className="rh-postcard" data-rise>
          <div className="rh-postcard-message">
            <h2>{t.signoff}</h2>
            <p>{t.message}</p>
            <p className="rh-postcard-drill">{t.drill}</p>
          </div>
          <div className="rh-postcard-address">
            <img className="rh-stamp" src={photos.kangri.src} width={photos.kangri.w} height={photos.kangri.h} alt="" loading="lazy" decoding="async" />
            <ul>{t.contact.map((l) => <li key={l}>{l}</li>)}</ul>
          </div>
          <div className="rh-imprint">
            <h3>{t.creditsTitle}</h3>
            <ul>
              {credits.map(([title, by, licence, href]) => (
                <li key={title}><a href={href}>{title}</a>, {by}, {licence}</li>
              ))}
            </ul>
          </div>
        </div>
      </footer>
    </div>
  )
}
