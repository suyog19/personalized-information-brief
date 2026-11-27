import { test, expect } from '@playwright/test'

test('missed account notification cannot reveal a retained edit after focus', async ({ page }) => {
  const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
  let owned = true, ownershipReads = 0
  await page.route('**/browser/**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path === '/browser/me') return route.fulfill({ json: {
      user: { emailId: 'fixture@example.test', status: 'ACTIVE', roles: ['USER'] },
      session: { expiresAt: '2099-01-01T00:00:00Z' }
    } })
    if (!owned) { ownershipReads++; return route.fulfill({ status: 404, json: {} }) }
    return route.fulfill({ headers: { ETag: '"retained-revision"' }, json: {
      id, state: 'error', recovery: {
        version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision',
        run_id: 'run:fixture', revision: 4, actions: ['edit_request'],
        draft: { kind: 'user_input', text: 'Original retained wording', run_id: 'run:fixture', revision: 4 }
      }
    } })
  })
  await page.goto(`/following/${id}`)
  await page.getByRole('button', { name: 'Edit retained request' }).click()
  await page.getByLabel('Describe your request in your own words').fill('Private edit for the previous owner')
  owned = false
  await page.evaluate(() => window.dispatchEvent(new Event('focus')))
  await expect(page.getByLabel('Describe your request in your own words')).toHaveCount(0)
  await expect(page.getByText('Original retained wording')).toHaveCount(0)
  await expect.poll(() => ownershipReads).toBeGreaterThan(0)
})

for (const width of [390, 1280]) {
  test(`retained request recovery, keyboard edit and reload at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
    let edited = false, writes = 0
    await page.route('**/browser/**', async route => {
      const path = new URL(route.request().url()).pathname
      if (path === '/browser/me') return route.fulfill({ json: {
        user: { emailId: 'fixture@example.test', status: 'ACTIVE', roles: ['USER'] },
        session: { expiresAt: '2099-01-01T00:00:00Z' }
      } })
      if (route.request().method() === 'POST') {
        expect(path).toBe(`/browser/api/v1/tracking/${id}/changes`)
        expect(route.request().headers()['if-match']).toBe('"retained-revision"')
        edited = true; writes++
        return route.fulfill({ status: 202, json: { id, state: 'working' } })
      }
      if (path === `/browser/api/v1/tracking/${id}`) return route.fulfill({ headers: { ETag: '"retained-revision"' }, json: edited ? {
        id, state: 'saved', title: 'Cycling routes', description: 'Compare local cycling routes and distances'
      } : {
        id, state: 'error', message: 'I could not finish saving this request.',
        recovery: { version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision', run_id: 'run:fixture', revision: 4, actions: ['refresh', 'edit_request'],
          draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:fixture', revision: 4 } }
      } })
      return route.fulfill({ json: { available: false, items: [], briefs: [] } })
    })
    await page.goto(`/following/${id}`)
    await expect(page.getByText('Compare local cycling routes', { exact: true })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Start research' })).toHaveCount(0)
    await page.getByRole('button', { name: 'Refresh request' }).click()
    await expect(page.getByText('Compare local cycling routes', { exact: true })).toBeVisible()
    expect(writes).toBe(0)
    await page.getByRole('button', { name: 'Edit retained request' }).focus()
    await page.keyboard.press('Enter')
    const input = page.getByLabel('Describe your request in your own words')
    await expect(input).toHaveValue('Compare local cycling routes')
    await input.fill('Compare local cycling routes and distances')
    await page.getByRole('button', { name: 'Save changes' }).click()
    await expect(page.getByRole('heading', { name: 'Cycling routes' })).toBeVisible()
    expect(writes).toBe(1)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.reload()
    await page.getByRole('tab', { name: 'Request & settings' }).click()
    await expect(page.getByText('Compare local cycling routes and distances')).toBeVisible()
    expect(writes).toBe(1)
  })
}
