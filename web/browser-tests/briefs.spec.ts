import { test, expect } from '@playwright/test'
import { finalBriefFixture } from '../src/brief-fixtures'
import { researchFixture } from '../src/research-fixtures'

// Unpaid browser/API fixtures. Real IAM and semantic acceptance are separate.
for (const width of [360, 1440]) {
  test(`brief history, citations, refresh and relogin at ${width}px`, async ({ page }, testInfo) => {
    await page.setViewportSize({ width, height: 900 })
    const id = 'trk_' + '1'.repeat(32)
    const old = { ...finalBriefFixture, brief_id: 'brf_' + 'b'.repeat(32), title: 'Earlier study',
      current_need: false, need_version: 1, published_at: '2026-10-13T05:00:00Z',
      evidence_cutoff: '2026-10-13T04:00:00Z',
      sources: finalBriefFixture.sources.map(source => ({ ...source, retrieved_at: '2026-10-13T04:00:00Z' })),
      content: { ...finalBriefFixture.content, title: 'Earlier study' } }
    let removed = false
    const feedback: unknown[] = []
    const latest = { ...finalBriefFixture, feedback_available: true, attention: {
      importance: 'Answers your question.', urgency: 'No immediate deadline.', priority: 'Ordinary.',
      rationale: 'This study addresses your accepted question.', personalization_influence: 'No personal narrative was used.',
    } }
    await page.route('**/auth/**', route => route.fulfill({ json: { accessToken: 'test-only' } }))
    await page.route('**/me', route => route.fulfill({ json: { user: { status: 'ACTIVE', roles: ['USER'] } } }))
    await page.route('**/api/v1/knowledge**', route => route.fulfill({ json: { status: 'UNAVAILABLE' } }))
    await page.route('**/api/v1/capabilities', route => route.fulfill({ json: { research_workbench: false } }))
    await page.route('**/api/v1/tracking/**', route => {
      const path = new URL(route.request().url()).pathname
      if (path.endsWith('/feedback')) {
        feedback.push(route.request().postDataJSON())
        return route.fulfill({ json: { recorded: true } })
      }
      if (path.includes('/briefs')) {
        if (removed) return route.fulfill({ status: 404, json: {} })
        if (path.endsWith(old.brief_id)) return route.fulfill({ json: old })
        if (path.endsWith(finalBriefFixture.brief_id)) return route.fulfill({ json: latest })
        return route.fulfill({ json: { briefs: [finalBriefFixture, old].map(({ content, sources, ...rest }) => rest), next_cursor: null } })
      }
      if (path.endsWith('/research')) return route.fulfill({ json: { available: false, run: { ...researchFixture, final_brief_status: 'PUBLISHED' }, briefs_available: true } })
      return route.fulfill({ headers: { ETag: '"' + 'a'.repeat(32) + '"' }, json: { id, state: 'saved', title: 'Study need', description: 'Compare the study.' } })
    })
    async function signIn() {
      await page.getByRole('button', { name: 'Sign in', exact: true }).click()
      await page.getByLabel('Email', { exact: true }).fill('test@example.com')
      await page.getByRole('button', { name: 'Send code' }).click()
      await page.getByLabel('Email code').fill('123456')
      await page.getByRole('button', { name: 'Verify code' }).click()
    }
    await page.goto(`/following/${id}`); await signIn()
    const brief = page.getByRole('article', { name: 'Published brief' })
    await page.getByText('Why this brief was prioritized').click()
    await expect(brief.getByText('No personal narrative was used.')).toBeVisible()
    await page.getByLabel('Your feedback').fill('Useful for this question.')
    await page.getByRole('button', { name: 'Send feedback' }).click()
    await expect(page.getByText('Feedback recorded.')).toBeVisible()
    expect(feedback).toHaveLength(1)
    expect(feedback[0]).toMatchObject({ expression: 'Useful for this question.', kind: 'RELEVANCE', scope: 'BRIEF' })
    await expect(brief.getByText('The requested geography remains unstudied.')).toBeVisible()
    await expect(brief.getByRole('link', { name: 'Original study' }).first()).toHaveAttribute('href', 'https://example.org/study')
    await expect(page.getByRole('button', { name: 'View research details' })).toHaveCount(0)
    await page.getByText('Previous briefs', { exact: true }).click()
    await page.getByRole('button', { name: 'Earlier study' }).focus(); await page.keyboard.press('Enter')
    await expect(brief.getByText('This brief answers an earlier version of this information need.')).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('brief-history.png'), fullPage: true })
    await page.reload(); await signIn()
    await expect(brief.getByRole('heading', { name: 'Earlier study' })).toBeVisible()
    const bookmark = page.url()
    await page.getByRole('button', { name: 'Sign out' }).click()
    await page.goto(bookmark); await signIn()
    await expect(brief.getByRole('heading', { name: 'Earlier study' })).toBeVisible()
    removed = true; await page.reload(); await signIn()
    await expect(page.getByRole('alert').filter({ hasText: 'This brief is no longer available.' })).toBeVisible()
    await expect(brief).toHaveCount(0)
  })
}
