import { test, expect } from '@playwright/test'
const current = { user: { emailId: 'fixture@example.test', status: 'ACTIVE', roles: ['USER'] }, session: { expiresAt: '2099-01-01T00:00:00Z' } }
// UI control-flow fixtures only: real cookie/TLS/IAM acceptance is a separate suite.

for (const path of ['/', '/following/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa']) {
  test(`returning from email preserves the pending OTP form at ${path}`, async ({ context, page }) => {
    let authenticated = false
    let requests = 0
    await context.route('**/browser/**', async (route) => {
      const endpoint = new URL(route.request().url()).pathname
      if (endpoint.endsWith('/otp/request')) requests++
      if (endpoint.endsWith('/otp/verify')) authenticated = true
      await route.fulfill({ status: endpoint.endsWith('/me') && !authenticated ? 401 : 200,
        contentType: 'application/json', body: JSON.stringify(endpoint.endsWith('/me') ? current : { items: [] }) })
    })
    await page.goto(path)
    if (path === '/') await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('fixture@example.test')
    await page.getByRole('button', { name: 'Send code', exact: true }).click()
    await page.getByLabel('Email code', { exact: true }).fill('123456')
    const email = await context.newPage()
    await email.goto('about:blank')
    await email.bringToFront()
    await page.bringToFront()
    // Exercise both browser resume handlers, including headless visibility behavior.
    await page.evaluate(() => {
      window.dispatchEvent(new Event('focus'))
      document.dispatchEvent(new Event('visibilitychange'))
      window.dispatchEvent(new Event('pageshow'))
    })
    await expect(page.getByLabel('Email', { exact: true })).toHaveValue('fixture@example.test')
    await expect(page.getByLabel('Email code', { exact: true })).toHaveValue('123456')
    await page.getByRole('button', { name: 'Verify code', exact: true }).click()
    await expect(page.getByRole('button', { name: 'Sign out', exact: true })).toBeVisible()
    expect(requests).toBe(1)
    expect(new URL(page.url()).pathname).toBe(path)
    await email.close()
  })
}

test('returning to an authenticated tab still revalidates revocation', async ({ context, page }) => {
  let revoked = false
  await context.route('**/browser/**', async (route) => {
    const endpoint = new URL(route.request().url()).pathname
    await route.fulfill({ status: revoked ? 401 : 200, contentType: 'application/json',
      body: JSON.stringify(endpoint.endsWith('/me') ? current : { items: [] }) })
  })
  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Sign out', exact: true })).toBeVisible()
  revoked = true
  await page.evaluate(() => window.dispatchEvent(new Event('focus')))
  await expect(page.getByRole('button', { name: 'Sign out', exact: true })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeEnabled()
})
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
