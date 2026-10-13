import { test, expect } from '@playwright/test'

for (const width of [360, 768, 1440]) {
  test(`owner workbench navigation, refresh and readable layout at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'test-only' } }))
    await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
    await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
    await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { research_workbench: true } }))
    await page.route('**/api/v1/tracking/**', route => {
      if (route.request().url().endsWith('/workbench')) {
        expect(route.request().headers()['if-match']).toBe('"' + 'a'.repeat(32) + '"')
        return route.fulfill({ json: {
          tracking_id: id, research_status: 'NOT_RESEARCHED',
          canonical: { canonical_ref: 'intent:accepted', version: 3, provenance_refs: ['expression:original'],
            semantic_payload: { goal: { text: 'Compare battery storage options' }, subjects: [],
              requirements: [], source_requirements: [], lifecycle: 'ONE_SHOT', unresolved_items: [] } },
          conversation: { status: 'PARTIAL', limitations: ['Historical choice controls were not recorded.'],
            turns: [{ role: 'user', text: 'Compare battery storage options. Preserve my wording.', evidence_ref: 'expression:original', recorded_at: '2026-10-13T01:00:00Z' },
              { role: 'assistant', text: 'Which region?', evidence_ref: 'interaction:one' },
              { role: 'user', text: 'India', evidence_ref: 'response:one' }] },
        } })
      }
      return route.fulfill({ headers: { ETag: '"' + 'a'.repeat(32) + '"' },
        json: { id, state: 'saved', title: 'Battery storage', description: 'Compare storage options.' } })
    })
    async function signIn() {
      await page.getByRole('button', { name: 'Sign in', exact: true }).click()
      await page.getByLabel('Email', { exact: true }).fill('test@example.com')
      await page.getByRole('button', { name: 'Send code' }).click()
      await page.getByLabel('Email code').fill('123456')
      await page.getByRole('button', { name: 'Verify code' }).click()
    }
    async function layout() {
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
      for (const button of await page.getByRole('button').all()) {
        if (await button.isVisible()) expect((await button.boundingBox())!.height).toBeGreaterThanOrEqual(44)
      }
    }
    await page.goto(`/following/${id}`)
    await signIn()
    await page.getByRole('button', { name: 'View research details' }).click()
    await expect(page.getByRole('heading', { name: 'Conversation', exact: true })).toBeFocused()
    await expect(page.getByText('Compare battery storage options. Preserve my wording.')).toBeVisible()
    await layout()
    await page.screenshot({ path: testInfo.outputPath('conversation.png'), fullPage: true })
    await page.getByRole('button', { name: 'Finalized intent', exact: true }).focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('heading', { name: 'Finalized intent', exact: true })).toBeFocused()
    await page.getByText('Accepted canonical JSON and provenance').click()
    await layout()
    await page.screenshot({ path: testInfo.outputPath('canonical.png'), fullPage: true })
    for (const name of ['Research activity', 'Final result', 'Evaluation']) {
      await page.getByRole('button', { name, exact: true }).click()
      await expect(page.getByText('Not researched yet.')).toBeVisible()
    }
    await page.reload()
    await signIn()
    await expect(page.getByRole('heading', { name: 'Conversation', exact: true })).toBeVisible()
    await page.getByRole('button', { name: 'Back to saved item' }).click()
    await expect(page.getByRole('heading', { name: 'Saved.', exact: true })).toBeVisible()
  })
}
