// READ-ONLY acceptance check against a RUNNING local Academic Demo, through the standalone UI's own proxy.
// It signs in, reads, and compares what the UI shows with what the API returns. It never starts research,
// never sends a write (it exits non-zero if any non-GET /api call is made) and prints booleans/counts, not
// research text. These are not unit tests: they need a running demo. They make no model or provider call.
//
//   DEMO_UI_URL=http://127.0.0.1:15231  LIVE_EMAIL=<demo email>  node acceptance/live-requests.mjs
//
// Start the UI first, pointing it at YOUR installation's API port (discover it with the managed launcher's
// status; do not assume):   DEMO_UI_API_TARGET=http://127.0.0.1:<api-port> npm run dev
import { chromium } from '@playwright/test'
const BASE = process.env.DEMO_UI_URL || 'http://127.0.0.1:15231'
if (!['127.0.0.1', 'localhost'].includes(new URL(BASE).hostname)) throw new Error('DEMO_UI_URL must be loopback')
const EMAIL = process.env.LIVE_EMAIL
if (!EMAIL) throw new Error('Set LIVE_EMAIL to the demo email to sign in with')
const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
const writes = []; let bearer = null; const logs = []
page.on('request', r => { const u = new URL(r.url()); if (/^\/(api|auth)\//.test(u.pathname) || u.pathname === '/me') { const a = r.headers().authorization; if (a) bearer = a.slice(7); if (!['GET', 'HEAD'].includes(r.method()) && !u.pathname.startsWith('/auth/')) writes.push(`${r.method()} ${u.pathname}`) } })
page.on('console', m => { if (!/React DevTools|\[vite\]/.test(m.text())) logs.push(`${m.type()}: ${m.text().slice(0, 140)} @${m.location().url.replace(/trk_[a-f0-9]{32}/, 'trk_…').slice(-80)}`) })
await page.goto(BASE + '/'); await page.getByLabel('Email').fill(EMAIL); await page.getByRole('button', { name: 'Sign in' }).click()
await page.getByRole('button', { name: 'Sign out' }).waitFor(); await page.getByRole('heading', { name: 'Your requests' }).waitFor()
// In-app navigation only: a full page load would (by design) drop the in-memory session.
const nav = async p => { await page.evaluate(x => { history.pushState(null, '', x); dispatchEvent(new PopStateEvent('popstate')) }, p) }
const get = async p => { const r = await fetch(BASE + p, { headers: { authorization: `Bearer ${bearer}` } }); return { status: r.status, body: r.status === 200 ? await r.json() : null } }
const settle = async (label) => { const t0 = Date.now(); await page.waitForFunction(() => { const t = document.querySelector('main')?.innerText ?? ''; return !/Loading |Checking status/.test(t) }, null, { timeout: 30000, polling: 100 }); await page.waitForTimeout(150); settleMs[label] = Math.max(settleMs[label] ?? 0, Date.now() - t0) }
const settleMs = {}
const norm = s => (s ?? '').replace(/\s+/g, ' ').trim()
const main = async () => norm(await page.locator('main').innerText())
const has = (hay, needle) => !needle || hay.includes(norm(needle))
const list = (await get('/api/v1/tracking')).body.items
const caps = (await get('/api/v1/capabilities')).body
const out = []
for (const [i, item] of list.entries()) {
  if (process.env.ONLY && String(i + 1) !== process.env.ONLY) continue
  const R = { n: i + 1, id: item.id.slice(0, 8) }
  const t = (await get(`/api/v1/tracking/${item.id}`)).body
  const research = (await get(`/api/v1/tracking/${item.id}/research`)).body; const run = research.run
  const bp = research.briefs_available ? (await get(`/api/v1/tracking/${item.id}/briefs`)).body : null
  const brief = bp?.briefs?.length ? (await get(`/api/v1/tracking/${item.id}/briefs/${bp.briefs[0].brief_id}`)).body : null
  R.api = { run: run ? { status: run.status, publication: run.publication.disposition, final: run.final_brief_status, assessment: run.outcome?.assessment ?? null, source: run.source_binding?.mode, observations: run.observations.length, eventsExposed: run.events.length, evaluationExposed: !!run.evaluation } : null,
    briefs: bp?.briefs?.length ?? 0, latestBrief: brief ? { assessment: brief.assessment, current_need: brief.current_need, findings: brief.content.findings.length } : null }

  // ---- B. accepted request details
  await nav(`/r/${item.id}?tab=settings`); await page.getByRole('heading', { name: 'Accepted understanding' }).waitFor()
  let m = await main()
  R.B = { titleShown: has(m, t.title), descriptionShown: has(m, t.description), detailsShown: (t.details ?? []).every(d => has(m, d.label) && has(m, d.value)), unresolvedShown: (t.unresolved_information ?? []).every(x => has(m, x)) }

  // ---- header status vs API
  await nav(`/r/${item.id}?tab=brief`); await page.getByRole('tab', { name: 'Brief' }).waitFor(); await settle('brief tab')
  m = await main()
  R.header = norm(await page.locator('main header .badge').first().innerText().catch(() => ''))

  // ---- C. brief tab
  if (brief) {
    const c = brief.content
    const label = { SUFFICIENT: 'Sufficient — supported within the stated scope', PARTIAL: 'Partial — some questions remain unanswered', INCONCLUSIVE: 'Inconclusive — no conclusion could be reached' }[brief.assessment]
    R.C = { assessmentLabelShown: has(m, label), otherAssessmentLabelsAbsent: Object.values({ S: 'Sufficient — supported', P: 'Partial — some questions', I: 'Inconclusive — no conclusion' }).filter(x => !label.startsWith(x.split(' —')[0])).every(x => !m.includes(x)),
      titleShown: has(m, c.title), summaryShown: has(m, c.summary.text), allFindingsShown: c.findings.every(f => has(m, f.text)), uncertaintiesShown: c.uncertainties.every(x => has(m, x)),
      unresolvedShown: c.unresolved_requirements.every(x => has(m, x)), limitationsShown: c.limitations.every(x => has(m, x)),
      currentNeedLabelCorrect: brief.current_need ? has(m, 'Answers the current need') && !m.includes('Earlier version of this need') : has(m, 'Earlier version of this need'),
      qualifiedBeforeFindings: c.unresolved_requirements.length === 0 || m.indexOf(norm(c.unresolved_requirements[0])) < m.indexOf('What we found') }
    // Derived from recorded fields: a strong warning only for a terminal run with an explicit no-publication record;
    // neutral note when the relationship is not established; nothing when the run records its own final publication.
    const runPublished = run && run.final_brief_status === 'PUBLISHED' && run.publication.disposition === 'PUBLISHED'
    const runActive = run && (run.status === 'QUEUED' || run.status === 'RUNNING')
    const explicitNone = run && !runActive && (run.final_brief_status === 'NOT_COMPOSED' || run.final_brief_status === 'WITHHELD' || run.publication.disposition === 'WITHHELD')
    R.C.olderBriefLabelledAsNotThisRun = !run || runPublished ? 'n/a (latest run records a final publication)'
      : explicitNone ? has(m, 'and recorded no final publication, so the brief below is a saved publication and is not the result of this run')
      : has(m, 'Its relationship to the latest run is not established by the available record')
  } else R.C = { noBrief: true, outcomeCardShown: /withheld|reviewed|not been|failed|cancelled|Not researched/i.test(m), publishedArticlePresent: (await page.getByLabel('Published brief').count()) > 0 }

  // ---- D. run analysis (adapts to the account: full Workbench record, or the reduced owner view)
  if (run) {
    const wbMode = caps.research_workbench === true
    await page.getByRole('tab', { name: 'Run analysis' }).click(); await page.getByText('Observed journey').waitFor(); await settle('run analysis')
    m = await main()
    const stages = {}; for (const b of await page.locator('button.stage').all()) { const tx = norm(await b.innerText()); stages[tx.replace(/^\d+\s*/, '').split(/\s/)[0] + (tx.includes('Independent') ? '-review' : '')] = tx }
    const st = k => Object.entries(stages).find(([n]) => n.startsWith(k))?.[1] ?? ''
    const pub = run.final_brief_status === 'WITHHELD' || run.publication.disposition === 'WITHHELD' ? 'Withheld' : run.publication.disposition === 'PUBLISHED' ? 'Completed' : 'Not reached'
    const comp = run.final_brief_status === 'PUBLISHED' ? 'Completed' : run.final_brief_status === 'WITHHELD' ? 'Withheld' : run.final_brief_status === 'NOT_COMPOSED' ? 'Not reached' : '?'
    R.D = { mode: wbMode ? 'full Workbench record (timeline, evaluation and replay are checked by live-run-analysis.mjs)' : 'reduced owner view',
      reducedCalloutShown: has(m, 'Detailed run records are not available to this account'),
      reducedCalloutMatchesAccess: wbMode ? !has(m, 'Detailed run records are not available to this account') : has(m, 'Detailed run records are not available to this account'),
      stagePublicationMatchesApi: st('Publication').includes(pub), stageComposerMatchesApi: st('Composer').includes(comp),
      usage: Object.fromEntries(await Promise.all([['Model calls', run.usage.model_calls], ['Tool calls', run.usage.tool_calls], ['Input tokens', run.usage.input_tokens], ['Output tokens', run.usage.output_tokens]].map(async ([l, v]) => [l, (await page.locator('.tile', { hasText: l }).first().locator('strong').innerText()) === Number(v).toLocaleString('en-US')]))),
      costShown: has(m, `USD ${run.usage.cost_usd.toFixed(4)}`), reservationShown: has(m, `USD ${run.usage.reserved_cost_usd.toFixed(4)}`), sourceModeLabel: has(m, run.source_binding.mode === 'SNAPSHOT' ? 'Snapshot Library (not live)' : 'Live Internet') }
    if (!wbMode) Object.assign(R.D, { stageReviewNotExposed: /Detail not available/.test(st('Independent')), eventsAbsenceNotClaimed: !m.includes('No research actions have been recorded'), replayOffered: (await page.getByRole('button', { name: /Replay saved history/ }).count()) > 0 })
    // ---- the selected-run path never substitutes another run
    await nav(`/r/${item.id}?tab=analysis&run=${run.run_id}`); await settle('saved run'); m = await main()
    R.runSelection = wbMode ? { ownRunShownAsSelected: has(m, 'Selected saved run') && has(m, run.run_id) } : { ownRunWithoutWorkbench_explainedAndNotSubstituted: has(m, 'needs research-workbench access') && !m.includes('Observed journey') }
    await nav(`/r/${item.id}?tab=analysis&run=res_${'0'.repeat(32)}`); await settle('unknown run'); m = await main()
    R.runSelection.unknownRun_notSubstituted = !m.includes('Observed journey') && !m.includes(run.run_id)
  } else R.D = 'no retained run for this request'

  // ---- E. sources
  await nav(`/r/${item.id}?tab=sources`); await page.getByRole('heading', { name: 'Sources and claims' }).waitFor(); await settle('sources')
  m = await main(); const hrefs = await page.locator('main a[href]').evaluateAll(a => a.map(x => x.href))
  if (brief) {
    const cited = new Set(brief.content.findings.flatMap(f => f.citation_observation_refs)); const have = new Set(brief.sources.map(s => s.observation_ref))
    const claims = new Set(brief.content.findings.map(f => f.finding_ref)).size
    const edges = brief.content.findings.reduce((n, f) => n + new Set(f.citation_observation_refs).size, 0)
    const total = new Set([...have, ...cited]).size; const missing = [...cited].filter(r => !have.has(r)).length
    const expectedHrefs = new Set(brief.sources.map(s => s.source_url))
    R.E = { countsLine: has(m, `${claims} claim${claims === 1 ? '' : 's'} · ${total} source${total === 1 ? '' : 's'} · ${edges} citation link${edges === 1 ? '' : 's'}`),
      missingStubsCorrect: missing === 0 ? !m.includes('unavailable and shown as stubs') : has(m, `${missing} cited observation(s) are unavailable`), noSnapshotHostLinks: hrefs.every(h => !h.includes('pib-snapshot.invalid')),
      everyExternalLinkIsARetainedSource: hrefs.filter(h => !h.startsWith(BASE)).every(h => [...expectedHrefs].some(u => new URL(u).href === h)), basis: has(m, 'selected published brief'), sourceBindingsInRun: run?.source_binding?.mode ?? null, apiSourcesWithSnapshotMarker: brief.sources.filter(s => s.snapshot).length }
  } else R.E = { noBrief: true, noClaimGraphShown: has(m, 'no published answer to link claims to') || has(m, 'No claims or inspected sources') }
  out.push(R)
}
// ---- cross-request and error handling
const X = {}
if (list.length >= 2) {
  const a = list[0], b = list[1]; const ta = (await get(`/api/v1/tracking/${a.id}`)).body.title; const tb = (await get(`/api/v1/tracking/${b.id}`)).body.title
  await nav(`/r/${a.id}?tab=brief`); await settle('switch a')
  await nav(`/r/${b.id}?tab=brief`); await settle('switch b')
  const m = await main(); X.switchingRequests = { newTitleShown: m.includes(norm(tb)), previousTitleGone: ta === tb ? 'same title' : !m.includes(norm(ta)) }
}
await nav(`/r/trk_${'0'.repeat(32)}?tab=brief`); await settle('missing request')
{ const m = await main(); X.nonexistentRequest = { unavailableShown: m.includes('This is no longer available.'), noStaleTitle: list.every(i => !i.title || !m.includes(norm(i.title))) } }
X.settleMsWorst = settleMs; X.writesIssued = writes; X.consoleNonTooling = logs; X.storageEntries = await page.evaluate(() => localStorage.length + sessionStorage.length)
await browser.close(); console.log(JSON.stringify({ requests: out, cross: X }, null, 1))
if (writes.length) { console.error(`FAIL: write requests were issued: ${writes.join(', ')}`); process.exitCode = 1 }
