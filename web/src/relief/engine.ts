// Distribution engine v1: a deterministic greedy allocator (no AI). Pure functions, so tests can run it directly.
// Order: most exposed groups first (outdoors, then unheated, then heated), warmth before food for anyone exposed,
// then groups with more vulnerable people. Same-place suppliers are preferred, then the largest remaining stock.
// Approved and delivered lines are kept on a re-plan; only proposed lines are redone.

export type Resource = 'blankets' | 'meals' | 'shelter'
export type Exposure = 'outdoors' | 'unheated' | 'heated'

export interface Group {
  id: string
  incidentId: string
  people: number
  place: string
  exposure: Exposure
  vulnerable: number
  needs: Partial<Record<Resource, number>>
}

export interface Offer {
  id: string
  incidentId: string
  from: string
  place: string
  resource: Resource
  qty: number
  status: 'active' | 'cancelled'
  source: 'seed' | 'public'
}

export interface Allocation {
  id: string
  offerId: string
  groupId: string
  resource: Resource
  qty: number
  status: 'proposed' | 'approved' | 'delivered'
  /** Set when a coordinator edited the line; it is kept on re-runs while its offer stands. */
  manual?: boolean
}

export interface Shortage { groupId: string; resource: Resource; qty: number }
export interface Plan { allocations: Allocation[]; shortages: Shortage[] }

const EXPOSURE_RANK: Record<Exposure, number> = { outdoors: 0, unheated: 1, heated: 2 }
const RESOURCES: Resource[] = ['shelter', 'blankets', 'meals']

function resourceRank(group: Group, resource: Resource): number {
  // Warmth first for anyone not already in a heated place; food first for people who are warm.
  if (group.exposure === 'heated') return resource === 'meals' ? 0 : 1
  return resource === 'meals' ? 1 : 0
}

/** The lines of a previous plan that still stand: approved or delivered, from an offer that has not been cancelled.
 *  Delivered lines always stand, even when the offer is later cancelled (the goods already arrived). */
export function keptLines(previous: Allocation[], offers: Offer[]): Allocation[] {
  const active = new Set(offers.filter((o) => o.status === 'active').map((o) => o.id))
  return previous.filter((a) => a.status === 'delivered' || ((a.status === 'approved' || a.manual) && active.has(a.offerId)))
}

export function planDistribution(groups: Group[], offers: Offer[], previous: Allocation[] = []): Plan {
  const kept = keptLines(previous, offers)
  const stock = new Map<string, number>()
  for (const o of offers) if (o.status === 'active') stock.set(o.id, o.qty)
  for (const a of kept) if (stock.has(a.offerId)) stock.set(a.offerId, Math.max(0, (stock.get(a.offerId) ?? 0) - a.qty))

  const got = (g: string, r: Resource) => kept.filter((a) => a.groupId === g && a.resource === r).reduce((s, a) => s + a.qty, 0)
  const items = groups.flatMap((g) => RESOURCES.filter((r) => (g.needs[r] ?? 0) > 0).map((r) => ({ g, r })))
  items.sort((x, y) =>
    EXPOSURE_RANK[x.g.exposure] - EXPOSURE_RANK[y.g.exposure] ||
    resourceRank(x.g, x.r) - resourceRank(y.g, y.r) ||
    y.g.vulnerable - x.g.vulnerable ||
    x.g.id.localeCompare(y.g.id))

  const allocations: Allocation[] = [...kept]
  const shortages: Shortage[] = []
  const usedIds = new Set(kept.map(a => a.id))
  let n = 0
  for (const { g, r } of items) {
    let left = (g.needs[r] ?? 0) - got(g.id, r)
    const candidates = offers
      .filter((o) => o.status === 'active' && o.resource === r)
      .sort((a, b) => Number(b.place === g.place) - Number(a.place === g.place) || (stock.get(b.id) ?? 0) - (stock.get(a.id) ?? 0) || a.id.localeCompare(b.id))
    for (const o of candidates) {
      if (left <= 0) break
      const have = stock.get(o.id) ?? 0
      if (have <= 0) continue
      const qty = Math.min(have, left)
      stock.set(o.id, have - qty)
      left -= qty
      // A manual partial allocation can keep the first ID for this exact match.
      let id: string
      do { id = `p${++n}-${o.id}-${g.id}-${r}` } while (usedIds.has(id))
      allocations.push({ id, offerId: o.id, groupId: g.id, resource: r, qty, status: 'proposed' })
    }
    if (left > 0) shortages.push({ groupId: g.id, resource: r, qty: left })
  }
  return { allocations, shortages }
}

/** Check a plan: no offer gives more than it has, no group gets more than it asked for. Returns problems found. */
export function validatePlan(groups: Group[], offers: Offer[], allocations: Allocation[]): string[] {
  const problems: string[] = []
  for (const o of offers) {
    const used = allocations.filter((a) => a.offerId === o.id).reduce((s, a) => s + a.qty, 0)
    if (used > o.qty) problems.push(`${o.id} gives ${used} of ${o.qty}`)
  }
  for (const g of groups) for (const r of RESOURCES) {
    const got = allocations.filter((a) => a.groupId === g.id && a.resource === r).reduce((s, a) => s + a.qty, 0)
    if (got > (g.needs[r] ?? 0)) problems.push(`${g.id} gets ${got} ${r} of ${g.needs[r] ?? 0}`)
  }
  return problems
}

/** What the public sees: total still to find per resource, after every active offer is counted. */
export function stillNeeded(groups: Group[], offers: Offer[], plan: Allocation[] | null = null): Partial<Record<Resource, number>> {
  const out: Partial<Record<Resource, number>> = {}
  for (const r of RESOURCES) {
    const need = groups.reduce((s, g) => s + (g.needs[r] ?? 0), 0)
    const have = offers.filter(o => o.resource === r).reduce((s, o) => {
      if (o.status === 'active') return s + o.qty
      return s + (plan ?? []).filter(a => a.offerId === o.id && a.status === 'delivered').reduce((sum,a) => sum + a.qty, 0)
    }, 0)
    if (need > have) out[r] = need - have
  }
  return out
}
