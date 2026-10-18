import { test, expect } from '@playwright/test'

// Keep FAIL/TIMEOUT intact while suppressing payload-bearing error artifacts.
// PLAYWRIGHT_NO_COPY_PROMPT also suppresses automatic page snapshots in this
// locked Playwright version. The launcher retains only the safe reporter counts.
test.afterEach(async ({}, info) => {
  for (const error of info.errors) {
    error.message = 'TEST failure; diagnostic payload deliberately omitted'
    error.stack = undefined
    error.snippet = undefined
    delete (error as { errorContext?: string }).errorContext
  }
})

test('owned TEST browser reaches a durable saved intent', async ({ page, request }) => {
  const identity = await request.get('/__test/identity')
  expect(identity.ok()).toBeTruthy()
  expect((await identity.json()).project).toBe(process.env.PII_TEST_PROJECT)
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('owner@example.invalid')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  await page.getByLabel(/Tell me what/).fill('direct')
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible({ timeout: 60000 })
})
