import { test, expect } from '@playwright/test'

for (const width of [390, 1280]) {
  test(`retained request recovery, keyboard edit and refresh at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
    let edited = false, writes = 0
    await page.route('**/auth/**', route => route.fulfill({ status: 200, json: { accessToken: 'test-only' } }))
    await page.route('**/me', route => route.fulfill({ json: {
      user: { emailId: 'fixture@example.test', status: 'ACTIVE', roles: ['USER'] }
    } }))
    await page.route('**/api/**', async route => {
      const path = new URL(route.request().url()).pathname
      if (route.request().method() === 'POST') {
        expect(path).toBe(`/api/v1/tracking/${id}/changes`)
        expect(route.request().headers()['if-match']).toBe('"retained-revision"')
        edited = true; writes++
        return route.fulfill({ status: 202, json: { id, state: 'working' } })
      }
      if (path === `/api/v1/tracking/${id}`) return route.fulfill({ headers: { ETag: '"retained-revision"' }, json: edited ? {
        id, state: 'saved', title: 'Cycling routes', description: 'Compare local cycling routes and distances'
      } : {
        id, state: 'error', message: 'I could not finish saving this request.',
        recovery: { version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision', run_id: 'run:fixture', revision: 4, actions: ['refresh', 'edit_request'],
          draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:fixture', revision: 4 } }
      } })
      return route.fulfill({ json: { available: false, status: 'EMPTY', items: [], briefs: [], narratives: [] } })
    })
    await page.goto(`/following/${id}`)
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('fixture@example.test')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
    await expect(page.getByText('Compare local cycling routes', { exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Start research' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Refresh request' }).click()
    await expect(page.getByText('Compare local cycling routes', { exact: true })).toBeVisible()
    expect(writes).toBe(0)
    const edit = page.getByRole('button', { name: 'Edit retained request' })
    await edit.focus(); await page.keyboard.press('Enter')
    const input = page.getByLabel('Describe the change in your own words')
    await expect(input).toHaveValue('Compare local cycling routes')
    await input.fill('Compare local cycling routes and distances')
    await page.getByRole('button', { name: 'Save changes' }).click()
    await expect(page.getByRole('heading', { name: 'Saved.' })).toBeVisible()
    expect(writes).toBe(1)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.reload()
    // Bearer credentials remain in memory only; reload requires sign-in.
    await expect(page.getByRole('button', { name: 'Sign in', exact: true })).toBeVisible()
    await expect(page.getByText('Compare local cycling routes', { exact: true })).toHaveCount(0)
  })
}
