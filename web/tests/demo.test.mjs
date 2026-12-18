import assert from 'node:assert/strict'
import { test } from 'node:test'
import { actionFor, checkHandover, driverBlanketShortage, familyBlankets, loadStep, publicNeeds, reduce, saveStep, stepOrder } from '../src/operations/planDemo.ts'
import { newDraft } from '../src/community/drafts.ts'

test('scripted relief plan preserves the family allocation and resolves the driver shortage', () => {
  let step = 'draft'
  const shortages = []
  for (const expected of stepOrder) {
    assert.equal(step, expected)
    assert.equal(familyBlankets(step), 6)
    shortages.push(driverBlanketShortage(step))
    if (actionFor[step]) step = reduce(step, actionFor[step])
  }
  assert.deepEqual(shortages, [0, 0, 0, 12, 6, 6, 0])
  assert.equal(reduce(step, 'RESET'), 'draft')
  assert.equal(reduce('draft', 'LOG_SHOP7'), 'draft')
})

test('public needs list shows only the uncovered drill shortage, by resource and quantity', () => {
  const shown = stepOrder.map((step) => publicNeeds(step))
  assert.deepEqual(shown.map((list) => list.reduce((sum, n) => sum + n.qty, 0)), [0, 0, 0, 12, 6, 6, 0])
  for (const list of shown) {
    for (const need of list) assert.deepEqual(Object.keys(need).sort(), ['id', 'qty'])
  }
})

test('saved drill step falls back to the start when storage is missing or invalid', () => {
  assert.equal(loadStep(), 'draft')
  const store = new Map()
  globalThis.localStorage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)) }
  try {
    saveStep('rerouted')
    assert.equal(loadStep(), 'rerouted')
    store.set('raahat.drill.step', 'unknown')
    assert.equal(loadStep(), 'draft')
  } finally {
    delete globalThis.localStorage
  }
})

test('handover requires the demo code and reports partial delivery', () => {
  assert.deepEqual(checkHandover('0000', 6), { kind: 'mismatch' })
  assert.deepEqual(checkHandover('4729', 4), { kind: 'short', qty: 4, missing: 2 })
  assert.deepEqual(checkHandover('4729', 6), { kind: 'full', qty: 6 })
})

test('new request and offer drafts start independently', () => {
  const request = newDraft()
  request.quantity = '6'
  assert.deepEqual(newDraft(), { supply: '', place: '', quantity: '', confirmed: false })
})
