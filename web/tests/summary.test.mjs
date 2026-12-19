import test from 'node:test'
import assert from 'node:assert/strict'
import { fixedSummary } from '../src/relief/fixedSummary.ts'
import { groupReports } from '../src/relief/reports.ts'
import { SEED_REPORTS } from '../src/relief/seedReports.ts'

test('fixed summary counts repeat callers once, in both languages', () => {
  const { drafts } = groupReports(SEED_REPORTS, {})
  const text = fixedSummary(drafts.find(d => d.village === 'Kullan'))
  assert.match(text.en, /45 people in 2 groups, 3 of them vulnerable: 45 indoors without heating/)
  assert.match(text.en, /38 blankets/)
  assert.match(text.hi, /2 समूह में 45 लोग/)
})
