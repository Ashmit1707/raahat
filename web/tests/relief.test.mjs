import test from 'node:test'
import assert from 'node:assert/strict'
import { planDistribution, validatePlan, stillNeeded } from '../src/relief/engine.ts'
import { GROUPS, SEED_OFFERS } from '../src/relief/data.ts'

const groups = GROUPS.filter((g) => g.incidentId === 'sonamarg-avalanche')
const offers = SEED_OFFERS.filter((o) => o.incidentId === 'sonamarg-avalanche')
const short = (plan, g, r) => plan.shortages.find((s) => s.groupId === g && s.resource === r)?.qty ?? 0
const got = (plan, g, r, from) => plan.allocations.filter((a) => a.groupId === g && a.resource === r && (!from || a.offerId === from)).reduce((s, a) => s + a.qty, 0)

test('first plan covers every Sonamarg need, drivers get the same-place shop', () => {
  const plan = planDistribution(groups, offers)
  assert.deepEqual(plan.shortages, [])
  assert.equal(got(plan, 'snm-drivers', 'blankets', 'shop-3'), 12)
  assert.equal(got(plan, 'snm-family', 'blankets', 'hall-gund'), 6)
  assert.deepEqual(validatePlan(groups, offers, plan.allocations), [])
})

test('Shop-3 cancels after approval: 12 short, re-plan 6 short, new offer 0 short', () => {
  const approved = planDistribution(groups, offers).allocations.map((a) => ({ ...a, status: 'approved' }))
  const cancelled = offers.map((o) => (o.id === 'shop-3' ? { ...o, status: 'cancelled' } : o))
  // Before re-planning, the drivers' 12 approved blankets are gone.
  const kept = approved.filter((a) => a.offerId !== 'shop-3')
  assert.equal(12 - got({ allocations: kept }, 'snm-drivers', 'blankets'), 12)

  const replan = planDistribution(groups, cancelled, approved)
  assert.equal(got(replan, 'snm-family', 'blankets'), 6, 'approved family line is kept')
  assert.equal(short(replan, 'snm-drivers', 'blankets'), 6)
  assert.deepEqual(validatePlan(groups, cancelled, replan.allocations), [])

  const withNew = [...cancelled, { id: 'shop-7', incidentId: 'sonamarg-avalanche', from: 'Shop-7', place: 'Sonamarg', resource: 'blankets', qty: 6, status: 'active', source: 'public' }]
  const closed = planDistribution(groups, withNew, replan.allocations.map((a) => ({ ...a, status: 'approved' })))
  assert.equal(short(closed, 'snm-drivers', 'blankets'), 0)
  assert.deepEqual(closed.shortages, [])
})

test('delivered lines survive their offer being cancelled', () => {
  const delivered = planDistribution(groups, offers).allocations.map((a) => ({ ...a, status: 'delivered' }))
  const cancelled = offers.map((o) => (o.id === 'shop-3' ? { ...o, status: 'cancelled' } : o))
  const replan = planDistribution(groups, cancelled, delivered)
  assert.equal(got(replan, 'snm-drivers', 'blankets'), 12)
  assert.deepEqual(replan.shortages, [])
})

test('public still-needed counts only resources, never people or places', () => {
  assert.deepEqual(stillNeeded(groups, offers), {})
  const cancelled = offers.map((o) => (o.id === 'shop-3' ? { ...o, status: 'cancelled' } : o))
  assert.deepEqual(stillNeeded(groups, cancelled), { blankets: 6 })
})

test('a coordinator edit survives a re-run and the validator catches over-promising', () => {
  const first = planDistribution(groups, offers).allocations
  const line = first.find((a) => a.groupId === 'snm-family' && a.resource === 'blankets')
  const edited = first.map((a) => (a === line ? { ...a, offerId: 'shop-3', manual: true } : a))
  assert.ok(validatePlan(groups, offers, edited).some((p) => p.startsWith('shop-3')), 'shop-3 now gives 18 of 12')
  const fixed = edited.map((a) => (a.groupId === 'snm-drivers' && a.resource === 'blankets' ? { ...a, qty: 6 } : a))
  const replan = planDistribution(groups, offers, fixed)
  assert.ok(replan.allocations.some((a) => a.manual && a.groupId === 'snm-family' && a.offerId === 'shop-3'))
  assert.deepEqual(validatePlan(groups, offers, replan.allocations), [])
  assert.deepEqual(replan.shortages, [])
})
