import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { TRK, brief, mockApi, runView } from './mock-api'

const SHOTS = process.env.DEMO_UI_SHOTS === '1'
// Let the 200ms tab fade finish so captures show settled colours.
const shot = async (page: Page, name: string, fullPage = false) => { if (SHOTS) { await page.waitForTimeout(450); await page.screenshot({ path: `docs/screenshots/${name}.png`, fullPage }) } }

async function signIn(page: Page, path: string) {
  await page.goto(path)
  await page.getByLabel('Email').fill('tester@example.test')
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
}
const overflow = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
const tab = (name: string) => `/r/${TRK}?tab=${name}`
// The timeline defaults to key steps; tests that count raw events switch to the full record first.
const allEvents = (page: Page) => page.getByRole('button', { name: 'All recorded events' }).click()

test.describe('layout and responsiveness', () => {
  for (const width of [360, 390, 768, 1024, 1440]) {
    test(`no horizontal page overflow at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 })
      await mockApi(page, { admin: true })
      await signIn(page, '/')
      for (const path of ['/', tab('brief'), tab('analysis'), tab('sources'), tab('settings'), '/admin']) {
        await page.evaluate(p => { history.pushState(null, '', p); dispatchEvent(new PopStateEvent('popstate')) }, path)
        await expect(page.locator('main h1, main h2').first()).toBeVisible()
        await page.waitForTimeout(150)
        expect(await overflow(page), `overflow on ${path}`).toBeLessThanOrEqual(1)
      }
    })
  }

  test('touch targets are at least 44px on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 })
    await mockApi(page)
    await signIn(page, tab('brief'))
    for (const b of await page.getByRole('tab').all()) expect((await b.boundingBox())!.height).toBeGreaterThanOrEqual(44)
  })

  test('sources default to the list on small screens', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 800 })
    await mockApi(page)
    await signIn(page, tab('sources'))
    await expect(page.getByRole('table', { name: /Claims and the sources they cite/ })).toBeVisible()
  })
})

test.describe('truthful states and interaction', () => {
  test('brief shows partial qualification, unanswered requirement and an unavailable stub', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await mockApi(page)
    await signIn(page, tab('brief'))
    await expect(page.getByText('Partial — some questions remain unanswered')).toBeVisible()
    await expect(page.getByText('Synthetic unanswered requirement')).toBeVisible()
    await expect(page.getByText('Source unavailable').first()).toBeVisible()
    // The synthetic snapshot host must never become a link.
    expect(await page.locator('a[href*="pib-snapshot.invalid"]').count()).toBe(0)
    await shot(page, '01-brief-desktop')
  })

  test('withheld run: no published answer and no all-green pipeline', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await mockApi(page, { briefs: false, run: runView({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Synthetic material veto' }, final_brief_status: undefined, composition: null }) })
    await signIn(page, tab('brief'))
    await expect(page.getByRole('heading', { name: /Publication withheld/ })).toBeVisible()
    await expect(page.getByLabel('Published brief')).toHaveCount(0)
    await shot(page, '02-withheld-desktop')
    await page.getByRole('tab', { name: 'Run analysis' }).click()
    await expect(page.locator('button.stage', { hasText: 'Publication' })).toContainText('Withheld')
    await expect(page.locator('button.stage', { hasText: 'Attention' })).toContainText('Not reached')
  })

  test('the latest acknowledgment and earlier findings are distinct published briefs', async ({ page }) => {
    await mockApi(page)
    const briefsPath = `/api/v1/tracking/${TRK}/briefs`
    const acknowledgment = {
      ...brief,
      brief_id: 'brf_' + '3'.repeat(32),
      title: 'No significant change',
      published_at: '2026-01-03T00:00:00Z',
      assessment: 'SUFFICIENT',
      content: {
        title: 'No significant change',
        summary: { text: 'The evidence reviewed showed no significant change.', finding_refs: [] },
        explanation: [], findings: [], uncertainties: [], limitations: [], unresolved_requirements: [],
      },
      sources: [],
    }
    await page.route(url => url.pathname === briefsPath, route => route.fulfill({
      json: { briefs: [acknowledgment, brief], next_cursor: null },
    }))
    await page.route(url => url.pathname === `${briefsPath}/${acknowledgment.brief_id}`,
      route => route.fulfill({ json: acknowledgment }))
    await signIn(page, tab('brief'))
    const published = page.getByLabel('Published brief')
    await expect(published).toContainText(acknowledgment.content.summary.text)
    await expect(published.getByRole('region', { name: 'What we found' })).toHaveCount(0)
    await page.getByText('Published briefs (2)').click()
    await page.getByRole('button', { name: 'Synthetic brief' }).click()
    await expect(published).toContainText('Synthetic finding one')
    await page.getByRole('button', { name: 'No significant change' }).click()
    await expect(published).toContainText(acknowledgment.content.summary.text)
  })

  test('withheld demo run shows the review report without publishing a brief', async ({ page }) => {
    await mockApi(page, { briefs: false, workbench: false, run: runView({
      publication: { eligible: false, disposition: 'WITHHELD', reason: 'Synthetic material veto' },
      final_brief_status: 'NOT_COMPOSED',
      review_report: [
        { checkpoint: 'Research Review', verdict: 'REJECT', findings: ['MATERIAL'], correction: 'UNAVAILABLE' },
        { checkpoint: 'Final Brief Fidelity', verdict: 'NOT_REACHED' },
        { checkpoint: 'Final publication', verdict: 'WITHHELD' },
      ],
    }) })
    await signIn(page, tab('brief'))
    await expect(page.getByText('Correction unavailable')).toBeVisible()
    await expect(page.getByText('Final Brief Fidelity')).toBeVisible()
    await expect(page.getByLabel('Published brief')).toHaveCount(0)
  })

  test('run analysis: stage filter, event selection, replay is labelled as saved history', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 1000 })
    await mockApi(page)
    await signIn(page, tab('analysis'))
    await expect(page.getByText('Observed journey')).toBeVisible()
    await page.getByRole('button', { name: /Research/ }).first().click()
    await expect(page.getByRole('status').filter({ hasText: 'Showing recorded events for Research only' })).toBeVisible()
    await page.getByRole('button', { name: 'Clear' }).click()
    await allEvents(page)
    await page.getByRole('list', { name: 'Recorded research events' }).getByRole('button').nth(2).click()
    await expect(page.getByLabel('Selected event')).toContainText('Referenced evidence')
    await page.getByRole('button', { name: /Replay saved history/ }).click()
    await expect(page.getByText(/Replaying saved history/)).toContainText('Not live')
    await page.getByRole('button', { name: 'Show all' }).click()
    await shot(page, '03-run-analysis-desktop')
  })

  test('without Workbench access the detail is explained, not reported as absent', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 })
    const calls = await mockApi(page, { workbench: false })
    await signIn(page, tab('analysis'))
    await expect(page.getByText('Detailed run records are not available to this account.')).toBeVisible()
    await expect(page.locator('button.stage', { hasText: /^\s*3\s*Independent review/ })).toContainText('Detail not available to this account')
    await expect(page.getByText(/No research actions have been recorded/)).toHaveCount(0)
    await expect(page.getByRole('button', { name: /Replay saved history/ })).toHaveCount(0)
    expect(calls.some(c => c.includes('/workbench'))).toBe(false)
  })

  test('timeline opens on key steps, says what is hidden, and the full record is one click away', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 1000 })
    await mockApi(page, { events: 18 })     // synthetic: every 9th event is a runtime event (2 of 18)
    await signIn(page, tab('analysis'))
    const list = page.getByRole('list', { name: 'Recorded research events' })
    await expect(page.getByText(/Showing 16 key steps of 18 recorded events; 2 routine runtime and model-call receipts are hidden/)).toBeVisible()
    await expect(list.getByRole('listitem')).toHaveCount(16)
    await expect(page.getByLabel('Selected event')).toContainText('Stage')          // detail pane is never empty
    await allEvents(page)
    await expect(list.getByRole('listitem')).toHaveCount(18)
  })

  test('reduced motion: no autoplay; user steps through events manually', async ({ page }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' })
    await mockApi(page)
    await signIn(page, tab('analysis'))
    await allEvents(page)
    await page.getByRole('button', { name: 'Step through saved history' }).click()
    await expect(page.getByText(/Replaying saved history — 1 of 12/)).toBeVisible()
    await page.waitForTimeout(1600)
    await expect(page.getByText(/Replaying saved history — 1 of 12/)).toBeVisible()
    await page.getByRole('button', { name: 'Next event' }).click()
    await expect(page.getByText(/Replaying saved history — 2 of 12/)).toBeVisible()
  })

  test('large timeline (250 events) stays responsive and collapses', async ({ page }) => {
    await mockApi(page, { events: 250 })
    await signIn(page, tab('analysis'))
    await allEvents(page)
    const list = page.getByRole('list', { name: 'Recorded research events' })
    await expect(list.getByRole('button', { name: 'Show all 250 events' })).toBeVisible()
    expect(await list.getByRole('listitem').count()).toBeLessThanOrEqual(101)
    const started = Date.now()
    await list.getByRole('button', { name: 'Show all 250 events' }).click()
    await expect(list.getByRole('listitem')).toHaveCount(250)
    expect(Date.now() - started).toBeLessThan(3000)
  })

  test('evidence graph is keyboard operable and links only exact citations', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 1000 })
    await mockApi(page)
    await signIn(page, tab('sources'))
    const first = page.getByRole('button', { name: /^Claim 1:/ })
    await first.focus(); await page.keyboard.press('Enter')
    await expect(first).toHaveAttribute('aria-pressed', 'true')
    await expect(page.getByText('Synthetic source one').first()).toBeVisible()
    await page.getByRole('button', { name: 'Unavailable source' }).focus(); await page.keyboard.press('Space')
    await expect(page.getByText(/no longer available to you/)).toBeVisible()
    await shot(page, '04-sources-desktop')
    await page.getByRole('button', { name: 'List' }).click()
    await expect(page.getByRole('table', { name: /Claims and the sources they cite/ })).toBeVisible()
  })

  test('tabs are URL aware and keyboard reachable', async ({ page }) => {
    await mockApi(page)
    await signIn(page, tab('brief'))
    await page.getByRole('tab', { name: 'Sources' }).focus(); await page.keyboard.press('Enter')
    await expect(page).toHaveURL(/tab=sources/)
    await page.goBack()
    await expect(page).toHaveURL(/tab=brief/)
  })

  test('mobile brief and timeline', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 })
    await mockApi(page)
    await signIn(page, tab('brief'))
    await shot(page, '05-brief-mobile')
    await page.getByRole('tab', { name: 'Run analysis' }).click()
    await expect(page.getByRole('heading', { name: 'Recorded events' })).toBeVisible()
    await shot(page, '06-timeline-mobile')
  })
})

test.describe('privacy and permissions', () => {
  test('uses no browser storage, no query-string content and logs nothing', async ({ page }) => {
    const logs: string[] = []
    page.on('console', m => logs.push(`${m.type()}: ${m.text()}`))
    await mockApi(page)
    await signIn(page, tab('analysis'))
    await page.getByRole('tab', { name: 'Brief' }).click()
    expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0)
    expect(new URL(page.url()).search).toBe('?tab=brief')
    // Only tooling banners (React dev build, Vite HMR) are allowed; any app log, warning or error fails the test.
    expect(logs.filter(l => !l.includes('Download the React DevTools') && !l.startsWith('debug: [vite]'))).toEqual([])
    expect(await page.evaluate(async () => (await navigator.serviceWorker?.getRegistrations?.())?.length ?? 0)).toBe(0)
  })

  test('ordinary user never requests admin data', async ({ page }) => {
    const calls = await mockApi(page, { admin: false })
    await signIn(page, '/admin')
    await expect(page.getByText(/available only to administrators/)).toBeVisible()
    expect(calls.some(c => c.includes('/admin/'))).toBe(false)
  })

  test('admin sees scoped overall analysis with partial-page and non-additive accounting labels', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 1000 })
    await mockApi(page, { admin: true })
    await signIn(page, '/admin')
    await expect(page.getByText('Data scope.')).toBeVisible()
    await expect(page.getByText(/more pages are available, so it is partial/)).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Cost and accounting' })).toBeVisible()
    await expect(page.getByText(/they are never added together/)).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Runs', exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Outcomes, quality and failures' })).toBeVisible()
    await expect(page.getByRole('img', { name: /Independent review verdict/ })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Where tokens, time and cost go' })).toBeVisible()
    await expect(page.getByLabel('Topic', { exact: true })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Failures by error type' })).toBeVisible()
    await expect(page.getByRole('table', { name: /grouped by error code/ }).getByRole('cell', { name: 'RESEARCH_OUTPUT_INVALID' })).toBeVisible()
    await expect(page.getByText('4 of 7 attempts · missing: independent review, brief composition, brief fidelity')).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Context growth per research step' })).toBeVisible()
    await expect(page.getByText('Historical evaluation — not current system accuracy')).toHaveCount(0)
    await expect(page.getByRole('heading', { name: 'Capture health' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Provider call latency' })).toBeVisible()
    await expect(page.getByText('Calls by duration').first()).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Cost per published brief' })).toBeVisible()
    await expect(page.getByRole('heading', { name: 'Token workload' })).toHaveCount(0)
    await expect(page.getByRole('heading', { name: 'Personalization evidence' })).toHaveCount(0)
    await shot(page, '07-admin-overall-analysis')
    await shot(page, '08-admin-latency-tokens', true)
  })

  test('sign out clears protected content', async ({ page }) => {
    await mockApi(page)
    await signIn(page, tab('brief'))
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByRole('heading', { name: 'Sign in', exact: true })).toBeVisible()
    await expect(page).toHaveTitle('PIB')
    await expect(page.getByRole('link', { name: 'Personalized Information Brief', exact: true })).toBeVisible()
    await expect(page.getByRole('note')).toContainText('This sign-in grants administrator access.')
    await expect(page.getByText(/\bdemo\b/i)).toHaveCount(0)
    await expect(page.getByText('Synthetic summary')).toHaveCount(0)
  })
})
