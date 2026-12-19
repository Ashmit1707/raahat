// What the planner says about its plan, in words for the coordinator. The planner answers in fixed English sentences,
// so each one is recognised here and written in both languages. One we do not know is shown as it came.
import type { Allocation } from './engine'
import { RESOURCE_NAMES, type Lang } from './data.ts'

export interface Advice {
  id: string // incident
  version: number
  celsius: number | null // null: no forecast
  lines: Allocation[]
  reasons: Record<string, string>
  notes: Record<string, string[]>
  alerts: { about: string; text: string }[]
  assumed: string[]
}

const place: Record<string, [string, string]> = {
  outdoors: ['Outdoors', 'खुले में'], 'unheated room': ['Indoors without heating', 'बिना हीटिंग के अंदर'],
  'heated indoor': ['Indoors with heating', 'हीटिंग के साथ अंदर'],
}
const item = (r: string, lang: Lang) => RESOURCE_NAMES[r as Allocation['resource']][lang]
const degrees = (n: string) => n.replace('-', '−') + ' °C'

type Rule = [RegExp, (m: string[], hi: boolean, name: (id: string) => string) => string]
const rules: Rule[] = [
  [/^(outdoors|unheated room|heated indoor), (-?\d+) C(?:, (\d+) vulnerable)?, waiting ([\d.]+) h, (?:harm likely (now)|harm likely in ([\d.]+) h|overdue by ([\d.]+) h)$/,
    (m, hi) => [
      place[m[1]][hi ? 1 : 0], degrees(m[2]),
      m[3] && (hi ? `${m[3]} ज़्यादा जोखिम में` : `${m[3]} vulnerable`),
      +m[4] >= 0.1 && (hi ? `${+m[4]} घंटे से इंतज़ार` : `waiting ${+m[4]} h`),
      m[5] ? (hi ? 'मदद अभी चाहिए' : 'help needed now')
        : m[6] ? (hi ? `${m[6]} घंटे में मदद चाहिए` : `help needed within ${m[6]} h`)
        : (hi ? `मदद में ${m[7]} घंटे की देरी` : `help is ${m[7]} h overdue`),
    ].filter(Boolean).join(' · ')],
  [/^in another village: they have to travel$/, (_, hi) => hi ? 'दूसरे गाँव में है: उन्हें जाना होगा' : 'In another village: they have to travel'],
  [/^(\d+) more is promised than it has$/, (m, hi) => hi ? `वादे से ${m[1]} ज़्यादा बाँटे गए` : `${m[1]} more given out than pledged`],
  [/^(\d+) (blankets|meals|shelter) more is promised than confirmed$/, (m, hi) => hi
    ? `पुष्ट ज़रूरत से ${m[1]} ज़्यादा ${item(m[2], 'hi')}` : `${m[1]} more ${item(m[2], 'en')} than confirmed`],
  [/^no place has (\d+) beds together, the largest has (\d+)\. Ask if they agree to split$/, (m, hi) => hi
    ? `एक जगह ${m[1]} बिस्तर नहीं हैं, सबसे ज़्यादा ${m[2]} हैं। पूछें कि क्या वे अलग-अलग रुकेंगे`
    : `No place has ${m[1]} beds together, the most is ${m[2]}. Ask if they agree to split up`],
  [/^no forecast: we assume (-?\d+) C$/, (m, hi) => hi
    ? `मौसम का पूर्वानुमान नहीं मिला। ${degrees(m[1])} मानकर योजना बनी।` : `No forecast available. The plan assumes ${degrees(m[1])}.`],
  [/^time of first report not known, counted as the earliest one here: (.+)$/, (m, hi, name) => {
    const who = m[1].split(', ').map(name).join(', ')
    return hi ? `पहली रिपोर्ट का समय पता नहीं, सबसे पहले का माना गया: ${who}` : `First report time not known, counted as the earliest here: ${who}`
  }],
]

/** The advice belongs to the plan it came with. Once someone edits, removes or withdraws a line it no longer holds. */
export function holds(advice: Advice, lines: Allocation[]) {
  const key = (a: Allocation) => [a.id, a.offerId, a.groupId, a.qty].join()
  const now = new Set(lines.map(key))
  return advice.lines.length === lines.length && advice.lines.every(a => now.has(key(a)))
}

export function explain(text: string, lang: Lang, name: (id: string) => string = id => id): string {
  for (const [pattern, write] of rules) {
    const found = text.match(pattern)
    if (found) return write(found, lang === 'hi', name)
  }
  return text
}
