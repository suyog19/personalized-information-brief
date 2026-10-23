// Actual Vite config + React UI + real LocalLogin. No Docker or shared Platform calls.
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import http from 'node:http'
import { createServer } from 'vite'
import { chromium } from '@playwright/test'

const backendSocket = http.createServer()
backendSocket.listen(0, '127.0.0.1')
await once(backendSocket, 'listening')
const backendPort = backendSocket.address().port
await new Promise(resolve => backendSocket.close(resolve))
let platformRequests = 0
const platform = http.createServer((_req, res) => {
  platformRequests++
  res.writeHead(200, { 'Content-Type': 'application/json' })
  res.end('{"fixture":"platform-boundary"}')
})
platform.listen(0, '127.0.0.1')
await once(platform, 'listening')
const api = `http://127.0.0.1:${backendPort}`
const platformTarget = `http://127.0.0.1:${platform.address().port}`
const python = process.env.PIB_SMOKE_PYTHON || 'python'
const backend = spawn(python, ['-m', 'tests.frontend_auth_server', String(backendPort)], {
  cwd: '..', stdio: ['ignore', 'ignore', 'pipe'],
})
let backendErrors = ''
backend.stderr.on('data', chunk => { backendErrors += chunk })
let frontend, browser
try {
  for (let count = 0; ; count++) {
    try { if ((await fetch(`${api}/me`)).status === 401) break } catch { /* startup */ }
    assert(count < 100 && backend.exitCode === null, `Auth fixture failed: ${backendErrors}`)
    await new Promise(resolve => setTimeout(resolve, 100))
  }
  process.env.PIB_API_TARGET = api
  // A stale explicit target must be ignored in local mode; the sentinel records leakage.
  process.env.PIB_AUTH_TARGET = platformTarget
  process.env.VITE_PIB_SIMULATED = '1'
  browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome', headless: true })
  for (const local of ['1', '0', '1']) {
    process.env.VITE_PIB_LOCAL_AUTH = local
    frontend = await createServer({ server: { host: '127.0.0.1', port: 5174, strictPort: true } })
    await frontend.listen()
    const previousPlatformRequests = platformRequests
    if (local === '0') {
      // Exercise explicit Platform proxy selection against an unpaid local sentinel.
      assert.deepEqual(await (await fetch('http://127.0.0.1:5174/me')).json(), { fixture: 'platform-boundary' })
      assert.equal(platformRequests, 1)
    } else {
      const context = await browser.newContext()
      await context.route('**/*', route => {
        assert.equal(new URL(route.request().url()).origin, 'http://127.0.0.1:5174')
        return route.continue()
      })
      const page = await context.newPage()
      page.setDefaultTimeout(10000)
      for (const persona of ['Admin', 'User']) {
        await page.goto('http://127.0.0.1:5174')
        await page.getByRole('button', { name: 'Sign in', exact: true }).click()
        const login = page.waitForResponse(r => r.url().endsWith('/auth/local/login'))
        const me = page.waitForResponse(r => r.url().endsWith('/me'))
        await page.getByRole('button', { name: `Local ${persona}`, exact: true }).click()
        assert.equal((await login).status(), 200)
        const identity = await (await me).json()
        assert.equal(identity.user.userId, `local-dev:${'a'.repeat(32)}:${persona.toLowerCase()}`)
        assert.equal(identity.user.roles.includes('ADMIN'), persona === 'Admin')
        await page.getByRole('button', { name: 'Sign out', exact: true }).waitFor()
        await page.getByRole('button', { name: 'Sign out', exact: true }).click()
        await page.getByRole('button', { name: 'Sign in', exact: true }).waitFor()
      }
      await context.close()
      assert.equal(platformRequests, previousPlatformRequests)
    }
    await frontend.close()
    frontend = undefined
  }
  console.log('PASS: port 5174 Admin/User /auth + /me; synthetic/platform/synthetic restart routing; zero synthetic Platform requests')
} finally {
  await frontend?.close()
  await browser?.close()
  backend.kill()
  await new Promise(resolve => platform.close(resolve))
}
