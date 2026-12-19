import { test } from 'node:test'
import assert from 'node:assert/strict'
import { Readable } from 'node:stream'
import { localAuth } from '../scripts/local-auth.mjs'

test('local auth requires opt-in and restricts sessions to loopback', async () => {
  const original = process.env.RAAHAT_LOCAL_AUTH
  let middleware
  let code
  const server = {
    config: {
      server: { host: '127.0.0.1' },
      preview: { host: '127.0.0.1' },
      logger: { info: message => { code = message.split(': ').at(-1) } },
    },
    middlewares: { use: handler => { middleware = handler } },
  }
  const request = async (method, { body, origin = 'http://127.0.0.1:4188', session, address = '127.0.0.1' } = {}) => {
    const req = Readable.from(body ? [JSON.stringify(body)] : [])
    Object.assign(req, {
      url: '/__raahat/session', method,
      socket: { remoteAddress: address },
      headers: { host: '127.0.0.1:4188', origin, cookie: session, 'content-type': 'application/json' },
    })
    const headers = {}
    const res = { setHeader: (key, value) => { headers[key] = value }, end: value => { res.body = JSON.parse(value) } }
    await middleware(req, res, () => assert.fail('session route fell through'))
    return { status: res.statusCode, headers, body: res.body }
  }
  try {
    delete process.env.RAAHAT_LOCAL_AUTH
    localAuth().configureServer(server)
    assert.equal(middleware, undefined)
    process.env.RAAHAT_LOCAL_AUTH = '1'
    localAuth().configurePreviewServer(server)
    assert.equal((await request('GET', { address: '10.0.0.1' })).status, 403)
    assert.equal((await request('POST', { body: { code }, origin: 'https://attacker.example' })).status, 403)
    assert.equal((await request('GET')).body.expiresAt, null)
    assert.equal((await request('POST', { body: { code: 'wrong' } })).status, 401)
    const login = await request('POST', { body: { code } })
    assert.equal(login.status, 200)
    assert.match(login.headers['Set-Cookie'], /HttpOnly; SameSite=Strict/)
    assert.ok(login.body.expiresAt > Date.now())
    assert.equal((await request('POST', { body: { code } })).status, 401)
    const session = login.headers['Set-Cookie'].split(';')[0]
    assert.equal((await request('GET', { session })).body.expiresAt, login.body.expiresAt)
    assert.equal((await request('DELETE', { session })).status, 200)
    assert.equal((await request('GET', { session })).body.expiresAt, null)
    assert.equal((await request('POST', { body: { code } })).status, 200)
    server.config.server.host = '0.0.0.0'
    assert.throws(() => localAuth().configureServer(server), /loopback-only/)
  } finally {
    if (original === undefined) delete process.env.RAAHAT_LOCAL_AUTH
    else process.env.RAAHAT_LOCAL_AUTH = original
  }
})
