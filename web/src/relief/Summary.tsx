import { useEffect, useState } from 'react'
import { api, shared } from './shared'
import { fixedSummary } from './fixedSummary'
import type { Draft } from './reports'
import type { Lang, Text } from './data'

/** For the coordinator only. Fixed sentences at once, replaced by the Bedrock text when it comes and passes the server's checks. */
export default function Summary({ draft, lang }: { draft: Draft; lang: Lang }) {
  const key = draft.reports.map(r => r.id).join()
  const [written, setWritten] = useState<{ key: string; text: Text } | null>(null)
  const hi = lang === 'hi'
  useEffect(() => {
    if (!shared) return
    let active = true
    api('coordinator/summary', { reports: key.split(',') })
      .then(r => { if (active && r.summary) setWritten({ key, text: r.summary }) })
      .catch(() => { /* the fixed sentences stay */ })
    return () => { active = false }
  }, [key])
  const ai = written?.key === key ? written.text : null
  return <div className="rl-summary" aria-live="polite">
    <strong>{hi ? 'सारांश' : 'Summary'}</strong>
    <p>{(ai ?? fixedSummary(draft))[lang]}</p>
    <small>{ai ? (hi ? 'AI ने लिखा (Amazon Bedrock)। नीचे की कॉल से मिलाकर जाँचें।' : 'Written by AI (Amazon Bedrock). Check it against the calls below.')
      : (hi ? 'रिपोर्ट की जानकारी से अपने-आप बना।' : 'Put together from the report details.')}</small>
  </div>
}
