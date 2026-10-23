import { test, expect } from '@playwright/test'

// Explicit opt-in connects to tests.standard_local_server, never a real account
// or provider. Run after building the UI and starting its unpaid boundary fixture.
test('normal local HTTP, PostgreSQL and Dapr consent journey', async ({ page }, testInfo) => {
  test.setTimeout(120000)
  test.skip(!process.env.PIB_CONSENT_LOCAL_URL, 'requires unpaid normal-local boundary server')
  const url = process.env.PIB_CONSENT_LOCAL_URL!
  async function login(email: string) {
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill(email)
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
  }
  await page.goto(url)
  await login('owner@example.invalid')
  await expect(page.getByRole('button', { name: 'Enable personalization' })).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('consent-local-onboarding.png'), fullPage: true })
  await page.getByRole('button', { name: 'Enable personalization' }).click()
  await expect(page.getByRole('button', { name: 'Not now' })).toHaveCount(0)
  await page.getByLabel(/Tell me what/).fill('direct')
  const created = page.waitForResponse(r => r.url().endsWith('/api/v1/tracking') && r.request().method() === 'POST')
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  expect((await created).request().postDataJSON()).toEqual({ message: 'direct' })
  await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible({ timeout: 60000 })
  const knowledgeRead = page.waitForResponse(r => r.url().endsWith('/api/v1/knowledge') && r.request().method() === 'GET')
  await page.getByRole('button', { name: 'What I know about you' }).click()
  const knowledgeResponse = await knowledgeRead
  // Background learning may change the generation during this guarded read.
  // Verify the product's explicit conflict recovery once; never retry 503/errors.
  if (knowledgeResponse.status() === 409) {
    await expect(page.getByRole('alert')).toHaveText('Your knowledge has changed. Refresh before trying again.')
    const refreshed = page.waitForResponse(r => r.url().endsWith('/api/v1/knowledge') && r.request().method() === 'GET')
    await page.getByRole('button', { name: 'Refresh knowledge' }).click()
    expect((await refreshed).status()).toBe(200)
  } else {
    expect(knowledgeResponse.status()).toBe(200)
  }
  await expect(page.getByRole('checkbox', { name: 'Learn from eligible conversations' })).toBeChecked()
  await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).toBeChecked()
  await expect(async () => {
    await page.getByRole('button', { name: 'Refresh knowledge' }).click()
    await expect(page.getByText('Prefers concise explanations.', { exact: true })).toBeVisible()
  }).toPass({ timeout: 60000 })
  await page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' }).click()
  await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).not.toBeChecked()
  await page.reload()
  await login('owner@example.invalid')
  await expect(page.getByRole('button', { name: 'Enable personalization' })).toHaveCount(0)
  await expect(page.getByRole('checkbox', { name: 'Learn from eligible conversations' })).toBeChecked()
  await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).not.toBeChecked()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await login('decline@example.invalid')
  await page.getByRole('button', { name: 'Not now' }).click()
  await page.getByRole('button', { name: 'What I know about you' }).click()
  await expect(page.getByText('Prefers concise explanations.', { exact: true })).toHaveCount(0)
  await page.reload()
  await login('decline@example.invalid')
  await expect(page.getByRole('button', { name: 'Enable personalization' })).toHaveCount(0)
  await expect(page.getByRole('checkbox', { name: 'Learn from eligible conversations' })).not.toBeChecked()
  await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).not.toBeChecked()
})
