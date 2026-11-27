// READ-ONLY acceptance check of the Run analysis screen against a RUNNING local Academic Demo, for an account that
// is permitted to read the Research Workbench (opt-in; see docs/development/teammate-demo-setup.md).
// For every retained run it re-derives expectations from the raw Workbench response (independently of the UI code)
// and compares them with what the browser actually renders: event order, key-step selection, stage attribution,
// replay (play / pause / step), independent evaluation, composition, outcome labelling and reduced motion.
// It never starts research and prints booleans/counts only. It exits NON-ZERO unless every applicable comparison holds:
// it also fails when the account has no Workbench access, when no retained run exists, on any nonzero attribution
// mismatch, page error or write request (rules and self-test: acceptance/lib/verdict.mjs).
//
//   DEMO_UI_URL=http://127.0.0.1:15231  LIVE_EMAIL=<demo email>  node acceptance/live-run-analysis.mjs
import { chromium } from '@playwright/test'
import { evaluate, summarize } from './lib/verdict.mjs'
const BASE = process.env.DEMO_UI_URL || 'http://127.0.0.1:15231'
if (!['127.0.0.1', 'localhost'].includes(new URL(BASE).hostname)) throw new Error('DEMO_UI_URL must be loopback')
const EMAIL = process.env.LIVE_EMAIL
if (!EMAIL) throw new Error('Set LIVE_EMAIL to the demo email to sign in with')
const norm = s => (s ?? '').replace(/\s+/g, ' ').trim()
const STAGES = ['Intent', 'Research', 'Independent review', 'Attention', 'Composer', 'Fidelity', 'Publication']
const browser = await chromium.launch(); const writes = []; const problems = []

async function session(options = {}) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 1000 }, ...options }); const page = await ctx.newPage(); let bearer = null
  page.on('request', r => { const u = new URL(r.url()); if (/^\/(api|auth)\//.test(u.pathname) || u.pathname === '/me') { const a = r.headers().authorization; if (a) bearer = a.slice(7); if (!['GET', 'HEAD'].includes(r.method()) && !u.pathname.startsWith('/auth/')) writes.push(`${r.method()} ${u.pathname}`) } })
  page.on('pageerror', e => problems.push(`pageerror: ${e.message.slice(0, 100)}`))
  await page.goto(BASE + '/'); await page.getByLabel('Email').fill(EMAIL); await page.getByRole('button', { name: 'Sign in' }).click()
  await page.getByRole('heading', { name: 'Your requests' }).waitFor()   // the request list comes from the API below; an account may legitimately own none
  const get = async (p, h = {}) => { const r = await fetch(BASE + p, { headers: { authorization: `Bearer ${bearer}`, ...h } }); return { status: r.status, etag: r.headers.get('etag'), body: r.ok ? await r.json() : null } }
  const nav = p => page.evaluate(x => { history.pushState(null, '', x); dispatchEvent(new PopStateEvent('popstate')) }, p)
  const settle = async () => { await page.waitForFunction(() => !/Loading |Checking status/.test(document.querySelector('main')?.innerText ?? ''), null, { timeout: 40000, polling: 100 }); await page.waitForTimeout(250) }
  return { ctx, page, get, nav, settle }
}

// ---- independent re-implementation of the rules (NOT imported from the UI)
const promptStage = p => /^brief-composition-v/.test(p) ? 'Composer' : /^brief-fidelity-v/.test(p) ? 'Fidelity' : /^independent-(focused-)?research-review-v/.test(p) ? 'Independent review'
  : /^attention-(proposal|review)-v/.test(p) ? 'Attention' : /^(research-(prompt-)?v|synthesis-research-(prompt-)?v)/.test(p) ? 'Research' : null
const actorStage = a => ({ researcher: 'Research', tool: 'Research', evaluator: 'Independent review', attention: 'Attention', composer: 'Composer', fidelity: 'Fidelity', publication: 'Publication' })[a.toLowerCase()] ?? null
const stageOf = e => (typeof e.data?.prompt_version === 'string' && promptStage(e.data.prompt_version)) || actorStage(e.actor)
// Routine (hidden in Key steps) = runtime action.started / execution.allowance, a runtime directory lookup that did not fail,
// or an operation.completed receipt whose status is exactly SUCCEEDED. Everything else, including unknown runtime kinds, is key.
const FAILING = /fail|error|unavailable|denied|blocked/i
const isKey = e => e.kind === 'operation.completed' ? e.data?.status !== 'SUCCEEDED'
  : e.actor.toLowerCase() === 'runtime' ? (['action.started', 'execution.allowance'].includes(e.kind) ? false : e.kind === 'curated-directory.lookup' ? (typeof e.data?.status === 'string' ? FAILING.test(e.data.status) : true) : true)
  : true

const S = await session(); const { page, get, nav, settle } = S
const caps = (await get('/api/v1/capabilities')).body
const list = (await get('/api/v1/tracking')).body.items
const report = { workbenchCapability: caps.research_workbench, requests: [] }
if (!caps.research_workbench) { const v = evaluate({ ...report, requests: [], writesIssued: writes, pageErrors: problems }); console.log(summarize(v)); console.error('Run analysis was NOT tested. Use an account opted in to Workbench access, or live-requests.mjs for the reduced owner view.'); await browser.close(); process.exit(1) }

const rowsInfo = () => page.locator('ol[aria-label="Recorded research events"] > li').evaluateAll(lis => lis.map(li => ({ seq: Number((li.textContent.match(/#(\d+) ·/) || [])[1]), stage: (li.querySelector('strong + small')?.textContent ?? '').replace(/^\s*·\s*/, '') || null })))
let firstRunId = null
for (const [i, item] of list.entries()) {
  const t = await get(`/api/v1/tracking/${item.id}`); const wb = (await get(`/api/v1/tracking/${item.id}/workbench`, { 'if-match': t.etag })).body
  const run = wb?.research; const R = { n: i + 1, id: item.id.slice(0, 8), hasRun: !!run }
  report.requests.push(R); if (!run) continue
  firstRunId ??= item.id
  const events = [...run.events].sort((a, b) => a.sequence - b.sequence); const keyEvents = events.filter(isKey)
  await nav(`/r/${item.id}?tab=analysis`); await page.getByText('Observed journey').waitFor(); await settle()
  const body = norm(await page.locator('main').innerText())
  // Final publication: eligibility alone is not publication; needs a PUBLISHED receipt and the recorded publication event.
  const published = run.publication.disposition === 'PUBLISHED' && run.final_brief_status === 'PUBLISHED' && events.some(e => e.kind === 'brief.publication.completed')
  const composerFailed = !run.composition && events.some(e => e.kind === 'brief.composition.failed')

  // ---- header and outcome labelling
  const claimsOk = (run.outcome?.findings ?? []).every(f => body.includes(norm(f.claim)))
  R.outcome = { fullRecordShown: !body.includes('Detailed run records are not available'), publishedLabelCorrect: published ? body.includes('Supported findings') && !body.includes('Findings proposed by the research agent') : body.includes('Findings proposed by the research agent') && body.includes('Not published.') && !body.includes('Supported findings'),
    findingCountAndTextMatch: claimsOk, causeNotAssertedByUi: !/independent review withheld publication/i.test(body), publicationReasonShown: body.includes(norm(run.publication.reason)) }

  // ---- stage strip vs recorded fields
  const stageText = await page.locator('button.stage').evaluateAll(b => b.map(x => x.textContent.replace(/\s+/g, ' ').trim()))
  const expect = { Research: run.outcome ? 'Completed' : '?', 'Independent review': run.evaluation ? 'Completed' : 'Not observed', Composer: run.final_brief_status === 'PUBLISHED' ? 'Completed' : composerFailed ? 'Failed' : run.final_brief_status === 'WITHHELD' ? 'Withheld' : run.final_brief_status === 'NOT_COMPOSED' ? 'Not reached' : '?',
    Fidelity: run.composition?.attempts?.some(a => a.fidelity) ? 'Completed' : run.final_brief_status === 'NOT_COMPOSED' ? 'Not reached' : 'Not observed', Publication: run.final_brief_status === 'WITHHELD' || run.publication.disposition === 'WITHHELD' ? 'Withheld' : published ? 'Completed'
      : run.publication.disposition === 'PUBLISHED' ? (run.final_brief_status === 'NOT_COMPOSED' ? 'Not reached' : 'Not observed') : run.status === 'FAILED' ? 'Failed' : 'Not reached',
    Attention: events.some(e => e.kind === 'attention.failed') ? 'Failed' : run.composition?.selection?.decision_ref ? 'Completed' : 'Not observed' }
  R.stages = Object.fromEntries(STAGES.filter(s => expect[s]).map(s => [s, stageText[STAGES.indexOf(s)]?.includes(expect[s]) ?? false]))
  R.reviewerVerdictShown = run.evaluation ? body.includes(`Verdict: ${run.evaluation.verdict}`) : 'no evaluation recorded'

  // ---- independent evaluation and composition
  if (run.evaluation) { const ev = run.evaluation
    R.evaluation = { verdict: body.includes(`Verdict: ${ev.verdict}`), summary: !ev.summary || body.includes(norm(ev.summary).slice(0, 80)), allIssuesShown: ev.issues.every(x => body.includes(norm(x.message).slice(0, 60))), issueSeverities: ev.issues.every(x => body.includes(x.severity)),
      checkpointCount: ev.checkpoints.length === 0 || body.includes(`Observed checkpoints (${ev.checkpoints.length})`), reviewAcceptNotEqualPublication: body.includes('A reviewer ACCEPT is not the same as publication') } }
  if (run.composition) R.composition = { composerVersion: body.includes(run.composition.composer_version), attempts: run.composition.attempts.every(a => !a.fidelity || body.includes(`Fidelity ${a.fidelity.verdict}`)), withholdingReasonShown: run.composition.attempts.every(a => !a.withholding_reason || body.includes(norm(a.withholding_reason).slice(0, 60))) }

  // ---- key steps, ordering, attribution
  const keyRows = await rowsInfo()
  R.keySteps = { count: keyRows.length === keyEvents.length, orderMatchesRecordedSequence: JSON.stringify(keyRows.map(r => r.seq)) === JSON.stringify(keyEvents.map(e => e.sequence)),
    summaryLine: body.includes(`Showing ${keyEvents.length} key step${keyEvents.length === 1 ? '' : 's'} of ${events.length} recorded events; ${events.length - keyEvents.length} routine runtime and model-call receipts are hidden`),
    noHiddenFailedOperation: events.filter(e => !isKey(e)).every(e => e.actor.toLowerCase() === 'runtime' || (e.kind === 'operation.completed' && e.data?.status === 'SUCCEEDED')),
    detailPaneNotEmpty: (await page.getByLabel('Selected event').innerText()).includes(`#${keyEvents[0]?.sequence}`) }
  await page.getByRole('button', { name: 'All recorded events' }).click(); await page.waitForTimeout(200)
  const allRows = await rowsInfo(); const expectedStage = new Map(events.map(e => [e.sequence, stageOf(e)]))
  R.allEvents = { count: allRows.length === events.length, orderMatchesRecordedSequence: JSON.stringify(allRows.map(r => r.seq)) === JSON.stringify(events.map(e => e.sequence)),
    stageAttributionMismatches: allRows.filter(r => (r.stage ?? null) !== (expectedStage.get(r.seq) ?? null)).length, attributedRows: allRows.filter(r => r.stage).length, unattributedRows: allRows.filter(r => !r.stage).length }

  // ---- recorded details for a research.inspect event are shown as facts
  const inspect = events.find(e => e.kind === 'research.inspect')
  if (inspect) { await page.locator('ol[aria-label="Recorded research events"] > li').nth(events.indexOf(inspect)).locator('button').click(); const pane = norm(await page.getByLabel('Selected event').innerText())
    R.eventDetail = { sequenceShown: pane.includes(`#${inspect.sequence}`), stageShown: pane.includes('Research'), toolFactShown: !inspect.data.tool || pane.includes(String(inspect.data.tool)) } }

  // ---- replay: play, pause, step; never live; the pane follows the newest revealed event
  await page.getByRole('button', { name: 'Key steps' }).click(); await page.waitForTimeout(150)
  await page.getByRole('button', { name: /Replay saved history/ }).click(); await page.waitForTimeout(1500)
  const label = () => page.getByText(/Replaying saved history/).innerText()
  const pauseBtn = page.getByRole('button', { name: 'Pause' }); const wasPlaying = (await pauseBtn.count()) > 0; if (wasPlaying) await pauseBtn.click()
  const n1 = Number(((await label()).match(/(\d+) of/) || [])[1]); await page.waitForTimeout(1300); const n2 = Number(((await label()).match(/(\d+) of/) || [])[1])
  await page.getByRole('button', { name: 'Next event' }).click(); const n3 = Number(((await label()).match(/(\d+) of/) || [])[1])
  const rows = await rowsInfo(); const pane = norm(await page.getByLabel('Selected event').innerText())
  R.replay = { labelSaysNotLive: (await label()).includes('Not live'), advancedWhilePlaying: n1 >= 1, pausedHoldsPosition: n1 === n2, stepAdvancesByOne: n3 === n2 + 1, rowsRevealedMatchCounter: rows.length === n3, paneFollowsNewest: pane.includes(`#${rows.at(-1)?.seq}`), noExecutionStarted: writes.length === 0 }
  await page.getByRole('button', { name: 'Show all' }).click(); await page.waitForTimeout(200)
  R.replay.showAllRestoresKeySteps = (await rowsInfo()).length === keyEvents.length
}

// ---- reduced motion: no autoplay, the reader steps manually (one fresh context, first request that has a run)
if (firstRunId) {
  const RM = await session({ reducedMotion: 'reduce' })
  await RM.nav(`/r/${firstRunId}?tab=analysis`); await RM.page.getByText('Observed journey').waitFor(); await RM.settle()
  const btn = RM.page.getByRole('button', { name: 'Step through saved history' }); const offered = (await btn.count()) > 0; if (offered) await btn.click(); await RM.page.waitForTimeout(2200)
  const t1 = await RM.page.getByText(/Replaying saved history/).innerText().catch(() => '')
  await RM.page.getByRole('button', { name: 'Next event' }).click().catch(() => {}); const t2 = await RM.page.getByText(/Replaying saved history/).innerText().catch(() => '')
  report.reducedMotion = { stepButtonOffered: offered, noAutoplayPauseButton: (await RM.page.getByRole('button', { name: 'Pause' }).count()) === 0, positionHeldAfter2s: /\b1 of\b/.test(t1), advancesOnlyOnRequest: /\b2 of\b/.test(t2) }
}
report.writesIssued = writes; report.pageErrors = problems
await browser.close()
const verdict = evaluate(report)
console.log(JSON.stringify(report, null, 1)); console.log(summarize(verdict))
process.exitCode = verdict.ok ? 0 : 1
