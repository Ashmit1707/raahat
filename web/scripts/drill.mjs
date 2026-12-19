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
const wait = async (p, text) => p.getByText(text).first().waitFor()
async function open(route, width = 390) {
  const p = (page = await browser.newPage({ viewport: { width, height: 850 } }))
  p.setDefaultTimeout(10000)
  p.on('pageerror', (e) => console.log('ERROR', e.message))
  p.on('response', (r) => {
    if (r.status() >= 400) console.log(r.status(), r.url())
  })
  await p.goto(url + '#' + route)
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
  for (let i = 0; i < 30; i++) {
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
  await draft.locator('summary').click()
  await wait(draft, '2 reports')
  await wait(draft, '5 people')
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
  await c.locator('h2.rl-current').filter({ hasText: 'Verified Gund road closure' }).waitFor()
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
