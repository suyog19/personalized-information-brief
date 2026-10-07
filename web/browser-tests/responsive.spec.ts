import { test, expect } from '@playwright/test'

for (const width of [360, 390, 430, 768, 1440]) {
  test(`complete accessible journey at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    let answered = false
    await page.route('**/auth/**', route => {
      const verify = route.request().url().endsWith('/verify')
      return route.fulfill({ status: verify ? 200 : 202, json: verify ? {
        accessToken: 'test-only', user: { emailId: 'test@example.com' },
      } : { status: 'accepted' } })
    })
    await page.route('**/me', route => route.fulfill({ json: {
      user: { emailId: 'test@example.com', status: 'ACTIVE', roles: ['USER'] },
    } }))
    await page.route('**/api/v1/tracking**', route => {
      const path = new URL(route.request().url()).pathname
      if (path.endsWith('/responses')) answered = true
      return route.fulfill({ status: route.request().method() === 'POST' ? 202 : 200,
        json: route.request().method() === 'POST' ? { id, state: 'working' } : answered ? {
          id, state: 'saved', title: 'Marathi theatre', description: 'Marathi plays in Pune',
        } : { id, state: 'needs_input', question: {
          id: 'q_' + '2'.repeat(64), text: 'Which city do you mean?',
          options: [{ id: 'pune', label: 'Pune' }, { id: 'mumbai', label: 'Mumbai' }],
          allow_text: true, allow_skip: true, multiple: false,
        } },
      })
    })
    async function layout() {
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
      for (const button of await page.getByRole('button').all()) {
        if (await button.isVisible()) expect((await button.boundingBox())!.height).toBeGreaterThanOrEqual(44)
      }
    }
    await page.goto('/')
    await expect(page.getByRole('heading', { name: 'Stay informed about what matters to you.' })).toBeVisible()
    await expect(page.getByRole('textbox')).toHaveCount(0)
    await layout()
    await page.screenshot({ path: testInfo.outputPath('landing.png'), fullPage: true })
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('test@example.com')
    await page.getByRole('button', { name: 'Send code', exact: true }).click()
    await page.getByLabel('Email code', { exact: true }).fill('123456')
    await page.getByRole('button', { name: 'Verify code', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'What would you like to follow?' })).toBeFocused()
    await page.getByLabel('Tell me what you’re interested in').fill('Marathi plays near me')
    await page.getByRole('button', { name: 'Continue', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Which city do you mean?' })).toBeVisible()
    await layout()
    await page.screenshot({ path: testInfo.outputPath('clarification.png'), fullPage: true })
    await page.getByRole('button', { name: 'Pune', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeFocused()
    await expect(page.getByText('Marathi plays in Pune')).toBeVisible()
    await layout()
    await page.screenshot({ path: testInfo.outputPath('saved.png'), fullPage: true })
    expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0)
  })
}
