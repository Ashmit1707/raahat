import { setAccessToken } from '../relief/shared'
import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { UserManager, WebStorageStateStore } from 'oidc-client-ts'
import type { User } from 'oidc-client-ts'
import { coordinatorReturn, cognitoConfig, isCoordinator, isOAuthCallback } from './policy'
import './coordinator.css'

type Lang = 'en' | 'hi'
type Status = 'loading' | 'missing' | 'signedOut' | 'denied' | 'failed' | 'expired' | 'authorized'
type Session = { status: Status; user?: User; localUntil?: number; demoCode?: string }

const config = cognitoConfig(
  import.meta.env.VITE_COGNITO_ISSUER,
  import.meta.env.VITE_COGNITO_CLIENT_ID,
  import.meta.env.VITE_COGNITO_DOMAIN,
)

const redirectUri = () => window.location.origin + '/'
const localEndpoint = '/__raahat/session'
async function localSession(method = 'GET', code?: string): Promise<Session> {
  if (!['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)) return { status: 'missing' }
  try {
    const response = await fetch(localEndpoint, {
      method, cache: 'no-store', credentials: 'same-origin',
      ...(code !== undefined ? { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }) } : {}),
    })
    if (response.status === 401) return { status: 'failed', localUntil: 0, demoCode: (await response.json()).demoCode }
    if (!response.ok) return { status: 'missing' }
    const data = await response.json()
    if (data.local !== true) return { status: 'missing' }
    return typeof data.expiresAt === 'number' && data.expiresAt > Date.now()
      ? { status: 'authorized', localUntil: data.expiresAt }
      : { status: 'signedOut', localUntil: 0, demoCode: data.demoCode }
  } catch {
    return { status: 'missing' }
  }
}
let manager: UserManager | undefined
function getManager() {
  if (!config) throw new Error('Missing Cognito configuration')
  return manager ??= new UserManager({
    authority: config.issuer,
    client_id: config.clientId,
    redirect_uri: redirectUri(),
    response_type: 'code',
    scope: 'openid',
    automaticSilentRenew: false,
    monitorSession: false,
    loadUserInfo: false,
    userStore: new WebStorageStateStore({ store: window.sessionStorage }),
    stateStore: new WebStorageStateStore({ store: window.sessionStorage }),
  })
}

function classify(user: User | null): Session {
  if (!user) return { status: 'signedOut' }
  if (user.expired || typeof user.profile.exp !== 'number' || user.profile.exp <= Date.now() / 1000) {
    return { status: 'expired' }
  }
  return isCoordinator(user.profile) ? { status: 'authorized', user } : { status: 'denied' }
}

// One callback transaction, including under React StrictMode.
let callback: Promise<Session> | undefined
function completeCallback(): Promise<Session> {
  return callback ??= (async () => {
    let result: Session = { status: 'failed' }
    let destination = coordinatorReturn(undefined)
    try {
      const user = await getManager().signinRedirectCallback()
      destination = coordinatorReturn(user.state)
      result = classify(user)
      if (result.status !== 'authorized') await getManager().removeUser()
    } catch {
      try { await manager?.removeUser() } catch { /* storage unavailable */ }
    }
    window.history.replaceState(null, '', redirectUri() + destination)
    window.dispatchEvent(new HashChangeEvent('hashchange'))
    return result
  })()
}

const copy = {
  en: {
    place: 'Sonamarg relief hub',
    title: 'Coordinator sign-in',
    detail: 'Sign in with your assigned coordinator account to manage the winter relief drill and hand over your shift.',
    loading: 'Checking your session…',
    missing: 'Coordinator sign-in is unavailable. Ask the drill administrator to configure Cognito.',
    denied: 'Your account has no coordinator access. Ask the administrator to assign your role.',
    failed: 'Sign-in could not be completed. Try again when connected.',
    expired: 'Your session has ended. Sign in again to continue.',
    signedOut: 'Use your assigned account. You’ll sign in on the Amazon Cognito page.',
    authorized: 'Coordinator session',
    signIn: 'Sign in securely',
    signOut: 'Sign out',
    switchAccount: 'Sign out and switch account',
    back: 'Return to home',
    note: 'Public help and supply pages remain available.',
    localCode: 'One-time local coordinator code',
    localDetail: 'Use your one-time code to review drafts, track pledges and plan deliveries.',
    localFailure: 'That code is invalid or already used.',
    localSession: 'Local coordinator session',
  },
  hi: {
    place: 'सोनमर्ग राहत केंद्र',
    title: 'समन्वयक साइन इन',
    detail: 'शीतकालीन राहत अभ्यास का प्रबंधन करने और अपनी पाली सौंपने के लिए अपने निर्धारित समन्वयक खाते से साइन इन करें।',
    loading: 'सत्र की जाँच हो रही है…',
    missing: 'समन्वयक साइन इन उपलब्ध नहीं है। अभ्यास व्यवस्थापक से Cognito सेट करने को कहें।',
    denied: 'आपके खाते को समन्वयक की अनुमति नहीं है। व्यवस्थापक से अनुमति माँगें।',
    failed: 'साइन इन पूरा नहीं हुआ। इंटरनेट से जुड़कर फिर कोशिश करें।',
    expired: 'आपका सत्र समाप्त हो गया है। जारी रखने के लिए फिर साइन इन करें।',
    signedOut: 'अपने निर्धारित खाते का उपयोग करें। साइन इन Amazon Cognito के पेज पर होगा।',
    authorized: 'समन्वयक सत्र',
    signIn: 'सुरक्षित साइन इन',
    signOut: 'साइन आउट',
    switchAccount: 'साइन आउट करें और खाता बदलें',
    back: 'होम पर लौटें',
    note: 'मदद माँगने और सामान देने के पेज खुले हैं।',
    localCode: 'स्थानीय समन्वयक का एक बार का कोड',
    localDetail: 'ड्राफ़्ट, योगदान और वितरण देखने के लिए अपना कोड दर्ज करें।',
    localFailure: 'कोड गलत है या पहले ही उपयोग हो चुका है।',
    localSession: 'स्थानीय समन्वयक सत्र',
  },
} as const

export default function CoordinatorGate({ lang, children }: { lang: Lang; children: ReactNode }) {
  const [session, setSession] = useState<Session>({ status: 'loading' })
  const [busy, setBusy] = useState(false)
  const [localCode, setLocalCode] = useState('')
  const t = copy[lang]

  useEffect(() => {
    let active = true
    const update = (value: Session) => { if (active) setSession(value) }
    const expire = () => {
      update({ status: 'expired' })
      void manager?.removeUser().catch(() => {})
    }
    const unloaded = () => update({ status: 'signedOut' })
    if (!config) {
      if (isOAuthCallback(window.location.search)) {
        window.history.replaceState(null, '', redirectUri() + '#dashboard')
        window.dispatchEvent(new HashChangeEvent('hashchange'))
      }
      void localSession().then(update)
      return () => { active = false }
    }
    try {
      const auth = getManager()
      auth.events.addAccessTokenExpired(expire)
      auth.events.addUserUnloaded(unloaded)
      const initialize = isOAuthCallback(window.location.search)
        ? completeCallback() : auth.getUser().then(classify)
      void initialize.then(update).catch(() => update({ status: 'failed' }))
      return () => {
        active = false
        auth.events.removeAccessTokenExpired(expire)
        auth.events.removeUserUnloaded(unloaded)
      }
    } catch {
      update({ status: 'failed' })
    }
  }, [])

  useEffect(() => {
    if (!session.localUntil) return
    const check = () => {
      if (session.localUntil! <= Date.now()) setSession({ status: 'expired', localUntil: 0 })
      void localSession().then(setSession)
    }
    const timer = window.setTimeout(check, Math.max(0, session.localUntil - Date.now()))
    document.addEventListener('visibilitychange', check)
    return () => {
      window.clearTimeout(timer)
      document.removeEventListener('visibilitychange', check)
    }
  }, [session.localUntil])

  useEffect(() => {
    if (!session.user) return
    const expiry = Math.min(session.user.expires_at ?? Infinity, session.user.profile.exp as number)
    const check = () => {
      if (expiry <= Date.now() / 1000) {
        setSession({ status: 'expired' })
        void manager?.removeUser().catch(() => {})
      }
    }
    const timer = window.setTimeout(check, Math.max(0, (expiry - Date.now() / 1000) * 1000))
    document.addEventListener('visibilitychange', check)
    return () => {
      window.clearTimeout(timer)
      document.removeEventListener('visibilitychange', check)
    }
  }, [session.user])

  async function signIn() {
    setBusy(true)
    if (session.localUntil !== undefined) {
      setSession(await localSession('POST', localCode))
      setLocalCode('')
      setBusy(false)
      return
    }
    try {
      await getManager().signinRedirect({ state: coordinatorReturn(window.location.hash) })
    } catch {
      setSession({ status: 'failed' })
      setBusy(false)
    }
  }

  async function signOut() {
    if (session.localUntil !== undefined) {
      setSession({ status: 'signedOut', localUntil: 0 })
      setSession(await localSession('DELETE'))
      return
    }
    if (!config) return
    setBusy(true)
    setSession({ status: 'signedOut' })
    try {
      const auth = getManager()
      await auth.removeUser()
      const url = new URL('/logout', config.domain)
      url.search = new URLSearchParams({ client_id: config.clientId, logout_uri: redirectUri() }).toString()
      window.location.assign(url.toString())
    } catch {
      setSession({ status: 'failed' })
      setBusy(false)
    }
  }

  const authorized = session.status === 'authorized' && (
    (session.localUntil !== undefined && session.localUntil > Date.now()) ||
    (session.user && isCoordinator(session.user.profile) && !session.user.expired)
  )
  useEffect(() => {
    setAccessToken(authorized ? session.user?.access_token ?? '' : '')
    if (authorized && session.user) window.dispatchEvent(new Event('relief-refresh'))
    return () => setAccessToken('')
  },[authorized,session.user])
  if (authorized) {
    return <>
      <div className="coordinator-session">
        <span>{session.localUntil ? t.localSession : t.authorized}</span>
        <button type="button" onClick={() => void signOut()} disabled={busy}>{t.signOut}</button>
      </div>
      {children}
    </>
  }

  const status = session.status === 'authorized' ? 'expired' : session.status
  return (
    <section className="coordinator-gate" lang={lang} aria-labelledby="coordinator-title">
      <div className="coordinator-scene" aria-hidden="true" />
      <div className="coordinator-panel">
        <p className="coordinator-place">{t.place}</p>
        <h1 id="coordinator-title">{t.title}</h1>
        {session.localUntil === undefined && <p className="coordinator-detail">{t.detail}</p>}
        {session.demoCode && <p className="demo-code">{lang === 'hi' ? 'स्थानीय अभ्यास का कोड' : 'Local demo code'} <strong>{session.demoCode}</strong></p>}
        <div className="coordinator-access">
          {session.demoCode ? <p role="status">{status === 'failed' ? (lang === 'hi' ? 'गलत कोड। फिर कोशिश करें।' : 'Incorrect code. Try again.') : (lang === 'hi' ? 'यह कोड केवल इस अभ्यास में काम करता है।' : 'Use this code for the local relief drill.')}</p> :
          <p role="status" aria-live="polite">{session.localUntil !== undefined ? (status === 'failed' ? t.localFailure : status === 'expired' ? t.expired : t.localDetail) : t[status]}</p>}
          {status !== 'missing' && status !== 'loading' && (
            <form onSubmit={event => { event.preventDefault(); void (status === 'denied' ? signOut() : signIn()) }}>
              {session.localUntil !== undefined && <label className="coordinator-code">{session.demoCode ? (lang === 'hi' ? 'समन्वयक कोड' : 'Coordinator code') : t.localCode}
                <input type="password" autoComplete="one-time-code" required value={localCode}
                  onChange={event => setLocalCode(event.target.value)} />
              </label>}
              <button type="submit" className="coordinator-primary" disabled={busy}>
                {status === 'denied' ? t.switchAccount : t.signIn}
              </button>
            </form>
          )}
          <a href="#home">{t.back}</a>
        </div>
        <p className="coordinator-note">{t.note}</p>
      </div>
    </section>
  )
}
