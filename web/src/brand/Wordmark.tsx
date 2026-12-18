import './wordmark.css'

type Lang = 'en' | 'hi'

/** A heavy condensed "A" drawn as a peak: no crossbar, jagged snow cap. */
function Peak({ road = false }: { road?: boolean }) {
  return (
    <svg className="rw-peak" viewBox="0 0 62 100" aria-hidden="true" focusable="false">
      <path d="M0 100 L22 0 H40 L62 100 H43 L31 38 L19 100 Z" fill="currentColor" />
      <path className="rw-cap" d="M22 0 H40 L46.6 30 L41 24.5 L36 32 L31 23.5 L26 31 L21 25.5 L15.4 30 Z" />
      {road && <rect className="rw-road" x="21" y="84" width="20" height="7" />}
    </svg>
  )
}

function Latin() {
  return (
    <span className="rw-latin" aria-hidden="true">
      R<Peak /><Peak road />H<Peak />T
    </span>
  )
}

/** Three overlapping peaks, the brand mark at icon size. */
export function RaahatMark({ className = '' }: { className?: string }) {
  return (
    <svg className={`rw-mark ${className}`} viewBox="0 0 56 36" aria-hidden="true" focusable="false">
      <path d="M0 36 L14 8 L22 22 L30 2 L42 24 L46 16 L56 36 Z" fill="var(--ink)" />
      <path d="M26.5 9 L30 2 L33.6 9.6 L31.4 8.2 L29.8 10.6 L28.2 8.4 Z" fill="var(--paper)" />
      <path d="M11.8 12.4 L14 8 L16.4 12.2 L14.8 11.2 L13.4 12.8 Z" fill="var(--paper)" />
      <rect x="25" y="30" width="10" height="3" fill="var(--accent)" />
    </svg>
  )
}

/** Compact lockup for headers and small spaces. */
export default function Wordmark({ lang }: { lang: Lang }) {
  return (
    <span className="rw-compact" data-primary={lang} role="img" aria-label={lang === 'hi' ? 'राहत, Raahat' : 'Raahat, राहत'}>
      <RaahatMark />
      <span className="rw-compact-en" aria-hidden="true">RAAHAT</span>
      <span className="rw-compact-hi" aria-hidden="true">राहत</span>
    </span>
  )
}

/** Large lockup for the home hero. Size it with font-size on a parent. */
export function HeroWordmark({ lang }: { lang: Lang }) {
  return (
    <span className="rw-hero" data-primary={lang} role="img" aria-label={lang === 'hi' ? 'राहत, Raahat' : 'Raahat, राहत'}>
      <Latin />
      <span className="rw-deva" aria-hidden="true">
        <span className="rw-deva-word">राहत</span>
        <span className="rw-ridge" />
      </span>
    </span>
  )
}
