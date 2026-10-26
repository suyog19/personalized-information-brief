import { test, expect } from '@playwright/test'
import { researchFixture } from '../src/research-fixtures'

// Browser/API plumbing fixtures only. Live source/model acceptance is separate.
for (const width of [360, 1440]) {
  test(`research command, five views and retained result after relogin at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    const etag = '"' + 'a'.repeat(32) + '"'
    const notice = 'Original author; required attribution and source permissions remain unchanged. '.repeat(22)
    const browserFixture = { ...researchFixture,
      briefing: { ...researchFixture.briefing!, summary: 'Evidence supports a bounded finding. Read [original source](https://example.org/source).', findings: [researchFixture.briefing!.findings[0], { finding_ref: 'finding:second', text: 'Another bounded finding', citation_observation_refs: ['observation:second-window'] }] },
      observations: [{ ...researchFixture.observations[0], attribution_notice: notice }, { ...researchFixture.observations[0], attribution_notice: notice, observation_ref: 'observation:second-window', retrieved_at: '2026-10-13T02:00:00Z' }],
    }
    let started = false
    let commands = 0
    let readUnavailable = false
    let retainedRun = browserFixture
    await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'test-only' } }))
    await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
    await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
    await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { research_workbench: true } }))
    await page.route('**/api/v1/tracking/**', route => {
      const path = new URL(route.request().url()).pathname
      if (path.endsWith('/research')) {
        if (route.request().method() === 'POST') {
          commands++; started = true
          expect(route.request().headers()['if-match']).toBe(etag)
          if (route.request().postDataJSON().rerun_of) {
            expect(route.request().postDataJSON().rerun_of).toBe(researchFixture.run_id)
            retainedRun = { ...browserFixture, run_id: 'res_' + '3'.repeat(32) }
          }
          return route.fulfill({ status: 202, json: retainedRun })
        }
        return route.fulfill({ json: { available: true, run: started ? retainedRun : null } })
      }
      if (path.endsWith('/workbench') && readUnavailable) return route.fulfill({ status: 503, json: { error: { code: 'UNAVAILABLE' } } })
      if (path.endsWith('/workbench')) return route.fulfill({ json: {
        tracking_id: id, research_status: 'COMPLETED', research: browserFixture,
        canonical: { canonical_ref: 'intent:accepted', version: 7, provenance_refs: ['expression:original'], semantic_payload: {
          goal: { text: 'Compare energy storage options' }, subjects: [], requirements: [], source_requirements: [], lifecycle: 'ONE_SHOT', unresolved_items: [],
        } }, conversation: { status: 'PARTIAL', limitations: ['Some historical controls were not recorded.'], turns: [{ role: 'user', text: 'Original information need', evidence_ref: 'expression:original' }] },
      } })
      return route.fulfill({ headers: { ETag: etag }, json: { id, state: 'saved', title: 'Fixture intent', description: 'Compare storage options.' } })
    })
    async function signIn() {
      await page.getByRole('button', { name: 'Sign in', exact: true }).click()
      await page.getByLabel('Email', { exact: true }).fill('test@example.com')
      await page.getByRole('button', { name: 'Send code' }).click()
      await page.getByLabel('Email code').fill('123456')
      await page.getByRole('button', { name: 'Verify code' }).click()
    }
    async function layout() { expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true) }
    await page.goto(`/following/${id}`); await signIn()
    await page.getByRole('button', { name: 'Research now' }).dblclick()
    await expect(page.getByText('Partial result')).toBeVisible()
    expect(commands).toBe(1)
    await expect(page.getByRole('link', { name: 'Inspected source' }).first()).toHaveAttribute('href', 'https://example.org/source')
    await expect(page.getByRole('link', { name: 'original source', exact: true })).toHaveAttribute('href', 'https://example.org/source')
    await expect(page.getByText(notice.trim(), { exact: true })).toHaveCount(1)
    await expect(page.locator('.research-findings').getByRole('link', { name: 'Inspected source' })).toHaveCount(2)
    await page.getByText('Inspected windows and retrieval times (2)').click()
    await expect(page.getByRole('region', { name: 'Briefing sources' }).getByText('observation:second-window', { exact: true })).toBeVisible()
    await layout()
    await page.screenshot({ path: testInfo.outputPath('synthetic-published-partial.png'), fullPage: true })
    await page.getByRole('button', { name: 'View research details' }).click()
    await expect(page.getByText('Original information need')).toBeVisible()
    await page.getByLabel('Saved research run ID').fill(researchFixture.run_id)
    await page.getByRole('button', { name: 'Open saved run', exact: true }).click()
    await expect(page).toHaveURL(new RegExp(`run_id=${researchFixture.run_id}$`))
    await expect(page.getByText('Viewing a selected saved run. The latest attempt and its status are unchanged.')).toBeVisible()
    readUnavailable = true
    await page.getByRole('button', { name: 'Open saved run', exact: true }).click()
    await expect(page.getByRole('alert').filter({ hasText: 'Research details could not be loaded.' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Sign in', exact: true })).toHaveCount(0)
    readUnavailable = false
    await page.getByRole('button', { name: 'Refresh research details' }).click()
    await expect(page.getByText('Original information need')).toBeVisible()
    expect(commands).toBe(1)
    for (const name of ['Finalized intent', 'Research activity', 'Final result', 'Evaluation']) {
      await page.getByRole('button', { name, exact: true }).focus(); await page.keyboard.press('Enter')
      await expect(page.getByRole('heading', { name, exact: true })).toBeFocused()
      await layout()
    }
    await expect(page.getByText('Coverage incomplete')).toBeVisible()
    await expect(page.getByText('published · Eligible')).toBeVisible()
    const downloadEvent = page.waitForEvent('download')
    await page.getByRole('button', { name: 'Export research record' }).click()
    const download = await downloadEvent
    expect(download.suggestedFilename()).toBe(`research-${researchFixture.run_id}.json`)
    const stream = await download.createReadStream()
    let exported = ''
    for await (const chunk of stream!) exported += chunk.toString()
    expect(JSON.parse(exported).research.run_id).toBe(researchFixture.run_id)
    expect(exported).not.toContain('test-only')
    expect(exported).not.toContain('Bearer')
    await page.screenshot({ path: testInfo.outputPath('synthetic-evaluation.png'), fullPage: true })
    await page.reload(); await signIn()
    await page.getByRole('button', { name: 'Back to saved item' }).click()
    await expect(page.getByText('Fixture briefing')).toBeVisible()
    await expect(page.getByRole('button', { name: 'Research now' })).toHaveCount(0)
    expect(commands).toBe(1)
    await expect(page.getByText('This starts a new research run within your approved budget.')).toBeVisible()
    await page.getByRole('button', { name: 'Research again' }).dblclick()
    await expect.poll(() => commands).toBe(2)
    await page.reload(); await signIn()
    await expect(page.getByText('Fixture briefing')).toBeVisible()
    expect(commands).toBe(2)
  })
}


test('Attention rejection shows reviewed research without suggesting no news or a delivered brief', async ({ page }) => {
  const id = 'trk_' + '1'.repeat(32)
  await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'test-only' } }))
  await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
  await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
  await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { research_workbench: true } }))
  await page.route('**/api/v1/tracking/**', route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/research')) return route.fulfill({ json: { available: true, run: {
      ...researchFixture, status: 'FAILED', publication_stopped_at: 'ATTENTION', rerun_eligible: false,
      error: 'Independent Attention review rejected the communication proposal. The reviewed research is retained; no final brief was published.',
    } } })
    return route.fulfill({ headers: { ETag: '"version"' }, json: { id, state: 'saved', title: 'Fixture intent', description: 'Compare storage options.' } })
  })
  await page.goto(`/following/${id}`)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('test@example.com')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  await expect(page.getByText('Reviewed research · final brief not published')).toBeVisible()
  await expect(page.getByText('Technical failure', { exact: true })).toHaveCount(0)
  await expect(page.getByText('Fixture briefing', { exact: true })).toHaveCount(0)
  await expect(page.getByText(/no news/i)).toHaveCount(0)
})
