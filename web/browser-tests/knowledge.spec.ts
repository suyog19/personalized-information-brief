import { test, expect } from '@playwright/test'

for (const width of [360, 768, 1440]) {
  test(`owner knowledge journey at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 })
    let generation = 0
    let controls = { learning_enabled: false, personalization_enabled: false }
    let narratives = [{ id: 'n', version: 1, prose: '<img src=x onerror=alert(1)> May prefer concise explanations.', basis: 'INFERRED', applicability: 'Prior conversations; uncertain' }]
    await page.route('**/auth/**', route => route.fulfill({ json: {
      accessToken: 'test-only', user: { emailId: 'test@example.com' },
    } }))
    await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
    await page.route('**/api/v1/tracking**', route => route.fulfill({ json: { items: [] } }))
    await page.route('**/api/v1/knowledge**', route => {
      const path = new URL(route.request().url()).pathname
      const view = () => ({ status: narratives.length ? 'AVAILABLE' : 'EMPTY', generation, controls, narratives })
      if (route.request().method() === 'POST') {
        const body = route.request().postDataJSON()
        expect(body.expected_generation).toBe(generation)
        expect(body.idempotency_key).toBeTruthy()
        generation++
        if (path.endsWith('/controls')) controls = { learning_enabled: body.learning_enabled, personalization_enabled: body.personalization_enabled }
        if (path.endsWith('/corrections')) return route.fulfill({ status: 202, json: { id: 'knowledge-correction:' + 'a'.repeat(64), status: 'CREATED' } })
        if (path.endsWith('/delete') || path.endsWith('/clear')) {
          narratives = []
          return route.fulfill({ json: { deletion: { logically_revoked: true, backup_purge: 'UNVERIFIED' }, knowledge: view() } })
        }
      }
      if (path.includes('/corrections/')) {
        narratives = [{ ...narratives[0], prose: 'Prefers detailed explanations.', basis: 'EXPLICIT', version: 2 }]
        return route.fulfill({ json: { status: 'COMPLETED', outcome: 'COMMITTED' } })
      }
      return route.fulfill({ json: view() })
    })
    await page.goto('/knowledge')
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
    await page.getByLabel('Email', { exact: true }).fill('test@example.com')
    await page.getByRole('button', { name: 'Send code' }).click()
    await page.getByLabel('Email code').fill('123456')
    await page.getByRole('button', { name: 'Verify code' }).click()
    await expect(page.getByRole('heading', { name: 'What I know about you' })).toBeVisible()
    await expect(page.getByText(/An interpretation, which may be uncertain/)).toBeVisible()
    await expect(page.locator('article img')).toHaveCount(0)
    await page.getByRole('checkbox', { name: 'Learn from eligible conversations' }).click()
    await expect(page.getByRole('checkbox', { name: 'Learn from eligible conversations' })).toBeChecked()
    await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).not.toBeChecked()
    await page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' }).click()
    await page.getByRole('button', { name: 'Correct', exact: true }).click()
    await page.getByLabel('What should I understand instead?').fill('I prefer detail.')
    await page.getByRole('button', { name: 'Review correction' }).click()
    await expect(page.getByText('Prefers detailed explanations.')).toBeVisible()
    await page.getByRole('checkbox', { name: 'Learn from eligible conversations' }).click()
    await expect(page.getByRole('checkbox', { name: 'Learn from eligible conversations' })).not.toBeChecked()
    await expect(page.getByRole('checkbox', { name: 'Use knowledge to personalize conversations' })).toBeChecked()
    await page.getByRole('button', { name: 'Delete', exact: true }).click()
    await page.getByRole('button', { name: 'Keep knowledge' }).click()
    await expect(page.getByText('Prefers detailed explanations.')).toBeVisible()
    await page.getByRole('button', { name: 'Clear all knowledge' }).click()
    await page.getByRole('button', { name: 'Confirm deletion' }).click()
    await expect(page.getByText(/backup erasure has not been verified/)).toBeVisible()
    await expect(page.getByText('There is no active knowledge about you yet.')).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    for (const button of await page.getByRole('button').all()) {
      if (await button.isVisible()) expect((await button.boundingBox())!.height).toBeGreaterThanOrEqual(44)
    }
    await page.getByRole('button', { name: 'Sign out' }).click()
    await expect(page.getByText('There is no active knowledge about you yet.')).toHaveCount(0)
  })
}
