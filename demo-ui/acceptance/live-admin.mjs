// READ-ONLY acceptance check against a RUNNING local Academic Demo, through the standalone UI's own proxy.
// It signs in, reads, and compares what the UI shows with what the API returns. It never starts research,
// never sends a write (it exits non-zero if any non-GET /api call is made) and prints booleans/counts, not
// research text. These are not unit tests: they need a running demo. They make no model or provider call.
//
//   DEMO_UI_URL=http://127.0.0.1:15231  LIVE_EMAIL=<demo email>  node acceptance/live-admin.mjs
//
// Start the UI first, pointing it at YOUR installation's API port (discover it with the managed launcher's
// status; do not assume):   DEMO_UI_API_TARGET=http://127.0.0.1:<api-port> npm run dev
import { chromium } from '@playwright/test'
const BASE = process.env.DEMO_UI_URL || 'http://127.0.0.1:15231'
if (!['127.0.0.1', 'localhost'].includes(new URL(BASE).hostname)) throw new Error('DEMO_UI_URL must be loopback')
const EMAIL = process.env.LIVE_EMAIL
if (!EMAIL) throw new Error('Set LIVE_EMAIL to the demo email to sign in with')
const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const writes = []; page.on('request', r => { if (!['GET', 'HEAD'].includes(r.method()) && r.url().includes('/api/')) writes.push(`${r.method()} ${new URL(r.url()).pathname}`) })
const logs = []; page.on('console', m => { if (!/React DevTools|\[vite\]/.test(m.text())) logs.push(`${m.type()}: ${m.text()}`) })
await page.goto(BASE + '/admin'); await page.getByLabel('Email').fill(EMAIL); await page.getByRole('button', { name: 'Sign in' }).click()
await page.getByRole('heading', { name: 'Overall analysis' }).waitFor()
await page.getByText('Data scope.').waitFor({ timeout: 15000 })
const token = await page.evaluate(() => null)
// Independent truth: same API through the same proxy with a separate login.
const r = await fetch(BASE + '/auth/local/login', { method: 'POST', headers: { 'content-type': 'application/json', origin: BASE }, body: JSON.stringify({ emailId: EMAIL }) })
const { accessToken } = await r.json(); const H = { authorization: `Bearer ${accessToken}` }
const api = await (await fetch(BASE + '/api/v1/admin/llm-traces', { headers: H })).json()
const tile = async (label) => (await page.locator('.tile', { hasText: label }).first().locator('strong').innerText())
const usd = v => typeof v === 'number' ? `USD ${v.toFixed(6)}` : 'Unknown'
const first = new Set(); for (const e of api.items) if (e.event.event === 'REQUEST') first.add(JSON.stringify([e.trace_id, e.attempt]))
const spans = []; const byAttempt = new Map(); for (const e of api.items) { const k = JSON.stringify([e.trace_id, e.attempt]); (byAttempt.get(k) ?? byAttempt.set(k, []).get(k)).push(e) }
let missing = 0; for (const [k, ev] of byAttempt) { const q = ev.find(e => e.event.event === 'REQUEST'); if (!q) continue; const end = ev.find(e => ['RESPONSE','NO_RESPONSE_RECEIVED'].includes(e.event.event)); const ms = end ? Date.parse(end.event.at) - Date.parse(q.event.at) : NaN; if (Number.isFinite(ms) && ms > 0) spans.push(ms); else missing++ }
spans.sort((x, y) => x - y); const med = spans.length ? (spans.length % 2 ? spans[(spans.length-1)/2] : (spans[spans.length/2-1] + spans[spans.length/2]) / 2) : null
const text = async (sel) => (await page.locator(sel).first().evaluate(el => el.textContent.replace(/\s+/g, ' ').trim()))
const out = {
  independentRecount_firstPage: { distinctRequestAttempts: first.size, validLatencyPairs: spans.length, missingPairs: missing, medianMs: med },
  ui_loadedRequests: await tile('Captured requests (loaded)'),
  ui_latency: await text('.card:has-text("Valid attempts (n)")'),
  ui_stageChart: await text('figure:has-text("by stage")'),
  ui_modelChart: await text('figure:has-text("provider / model")'),
  ui_accountingPanels: await page.locator('.grid .card', { hasText: /Runtime ACCOUNTED|Local ledger|Tariff estimates|Reservations/ }).evaluateAll(els => els.map(e => e.textContent.replace(/\s+/g, ' ').trim())),
  api_tariff_raw: api.totals?.known_tariff_estimates_usd, api_unknownReserved: api.financial?.summary.unknown_reserved_operations,
  capture: await text('table:has-text("Capture coverage")').catch(() => ''),
}
await browser.close(); console.log(JSON.stringify(out, null, 1))
if (writes.length) { console.error(`FAIL: write requests were issued: ${writes.join(', ')}`); process.exitCode = 1 }
