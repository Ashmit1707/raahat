import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { groupReports, subjects } from '../src/relief/reports.ts'
import { SEED_REPORTS } from '../src/relief/seedReports.ts'

test('nearby reports of the same kind form one draft; far ones stay apart', () => {
  const { drafts } = groupReports(SEED_REPORTS)
  assert.equal(drafts.length, 2)
  const kullan = drafts.find((d) => d.kind === 'power')
  assert.deepEqual(kullan.reports.map((r) => r.id), ['r1', 'r2', 'r3'])
  assert.equal(kullan.village, 'Kullan')
  assert.deepEqual(drafts.find((d) => d.kind === 'road').reports.map((r) => r.id), ['r4'])
})

test('a second caller about the same people merges instead of double-counting', () => {
  const kullan = groupReports(SEED_REPORTS).drafts.find((d) => d.kind === 'power')
  assert.equal(kullan.people, 45, '15 in the mohalla (reported twice) + 30 in the hostel')
  assert.deepEqual(kullan.needs, { blankets: 38, meals: 45 })
  assert.equal(subjects(kullan.reports).length, 2)
})

test('life-threatening reports go to 112/108 and are never grouped', () => {
  const { drafts, urgent } = groupReports(SEED_REPORTS)
  assert.deepEqual(urgent.map((r) => r.id), ['r5'])
  assert.ok(drafts.every((d) => d.reports.every((r) => !r.lifeThreat)))
})

test('reports too far apart in time do not group', () => {
  const late = { ...SEED_REPORTS[2], id: 'r9', at: new Date(Date.parse(SEED_REPORTS[0].at) + 9 * 3600_000).toISOString() }
  const { drafts } = groupReports([SEED_REPORTS[0], late])
  assert.equal(drafts.length, 2)
})

test('a coordinator can split a report out and merge it back by pinning', () => {
  const split = groupReports(SEED_REPORTS, { r3: 'd-r3' }).drafts
  assert.equal(split.length, 3)
  assert.deepEqual(split.find((d) => d.id === 'd-r3').reports.map((r) => r.id), ['r3'])
  const merged = groupReports(SEED_REPORTS, { r4: 'd-r1' }).drafts
  assert.equal(merged.length, 1)
  assert.equal(merged[0].reports.length, 4)
})

const said = (id, minutes, extra = {}) => ({ ...SEED_REPORTS[3], id, subject: 'x:Gund', caller: 'x', people: 20, exposure: 'heated',
  needs: { blankets: 20 }, at: new Date(Date.UTC(2026, 11, 19, 6, minutes)).toISOString(), ...extra })

test('thirty calls from one caller count the same as one', () => {
  const [one] = groupReports([said('a0', 0)]).drafts
  const { drafts } = groupReports(Array.from({ length: 30 }, (_, i) => said('a' + i, i)))
  assert.equal(drafts.length, 1)
  assert.equal(drafts[0].reports.length, 30)
  assert.deepEqual([drafts[0].people, drafts[0].needs], [one.people, one.needs])
})

test('the newest word of a caller counts, whatever order reports are listed in', () => {
  const [group] = subjects([said('b', 10, { people: 12, needs: { blankets: 12 }, exposure: 'outdoors' }), said('a', 0, { needs: { blankets: 20, meals: 5 } })])
  assert.equal(group.people, 12)
  assert.equal(group.exposure, 'outdoors')
  assert.deepEqual(group.needs, { blankets: 12, meals: 5 }, 'a need not mentioned again is kept')
})

test('between two callers the larger figure and the colder place count', () => {
  const [group] = subjects([said('a', 0), said('b', 5, { caller: 'y', people: 15, exposure: 'unheated', needs: { blankets: 15 } })])
  assert.deepEqual([group.people, group.exposure, group.needs], [20, 'unheated', { blankets: 20 }])
})

test('one group stays in one incident when it changes the cause or calls much later', () => {
  const other = { subject: 'y:Gund', caller: 'y', kind: 'power' }
  const { drafts } = groupReports([said('a', 0), said('b', 5, { kind: 'power' }), said('c', 10, other), said('d', 600)])
  assert.deepEqual(drafts.map((d) => d.reports.map((r) => r.id)), [['a', 'b', 'd'], ['c']], 'and does not pull in others of the new kind')
})

test('pins win over the subject, and life threats stay apart', () => {
  const { drafts, urgent } = groupReports([said('a', 0), said('b', 5), said('c', 6, { lifeThreat: true })], { b: 'd-b' })
  assert.deepEqual(drafts.map((d) => d.reports.map((r) => r.id)), [['a'], ['b']])
  assert.deepEqual(urgent.map((r) => r.id), ['c'])
})

test('groups match the API on the shared example', () => {
  const { reports, needs } = JSON.parse(readFileSync(new URL('./groups.json', import.meta.url), 'utf8'))
  const full = reports.map((r) => ({ ...SEED_REPORTS[0], caller: undefined, ...r }))
  assert.deepEqual(subjects(full).map((g) => g.needs), needs)
  assert.deepEqual(subjects([...full].reverse()).map((g) => g.needs), needs)
})
