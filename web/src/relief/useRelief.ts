import { useEffect, useState } from 'react'
import { loadOffers, STORE_EVENT } from './data'
import type { Offer } from './engine'

/** Offers as stored on this device, refreshed when this tab or another tab changes them. */
export function useOffers(): Offer[] {
  const [offers, setOffers] = useState<Offer[]>(loadOffers)
  useEffect(() => {
    const refresh = () => setOffers(loadOffers())
    window.addEventListener(STORE_EVENT, refresh)
    window.addEventListener('storage', refresh)
    return () => {
      window.removeEventListener(STORE_EVENT, refresh)
      window.removeEventListener('storage', refresh)
    }
  }, [])
  return offers
}

export function timeAgo(iso: string, lang: 'en' | 'hi'): string {
  const h = Math.max(1, Math.round((Date.now() - new Date(iso).getTime()) / 3600_000))
  return lang === 'hi' ? `${h} घंटे पहले` : `${h} h ago`
}

export function incidentIdFromHash(): string {
  const m = window.location.hash.match(/^#incident\/([\w-]+)/)
  return m ? m[1] : ''
}
