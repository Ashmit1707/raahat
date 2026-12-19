import test, { beforeEach } from 'node:test'
import assert from 'node:assert/strict'
import { allIncidents, callsFor, groupsFor, groupLabel, inbox, moveReport, publish, submitReport, resetDrill, addOffer, offersFor, savePlan, loadPlan } from '../src/relief/data.ts'
import { subjects } from '../src/relief/reports.ts'
import { SEED_REPORTS } from '../src/relief/seedReports.ts'
import { planDistribution, stillNeeded } from '../src/relief/engine.ts'

beforeEach(() => {
  const storage = new Map()
  Object.defineProperty(globalThis, 'localStorage', { configurable:true, value:{
    getItem: key => storage.get(key), setItem: (key,value) => storage.set(key,value), removeItem: key => storage.delete(key),
  } })
})
const hub = 'gund-power'

test('only published reports appear, with safe locations and deduplicated groups', () => {
  assert.equal(allIncidents().length, 3)
  const draft = inbox().drafts[0]
  publish(draft, hub)
  const incident = allIncidents().at(-1)
  assert.equal(incident.place.en, 'Kullan, Ganderbal')
  assert.equal(incident.lat, 34.29)
  assert.equal(incident.title.hi, 'कुल्लन में बिजली गुल')
  assert.ok(!JSON.stringify(incident).includes('hostel'))
  assert.equal(callsFor(incident.id).length,3)
  const groups = groupsFor(incident.id)
  assert.equal(groups.length, 2)
  assert.equal(groupLabel(groups[1].id,'hi'), 'समूह 2')
  assert.deepEqual(stillNeeded(groups,[]), { blankets:38, meals:45 })
  assert.throws(() => publish(draft, hub))
  assert.equal(inbox().drafts.length,1)
  assert.equal(inbox().urgent.length,1)
})

test('splitting the first report keeps the other calls together and merging restores totals', () => {
  const original = inbox().drafts[0]
  moveReport('r1','')
  assert.equal(inbox().drafts.length,3)
  assert.throws(() => publish(original,hub))
  moveReport('r1',inbox().drafts.find(d => d.reports.length === 2).id)
  assert.equal(inbox().drafts[0].people,45)
})

test('later requests cannot change published membership or duplicate a submitted request', () => {
  const draft = inbox().drafts[0]
  publish(draft,hub)
  const report = {...SEED_REPORTS[0], id:'new', subject:'new'}
  submitReport(report)
  submitReport(report)
  assert.equal(inbox().drafts.flatMap(d => d.reports).length,2)
  assert.equal(callsFor(draft.id).length,3)
  assert.throws(() => submitReport(SEED_REPORTS[4]))
})

test('a published request accepts a pledge, runs distribution and resets', () => {
  submitReport({...SEED_REPORTS[0], id:'local', subject:'local', kind:'other'})
  const draft = inbox().drafts.find(d => d.kind === 'other')
  publish(draft,hub)
  addOffer({incidentId:draft.id,from:'Shop-7',place:'Gund',qty:8,resource:'blankets'})
  const plan = planDistribution(groupsFor(draft.id),offersFor(draft.id))
  assert.equal(plan.allocations[0].qty,8)
  assert.deepEqual(plan.shortages,[])
  savePlan(draft.id,plan.allocations)
  resetDrill()
  assert.equal(loadPlan(draft.id), null)
  assert.equal(allIncidents().length,3)
  assert.equal(offersFor(draft.id).length,0)
  assert.equal(inbox().drafts.length,2)
})

test('storage failure never reports a successful publication', () => {
  localStorage.setItem = () => { throw new Error('quota') }
  assert.throws(() => publish(inbox().drafts[0],hub), /quota/)
  assert.equal(allIncidents().length,3)
})

test('one number updates its own group, but can speak for several', () => {
  const send = (id, caller, people, another) => submitReport({...SEED_REPORTS[3], id, subject:id, caller, people, kind:'other', at:new Date().toISOString()}, another)
  const groups = () => inbox().drafts.filter(d => d.kind === 'other').flatMap(d => subjects(d.reports).map(g => g.people)).sort()
  send('a','9000000001',20)
  send('b','9000000001',12)
  assert.deepEqual(groups(),[12])
  send('c','9000000002',12)
  assert.deepEqual(groups(),[12,12], 'two callers are not merged by guessing')
  send('d','9000000001',30,true)
  assert.deepEqual(groups(),[12,12,30])
  send('e','9000000001',5)
  assert.deepEqual(groups(),[12,12,30,5], 'unclear which group is meant, so it stays separate')
})
