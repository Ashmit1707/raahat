// Run from the repository root with the shared PWA built and local ports free.
import { fork } from 'node:child_process'
import assert from 'node:assert/strict'
import { setTimeout as delay } from 'node:timers/promises'

const origin = 'http://127.0.0.1:14188'
const app = fork('start.mjs', ['--simulate-intake','--skip-build'], {silent:true})
let code
app.stdout.on('data', data => { code ||= /coordinator code: (\S+)/.exec(String(data))?.[1] })
app.stderr.pipe(process.stderr)
try {
  for (let n=0;n<90 && !code && app.exitCode===null;n++) await delay(1000)
  assert.ok(code,'No local coordinator code')
  const url = origin+'/api/coordinator/intake'
  assert.equal((await fetch(url)).status,403)
  const headers = {origin,'Content-Type':'application/json'}
  const login = await fetch(origin+'/__raahat/session',{method:'POST',headers,body:JSON.stringify({code})})
  assert.equal(login.status,200)
  headers.cookie = login.headers.get('set-cookie').split(';')[0]
  const rows = await (await fetch(url,{headers})).json()
  assert.equal(rows.length,4)
  assert.ok(rows.every(row=>row.simulated))
  const row = rows.find(r=>r.status==='pending')
  const response = await fetch(url+'/'+row.id+'/approve',{method:'POST',headers,
    body:JSON.stringify({revision:row.revision,facts:row.facts})})
  assert.equal(response.status,200)
  const board = await (await fetch(origin+'/api/coordinator/board',{headers})).json()
  assert.equal(board.reports.length,1)
  assert.ok(board.intakeEnabled)
  console.log('Offline intake, local authentication and approval passed.')
} finally {
  if (app.connected) app.disconnect()
}
