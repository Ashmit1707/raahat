// Distress reports and the fixed rules (no AI) that group them into draft incidents.
// A report holds facts already extracted from a call or form (for the drill: pre-written).
// Rules: same kind, within RADIUS_KM of a report already in the draft, and within WINDOW_H hours of it.
// Reports with a life threat are never grouped or ranked: they are listed for 112/108.
// Reports about the same people (same subject key) always share a draft and merge. The newest word of each caller counts;
// between callers the largest figure and the coldest place count, not the sum.
import type { Exposure, Resource } from './engine'

export type Kind = 'avalanche' | 'power' | 'roof' | 'road' | 'other'
type Text = { en: string; hi: string }

export interface Report {
  id: string
  at: string // ISO time
  language: Text
  lat: number
  lon: number
  village: string
  kind: Kind
  subject: string // who the report is about; two reports with the same subject are the same people
  people: number
  exposure: Exposure
  vulnerable: number
  needs: Partial<Record<Resource, number>>
  summary: Text
  lifeThreat?: boolean
  caller?: string // who sent it (a keyed hash from the API), not who it is about
}

export interface Draft {
  id: string
  kind: Kind
  reports: Report[]
  people: number
  needs: Partial<Record<Resource, number>>
  village: string
  lat: number
  lon: number
}

export const RADIUS_KM = 5
export const WINDOW_H = 6

export function km(a: { lat: number; lon: number }, b: { lat: number; lon: number }) {
  const rad = Math.PI / 180
  const h = Math.sin(((b.lat - a.lat) * rad) / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(((b.lon - a.lon) * rad) / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(h))
}

const hoursApart = (a: Report, b: Report) => Math.abs(new Date(a.at).getTime() - new Date(b.at).getTime()) / 3600_000

const earlier = (a: Report, b: Report) => (a.at < b.at ? -1 : a.at > b.at ? 1 : a.id < b.id ? -1 : 1)
const RANK: Record<Exposure, number> = { outdoors: 0, unheated: 1, heated: 2 }

/** One entry per subject, in order of first report. The API's groups() follows the same rules. */
export function subjects(reports: Report[]): Report[] {
  const by = new Map<string, Map<string, Report>>()
  for (const r of [...reports].sort(earlier)) {
    const callers = by.get(r.subject) ?? new Map<string, Report>()
    const who = r.caller ?? r.id
    const prev = callers.get(who)
    callers.set(who, prev ? { ...prev, people: r.people, vulnerable: r.vulnerable, exposure: r.exposure, needs: { ...prev.needs, ...r.needs } } : r)
    by.set(r.subject, callers)
  }
  return [...by.values()].map((callers) => [...callers.values()].reduce((a, b) => {
    const needs = { ...a.needs }
    for (const [k, v] of Object.entries(b.needs) as [Resource, number][]) needs[k] = Math.max(needs[k] ?? 0, v)
    return { ...a, needs, people: Math.max(a.people, b.people), vulnerable: Math.max(a.vulnerable, b.vulnerable),
      exposure: RANK[b.exposure] < RANK[a.exposure] ? b.exposure : a.exposure }
  }))
}

function summarise(id: string, kind: Kind, reports: Report[]): Draft {
  const subs = subjects(reports)
  const needs: Partial<Record<Resource, number>> = {}
  for (const s of subs) for (const [k, v] of Object.entries(s.needs) as [Resource, number][]) needs[k] = (needs[k] ?? 0) + v
  const count = new Map<string, number>()
  for (const r of reports) count.set(r.village, (count.get(r.village) ?? 0) + 1)
  const village = [...count.entries()].sort((a, b) => b[1] - a[1])[0]?.[0] ?? ''
  return {
    id, kind, reports, needs, village,
    people: subs.reduce((s, r) => s + r.people, 0),
    lat: reports.reduce((s, r) => s + r.lat, 0) / reports.length,
    lon: reports.reduce((s, r) => s + r.lon, 0) / reports.length,
  }
}

/** Group reports into drafts. `pins` (report id -> draft id) records a coordinator's merge or split and wins over the rules. */
export function groupReports(reports: Report[], pins: Record<string, string> = {}): { drafts: Draft[]; urgent: Report[] } {
  const urgent = reports.filter((r) => r.lifeThreat)
  const sorted = reports.filter((r) => !r.lifeThreat).sort((a, b) => a.at.localeCompare(b.at) || a.id.localeCompare(b.id))
  const groups = new Map<string, Report[]>()
  const followed = new Set<string>() // joined through their subject under another kind, so they must not attract that kind
  for (const r of sorted) {
    const pinned = pins[r.id]
    if (pinned) { groups.set(pinned, [...(groups.get(pinned) ?? []), r]); continue }
    const same = [...groups.entries()].find(([, rs]) => rs.some((x) => x.subject === r.subject))
    if (same) {
      if (same[1][0].kind !== r.kind) followed.add(r.id)
      same[1].push(r)
      continue
    }
    // Join the first draft holding an unpinned report of the same kind, near enough in place and time.
    const home = [...groups.entries()].find(([, rs]) =>
      rs.some((x) => !pins[x.id] && !followed.has(x.id) && x.kind === r.kind && km(x, r) <= RADIUS_KM && hoursApart(x, r) <= WINDOW_H))
    const gid = home ? home[0] : `d-${r.id}`
    groups.set(gid, [...(groups.get(gid) ?? []), r])
  }
  const drafts = [...groups.entries()].map(([gid, rs]) => summarise(gid, rs[0].kind, rs))
  return { drafts, urgent }
}
