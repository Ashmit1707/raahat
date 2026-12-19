import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import { registerSW } from 'virtual:pwa-register'
import '@fontsource/hanken-grotesk/latin-400.css'
import '@fontsource/hanken-grotesk/latin-500.css'
import '@fontsource/hanken-grotesk/latin-600.css'
import '@fontsource/noto-sans-devanagari/devanagari-400.css'
import '@fontsource/noto-sans-devanagari/devanagari-500.css'
import '@fontsource/noto-sans-devanagari/devanagari-600.css'
import '@fontsource/noto-sans-devanagari/devanagari-700.css'
import './brand/theme.css'
import './shell.css'
import './ultra.css'
import App from './App'

// Feature workers can add strings with i18n.addResourceBundle(lang, ns, data).
void i18n.use(initReactI18next).init({
  lng: 'en',
  fallbackLng: 'en',
  resources: { en: {}, hi: {} },
  interpolation: { escapeValue: false },
})

// Older installations launch at #home. Normalize only on document startup,
// leaving in-app Continue, incident links and coordinator callbacks intact.
if (/^#\/?home$/.test(location.hash)) {
  history.replaceState(history.state, '', '#welcome')
  window.scrollTo(0, 0)
}

registerSW({ immediate: true })

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
