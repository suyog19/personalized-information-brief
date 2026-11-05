import { test, expect } from '@playwright/test'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'

// Opt-in, synthetic full-stack acceptance. No mocked product routes or paid calls.
const base = process.env.PIB_TRACE_ACCEPTANCE_URL || ''
const evidence = process.env.PIB_TRACE_ACCEPTANCE_EVIDENCE_HOST || ''
const root = resolve('..')
const admin = { Authorization: 'Bearer synthetic-admin' }
test.skip(!base, 'Explicit isolated trace acceptance stack required')

function database(statement: string, role = 'pii_migrator') {
  const guard = "DO $$ BEGIN IF current_database()<>'pib_trace_acceptance_tests' THEN RAISE EXCEPTION 'Wrong TEST database'; END IF; END $$; "
  return execFileSync('docker', ['--context', 'desktop-linux', 'compose', '--project-name', 'pib-issue134-trace-acceptance',
    '--project-directory', root, '-f', resolve(root, 'infra/test/compose.trace-acceptance.yaml'),
    'exec', '-T', 'postgres', 'psql', '-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-U', role,
    '-d', 'pib_trace_acceptance_tests', '-c', guard + statement], { encoding: 'utf8' }).trim()
}
const literal = (value: string) => "'" + value.replaceAll("'", "''") + "'"
const digest = (bytes: Buffer) => createHash('sha256').update(bytes).digest('hex')
function normalizedContent(content: any) {
  const identities = new Map<string, string>()
  return JSON.parse(JSON.stringify(content).replace(/(?:finding|source):[a-f0-9]{64}/g, id => {
    if (!identities.has(id)) identities.set(id, id.split(':')[0] + ':' + identities.size)
    return identities.get(id)!
  }))
}

test('authentic serving-role journey, exact Admin downloads, trace failure and recovery', async ({ page }, testInfo) => {
  test.setTimeout(300000)
  page.setDefaultTimeout(15000)
  expect(base).toBe('http://127.0.0.1:18159')
  expect(evidence).not.toBe('')
  await page.context().grantPermissions(['clipboard-read', 'clipboard-write'], { origin: base })
  await page.addInitScript(() => {
    const write = navigator.clipboard.writeText.bind(navigator.clipboard)
    navigator.clipboard.writeText = async text => {
      ;(window as any).__traceClipboardWritten = text
      return write(text)
    }
  })
  await mkdir(resolve(evidence, 'downloads'), { recursive: true })
  expect(database('SELECT max(version) FROM pii.schema_migrations')).toBe('59')
  expect(database("SELECT has_any_column_privilege('pii_app','pii.knowledge_restore_gate','UPDATE')")).toBe('f')
  expect(database('SELECT current_user', 'pii_app')).toBe('pii_app')
  await expect.poll(async () => {
    try { return (await page.request.get(base + '/healthz')).status() } catch { return 0 }
  }, { timeout: 60000 }).toBe(200)

  async function signIn() {
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('admin@example.test')
    await page.getByRole('button', { name: 'Send code', exact: true }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  }
  await page.goto(base + '/admin/capabilities')
  await signIn()
  const trace = page.getByRole('region', { name: 'LLM Execution Explorer', exact: true })
  const settings = page.getByRole('region', { name: 'Trace settings', exact: true })
  async function navigateAdmin(path: string) {
    await page.evaluate(path => { history.pushState(null, '', path); dispatchEvent(new PopStateEvent('popstate')) }, path)
    await expect(page.getByRole('navigation', { name: 'Administration', exact: true })).toBeVisible()
  }
  for (const name of ['Fetch all public sources', 'Inspect all public sources', 'Store all public sources', 'Enable final brief composition']) {
    await page.getByLabel(new RegExp('^' + name)).check()
  }
  if (await page.getByRole('button', { name: 'Save capabilities', exact: true }).isEnabled()) {
    await page.getByRole('button', { name: 'Save capabilities', exact: true }).click()
    await expect(page.getByText('Capabilities saved.', { exact: true })).toBeVisible()
  }
  await page.getByRole('link', { name: 'LLM Providers', exact: true }).click()
  await page.getByLabel('OpenAI model', { exact: true }).selectOption('gpt-6-sol')
  await page.getByLabel('openai enabled', { exact: true }).check()
  await page.getByLabel('openai budget USD', { exact: true }).fill('1')
  if (await page.getByRole('button', { name: 'Save Changes', exact: true }).isEnabled()) {
    await page.getByRole('button', { name: 'Save Changes', exact: true }).click()
    await expect(page.getByText('All changes saved.', { exact: true })).toBeVisible()
  }
  await page.getByRole('link', { name: 'Trace Settings', exact: true }).click()
  await settings.getByLabel('Capture new LLM requests and responses').uncheck()
  await settings.getByRole('button', { name: 'Save trace setting' }).click()
  await expect(settings.getByText('OFF', { exact: true })).toBeVisible()
  await settings.getByLabel('Capture new LLM requests and responses').check()
  await settings.getByRole('button', { name: 'Save trace setting' }).click()
  await expect(settings.getByText('ON', { exact: true })).toBeVisible()

  async function allEvents(tracking: string) {
    const items: any[] = []
    let after = '', result: any
    do {
      const query = new URLSearchParams({ tracking, after })
      const response = await page.request.get(base + '/api/v1/admin/llm-traces?' + query, { headers: admin })
      expect(response.status()).toBe(200)
      result = await response.json(); items.push(...result.items); after = result.next || ''
    } while (after)
    return { ...result, items }
  }

  const results: any[] = []
  for (const mode of ['normal', 'trace-database-failure', 'recovered']) {
    const before = new Set(await readdir(resolve(evidence, 'http')).catch(() => [] as string[]))
    const fault = mode === 'trace-database-failure'
    if (fault) database('REVOKE EXECUTE ON FUNCTION pii.lock_llm_trace_restore() FROM pii_app')
    try {
      await page.getByRole('link', { name: 'Things I follow', exact: true }).click()
      await page.getByLabel('Tell me what you’re interested in').fill('direct')
      await page.getByRole('button', { name: 'Continue', exact: true }).click()
      await expect(page).toHaveURL(/\/following\/trk_[a-f0-9]{32}$/)
      const tracking = new URL(page.url()).pathname.split('/').at(-1)!
      const path = base + '/api/v1/tracking/' + tracking
      await expect.poll(async () => (await (await page.request.get(path, { headers: admin })).json()).state,
        { timeout: 90000 }).toBe('saved')
      await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible()
      const launchPromise = page.waitForResponse(r => r.url() === path + '/research' && r.request().method() === 'POST')
      await page.getByRole('button', { name: 'Research now', exact: true }).click()
      const launch = await launchPromise; expect(launch.status()).toBe(202)
      const run = (await launch.json()).run_id
      await expect.poll(async () => (await (await page.request.get(path + '/research/' + run, { headers: admin })).json()).status,
        { timeout: 90000 }).toBe('COMPLETED')
      const briefList = await (await page.request.get(path + '/briefs', { headers: admin })).json()
      expect(briefList.briefs).toHaveLength(1)
      const brief = await (await page.request.get(path + '/briefs/' + briefList.briefs[0].brief_id, { headers: admin })).json()
      expect(brief.assessment).toBe('SUFFICIENT')
      await expect(page.getByRole('article', { name: 'Published brief' })).toBeVisible({ timeout: 30000 })
      await page.screenshot({ path: resolve(evidence, mode + '-brief.png'), fullPage: true })

      const metadataFiles = (await readdir(resolve(evidence, 'http'))).filter(name => name.endsWith('.json') && !before.has(name))
      const witnesses = await Promise.all(metadataFiles.map(async name => ({ name, ...JSON.parse(await readFile(resolve(evidence, 'http', name), 'utf8')) })))
      expect(witnesses.length).toBeGreaterThan(6)
      expect(witnesses.every(w => w.external_dispatches === 0)).toBe(true)
      const financial = JSON.parse(database('SELECT row_to_json(q) FROM (SELECT count(*) AS operations,' +
        ' sum(actual_usd) AS settled,count(*) FILTER(WHERE actual_usd IS NULL) AS unsettled FROM pii.research_budget_operations WHERE run_ref=' + literal(run) + ') q'))
      expect(financial.unsettled).toBe(0)
      const attempts = JSON.parse(database("SELECT json_agg(q) FROM (SELECT record->>'kind' AS kind," +
        "record->>'status' AS status,(record->>'attempt_count')::integer AS attempts FROM pii.operations WHERE run_id IN (" +
        literal('run:' + tracking.slice(4)) + ',(SELECT runtime_run_ref FROM pii.research_runs WHERE run_ref=' + literal(run) + '))) q'))
      expect(attempts.every((o: any) => o.status === 'SUCCEEDED' && o.attempts === 1)).toBe(true)

      await page.getByRole('button', { name: 'Administration', exact: true }).click()
      await navigateAdmin('/admin/executions?' + new URLSearchParams({ need: tracking, run: '*' }))
      let listing = await allEvents(tracking)
      if (fault) {
        await expect(trace.getByText(/Index: GAPS_PRESENT/)).toBeVisible()
        expect(listing.gaps.length).toBeGreaterThan(0)
        expect(listing.items.filter((item: any) => item.event.event === 'REQUEST')).toHaveLength(0)
      } else {
        await expect.poll(async () => {
          listing = await allEvents(tracking)
          return listing.items.filter((item: any) => item.event.event === 'RESPONSE' && item.event.capture_status === 'COMPLETE').length
        }, { timeout: 30000 }).toBe(witnesses.length)
        expect(listing.gaps).toHaveLength(0)
        expect(listing.totals.provider_attempts).toBe(witnesses.length)
        expect(listing.totals.known_provider_input_tokens).toBe(10 * witnesses.length)
        expect(listing.totals.known_provider_output_tokens).toBe(10 * witnesses.length)
        while (await trace.getByRole('button', { name: 'Load more execution events' }).count()) {
          await trace.getByRole('button', { name: 'Load more execution events' }).click()
          await expect(trace.getByRole('button', { name: 'Refresh execution records' })).toBeEnabled()
        }
        for (const witness of witnesses) {
          let invocation = ''
          let requestTime = 0
          for (const event of ['REQUEST', 'RESPONSE']) {
            // Presentation has a service operation identity distinct from the
            // adapter's request identity. Match independent transport digests,
            // then prove the original pair shares its persisted invocation.
            const matching = listing.items.filter((item: any) => item.event.sha256 === witness[event.toLowerCase() + '_sha256'] && item.event.event === event)
            expect(matching).toHaveLength(1)
            const item = matching[0]
            if (event === 'REQUEST') { invocation = item.trace_id; requestTime = Date.parse(item.event.at) }
            else expect(Date.parse(item.event.at)).toBeGreaterThanOrEqual(requestTime)
            expect(item.trace_id).toBe(invocation)
            if (item.execution_kind === 'APPLICATION') {
              expect(witness.operation_ref.startsWith('presentation:')).toBe(true)
              expect(item.operation_ref.startsWith('presentation:intent:')).toBe(true)
              expect(item.attempt).toBe(0) // Existing non-durable application convention.
            } else expect(item.operation_ref).toBe(witness.operation_ref)
            if (item.execution_kind === 'RUNTIME') expect(item.attempt).toBe(1)
            expect(item.tracking_ref).toBe(tracking)
            expect(item.event.provider).toBe('openai')
            expect(item.event.model).toBe('gpt-6-sol')
            const artifact = await (await page.request.get(base + '/api/v1/admin/llm-traces/artifacts/' + item.id, { headers: admin })).json()
            const kind = event.toLowerCase()
            const original = await readFile(resolve(evidence, 'http', witness.name.replace('.json', '.' + kind + '.bin')))
            expect(artifact.sha256).toBe(digest(original))
            expect(artifact.byte_length).toBe(original.length)
            expect(Buffer.from(artifact.base64, 'base64').equals(original)).toBe(true)
            const params = new URLSearchParams({ need: tracking, run: '*',
              call: JSON.stringify([item.execution_kind || 'RUNTIME', item.runtime_run_ref, item.operation_ref]),
              attempt: JSON.stringify([item.trace_id, item.attempt]) })
            await navigateAdmin('/admin/executions?' + params)
            while (await trace.getByRole('button', { name: 'Load more execution events' }).count()) {
              await trace.getByRole('button', { name: 'Load more execution events' }).click()
              await expect(trace.getByRole('button', { name: 'Refresh execution records' })).toBeEnabled()
            }
            await trace.getByRole('button', { name: 'Load request and response originals' }).click()
            const panel = trace.getByRole('region', { name: event === 'REQUEST' ? 'Request original' : 'Response original', exact: true })
            const capture = panel.getByLabel(event === 'REQUEST' ? 'Request capture' : 'Response capture', { exact: true })
            if (await capture.count()) await capture.selectOption(String(item.id))
            await expect(panel.getByText('COMPLETE', { exact: true })).toBeVisible()
            const downloadPromise = page.waitForEvent('download')
            await panel.getByRole('button', { name: 'Download ' + kind + ' original', exact: true }).click()
            const download = await downloadPromise
            const target = resolve(evidence, 'downloads', mode + '-' + item.id + '-' + kind + '.bin')
            await download.saveAs(target)
            const bytes = await readFile(target)
            expect(bytes.equals(original)).toBe(true)
            expect(digest(bytes)).toBe(artifact.sha256)
            await panel.getByRole('button', { name: 'Copy ' + kind + ' original', exact: true }).click()
            expect(await page.evaluate(() => (window as any).__traceClipboardWritten)).toBe(original.toString('utf8'))
            // Windows/Chromium clipboard text uses CRLF. App-supplied text and
            // downloaded bytes above remain exact; clipboard is a text export.
            expect((await page.evaluate(() => navigator.clipboard.readText())).replaceAll('\r\n', '\n')).toBe(original.toString('utf8'))
            if (event === 'REQUEST') {
              expect(JSON.parse(bytes.toString())).toHaveProperty('text.format.schema')
              expect(JSON.parse(bytes.toString())).toHaveProperty('instructions')
            }
          }
        }
        const id = listing.items.find((item: any) => item.event.event === 'RESPONSE').id
        for (const token of ['synthetic-user', 'synthetic-foreign']) {
          expect((await page.request.get(base + '/api/v1/admin/llm-traces/artifacts/' + id,
            { headers: { Authorization: 'Bearer ' + token } })).status()).toBe(404)
        }
      }
      expect(listing.financial.summary.known_currently_reserved_usd).toBe(0)
      expect(listing.financial.summary.unknown_reserved_operations).toBe(0)
      expect(listing.financial.summary.known_unresolved_reservation_ceiling_usd).toBe(0)
      expect(listing.financial.summary.unknown_unresolved_ceiling_operations).toBe(0)
      const runtimeAccounting = listing.financial.operations.map((operation: any) => ({
        status: operation.status, attempts: operation.attempts,
        currently_reserved_usd: operation.currently_reserved_usd,
        latest_attempt_settled_accounting_usd: operation.latest_attempt_settled_accounting_usd,
        research_settled_accounting_usd: operation.research_settled_accounting_usd,
        unresolved_reservation_ceiling_usd: operation.unresolved_reservation_ceiling_usd,
      })).sort((left: any, right: any) => JSON.stringify(left).localeCompare(JSON.stringify(right)))
      // Re-reading completed durable results must not dispatch another request.
      await page.request.get(path, { headers: admin }); await page.request.get(path + '/research/' + run, { headers: admin })
      expect((await readdir(resolve(evidence, 'http'))).filter(name => name.endsWith('.json') && !before.has(name))).toHaveLength(witnesses.length)
      results.push({ mode, tracking, run, brief: brief.brief_id, provider_attempts: witnesses.length,
        purposes: witnesses.map(w => w.schema + ':' + w.prompt_version).sort(),
        financial, runtimeAccounting, financial_summary: listing.financial.summary,
        attempts, content: normalizedContent(brief.content),
        trace_totals: listing.totals, gaps: listing.gaps, external_cost_usd: 0 })
      await writeFile(resolve(evidence, 'journeys.json'), JSON.stringify(results, null, 2))
    } finally {
      if (fault) database('GRANT EXECUTE ON FUNCTION pii.lock_llm_trace_restore() TO pii_app')
    }
  }
  for (const result of results.slice(1)) {
    expect(result.provider_attempts).toBe(results[0].provider_attempts)
    expect(result.financial).toEqual(results[0].financial)
    expect(result.runtimeAccounting).toEqual(results[0].runtimeAccounting)
    expect(result.financial_summary).toEqual(results[0].financial_summary)
    expect(result.content).toEqual(results[0].content)
    expect(result.purposes).toEqual(results[0].purposes)
    expect(result.attempts.length).toBe(results[0].attempts.length)
  }
  // Restart only this explicitly named disposable application, then read the
  // persisted setting and an original artifact through the application again.
  execFileSync('docker', ['--context', 'desktop-linux', 'restart', 'pib-issue134-trace-acceptance-app-1'])
  await expect.poll(async () => {
    try { return (await page.request.get(base + '/healthz')).status() } catch { return 0 }
  }, { timeout: 30000 }).toBe(200)
  await page.reload()
  await signIn()
  await page.getByRole('link', { name: 'Trace Settings', exact: true }).click()
  await expect(settings.getByText('ON', { exact: true })).toBeVisible()
  const persisted = await allEvents(results[2].tracking)
  const retained = persisted.items.find((item: any) => item.event.event === 'RESPONSE')
  const original = await (await page.request.get(base + '/api/v1/admin/llm-traces/artifacts/' + retained.id, { headers: admin })).json()
  expect(digest(Buffer.from(original.base64, 'base64'))).toBe(retained.event.sha256)
  await page.screenshot({ path: resolve(evidence, 'recovered-admin-trace.png'), fullPage: true })
  await testInfo.attach('synthetic-acceptance-summary', { path: resolve(evidence, 'journeys.json'), contentType: 'application/json' })
})
