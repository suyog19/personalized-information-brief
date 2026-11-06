import { test, expect } from '@playwright/test'
const current = { user: { emailId: 'fixture@example.test', status: 'ACTIVE', roles: ['USER'] }, session: { expiresAt: '2099-01-01T00:00:00Z' } }
// UI control-flow fixtures only: real cookie/TLS/IAM acceptance is a separate suite.
test('shared-profile tabs restore and logout invalidates previously opened content', async ({ context, page }) => {
  let authenticated = true
  const authorization: string[] = []
  await context.route('**/browser/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    if (route.request().headers().authorization) authorization.push('unexpected credential')
    if (path.endsWith('/auth/logout')) authenticated = false
    await route.fulfill({ status: authenticated || path.endsWith('/logout') ? 200 : 401, contentType: 'application/json', body: JSON.stringify(path.endsWith('/me') ? current : { items: [] }) })
  })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Home', exact: true })).toBeVisible()
  const second = await context.newPage()
  await second.goto('/')
  await expect(second.getByRole('heading', { name: 'Home', exact: true })).toBeVisible()
  await second.getByRole('button', { name: 'Sign out', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Home', exact: true })).toHaveCount(0)
  await page.reload()
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeEnabled()
  expect(authorization).toEqual([])
})
test('logout failure remains blocked after page reload and permits explicit revoke retry', async ({ context, page }) => {
  let attempts = 0
  let authenticated = true
  await context.route('**/browser/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    if (path.endsWith('/logout')) {
      attempts++
      if (attempts === 1) { await route.fulfill({ status: 503, body: '{}' }); return }
      authenticated = false
    }
    await route.fulfill({ status: authenticated || path.endsWith('/logout') ? 200 : 401, contentType: 'application/json', body: JSON.stringify(path.endsWith('/me') ? current : { items: [] }) })
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Sign out', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText('could not be confirmed')
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Finish signing out' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeDisabled()
  await page.getByRole('button', { name: 'Retry sign-out' }).click()
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeEnabled()
  expect(attempts).toBe(2)
})
