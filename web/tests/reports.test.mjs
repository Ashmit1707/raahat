import test from 'node:test'
import assert from 'node:assert/strict'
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
