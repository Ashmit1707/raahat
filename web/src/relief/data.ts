// Fictional drill data. Places are real; every person, shop, number and call is invented.
// Everything a visitor or coordinator changes is kept on this device only (localStorage).
import { groupReports, subjects, type Draft, type Kind, type Report } from './reports.ts'
import { SEED_REPORTS } from './seedReports.ts'
import type { Allocation, Group, Offer, Resource } from './engine'

export type Lang = 'en' | 'hi'
type Text = Record<Lang, string>

export interface Incident {
  id: string
  title: Text
  place: Text
  summary: Text
  startedAt: string // ISO time, used for "2 h ago"
  lat: number
  lon: number
  hub: { name: Text; address: Text; hours: Text }
  photo: { src: string; alt: Text; pos: string }
  severity: 'severe' | 'serious'
}

export interface Call {
  incidentId: string
  at: string
  language: Text
  summary: Text
  people: number
}

const hoursAgo = (h: number) => new Date(Date.now() - h * 3600_000).toISOString()

export const INCIDENTS: Incident[] = [
  {
    id: 'sonamarg-avalanche',
    title: { en: 'Avalanche blocks NH1 above Sonamarg', hi: 'सोनमर्ग के ऊपर हिमस्खलन से NH1 बंद' },
    place: { en: 'Sonamarg, Ganderbal', hi: 'सोनमर्ग, गांदरबल' },
    summary: {
      en: 'Snow slid across the highway at 4 am. Stranded vehicles and unheated rooms need winter supplies.',
      hi: 'सुबह 4 बजे हाईवे पर बर्फ़ खिसक आई। फँसी गाड़ियों और बिना हीटिंग वाले कमरों के लिए राहत सामग्री चाहिए।',
    },
    startedAt: hoursAgo(3),
    lat: 34.3036, lon: 75.2933,
    hub: {
      name: { en: 'Sonamarg community hall', hi: 'सोनमर्ग सामुदायिक भवन' },
      address: { en: 'Main market, next to the taxi stand', hi: 'मुख्य बाज़ार, टैक्सी स्टैंड के पास' },
      hours: { en: 'Open 8 am – 8 pm', hi: 'सुबह 8 – रात 8 बजे तक खुला' },
    },
    photo: { src: '/photos/zoji-la-jammu-and-kasmir.jpg', pos: '62% 50%', alt: { en: 'Vehicles queued on a snowbound mountain road', hi: 'बर्फ़ से घिरी पहाड़ी सड़क पर कतार में गाड़ियाँ' } },
    severity: 'severe',
  },
  {
    id: 'gund-power',
    title: { en: 'Snow brings down power lines in Gund', hi: 'गुंड में बर्फ़ से बिजली की लाइनें गिरीं' },
    place: { en: 'Gund, Ganderbal', hi: 'गुंड, गांदरबल' },
    summary: {
      en: 'About twenty homes have had no power since last night. Families are cooking on wood and running short of blankets.',
      hi: 'कल रात से करीब बीस घरों में बिजली नहीं है। परिवार लकड़ी पर खाना बना रहे हैं और कंबल कम पड़ रहे हैं।',
    },
    startedAt: hoursAgo(11),
    lat: 34.2586, lon: 75.0655,
    hub: {
      name: { en: 'Gund panchayat ghar', hi: 'गुंड पंचायत घर' },
      address: { en: 'Beside the bridge on NH1', hi: 'NH1 पर पुल के पास' },
      hours: { en: 'Open 9 am – 6 pm', hi: 'सुबह 9 – शाम 6 बजे तक खुला' },
    },
    photo: { src: '/photos/sonamarg-kashmir-03.jpg', pos: '30% 70%', alt: { en: 'Snowfields and pine forest in the valley above Gund', hi: 'गुंड के ऊपर घाटी में बर्फ़ के मैदान और देवदार' } },
    severity: 'serious',
  },
  {
    id: 'kangan-roof',
    title: { en: 'Roof gives way under snow in Kangan', hi: 'कंगन में बर्फ़ के बोझ से छत गिरी' },
    place: { en: 'Kangan, Ganderbal', hi: 'कंगन, गांदरबल' },
    summary: {
      en: 'A house roof collapsed overnight. No one is hurt, but five people need a warm place to sleep for a few nights.',
      hi: 'रात में एक घर की छत गिर गई। कोई घायल नहीं है, पर पाँच लोगों को कुछ रातों के लिए सोने की गर्म जगह चाहिए।',
    },
    startedAt: hoursAgo(6),
    lat: 34.2627, lon: 74.9056,
    hub: {
      name: { en: 'Kangan boys\' school', hi: 'कंगन बॉयज़ स्कूल' },
      address: { en: 'Main road, near the bus stand', hi: 'मुख्य सड़क, बस स्टैंड के पास' },
      hours: { en: 'Open 8 am – 7 pm', hi: 'सुबह 8 – शाम 7 बजे तक खुला' },
    },
    photo: { src: '/photos/on-way-to-sonamarg-sindh-river.jpg', pos: '40% 60%', alt: { en: 'The Sindh river beside the road near Kangan', hi: 'कंगन के पास सड़क के साथ बहती सिंध नदी' } },
    severity: 'serious',
  },
]

export const GROUP_LABELS: Record<string, Text> = {
  'snm-drivers': { en: '12 drivers in vehicles, taxi stand', hi: 'टैक्सी स्टैंड पर गाड़ियों में 12 ड्राइवर' },
  'snm-family': { en: 'Family of 6 in an unheated room', hi: 'बिना हीटिंग वाले कमरे में 6 लोगों का परिवार' },
  'snm-pilgrims': { en: '8 travellers sheltering in the mosque hall', hi: 'मस्जिद के हॉल में रुके 8 यात्री' },
  'gund-homes': { en: '20 people in homes without power', hi: 'बिना बिजली वाले घरों में 20 लोग' },
  'kgn-house': { en: '5 people whose roof collapsed', hi: 'छत गिरने से बेघर 5 लोग' },
}

export const GROUPS: Group[] = [
  { id: 'snm-drivers', incidentId: 'sonamarg-avalanche', people: 12, place: 'Sonamarg', exposure: 'outdoors', vulnerable: 0, needs: { blankets: 12, meals: 12 } },
  { id: 'snm-family', incidentId: 'sonamarg-avalanche', people: 6, place: 'Sonamarg', exposure: 'unheated', vulnerable: 2, needs: { blankets: 6, shelter: 6 } },
  { id: 'snm-pilgrims', incidentId: 'sonamarg-avalanche', people: 8, place: 'Sonamarg', exposure: 'heated', vulnerable: 1, needs: { meals: 8 } },
  { id: 'gund-homes', incidentId: 'gund-power', people: 20, place: 'Gund', exposure: 'unheated', vulnerable: 4, needs: { blankets: 10, meals: 20 } },
  { id: 'kgn-house', incidentId: 'kangan-roof', people: 5, place: 'Kangan', exposure: 'unheated', vulnerable: 1, needs: { shelter: 5, blankets: 5 } },
]

export const CALLS: Call[] = [
  { incidentId: 'sonamarg-avalanche', at: '04:40', people: 12, language: { en: 'Kashmiri', hi: 'कश्मीरी' }, summary: { en: 'Truck driver: about a dozen vehicles stopped at the taxi stand, engines off to save fuel, no blankets.', hi: 'ट्रक ड्राइवर: टैक्सी स्टैंड पर करीब दर्जन गाड़ियाँ रुकी हैं, ईंधन बचाने को इंजन बंद, कंबल नहीं।' } },
  { incidentId: 'sonamarg-avalanche', at: '05:15', people: 6, language: { en: 'Hindi', hi: 'हिंदी' }, summary: { en: 'Mother of four: heater failed, two small children, room is very cold.', hi: 'चार बच्चों की माँ: हीटर ख़राब, दो छोटे बच्चे, कमरा बहुत ठंडा।' } },
  { incidentId: 'sonamarg-avalanche', at: '06:02', people: 12, language: { en: 'Urdu', hi: 'उर्दू' }, summary: { en: 'Second driver confirms the same group; nobody has eaten since last evening.', hi: 'दूसरे ड्राइवर ने उसी समूह की पुष्टि की; कल शाम से किसी ने खाना नहीं खाया।' } },
  { incidentId: 'sonamarg-avalanche', at: '07:30', people: 8, language: { en: 'English', hi: 'अंग्रेज़ी' }, summary: { en: 'Travellers in the mosque hall are warm but need food for 8.', hi: 'मस्जिद के हॉल में यात्री गर्म हैं, पर 8 लोगों के लिए खाना चाहिए।' } },
  { incidentId: 'gund-power', at: '21:10', people: 20, language: { en: 'Kashmiri', hi: 'कश्मीरी' }, summary: { en: 'Sarpanch: about twenty homes without power, elderly residents, blankets running short.', hi: 'सरपंच: करीब बीस घरों में बिजली नहीं, बुज़ुर्ग हैं, कंबल कम पड़ रहे हैं।' } },
  { incidentId: 'gund-power', at: '07:05', people: 20, language: { en: 'Hindi', hi: 'हिंदी' }, summary: { en: 'Resident: wood is wet, hard to cook; hot meals would help.', hi: 'निवासी: लकड़ी गीली है, खाना बनाना मुश्किल; गर्म खाना मदद करेगा।' } },
  { incidentId: 'kangan-roof', at: '02:20', people: 5, language: { en: 'Kashmiri', hi: 'कश्मीरी' }, summary: { en: 'Neighbour: roof fell in, family of five out, staying with us tonight only.', hi: 'पड़ोसी: छत गिर गई, पाँच लोगों का परिवार बाहर, आज रात ही हमारे पास।' } },
]

export const SEED_OFFERS: Offer[] = [
  { id: 'shop-3', incidentId: 'sonamarg-avalanche', from: 'Shop-3 (Sonamarg market)', place: 'Sonamarg', resource: 'blankets', qty: 12, status: 'active', source: 'seed' },
  { id: 'hall-gund', incidentId: 'sonamarg-avalanche', from: 'Gund community hall store', place: 'Gund', resource: 'blankets', qty: 12, status: 'active', source: 'seed' },
  { id: 'dhaba-1', incidentId: 'sonamarg-avalanche', from: 'Dhaba-1 (highway)', place: 'Sonamarg', resource: 'meals', qty: 20, status: 'active', source: 'seed' },
  { id: 'hotel-2', incidentId: 'sonamarg-avalanche', from: 'Hotel-2 (heated rooms)', place: 'Sonamarg', resource: 'shelter', qty: 6, status: 'active', source: 'seed' },
  { id: 'gund-kitchen', incidentId: 'gund-power', from: 'Gund mosque kitchen', place: 'Gund', resource: 'meals', qty: 10, status: 'active', source: 'seed' },
]

// ---- local store ----
const OFFERS_KEY = 'raahat.relief.offers'
const PLAN_KEY = 'raahat.relief.plans'
export const STORE_EVENT = 'raahat-relief-change'

function read<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : fallback
  } catch {
    return fallback
  }
}
function write(key: string, value: unknown) {
  localStorage.setItem(key, JSON.stringify(value))
  try { window.dispatchEvent(new Event(STORE_EVENT)) } catch { /* not in a browser */ }
}

/** Seed offers with any local changes (cancellations) applied, then offers made on this device. */
export function loadOffers(): Offer[] {
  const saved = read<{ added: Offer[]; cancelled: string[] }>(OFFERS_KEY, { added: [], cancelled: [] })
  return [...SEED_OFFERS, ...saved.added].map((o) => (saved.cancelled.includes(o.id) ? { ...o, status: 'cancelled' as const } : o))
}

export function addOffer(offer: Omit<Offer, 'id' | 'status' | 'source'>): Offer {
  const saved = read<{ added: Offer[]; cancelled: string[] }>(OFFERS_KEY, { added: [], cancelled: [] })
  const made: Offer = { ...offer, id: `pub-${Date.now().toString(36)}`, status: 'active', source: 'public' }
  write(OFFERS_KEY, { ...saved, added: [...saved.added, made] })
  return made
}

export function cancelOffer(id: string) {
  const saved = read<{ added: Offer[]; cancelled: string[] }>(OFFERS_KEY, { added: [], cancelled: [] })
  if (!saved.cancelled.includes(id)) write(OFFERS_KEY, { ...saved, cancelled: [...saved.cancelled, id] })
}

export function loadPlan(incidentId: string): Allocation[] | null {
  return read<Record<string, Allocation[]>>(PLAN_KEY, {})[incidentId] ?? null
}

export function savePlan(incidentId: string, allocations: Allocation[] | null) {
  const all = read<Record<string, Allocation[]>>(PLAN_KEY, {})
  if (allocations) all[incidentId] = allocations
  else delete all[incidentId]
  write(PLAN_KEY, all)
}

export function resetDrill() {
  for (const key of [OFFERS_KEY, PLAN_KEY, REPORTS, PINS, PUBLISHED]) localStorage.removeItem(key)
  try { window.dispatchEvent(new Event(STORE_EVENT)) } catch { /* ignore */ }
}

export function offersFor(incidentId: string, offers = loadOffers()) { return offers.filter((o) => o.incidentId === incidentId) }
export function distanceKm(a: { lat: number; lon: number }, b: { lat: number; lon: number }) {
  const rad = Math.PI / 180
  const dLat = (b.lat - a.lat) * rad
  const dLon = (b.lon - a.lon) * rad
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(h))
}

export const RESOURCE_NAMES: Record<Resource, Text> = {
  blankets: { en: 'blankets', hi: 'कंबल' },
  meals: { en: 'hot meals', hi: 'गर्म खाने' },
  shelter: { en: 'warm beds', hi: 'गर्म बिस्तर' },
}

const REPORTS = 'raahat.relief.reports'
const PINS = 'raahat.relief.pins'
const PUBLISHED = 'raahat.relief.published'
type Publication = { draft: Draft; hubId: string }
const publications = () => read<Record<string, Publication>>(PUBLISHED, {})
const pins = () => read<Record<string, string>>(PINS, {})

export const kinds: Record<Kind, Text> = {
  avalanche: { en: 'Avalanche', hi: 'हिमस्खलन' },
  road: { en: 'Road closure', hi: 'सड़क बंद' },
  power: { en: 'Power outage', hi: 'बिजली गुल' },
  roof: { en: 'Roof collapse', hi: 'छत गिरी' },
  other: { en: 'Winter relief', hi: 'सर्दी में राहत' },
}
const hindi: Record<string,string> = { Srinagar:'श्रीनगर', Ganderbal:'गांदरबल', Sonamarg:'सोनमर्ग', Gund:'गुंड', Kangan:'कंगन', Kullan:'कुल्लन', Wayil:'वायिल', Baltal:'बालटाल' }
export const villageName = (v: string, lang: Lang) => lang === 'hi' ? hindi[v] ?? v : v

export function submitReport(report: Report) {
  const saved = read<Report[]>(REPORTS, [])
  if (report.lifeThreat) throw new Error('Emergency')
  if (!saved.some(r => r.id === report.id)) write(REPORTS, [...saved, report])
}

export function inbox() {
  const used = new Set(Object.values(publications()).flatMap(p => p.draft.reports.map(r => r.id)))
  const reports = [...SEED_REPORTS, ...read<Report[]>(REPORTS, [])]
  return groupReports(reports.filter(r => !used.has(r.id)), pins())
}

// Keep the remaining members together even when moving the report that named the draft.
export function moveReport(id: string, destination: string) {
  const { drafts } = inbox()
  const source = drafts.find(d => d.reports.some(r => r.id === id))
  if (!source || (destination && !drafts.some(d => d.id === destination))) return
  const remaining = source.reports.filter(r => r.id !== id)
  const next = pins()
  const own = 'd-' + id
  const taken = publications()[own] || drafts.some(d => d.id === own && d !== source)
  const target = destination || (taken ? 'split-' + crypto.randomUUID() : own)
  if (remaining.length && source.id === target) {
    const free = remaining.map(r => 'd-' + r.id).find(key => !publications()[key] && !drafts.some(d => d.id === key))
    const key = free ?? 'split-' + crypto.randomUUID()
    for (const r of remaining) next[r.id] = key
  } else {
    for (const r of remaining) next[r.id] = source.id
  }
  next[id] = target
  write(PINS, next)
}

export function preview(d: Draft, hubId: string): Incident {
  const hub = INCIDENTS.find(i => i.id === hubId)!
  const hi = villageName(d.village, 'hi')
  return {
    id: d.id,
    title: { en: kinds[d.kind].en + ' in ' + d.village, hi: hi + ' में ' + kinds[d.kind].hi },
    place: { en: d.village + ', Ganderbal', hi: hi + ', गांदरबल' },
    summary: { en: 'Bring pledged supplies to ' + hub.hub.name.en + '.', hi: 'तय सामान ' + hub.hub.name.hi + ' पहुँचाएँ।' },
    startedAt: d.reports[0].at, lat: +d.lat.toFixed(2), lon: +d.lon.toFixed(2),
    hub: hub.hub, severity: 'serious',
    photo: { src: '/photos/sonamarg-4.jpg', pos: 'center', alt: { en: 'Sonamarg valley', hi: 'सोनमर्ग घाटी' } },
  }
}

export function publish(draft: Draft, hubId: string) {
  const current = inbox().drafts.find(d => d.id === draft.id)
  if (!current || current.reports.map(r => r.id).join() !== draft.reports.map(r => r.id).join()
    || !INCIDENTS.some(i => i.id === hubId) || publications()[draft.id]) throw new Error('Invalid draft')
  write(PUBLISHED, { ...publications(), [draft.id]: { draft: current, hubId } })
}

export function allIncidents() {
  return [...INCIDENTS, ...Object.values(publications()).map(p => preview(p.draft, p.hubId))]
}
export function callsFor(id: string): Call[] {
  const entry = publications()[id]
  return entry ? entry.draft.reports.map(({at, language, summary, people}) => ({ incidentId:id, at, language, summary, people }))
    : CALLS.filter(c => c.incidentId === id)
}
export function groupsFor(id: string): Group[] {
  const entry = publications()[id]
  return entry ? subjects(entry.draft.reports).map((r,i) => ({
    id: id + ':' + (i+1), incidentId:id, place:r.village, needs:r.needs,
    people:r.people, vulnerable:r.vulnerable, exposure:r.exposure,
  })) : GROUPS.filter(g => g.incidentId === id)
}
export function groupLabel(id: string, lang: Lang) {
  return GROUP_LABELS[id]?.[lang] ?? (lang === 'hi' ? 'समूह ' : 'Group ') + id.split(':')[1]
}
