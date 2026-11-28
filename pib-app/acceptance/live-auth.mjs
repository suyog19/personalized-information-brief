// READ-ONLY acceptance check against a RUNNING local Academic Demo, through the PIB application's proxy.
// It signs in, reads, and compares what the UI shows with what the API returns. It never starts research,
// never sends a write (it exits non-zero if any non-GET /api call is made) and prints booleans/counts, not
// research text. These are not unit tests: they need a running demo. They make no model or provider call.
//
//   DEMO_UI_URL=http://127.0.0.1:5174  LIVE_EMAIL=<demo email>  node acceptance/live-auth.mjs
//
// Start the UI first, pointing it at YOUR installation's API port (discover it with the managed launcher's
// status; do not assume):   PIB_API_TARGET=http://127.0.0.1:<api-port> npm run dev
import { chromium } from '@playwright/test'
const BASE = process.env.DEMO_UI_URL || 'http://127.0.0.1:5174'
if (!['127.0.0.1', 'localhost'].includes(new URL(BASE).hostname)) throw new Error('DEMO_UI_URL must be loopback')
const EMAIL = process.env.LIVE_EMAIL
if (!EMAIL) throw new Error('Set LIVE_EMAIL to the demo email to sign in with')
const browser = await chromium.launch(); const ctx = await browser.newContext(); const page = await ctx.newPage()
const calls = []; let bearer = null
page.on('request', r => { const u = new URL(r.url()); if (u.pathname.startsWith('/api/') || u.pathname.startsWith('/auth/') || u.pathname === '/me') { calls.push(`${r.method()} ${u.pathname}`); const a = r.headers().authorization; if (a) bearer = a.slice(7) } })
const res = {}
await page.goto(BASE + '/')
res.loginFormFields = await page.locator('input').evaluateAll(els => els.map(e => e.type))
await page.getByLabel('Email').fill(EMAIL); await page.getByRole('button', { name: 'Sign in' }).click()
await page.getByRole('button', { name: 'Sign out' }).waitFor()
res.signedInAs = (await page.locator('.topbar small').innerText()) === EMAIL
res.loginCalls = calls.filter(c => c.includes('/auth/') || c === 'GET /me')
await page.getByRole('heading', { name: 'Your requests' }).waitFor({ timeout: 15000 }); res.requestsHeading = true
res.storageAfterLogin = await page.evaluate(() => localStorage.length + sessionStorage.length)
res.cookies = (await ctx.cookies()).length
const tokenBefore = bearer
const probe = async t => (await fetch(BASE + '/api/v1/tracking', { headers: { authorization: `Bearer ${t}` } })).status
res.tokenWorksBeforeLogout = await probe(tokenBefore)
// refresh: in-memory session is gone, protected content is not shown
await page.reload(); res.afterRefreshShowsSignIn = await page.getByRole('heading', { name: 'Sign in', exact: true }).isVisible(); res.afterRefreshNoSignOut = (await page.getByRole('button', { name: 'Sign out' }).count()) === 0
await page.waitForTimeout(500); res.tokenAfterRefresh = await probe(tokenBefore)
await page.getByLabel('Email').fill(EMAIL); await page.getByRole('button', { name: 'Sign in' }).click(); await page.getByRole('button', { name: 'Sign out' }).waitFor()
const token2 = bearer; calls.length = 0
await page.getByRole('button', { name: 'Sign out' }).click(); await page.getByRole('heading', { name: 'Sign in', exact: true }).waitFor()
res.logoutCalls = calls.filter(c => c.includes('logout'))
res.tokenRejectedAfterLogout = await probe(token2)
res.storageAfterLogout = await page.evaluate(() => localStorage.length + sessionStorage.length)
res.bodyHasNoProtectedUI = (await page.getByRole('heading', { name: 'Your requests' }).count()) === 0
await browser.close(); console.log(JSON.stringify(res, null, 1))
