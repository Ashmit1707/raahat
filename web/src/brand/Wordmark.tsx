import './wordmark.css'

type Lang = 'en' | 'hi'

export function RaahatMark({ className = '' }: { className?: string }) {
  return (
    <svg className={`rw-mark ${className}`} viewBox="0 0 40 32" fill="none" aria-hidden="true">
      <path d="M2 27 15 5l9 15 5-8 9 15H2Z" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" />
      <path d="m10 14 5 3 5-3" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
    </svg>
  )
}

export default function Wordmark({ lang }: { lang: Lang }) {
  return (
    <span className="rw-compact">
      <RaahatMark />
      <span>{lang === 'hi' ? 'राहत' : 'Raahat'}</span>
    </span>
  )
}
