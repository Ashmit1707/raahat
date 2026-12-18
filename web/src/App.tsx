import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import type { ComponentType } from 'react'
import i18n from 'i18next'
import { ClipboardList, HandHeart, House, LayoutDashboard, LifeBuoy } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import Wordmark from './brand/Wordmark'

type Lang = 'en' | 'hi'
type Route = 'home' | 'request' | 'offer' | 'dashboard' | 'handover'
type ViewProps = { lang: Lang }

const ROUTES: Route[] = ['home', 'request', 'offer', 'dashboard', 'handover']

const VIEWS: Record<Route, ComponentType<ViewProps>> = {
  home: lazy(() => import('./brand/Home')),
  request: lazy(() => import('./community/Request')),
  offer: lazy(() => import('./community/Offer')),
  dashboard: lazy(() => import('./operations/Dashboard')),
  handover: lazy(() => import('./operations/Handover')),
}

const ICONS: Record<Route, LucideIcon> = {
  home: House,
  request: LifeBuoy,
  offer: HandHeart,
  dashboard: LayoutDashboard,
  handover: ClipboardList,
}

const COPY = {
  en: {
    skip: 'Skip to content',
    home: 'Raahat home',
    nav: 'Sections',
    language: 'Language',
    drill: 'Drill: Sonamarg, −6°C. Simulated data, nothing is sent.',
    loading: 'Loading…',
    labels: { home: 'Home', request: 'Need help', offer: 'Offer help', dashboard: 'Control room', handover: 'Handover' },
  },
  hi: {
    skip: 'सीधे सामग्री पर जाएँ',
    home: 'राहत होम',
    nav: 'हिस्से',
    language: 'भाषा',
    drill: 'अभ्यास: सोनमर्ग, −6°C. काल्पनिक डेटा, कुछ भेजा नहीं जाता.',
    loading: 'लोड हो रहा है…',
    labels: { home: 'होम', request: 'मदद चाहिए', offer: 'मदद दें', dashboard: 'कंट्रोल रूम', handover: 'हैंडओवर' },
  },
} as const

function readRoute(): Route {
  const hash = window.location.hash.replace(/^#\/?/, '')
  return (ROUTES as string[]).includes(hash) ? (hash as Route) : 'home'
}

function readLang(): Lang {
  try {
    return localStorage.getItem('raahat.lang') === 'hi' ? 'hi' : 'en'
  } catch {
    return 'en'
  }
}

export default function App() {
  const [route, setRoute] = useState<Route>(readRoute)
  const [lang, setLang] = useState<Lang>(readLang)
  const mainRef = useRef<HTMLElement>(null)
  const previousRoute = useRef(route)
  const t = COPY[lang]

  // Hash routing. The browser pushes a history entry per hash change, so Back works for free.
  useEffect(() => {
    const onHash = () => {
      const next = readRoute()
      if (window.location.hash !== `#${next}`) {
        history.replaceState(null, '', `#${next}`)
      }
      setRoute(next)
    }
    onHash()
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // Move focus to the new view so screen readers announce it. Skip on first load.
  useEffect(() => {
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

  return (
    <div className="rh-shell" data-lang={lang}>
      <button type="button" className="rh-skip" onClick={() => mainRef.current?.focus()}>
        {t.skip}
      </button>

      <header className="rh-top">
        <a className="rh-brand" href="#home" aria-label={t.home}>
          <Wordmark lang={lang} />
        </a>
        <p className="rh-drill">
          <span className="rh-drill-mark" aria-hidden="true" />
          {t.drill}
        </p>
        <div className="rh-lang" role="group" aria-label={t.language}>
          <button type="button" lang="en" aria-pressed={lang === 'en'} onClick={() => setLang('en')}>
            EN
          </button>
          <button type="button" lang="hi" aria-pressed={lang === 'hi'} onClick={() => setLang('hi')}>
            हिंदी
          </button>
        </div>
      </header>

      <nav className="rh-nav" aria-label={t.nav}>
        <ul>
          {ROUTES.map((r) => {
            const Icon = ICONS[r]
            return (
              <li key={r}>
                <a href={`#${r}`} aria-current={route === r ? 'page' : undefined}>
                  <Icon size={22} strokeWidth={2} aria-hidden="true" />
                  <span>{t.labels[r]}</span>
                </a>
              </li>
            )
          })}
        </ul>
      </nav>

      <main id="rh-main" className="rh-main" ref={mainRef} tabIndex={-1}>
        <Suspense fallback={<p className="rh-loading" role="status">{t.loading}</p>}>
          <View lang={lang} />
        </Suspense>
      </main>
    </div>
  )
}
