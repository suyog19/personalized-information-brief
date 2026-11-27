import { test, expect } from '@playwright/test'

// Keep FAIL/TIMEOUT intact while suppressing payload-bearing error artifacts.
// PLAYWRIGHT_NO_COPY_PROMPT also suppresses automatic page snapshots in this
// locked Playwright version. The launcher retains only the safe reporter counts.
test.afterEach(async ({}, info) => {
  for (const error of info.errors) {
    for (const key of Reflect.ownKeys(error)) Reflect.deleteProperty(error, key)
    error.message = 'TEST failure; diagnostic payload deliberately omitted'
  }
})

test('owned TEST browser reaches a durable saved intent', async ({ page, request }) => {
  const identity = await request.get('/__test/identity')
  expect(identity.ok()).toBeTruthy()
  expect((await identity.json()).project).toBe(process.env.PII_TEST_PROJECT)
  await page.goto('/')
  await page.getByLabel('Email', { exact: true }).fill('owner@example.invalid')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  await page.getByLabel(/Your question or information need/).fill('direct')
  await page.getByRole('button', { name: 'Continue', exact: true }).click()
  await expect(page.getByRole('tab', { name: 'Request & settings' })).toBeVisible({ timeout: 60000 })
})
