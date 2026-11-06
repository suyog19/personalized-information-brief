import { test, expect, type Route } from '@playwright/test'

test('consumer renders UTF-8 punctuation in shell and loading screens', async ({ page }) => {
  const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
  const brief = 'brf_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'
  const pending = new Map<string, Route>()
  await page.route('**/browser/**', async (route) => {
    const path = new URL(route.request().url()).pathname
    if (path === '/browser/me') {
      await route.fulfill({ contentType: 'application/json', body: JSON.stringify({
        user: { emailId: 'fixture@example.test', status: 'ACTIVE', roles: ['USER'] },
        session: { expiresAt: '2099-01-01T00:00:00Z' }
      }) })
    } else pending.set(path, route)
  })
  await page.goto('/')
  await expect(page.locator('header .brand')).toHaveText('Your brief PIB · DEV')
  await expect(page.locator('footer')).toHaveText('PIB · Local DEV preview')
  await expect(page.getByRole('status')).toHaveText('Loading your requests…')
  await expect.poll(() => pending.has('/browser/api/v1/tracking')).toBe(true)
  await pending.get('/browser/api/v1/tracking')!.fulfill({ contentType: 'application/json', body: '{"items":[]}' })

  await page.goto(`/following/${id}`)
  await expect(page.getByRole('status')).toHaveText('Loading your request…')
  await expect.poll(() => pending.has(`/browser/api/v1/tracking/${id}`)).toBe(true)
  await pending.get(`/browser/api/v1/tracking/${id}`)!.fulfill({ contentType: 'application/json',
    headers: { etag: '"fixture-v1"' }, body: JSON.stringify({ id, state: 'saved', title: 'Synthetic need' }) })
  await expect(page.getByText('Checking research availability…', { exact: true })).toBeVisible()
  await expect(page.getByText('Loading published briefs…', { exact: true })).toBeVisible()
  await expect.poll(() => pending.has(`/browser/api/v1/tracking/${id}/briefs`)).toBe(true)
  await pending.get(`/browser/api/v1/tracking/${id}/briefs`)!.fulfill({ contentType: 'application/json',
    body: JSON.stringify({ briefs: [{ brief_id: brief, title: 'Earlier brief',
      published_at: '2026-11-01T00:00:00Z', current_need: false }], next_cursor: null }) })
  await expect(page.getByText(/· Earlier version of this need/)).toBeVisible()

  await page.goto(`/following/${id}/briefs/${brief}`)
  await expect(page.getByText('Checking published brief access…', { exact: true })).toBeVisible()
})
