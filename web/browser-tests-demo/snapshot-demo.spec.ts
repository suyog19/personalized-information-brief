import { test, expect } from '@playwright/test'

test('snapshot research publishes a replay-attributed brief and switches modes in the ordinary UI', async ({ page, request }, testInfo) => {
  test.setTimeout(240000)
  const api = process.env.PIB_TEST_ACADEMIC_DEMO_URL
  const t0 = process.env.PIB_TEST_SNAPSHOT_T0 === '1'
  const complete = process.env.PIB_TEST_SNAPSHOT_LIBRARY === 't0-v2'
  test.skip(!api, 'Explicit isolated academic TEST fixture required')
  expect((await (await request.get(`${api}/__academic_demo_fixture`)).json()).fixture).toBe(true)
  // The fresh API witness configured a fictitious provider key, never source policy.
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill(`snapshot-browser-${Date.now()}@example.test`)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel(/Tell me what/).fill(complete ? 'Who won the India South Africa cricket final in 2024?' : t0 ? 'Explain Python free threading and extension compatibility.' : 'Explain Cedar runtime concurrency and extension compatibility.')
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible({ timeout: 90000 })
  const selector = page.getByRole('combobox', { name: 'Research source' })
  await expect(selector).toHaveValue('LIVE')
  await expect(selector.getByRole('option')).toHaveText(['Live Internet', 'Snapshot Library'])
  await selector.selectOption('SNAPSHOT')
  const sourceRequestsBefore = (await (await request.get(`${api}/__academic_demo_fixture`)).json()).live_source_requests || 0
  const launched = page.waitForResponse(r => r.request().method() === 'POST' && /\/research$/.test(r.url()))
  await page.getByRole('button', { name: 'Research now', exact: true }).click()
  const run = await (await launched).json()
  expect(run.source_binding.mode).toBe('SNAPSHOT')
  await expect(page.getByRole('article', { name: 'Published brief' })).toBeVisible({ timeout: 90000 })
  await expect(page.getByRole('article', { name: 'Published brief' }).getByText(t0 ? /local authorized_excerpt replay/ : /local synthetic_fixture replay/).first()).toBeVisible()
  expect((await (await request.get(`${api}/__academic_demo_fixture`)).json()).live_source_requests || 0).toBe(sourceRequestsBefore)
  await expect(page.locator('a[href*="pib-snapshot.invalid"]')).toHaveCount(0)
  await expect(page.getByRole('article', { name: 'Published brief' }).getByRole('link', { name: 'Original source', exact: true })).toHaveCount(0)
  if (t0) await expect(page.getByRole('article', { name: 'Published brief' }).getByText(/Original source \(attribution only\)/)).toBeVisible()
  if (complete) await expect(page.getByRole('article', { name: 'Published brief' }).getByText(/historical match|Historical match/)).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('snapshot-published.png'), fullPage: true })
  await selector.selectOption('LIVE')
  const again = page.waitForResponse(r => r.request().method() === 'POST' && /\/research$/.test(r.url()))
  await page.getByRole('button', { name: 'Research again', exact: true }).click()
  const next = await (await again).json()
  expect(next.source_binding.mode).toBe('LIVE')
  expect(next.run_id).not.toBe(run.run_id)
  await expect(page.getByText('Research source: Live Internet. This attribution belongs to the retained run.')).toBeVisible({ timeout: 90000 })
  await expect(page.getByRole('button', { name: 'Research again', exact: true })).toBeVisible({ timeout: 90000 })
  await page.screenshot({ path: testInfo.outputPath('live-after-switch.png'), fullPage: true })
})
