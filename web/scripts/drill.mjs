import { chromium } from 'playwright-core'
import { preview, createLogger } from 'vite'
import { localAuth } from './local-auth.mjs'
import { mkdirSync } from 'node:fs'
import { spawn, execFileSync } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import assert from 'node:assert/strict'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('../', import.meta.url)))
mkdirSync('.taste-skill/e2e', { recursive: true })
const env = {
  ...process.env,
  RELIEF_TABLE: 'test-' + randomUUID(),
  AWS_LAMBDA_FUNCTION_NAME: '',
  RELIEF_SECRET: randomUUID(),
  RAAHAT_MODE: 'directory',
  RAAHAT_DIRECTORY: fileURLToPath(new URL('../../discovery/providers.json', import.meta.url)),
  RAAHAT_LLM: process.env.RAAHAT_LLM ?? 'off', // 'on' asks Amazon Bedrock for the summaries: costs money
  RAAHAT_FORECAST: process.env.RAAHAT_FORECAST ?? 'off', // set to 'on' to ask the weather service
}
process.env.RELIEF_SECRET = env.RELIEF_SECRET
process.env.RAAHAT_LOCAL_AUTH = '1'
const python = fileURLToPath(new URL('../../discovery/.venv/Scripts/python.exe', import.meta.url))
const api = spawn(
  python,
  ['-m', 'uvicorn', 'service:app', '--host', '127.0.0.1', '--port', '8767', '--log-level', 'warning'],
  { cwd: '../discovery', env, stdio: 'inherit' },
)
let browser, server, page, code
let isolated = false
const url = 'http://127.0.0.1:4191/'
const btn = (p, name) => p.getByRole('button', { name, exact: true })
const call = async (path, body, method = 'POST') => {
  const r = await fetch('http://127.0.0.1:8767' + path, {
    method: body ? method : 'GET', body: body && JSON.stringify(body),
    headers: { 'Content-Type': 'application/json', 'x-relief': env.RELIEF_SECRET },
  })
  assert.ok(r.ok, path + ' ' + r.status)
  return r.json()
}
const wait = async (p, text) => p.getByText(text).first().waitFor()
async function open(route, width = 390) {
  const p = (page = await browser.newPage({ viewport: { width, height: 850 } }))
  p.setDefaultTimeout(10000)
  p.on('pageerror', (e) => console.log('ERROR', e.message))
  p.on('response', (r) => {
    if (r.status() >= 400) console.log(r.status(), r.url())
  })
  await p.goto(url + '#' + route)
  await p.locator('#launch').waitFor({ state: 'detached' })
  if (route === 'home') await p.locator('.path-drill a').click()
  return p
}
try {
  const logger = createLogger()
  const log = logger.info
  logger.info = (...args) => {
    const m = args.join(' ').match(/coordinator code: (\S+)/)
    if (m) code = m[1]
    else log(...args)
  }
  server = await preview({
    customLogger: logger,
    configFile: false,
    plugins: [localAuth(8767)],
    preview: { host: '127.0.0.1', port: 4191, strictPort: true },
  })
  logger.info = log
  browser = await chromium.launch({ channel: 'chrome', headless: true })
  for (let i = 0; i < 100; i++) {
    if (
      await fetch('http://127.0.0.1:8767/incidents')
        .then((r) => r.ok)
        .catch(() => false)
    )
      break
    await new Promise((r) => setTimeout(r, 300))
  }
  const check = await fetch('http://127.0.0.1:8767/coordinator/board', {
    headers: { 'x-relief': env.RELIEF_SECRET },
  })
  assert.ok(check.ok, 'Isolated API not available')
  isolated = true
  const before = await open('incident/sonamarg-avalanche', 1200)
  await wait(before, 'Pledge to this incident')
  assert.equal(await btn(before, 'Make a pledge').count(), 0)
  await before.evaluate(() => Promise.all(document.getAnimations().map((a) => a.finished)))
  await before.screenshot({ path: '.taste-skill/e2e/olive.png', fullPage: true })
  for (const [method, values, phone] of [
    ['a call', [3, 1, 3, 3, 0], '9000000001'],
    ['an SMS', [2, 0, 2, 2, 2], '9000000002'],
  ]) {
    const p = await open('home')
    await p.locator('.rl-report a').click()
    await btn(p, 'Simulate ' + method).click()
    await p.locator('input[type=tel]').fill(phone)
    for (const [i, val] of ['Gund', 'road', 'outdoors'].entries())
      await p.locator('form select').nth(i).selectOption(val)
    for (const [i, val] of values.entries()) await p.locator('input[type=number]').nth(i).fill(String(val))
    await btn(p, 'Review request').click()
    await btn(p, 'Submit simulated report').click()
    await wait(p, 'received by service')
    console.log(method, 'received')
  }
  const c = await open('coordinator', 1280)
  await c.locator('input[type=password]').fill(code)
  await c.locator('.coordinator-primary').click()
  await c.locator('.rl-inbox > summary').click()
  const draft = c
    .locator('.rl-draft')
    .filter({ has: c.locator('summary').filter({ hasText: 'Road closure in Gund' }) })
  await c.locator('.rl-inbox').evaluate(el => Promise.all(el.getAnimations({subtree:true}).filter(a => a.effect.getTiming().iterations !== Infinity).map(a=>a.finished)))
  await c.locator('.rl-inbox').screenshot({path:'.taste-skill/e2e/drafts.png'})
  await c.setViewportSize({width:390,height:850})
  await c.locator('.rl-inbox').screenshot({path:'.taste-skill/e2e/drafts-mobile.png'})
  await c.setViewportSize({width:1280,height:850})
  await draft.locator('summary').click()
  await wait(draft, '2 reports')
  await wait(draft, '5 people')
  await draft.locator('.rl-summary').filter({ hasText: 'Road closure in Gund. 5 people in 2 groups, 1 of them vulnerable' }).waitFor()
  const kullan = c.locator('.rl-draft').filter({ hasText: 'in Kullan' }).first()
  await kullan.locator('summary').click()
  await kullan.locator('.rl-summary').filter({ hasText: env.RAAHAT_LLM === 'on' ? 'Amazon Bedrock' : '45 people in 2 groups, 3 of them vulnerable' }).waitFor({ timeout: 25000 })
  console.log('summary', await kullan.locator('.rl-summary').innerText())
  await kullan.screenshot({ path: '.taste-skill/e2e/summary.png' })
  await kullan.locator('summary').click()
  await wait(draft.locator('.rl-calls'), 'SMS · Gund')
  await wait(draft.locator('.rl-calls'), 'Call · Gund')
  await btn(draft, 'Create incident').click()
  await c.getByRole('dialog').waitFor()
  await btn(c, 'Cancel').click()
  await draft.waitFor()
  await btn(draft, 'Create incident').click()
  await c.getByLabel('Incident title').fill('Verified Gund road closure')
  await c.getByLabel('blankets', {exact:true}).first().fill('6')
  await btn(c, 'Confirm and publish').click()
  await c.locator('#workspace-title').filter({ hasText: 'Verified Gund road closure' }).waitFor()
  console.log('published')
  for (const [i, n] of [6, 5, 2].entries()) {
    const d = await open('home')
    await d.getByRole('link', { name: 'Verified Gund road closure' }).click()
    await d.locator('input[type=radio]').nth(i).check()
    await d.locator('input[type=number]').fill(String(n))
    await d.locator('.rl-pledge input:not([type=radio],[type=number])').fill('Shop ' + i)
    await btn(d, 'Pledge to this incident').click()
    await wait(d, 'received by service')
    console.log('pledge', i, n)
  }
  page = c
  await wait(c, 'Shop 2')
  await btn(c, 'Distribution').click()
  await btn(c, 'Run distribution').click()
  await btn(c, 'Approve plan').click()
  await btn(c, 'Mark delivered').first().waitFor()
  assert.equal(await btn(c, 'Mark delivered').count(), 5)
  for (let i = 4; i >= 0; i--) {
    await btn(c, 'Mark delivered').first().click()
    await c
      .locator('.rl-lines li.is-delivered')
      .nth(4 - i)
      .waitFor()
  }
  await c.reload()
  await c.locator('.rl-tabs button').filter({ hasText: 'Verified Gund road closure' }).click()
  await btn(c, 'Distribution').click()
  await c.locator('.rl-lines li.is-delivered').nth(4).waitFor()
  const lines = await c.locator('.rl-lines li.is-delivered').allInnerTexts()
  assert.deepEqual(lines.map((s) => s.split('\n')[0]).sort(), [
    '2 blankets',
    '2 hot meals',
    '2 warm beds',
    '3 hot meals',
    '4 blankets',
  ])
  console.log(lines)

  // Demo data: 15 hot meals for a group of 15 and a group of 30. Both get some.
  for (const [people, caller] of [[15, '9000000011'], [30, '9000000012']])
    await call('/reports', {
      id: randomUUID(), receipt: randomUUID(), channel: 'sms', village: 'Kangan', kind: 'road', people, vulnerable: 0,
      exposure: 'unheated', needs: { meals: people }, lang: 'en', at: '', caller,
    })
  let board = await call('/coordinator/board')
  const iid = 'd-' + randomUUID()
  await call('/coordinator/incidents', {
    version: board.version, key: 'published',
    value: { [iid]: { hubId: 'kangan-roof', draft: { id: iid, reports: board.reports.slice(-2) } } },
  })
  await call('/offers', {
    id: randomUUID(), receipt: randomUUID(), incidentId: iid, resource: 'meals', qty: 15, place: 'Kangan', supplier: 'Demo kitchen',
  })
  page = c
  const amounts = async () => (await c.locator('.rl-lines li strong').allInnerTexts()).sort()
  await c.locator('.rl-tabs button').filter({ hasText: 'Road closure in Kangan' }).click()
  await c.locator('.rl-contribution').filter({hasText:'Demo kitchen'}).waitFor({state:'attached'})
  await btn(c, 'Run distribution').click()
  await c.locator('.rl-why').nth(1).waitFor()
  assert.deepEqual(await amounts(), ['10 hot meals', '5 hot meals'])
  assert.equal(await c.locator('.supplier-options').count(), 1)
  await btn(c, 'Check supplier directory').click()
  await c.locator('.supplier-lead').first().waitFor()
  await wait(c, 'Saved listings only.')
  await c.locator('.rl-short').screenshot({path:'.taste-skill/e2e/leads.png'})
  console.log('shared shortage', await c.locator('.rl-why').allInnerTexts())
  await c.screenshot({ path: '.taste-skill/e2e/shortage-en.png', fullPage: true })
  await c.locator('button[lang=hi]').click()
  await c.locator('.rl-board[lang=hi] .rl-why').first().waitFor()
  for (const text of await c.locator('.rl-why').allInnerTexts()) assert.doesNotMatch(text.replace('°C', ''), /[a-z]/i)
  await c.screenshot({ path: '.taste-skill/e2e/shortage-hi.png', fullPage: true })
  await c.setViewportSize({ width: 390, height: 850 })
  await c.locator('.rl-panel--plan').screenshot({ path: '.taste-skill/e2e/shortage-hi-phone.png' })
  await c.setViewportSize({ width: 1280, height: 850 })
  await c.locator('button[lang=en]').click()

  // A second coordinator approves while this one waits for a suggestion. The approval stays.
  await c.route('**/api/coordinator/suggest/*', async (route) => {
    const response = await route.fetch()
    board = await call('/coordinator/board')
    const approved = board.plans[iid].map((a) => ({ ...a, status: 'approved' }))
    await call('/coordinator/plans/' + iid, { version: board.version, key: 'plans', value: approved }, 'PUT')
    await route.fulfill({ response })
  })
  await btn(c, 'Re-run distribution').click()
  await wait(c, 'Could not save changes')
  await c.locator('.rl-lines li.is-approved').nth(1).waitFor()
  await c.unroute('**/api/coordinator/suggest/*')
  board = await call('/coordinator/board')
  assert.deepEqual(board.plans[iid].map((a) => a.status), ['approved', 'approved'])
  console.log('older suggestion refused, approval kept')

  // README rehearsal: Shop-3 withdraws. 12 blankets short, then 6, then none.
  const short = (text) => c.locator('.rl-short li strong').filter({ hasText: text }).waitFor()
  c.on('dialog', (d) => d.accept())
  await c.locator('.rl-tabs button').filter({ hasText: 'Sonamarg' }).first().click()
  await btn(c, 'Run distribution').click()
  await btn(c, 'Approve plan').click()
  await btn(c, 'Mark delivered').first().waitFor()
  await c.screenshot({ path: '.taste-skill/e2e/sonamarg.png', fullPage: true })
  await c.locator('.work-switch button').first().click()
  await c.locator('.rl-contribution').filter({ hasText: 'Shop-3' }).getByRole('button', { name: 'Cancel pledge' }).click()
  await btn(c, 'Distribution').click()
  await short(/^12 blankets$/)
  await btn(c, 'Re-run distribution').click()
  await short(/^6 blankets$/)
  await c.route('**/api/providers/discover', route => route.abort(), {times:1})
  await btn(c, 'Check supplier directory').click()
  await wait(c, 'Directory unavailable')
  await c.getByText('Record confirmed supply').click()
  await c.locator('[name=supplier]').fill('Demo shop')
  await c.locator('[name=place]').fill('Sonamarg')
  assert.equal(await c.locator('[name=qty]').inputValue(),'6')
  await c.locator('.supplier-form input[type=checkbox]').check()
  await btn(c, 'Add pledge').click()
  await c.locator('.rl-contribution').filter({hasText:'Demo shop'}).waitFor({state:'attached'})
  await btn(c, 'Re-run distribution').click()
  await btn(c, 'Approve plan').click()
  await wait(c, 'This plan covers all reported needs.')
  console.log('rehearsal 12, 6, 0')

  const h = await open('home')
  await wait(
    h.locator('.rl-incident').filter({ hasText: 'Verified Gund road closure' }),
    'All requested supplies are pledged',
  )
  console.log('PASS')
} catch (e) {
  console.log((await page?.locator('body').innerText())?.slice(-1300))
  throw e
} finally {
  await browser?.close()
  server?.httpServer.close()
  api.kill()
  // Only the randomly named local table allocated by this run.
  if (isolated) {
    execFileSync(python, ['-c', 'import service; assert not service.cloud; service.database().delete()'], {
      cwd: '../discovery', env,
    })
  }
}
