import { test, expect } from '@playwright/test'

for (const width of [360, 390, 430, 768, 1440]) {
  test(`complete accessible journey at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    let answered = false
    let editing = false
    let removed = false
    await page.route('**/auth/**', route => {
      const verify = route.request().url().endsWith('/verify')
      return route.fulfill({ status: verify ? 200 : 202, json: verify ? {
        accessToken: 'test-only', user: { emailId: 'test@example.com' },
      } : { status: 'accepted' } })
    })
    await page.route('**/me', route => route.fulfill({ json: {
      user: { emailId: 'test@example.com', status: 'ACTIVE', roles: ['USER'] },
    } }))
    await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: {
      status: 'EMPTY', generation: 1, controls: {
        learning_enabled: false, personalization_enabled: false, revision: 1,
      }, narratives: [],
    } }))
    await page.route('**/api/v1/tracking**', route => {
      const path = new URL(route.request().url()).pathname
      if (path.endsWith('/responses')) answered = true
      if (path.endsWith('/changes')) { editing = true; answered = false }
      if (route.request().method() === 'DELETE') { removed = true; return route.fulfill({ status: 204 }) }
      if (path === '/api/v1/tracking' && route.request().method() === 'GET') return route.fulfill({ json: {
        items: answered && !removed ? [{ id, state: 'saved', title: 'Marathi theatre', summary: 'Follow Marathi theatre.', frequency_label: 'Weekly' }] : [],
      } })
      return route.fulfill({ status: route.request().method() === 'POST' ? 202 : 200,
        headers: { ETag: '"' + 'a'.repeat(32) + '"' },
        json: route.request().method() === 'POST' ? { id, state: 'working' } : answered ? {
          id, state: 'saved', title: 'Marathi theatre', description: editing ? 'Marathi plays in Mumbai' : 'Marathi plays in Pune', frequency_label: 'Weekly',
          details: [{ key: 'geography', label: 'Where', value: editing ? 'Mumbai' : 'Pune' },
            { key: 'cadence', label: 'How often', value: 'Weekly' },
            { key: 'sources', label: 'Preferred sources', value: 'Official venues' }],
          unresolved_information: ['Budget has not been specified.'],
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
        if (await button.isVisible()) {
          const box = await button.boundingBox()
          if (box) expect(box.height).toBeGreaterThanOrEqual(44)
          else await expect(button).not.toBeVisible()
        }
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
    await page.getByRole('button', { name: 'Remove', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Remove this?' })).toBeFocused()
    await expect(page.getByRole('button', { name: 'Pune', exact: true })).toHaveCount(0)
    await layout()
    await page.screenshot({ path: testInfo.outputPath('waiting-remove.png'), fullPage: true })
    await page.getByRole('button', { name: 'Keep it', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Which city do you mean?' })).toBeFocused()
    await page.getByRole('button', { name: 'Pune', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeFocused()
    await expect(page.getByText('Marathi plays in Pune')).toBeVisible()
    await expect(page.getByText('Official venues')).toBeVisible()
    await expect(page.getByText('Budget has not been specified.')).toBeVisible()
    await expect(page.getByText('Weekly', { exact: true })).toHaveCount(1)
    await layout()
    await page.screenshot({ path: testInfo.outputPath('saved.png'), fullPage: true })
    await page.getByRole('button', { name: '‹ Back', exact: true }).click()
    await expect(page.getByText('Follow Marathi theatre.')).toBeVisible()
    await page.getByRole('link', { name: /Marathi theatre/ }).click()
    await page.getByRole('button', { name: 'Edit', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'What would you like to change?' })).toBeFocused()
    await layout()
    await page.getByLabel('Describe the change in your own words').fill('Change the city')
    await page.getByRole('button', { name: 'Save changes', exact: true }).click()
    await page.getByRole('button', { name: 'Mumbai', exact: true }).click()
    await expect(page.getByText('Marathi plays in Mumbai')).toBeVisible()
    await page.getByRole('button', { name: 'Remove', exact: true }).click()
    await expect(page.getByRole('heading', { name: 'Remove this?' })).toBeFocused()
    await layout()
    await page.screenshot({ path: testInfo.outputPath('remove.png'), fullPage: true })
    await page.getByRole('button', { name: 'Keep it', exact: true }).click()
    await page.getByRole('button', { name: 'Remove', exact: true }).click()
    await page.getByRole('button', { name: 'Remove', exact: true }).click()
    await expect(page.getByText('Nothing here yet.')).toBeVisible()
    await layout()
    expect(await page.evaluate(() => localStorage.length + sessionStorage.length)).toBe(0)
  })
}
