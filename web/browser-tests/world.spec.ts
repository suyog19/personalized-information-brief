import { test, expect } from '@playwright/test'
import { researchFixture } from '../src/research-fixtures'

for (const width of [360, 1440]) {
  test(`qualified change intelligence survives refresh at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    let revoked = false
    let conflicted = false
    const run = { ...researchFixture, knowledge_commit: 'COMMITTED', developments: [{
      title: 'Publisher corrected the pilot estimate', explanation: 'A transcription error was corrected.',
      previous: 'The original estimate was higher.', current: 'The pilot result remains uncertain.',
      uncertainty: 'No causal conclusion.', applicability: 'Adults in this pilot only.',
      changes: ['KNOWLEDGE_CHANGE', 'SOURCE_CORRECTION'], observed_at: '2026-10-15T06:00:00Z',
      time: { state: 'UNKNOWN', qualification: 'A source correction, not a new experiment.' },
      evidence_refs: [researchFixture.observations[0].observation_ref],
    }] }
    await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'test-only' } }))
    await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
    await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
    await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { research_workbench: false } }))
    await page.route('**/api/v1/tracking/**', route => {
      const path = new URL(route.request().url()).pathname
      if (path.endsWith('/research')) return route.fulfill({ json: { available: true, run: revoked ? { ...run, status: 'REVOKED', developments: [], briefing: null, outcome: null, observations: [], publication: { eligible: false, disposition: 'WITHHELD', reason: 'Source withdrawn' } } : conflicted ? { ...run, knowledge_commit: 'CONFLICT' } : run } })
      return route.fulfill({ headers: { ETag: '"' + 'a'.repeat(32) + '"' }, json: { id, state: 'saved', title: 'Follow the pilot study', description: 'Preserve study scope and corrections.' } })
    })
    await page.goto(`/following/${id}`)
    async function signIn() {
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('fixture@example.com')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
    }
    await signIn()
    const changes = page.getByRole('region', { name: 'What changed' })
    await expect(changes.getByText(/Our understanding changed/)).toBeVisible()
    await expect(changes.getByText('The original estimate was higher.')).toBeVisible()
    await expect(changes.getByText('No causal conclusion.')).toBeVisible()
    await expect(changes.getByRole('link', { name: 'Inspected source' })).toHaveAttribute('href', 'https://example.org/source')
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('qualified-correction.png'), fullPage: true })
    await page.reload()
    await signIn()
    await expect(page.getByText('The pilot result remains uncertain.')).toBeVisible()
    conflicted = true
    await page.reload()
    await signIn()
    await expect(page.getByText(/needs reconciliation/)).toBeVisible()
    await expect(page.getByText('The pilot result remains uncertain.')).toHaveCount(0)
    await expect(page.getByText('Current understanding', { exact: true })).toHaveCount(0)
    revoked = true
    await page.reload()
    await signIn()
    await expect(page.getByText('Access to this research has been revoked.')).toBeVisible()
    await expect(page.getByText('The pilot result remains uncertain.')).toHaveCount(0)
  })
}
