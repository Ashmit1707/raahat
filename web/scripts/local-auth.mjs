import { randomBytes, timingSafeEqual } from 'node:crypto'

const path = '/__raahat/session'
const drill = process.env.RAAHAT_INTAKE_DRILL === '1'
const cookie = drill ? 'raahat-drill-session' : 'raahat-local-session'
const lifespan = 60 * 60 * 1000
const loopback = new Set(['127.0.0.1', '::1', '::ffff:127.0.0.1'])
const allowedHost = /^(localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$/

export function localAuth(apiPort = drill ? 18765 : 8765) {
  function configure(server) {
    if (process.env.RAAHAT_LOCAL_AUTH !== '1') return
    const host = server.config.server.host
    const previewHost = server.config.preview.host
    if ([host, previewHost].some(value => value && !['localhost', '127.0.0.1', '::1'].includes(value))) {
      throw new Error('Local coordinator authentication requires a loopback-only Vite server.')
    }
    const demoCode = process.env.RAAHAT_DEMO_LOGIN === '1' ? '123' : undefined
    let password
    const sessions = new Map()
    function issuePassword() {
      password = demoCode ?? randomBytes(12).toString('base64url')
      server.config.logger.info(demoCode ? '[Raahat] Demo coordinator code: ' + demoCode : '[Raahat] One-time local coordinator code: ' + password)
    }
    issuePassword()
    server.middlewares.use(async (req, res, next) => {
      const api = req.url?.startsWith('/api/')
      if (req.url !== path && !api) return next()
      const send = (status, value) => {
        res.statusCode = status
        res.setHeader('Cache-Control', 'no-store')
        res.setHeader('Content-Type', 'application/json')
        res.end(JSON.stringify(value))
      }
      if (!loopback.has(req.socket.remoteAddress) || !allowedHost.test(req.headers.host ?? '')) {
        return send(403, {})
      }
      const now = Date.now()
      for (const [token, expiry] of sessions) {
        if (expiry <= now) sessions.delete(token)
      }
      if (!password && sessions.size === 0) issuePassword()
      const session = (req.headers.cookie ?? '').split(';').map(value => value.trim())
        .find(value => value.startsWith(cookie + '='))?.slice(cookie.length + 1)
      if (api) {
        const route = req.url.slice(4)
        if (!/^\/(reports|offers|incidents|coordinator|providers)(\/[a-zA-Z0-9_-]+)*$/.test(route)) return send(404,{})
        if (req.method !== 'GET' && req.headers.origin !== 'http://' + req.headers.host) return send(403,{})
        const privateRoute = /^\/(coordinator|providers)/.test(route)
        if (privateRoute && !sessions.has(session)) return send(403,{})
        if (!process.env.RELIEF_SECRET) return send(503,{})
        try {
          let body = ''
          req.setEncoding('utf8')
          for await (const chunk of req) {
            body += chunk
            if (body.length > 400000) return send(413,{})
          }
          const result = await fetch('http://127.0.0.1:' + apiPort + route, {
            method:req.method, body:body || undefined, signal:AbortSignal.timeout(18000),
            headers:{'Content-Type':'application/json','X-Receipt':req.headers['x-receipt'] || '',
              'X-Relief':privateRoute ? process.env.RELIEF_SECRET : ''},
          })
          return send(result.status, await result.json())
        } catch { return send(503,{}) }
      }
      if (req.method === 'GET') {
        return send(200, { local: true, demoCode, expiresAt: sessions.get(session) ?? null })
      }
      if (req.headers.origin !== 'http://' + req.headers.host) return send(403, {})
      if (req.method === 'DELETE') {
        if (sessions.delete(session)) issuePassword()
        res.setHeader('Set-Cookie', cookie + '=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0')
        return send(200, { local: true, demoCode, expiresAt: null })
      }
      if (req.method !== 'POST' || req.headers['content-type'] !== 'application/json') return send(405, {})
      try {
        let body = ''
        for await (const chunk of req) {
          body += chunk.toString()
          if (body.length > 1024) return send(413, {})
        }
        const code = JSON.parse(body).code
        if (typeof code !== 'string' || !password || code.length !== password.length
          || !timingSafeEqual(Buffer.from(code), Buffer.from(password))) return send(401, {demoCode})
        if (!demoCode) password = undefined
        const token = randomBytes(32).toString('base64url')
        const expiresAt = now + lifespan
        sessions.set(token, expiresAt)
        res.setHeader('Set-Cookie', cookie + '=' + token + '; Path=/; HttpOnly; SameSite=Strict; Max-Age=3600')
        return send(200, { local: true, demoCode, expiresAt })
      } catch {
        return send(400, {})
      }
    })
  }
  return { name: 'raahat-local-auth', configureServer: configure, configurePreviewServer: configure }
}
