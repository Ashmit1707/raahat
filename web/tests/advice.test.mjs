import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { explain, holds } from '../src/relief/advice.ts'

const said = [
  'outdoors, -7 C, waiting 0.0 h, harm likely now', 'outdoors, -7 C, 2 vulnerable, waiting 1.5 h, harm likely in 0.5 h',
  'unheated room, -12 C, waiting 3.0 h, overdue by 2.5 h', 'heated indoor, 4 C, 1 vulnerable, waiting 10.2 h, harm likely in 12 h',
  'in another village: they have to travel', '3 more is promised than it has', '2 shelter more is promised than confirmed',
  'no place has 6 beds together, the largest has 4. Ask if they agree to split', 'no forecast: we assume -7 C',
  'time of first report not known, counted as the earliest one here: snm-drivers, snm-family',
]
test('every sentence of the planner has words in both languages', () => {
  for (const text of said) {
    assert.notEqual(explain(text, 'en'), text)
    assert.doesNotMatch(explain(text, 'hi', () => 'समूह').replace('°C', ''), /[a-z]/i, text)
  }
  assert.equal(explain(said[1], 'en'), 'Outdoors · −7 °C · 2 vulnerable · waiting 1.5 h · help needed within 0.5 h')
  assert.equal(explain(said[9], 'en', id => id.toUpperCase()), 'First report time not known, counted as the earliest here: SNM-DRIVERS, SNM-FAMILY')
  assert.equal(explain('something new', 'hi'), 'something new')
})

test('the sentences above are still the ones the planner writes', () => {
  const source = ['app_plan', 'confirmed', 'priority'].map(name => readFileSync(new URL(`../../planner/${name}.py`, import.meta.url), 'utf8')).join('')
  for (const part of [', waiting {', 'harm likely in {', 'overdue by {', 'harm likely now', 'in another village: they have to travel', ' more is promised than it has',
    ' more is promised than confirmed', ': no place has {', ' beds together, the largest has {', 'Ask if they agree to split', 'no forecast: we assume {', 'counted as the earliest one here: '])
    assert.ok(source.includes(part), part)
})

test('advice is dropped once the plan it explains has changed', () => {
  const line = { id: 'a', offerId: 'o', groupId: 'g', resource: 'meals', qty: 5, status: 'proposed' }
  const advice = { lines: [line] }
  assert.ok(holds(advice, [{ ...line, status: 'approved' }]))
  assert.ok(!holds(advice, [{ ...line, qty: 4 }]))
  assert.ok(!holds(advice, []))
})
