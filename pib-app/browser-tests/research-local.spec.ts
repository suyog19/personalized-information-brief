import { test, expect } from '@playwright/test'

// No route mocks. Real HTTP, database, production Agent/Runtime wiring and Dapr.
// Identity, model and source adapters remain synthetic and cannot prove semantics.
test('unpaid real API research journey retains exact intent and independent publication', async ({ page }, testInfo) => {
  test.setTimeout(180000)
  test.skip(!process.env.PIB_RESEARCH_LOCAL_URL, 'requires isolated unpaid research browser server')
  const mode = process.env.PIB_TEST_RESEARCH_CASE || 'supported'
  const url = process.env.PIB_RESEARCH_LOCAL_URL!
  await page.setViewportSize({ width: 360, height: 900 })
  async function login() {
    await page.getByLabel('Email', { exact: true }).fill('owner@example.invalid')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
  }
  await page.goto(url); await login()
  await page.getByLabel(/Your question or information need/).fill('direct')
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  await expect(page.getByRole('tab', { name: 'Request & settings' })).toBeVisible({ timeout: 60000 })
  await page.getByRole('tab', { name: 'Run analysis' }).click()
  await page.getByText('Retained conversation', { exact: true }).click()
  await expect(page.getByText('direct', { exact: true })).toBeVisible()
  await page.getByText('Finalized intent and provenance', { exact: true }).click()
  await expect(page.getByText('Accepted version', { exact: true })).toBeVisible()
  const started = page.waitForResponse(response => response.url().endsWith('/research') && response.request().method() === 'POST')
  await page.getByRole('button', { name: 'Research now' }).click()
  await page.getByRole('button', { name: 'Yes, start research' }).click()
  await page.getByRole('tab', { name: 'Brief', exact: true }).click()
  await page.getByText('Research result', { exact: true }).click({ timeout: 90000 })
  const startResponse = await started
  expect(startResponse.status()).toBe(202)
  const run = await startResponse.json()
  expect(run.run_id).toMatch(/^res_[a-f0-9]{32}$/)
  await expect(page.getByText(mode === 'partial' ? 'Partial result' : 'Supported result', { exact: true })).toBeVisible({ timeout: 90000 })
  await expect(page.getByRole('heading', { name: 'Synthetic research' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Synthetic original-source fixture' }).first()).toHaveAttribute('href', 'https://source.example/measurement')
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  await page.screenshot({ path: testInfo.outputPath(`offline-real-api-${mode}-result.png`), fullPage: true })
  const diagnostics = page.waitForResponse(response => response.url().endsWith('/workbench') && response.request().method() === 'GET')
  await page.getByRole('tab', { name: 'Run analysis' }).click()
  const actualDiagnostics = await (await diagnostics).json()
  if (mode === 'source-only') {
    expect(actualDiagnostics.research.usage.tool_calls).toBe(1)
    expect(actualDiagnostics.research.observations).toHaveLength(1)
    expect(JSON.stringify(actualDiagnostics.research.events)).not.toContain('research.search')
  }
  expect(actualDiagnostics.research.run_id).toBe(run.run_id)
  await expect(page.getByText('Synthetic independent source audit').first()).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  const exportResponse = page.waitForResponse(response => response.url().endsWith('/workbench') && response.request().method() === 'GET')
  const downloadEvent = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export research record' }).click()
  expect((await exportResponse).status()).toBe(200)
  const download = await downloadEvent
  expect(download.suggestedFilename()).toBe(`research-${run.run_id}.json`)
  const stream = await download.createReadStream()
  let exported = ''
  for await (const chunk of stream!) exported += chunk.toString()
  const record = JSON.parse(exported)
  expect(record.research.run_id).toBe(run.run_id)
  expect(record.research.rerun_of).toBeNull()
  expect(Date.parse(record.research.retention_until)).toBeGreaterThan(Date.now())
  expect(record.research.events.length).toBeGreaterThan(0)
  expect(record.research.observations).toHaveLength(1)
  expect(record.canonical.version).toBe(actualDiagnostics.canonical.version)
  expect(exported).not.toContain('Bearer')
  expect(exported).not.toContain('Authorization')
  await page.screenshot({ path: testInfo.outputPath(`offline-real-api-${mode}-evaluation.png`), fullPage: true })
  await page.reload(); await login()
  await expect(page.getByRole('button', { name: 'Export research record' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Research now' })).toHaveCount(0)
})
