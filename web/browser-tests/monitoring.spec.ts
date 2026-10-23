import { test, expect } from '@playwright/test'

for (const width of [360, 1440]) {
  test(`monitoring lifecycle and brief links at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    let state = 'ACTIVE'
    await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'test-only' } }))
    await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
    await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { research_workbench: false } }))
    await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
    await page.route('**/api/v1/tracking/**', route => {
      const path = new URL(route.request().url()).pathname
      if (path.includes('/monitoring')) {
        if (path.endsWith('/pause')) state = 'PAUSED'
        if (path.endsWith('/resume')) state = 'ACTIVE'
        if (path.endsWith('/complete')) state = 'COMPLETED'
        return route.fulfill({ json: { status: state, reason: 'Synthetic recurring monitoring.',
          next_investigation: state === 'ACTIVE' ? '2026-10-16T03:30:00Z' : null,
          history: [{ investigation_id: 'occ_test', due_at: '2026-10-15T03:30:00Z', status: 'COMPLETED', decision: 'Investigation completed.', brief_ids: ['brf_' + 'b'.repeat(32)] }] } })
      }
      if (path.endsWith('/research')) return route.fulfill({ json: { available: false, run: null } })
      return route.fulfill({ headers: { ETag: '"' + 'a'.repeat(32) + '"' }, json: { id, state: 'saved', title: 'Hourly monitoring', description: 'Follow the accepted need hourly in UTC.' } })
    })
    await page.goto(`/following/${id}`)
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('fixture@example.com')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
    await expect(page.getByText(/Next investigation:/)).toBeVisible()
    await page.getByRole('button', { name: 'Pause monitoring' }).click()
    await expect(page.getByText('Paused', { exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Resume monitoring' }).click()
    await expect(page.getByRole('button', { name: 'Pause monitoring' })).toBeVisible()
    await expect(page.getByRole('link', { name: 'View resulting brief' })).toHaveAttribute('href', `/following/${id}?brief=brf_${'b'.repeat(32)}#brief-inbox`)
    await page.getByRole('button', { name: 'Finish monitoring' }).click()
    await expect(page.getByText('Monitoring completed', { exact: true })).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('monitoring.png'), fullPage: true })
  })
}
