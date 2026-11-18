// @vitest-environment node
import http from 'node:http'
import type { AddressInfo } from 'node:net'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
import { createServer } from 'vite'
import type { ViteDevServer } from 'vite'

// The fake backend mirrors the same-origin rule in src/pib/bootstrap/developer_auth.py (LocalLogin):
// hostname must be loopback and Origin must be absent or equal to http(s)://<Host>.
// Real-backend behaviour is checked separately by the live acceptance run, not here.
let backend: http.Server; let ui: ViteDevServer; let uiPort = 0
const seen: { path: string; host: string; origin: string | null }[] = []

function post(path: string, headers: Record<string, string>): Promise<{ status: number; body: string }> {
  return new Promise((resolve, reject) => {
    const body = JSON.stringify({ emailId: 'person@example.test' })
    const req = http.request({ host: '127.0.0.1', port: uiPort, path, method: 'POST', headers: { 'content-type': 'application/json', 'content-length': Buffer.byteLength(body), ...headers } },
      res => { let data = ''; res.on('data', c => { data += c }); res.on('end', () => resolve({ status: res.statusCode ?? 0, body: data })) })
    req.on('error', reject); req.end(body)
  })
}

beforeAll(async () => {
  backend = http.createServer((req, res) => {
    const host = req.headers.host ?? ''; const origin = req.headers.origin
    seen.push({ path: req.url ?? '', host, origin: origin ?? null })
    const hostOk = ['127.0.0.1', 'localhost', '[::1]'].includes(host.split(':')[0])
    const originOk = origin === undefined || origin === `http://${host}` || origin === `https://${host}`
    res.setHeader('content-type', 'application/json')
    res.statusCode = hostOk && originOk ? 200 : 401
    res.end(JSON.stringify(res.statusCode === 200 ? { accessToken: 'fake' } : { error: 'LOCAL_SESSION_REQUIRED' }))
  })
  await new Promise<void>(r => backend.listen(0, '127.0.0.1', r))
  process.env.DEMO_UI_API_TARGET = `http://127.0.0.1:${(backend.address() as AddressInfo).port}`
  ui = await createServer({ configFile: new URL('../../vite.config.ts', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'), logLevel: 'silent', server: { port: 0, strictPort: false, host: '127.0.0.1' } })
  await ui.listen(); uiPort = (ui.httpServer!.address() as AddressInfo).port
})
afterAll(async () => { await ui?.close(); await new Promise(r => backend?.close(r)); delete process.env.DEMO_UI_API_TARGET })

describe('standalone dev proxy and the backend same-origin login rule', () => {
  it('binds to loopback only', () => {
    expect((ui.httpServer!.address() as AddressInfo).address).toBe('127.0.0.1')
  })
  it('a same-origin email login succeeds, with Origin and Host forwarded untouched', async () => {
    const before = seen.length
    const r = await post('/auth/local/login', { origin: `http://127.0.0.1:${uiPort}` })
    expect(r.status).toBe(200); expect(JSON.parse(r.body).accessToken).toBe('fake')
    const hit = seen.slice(before).find(s => s.path === '/auth/local/login')!
    expect(hit.origin).toBe(`http://127.0.0.1:${uiPort}`)   // not stripped
    expect(hit.host).toBe(`127.0.0.1:${uiPort}`)            // not rewritten to the API host
  })
  it('a foreign Origin is rejected by the backend rule, not hidden by the proxy', async () => {
    for (const origin of ['http://evil.example', 'http://127.0.0.1:9999', 'http://localhost:15999']) {
      expect((await post('/auth/local/login', { origin })).status, origin).toBe(401)
    }
  })
  it('a non-loopback Host is refused by Vite itself and never reaches the backend', async () => {
    const before = seen.length
    expect((await post('/auth/local/login', { host: 'evil.example' })).status).toBe(403)
    expect(seen.length).toBe(before)
  })
  it('a request with no Origin (non-browser) still follows the backend rule', async () => {
    expect((await post('/auth/local/login', {})).status).toBe(200)
  })
})
