import { shared, flush } from './relief/shared'
import { lazy, Suspense, useEffect, useLayoutEffect, useRef, useState, useTransition } from 'react'
import type { ComponentType } from 'react'
import i18n from 'i18next'
import { LockKeyhole } from 'lucide-react'
import CoordinatorGate from './auth/CoordinatorGate'
import { isOAuthCallback } from './auth/policy'
import Welcome from './Welcome'
import { flushSync } from 'react-dom'
import Landing from './relief/Landing'
import IncidentPage from './relief/Incident'
import Wordmark from './brand/Wordmark'

type Lang = 'en' | 'hi'
type Route = 'welcome' | 'home' | 'incident' | 'request' | 'offer' | 'dashboard' | 'handover'
type ViewProps = { lang: Lang }

const ROUTES: Route[] = ['welcome', 'home', 'incident', 'request', 'offer', 'dashboard', 'handover']

const VIEWS: Record<Route, ComponentType<ViewProps>> = {
  welcome: Welcome,
  home: Landing,
  incident: IncidentPage,
  request: lazy(() => import('./community/Request')),
  offer: lazy(() => import('./community/Offer')),
  dashboard: lazy(() => import('./relief/Board')),
  handover: lazy(() => import('./operations/Handover')),
}


const COPY = {
  en: {
    skip: 'Skip to content',
    home: 'Raahat home',
    nav: 'Sections', coordinator: 'Coordinator sign in',
    language: 'Language',
    drill: 'Drill: Sonamarg, −6°C. Simulated data, nothing is sent.',
    loading: 'Loading…',
    labels: { welcome: 'Emergency help', home: 'Incidents', incident: 'Incident', request: 'Need help', offer: 'Offer help', dashboard: 'Control room', handover: 'Handover' },
  },
  hi: {
    skip: 'सीधे सामग्री पर जाएँ',
    home: 'राहत होम',
    nav: 'हिस्से', coordinator: 'समन्वयक साइन इन',
    language: 'भाषा',
    drill: 'अभ्यास: सोनमर्ग, −6°C. काल्पनिक डेटा, कुछ भेजा नहीं जाता.',
    loading: 'लोड हो रहा है…',
    labels: { welcome: 'आपात सहायता', home: 'घटनाएँ', incident: 'घटना', request: 'मदद चाहिए', offer: 'मदद दें', dashboard: 'कंट्रोल रूम', handover: 'हैंडओवर' },
  },
} as const

function readRoute(): Route {
  const hash = window.location.hash.replace(/^#\/?/, '')
  if (hash === 'coordinator' || isOAuthCallback(window.location.search)) return 'dashboard'
  if (/^incident\/[\w-]+(?:\/(?:blankets|meals|shelter))?$/.test(hash)) return 'incident'
  if (!hash) return 'welcome'
  if (hash === 'offer') return 'home'
  return (ROUTES as string[]).includes(hash) ? (hash as Route) : 'home'
}

function readLang(): Lang {
  try {
    return localStorage.getItem('raahat.lang') === 'hi' ? 'hi' : 'en'
  } catch {
    return 'en'
  }
}

// Mounted only when the first lazy screen has resolved inside Suspense.
function LaunchReady() {
  useEffect(() => { window.dispatchEvent(new Event('raahat-ready')) }, [])
  return null
}

export default function App() {
  const [route, setRoute] = useState<Route>(readRoute)
  const [navigating, startNavigation] = useTransition()
  const [lang, setLang] = useState<Lang>(readLang)
  const mainRef = useRef<HTMLElement>(null)
  const previousRoute = useRef(route)
  const t = COPY[lang]
  const [counts,setCounts] = useState<number[]>([])
  const [offline,setOffline] = useState(false)
  useEffect(() => {
    if (!shared) return
    const processQueue = () => { if (!document.hidden) void flush().catch(()=>setOffline(true)) }
    const receipt = (e:Event) => setCounts((e as CustomEvent).detail)
    const unavailable = () => setOffline(true)
    const connected = () => setOffline(false)
    window.addEventListener('relief-status',receipt)
    window.addEventListener('relief-unavailable',unavailable)
    window.addEventListener('raahat-relief-change',connected)
    window.addEventListener('online',processQueue)
    processQueue()
    const timer = setInterval(processQueue,5000)
    return () => {
      clearInterval(timer)
      window.removeEventListener('relief-status',receipt)
      window.removeEventListener('relief-unavailable',unavailable)
      window.removeEventListener('raahat-relief-change',connected)
      window.removeEventListener('online',processQueue)
    }
  }, [])

  // Hash routing. The browser pushes a history entry per hash change, so Back works for free.
  useEffect(() => {
    const onHash = () => {
      const next = readRoute()
      if (next !== 'incident' && !isOAuthCallback(window.location.search) && window.location.hash !== `#${next}`) {
        history.replaceState(null, '', `#${next}`)
      }
      const navigate = () => startNavigation(() => setRoute(next))
      // Share the portrait or incident photograph between public views.
      const publicViews = ['welcome', 'home', 'incident']
      if (document.startViewTransition && next !== previousRoute.current &&
          publicViews.includes(next) && publicViews.includes(previousRoute.current) &&
          !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        // These three routes are bundled together. Commit before the browser takes its next snapshot.
        document.startViewTransition(() => flushSync(() => setRoute(readRoute())))
      } else navigate()
    }
    onHash()
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // Move focus to the new view so screen readers announce it. Skip on first load.
  useLayoutEffect(() => {
    if (previousRoute.current === route) return
    previousRoute.current = route
    window.scrollTo(0, 0)
    mainRef.current?.focus({ preventScroll: true })
  }, [route])

  useEffect(() => {
    document.documentElement.lang = lang
    void i18n.changeLanguage(lang)
    try {
      localStorage.setItem('raahat.lang', lang)
    } catch {
      /* private mode: keep the choice in memory only */
    }
  }, [lang])

  useEffect(() => {
    document.title = `${COPY[lang].labels[route]} · Raahat`
  }, [lang, route])

  const View = VIEWS[route]
  // Coordinator pages carry their own sign-in, sign-out and simulation notice.
  const staffRoute = route === 'dashboard' || route === 'handover'

  return (
    <div className="rh-shell" data-view={route} data-lang={lang}>
      <button type="button" className="rh-skip" onClick={() => mainRef.current?.focus()}>
        {t.skip}
      </button>

      <header className="rh-top">
        <a className="rh-brand" href="#welcome" aria-label={t.home}>
          <Wordmark lang={lang} />
        </a>
        {!staffRoute && route !== 'welcome' && <a className="rh-staff-link" href="#coordinator" aria-label={t.coordinator} title={t.coordinator}><LockKeyhole size={15} aria-hidden="true" /><span className="rh-staff-text">{lang === 'hi' ? 'समन्वयक' : 'Coordinator'}</span></a>}
        <div className="rh-lang" role="group" aria-label={t.language}>
          <button type="button" lang="en" aria-pressed={lang === 'en'} onClick={() => setLang('en')}>
            EN
          </button>
          <button type="button" lang="hi" aria-pressed={lang === 'hi'} onClick={() => setLang('hi')}>
            हिंदी
          </button>
        </div>
      </header>

      {offline && <p role="alert" className="rh-drill">{lang==='hi'?'संपर्क नहीं है। पुरानी जानकारी हो सकती है।':'Connection unavailable. Information may be outdated.'}</p>}
      {!staffRoute && route !== 'welcome' && counts.some(Boolean) && <p className="rh-drill" role="status">{counts.map((n,i)=>n ?
        n+' '+(lang==='hi'?['भेजना बाकी','सेवा को मिला','समीक्षित','स्थिति जाँचें']:['waiting to send','received by service','reviewed','check submission'])[i]:'').filter(Boolean).join(' · ')}</p>}
      {!shared && route === 'request' && <p className="rh-drill">{t.drill}</p>}

      <main id="rh-main" className="rh-main" ref={mainRef} tabIndex={-1} aria-busy={navigating}>
        <Suspense fallback={<p className="rh-loading" role="status">{t.loading}</p>}>
          {staffRoute ? <CoordinatorGate lang={lang}><View lang={lang} /></CoordinatorGate> : <View lang={lang} />}
          <LaunchReady />
        </Suspense>
      </main>
    </div>
  )
}
