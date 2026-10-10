import { test, expect } from '@playwright/test'

for (const width of [360, 1440]) test(`research progress and persisted citations at ${width}px`, async ({ page }, testInfo) => {
  await page.setViewportSize({ width, height: 900 })
  const id = 'trk_' + 'a'.repeat(32)
  let started = false
  let complete = false
  let launches = 0
  const result = () => ({ id: 'research:' + 'b'.repeat(64), tracking_id: id,
    state: complete ? 'partial' : 'researching', sources: complete ? [{ id: 'observation:1', url: 'https://example.com/study', title: 'Original study' }] : [],
    briefing: complete ? { title: 'Limited evidence', summary: 'A qualified report, with incomplete coverage.',
      observed_through: '2026-10-09T00:00:00Z', limitations: ['Abstract only; conflicting evidence unresolved.'],
      findings: [{ finding_ref: 'finding:1', text: 'A bounded claim.\nUncertainty: unknown scope', citation_observation_refs: ['observation:1'] }] } : null })
  await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'fixture', user: { emailId: 'test@example.invalid' } } }))
  await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
  await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'EMPTY', generation: 1,
    controls: { learning_enabled: false, personalization_enabled: false, revision: 1 }, narratives: [] } }))
  await page.route('**/api/v1/tracking**', route => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/research')) {
      if (route.request().method() === 'POST') {
        expect(route.request().postDataJSON()).toEqual({ idempotency_key: 'research-v1:' + 'a'.repeat(32), expected_edit_token: 'a'.repeat(32) })
        launches++; started = true
        return route.fulfill({ status: 202, json: result() })
      }
      return route.fulfill({ json: { available: true, research: started ? result() : null } })
    }
    return route.fulfill({ headers: { ETag: '"' + 'a'.repeat(32) + '"' }, json: path === '/api/v1/tracking' ? {
      items: [{ id, state: 'saved', title: 'Accepted research question', summary: 'Public evidence only', frequency_label: 'One task' }],
    } : { id, state: 'saved', title: 'Accepted research question', description: 'Public evidence only', frequency_label: 'One task', details: [], unresolved_information: [] } })
  })
  async function login() {
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('test@example.invalid')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
  }
  await page.goto(`/following/${id}`)
  await login()
  await page.getByRole('button', { name: 'Research now' }).click()
  await expect(page.getByRole('button', { name: 'Cancel research' })).toBeVisible()
  complete = true
  await expect(page.getByText('Limited evidence', { exact: true })).toBeVisible()
  await expect(page.getByText('Abstract only; conflicting evidence unresolved.')).toBeVisible()
  await expect(page.getByRole('link', { name: 'Original study' })).toHaveAttribute('href', 'https://example.com/study')
  await page.screenshot({ path: testInfo.outputPath('research-partial.png'), fullPage: true })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  await page.reload()
  await login()
  await expect(page.getByText('Limited evidence', { exact: true })).toBeVisible()
  expect(launches).toBe(1)
})
