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
    const exactCode = 'def twice(number):\n    return number * 2'
    let latest = { ...finalBriefFixture, feedback_available: true, quotations: [{
      finding_ref: finalBriefFixture.content.findings[0].finding_ref,
      observation_ref: finalBriefFixture.sources[0].observation_ref,
      text: exactCode, work_title: 'Reviewed source example', author: 'Mira Example', is_code: true,
    }], attention: {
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
        if (path.endsWith('/conversations')) return route.fulfill({ json: { threads: [], execution_available: false } })
        if (path.endsWith(old.brief_id)) return route.fulfill({ json: old })
        if (path.endsWith(finalBriefFixture.brief_id)) return route.fulfill({ json: latest })
        return route.fulfill({ json: { briefs: [latest, old].map(({ content, sources, ...rest }) => rest), next_cursor: null } })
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
    const inbox = page.getByRole('region', { name: 'Your briefs', exact: true })
    const read = page.getByRole('link', { name: 'Read published brief' })
    await read.focus(); await page.keyboard.press('Enter')
    await expect(inbox).toBeFocused()
    await expect(inbox).toHaveCSS('outline-style', 'solid')
    await expect(page).toHaveURL(/#brief-inbox$/)
    await expect(brief.getByRole('region', { name: 'At a glance' })).toContainText(finalBriefFixture.content.summary.text)
    await expect(brief.getByRole('region', { name: 'At a glance' })).toBeInViewport()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('brief-opening.png') })
    await page.getByText('Why this brief was prioritized').click()
    await expect(brief.getByText('No personal narrative was used.')).toBeVisible()
    await page.getByLabel('Your feedback').fill('Useful for this question.')
    await page.getByRole('button', { name: 'Send feedback' }).click()
    await expect(page.getByText('Feedback recorded.')).toBeVisible()
    expect(feedback).toHaveLength(1)
    expect(feedback[0]).toMatchObject({ expression: 'Useful for this question.', kind: 'RELEVANCE', scope: 'BRIEF' })
    await expect(brief.getByText('The requested geography remains unstudied.')).toBeVisible()
    await expect(brief.getByRole('link', { name: 'Original study' }).first()).toHaveAttribute('href', 'https://example.org/study')
    const quote = brief.locator('figure').filter({ hasText: 'Reviewed source example by Mira Example' })
    await expect(quote).toBeVisible()
    expect(await quote.locator('pre code').textContent()).toBe(exactCode)
    await expect(quote.getByRole('link', { name: 'Original study' })).toHaveAttribute('href', 'https://example.org/study')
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

    latest = { ...latest,
      title: 'A long synthetic brief title about a bounded study, its findings, source populations and the questions that still remain unanswered',
      content: { ...latest.content,
        title: 'A long synthetic brief title about a bounded study, its findings, source populations and the questions that still remain unanswered',
        findings: [{ ...latest.content.findings[0], citation_observation_refs: Array.from({ length: 5 }, (_,i) => `source:${i + 1}`) }],
        uncertainties: Array.from({ length: 12 }, (_,i) => `Distinct uncertainty ${i + 1}: this condition remains uncertain.`),
        unresolved_requirements: Array.from({ length: 4 }, (_,i) => `Unanswered question ${i + 1} remains open.`),
        limitations: Array.from({ length: 14 }, (_,i) => `Limitation ${i + 1}: a separate population or study condition must remain visible.`),
      },
      sources: Array.from({ length: 5 }, (_,i) => ({ ...finalBriefFixture.sources[0], observation_ref: `source:${i + 1}`,
        source_title: `Original study ${i + 1} with a longer source title`, source_url: `https://example.org/study/${i + 1}` })),
    }
    await page.reload(); await signIn()
    await page.getByRole('button', { name: latest.title, exact: true }).click()
    await read.focus(); await page.keyboard.press('Enter')
    await expect(inbox).toBeFocused()
    expect(new URL(page.url()).searchParams.get('brief')).toBe(latest.brief_id)
    const opening = brief.getByRole('region', { name: 'At a glance' })
    expect(await opening.locator('p').textContent()).toBe(latest.content.summary.text)
    await expect(opening.getByRole('link')).toHaveCount(5)
    for (const text of [...latest.content.uncertainties, ...latest.content.unresolved_requirements, ...latest.content.limitations]) {
      await expect(brief.getByText(text, { exact: true })).toHaveCount(1)
    }
    expect(await brief.getByRole('heading').allTextContents()).toEqual([
      latest.title, 'At a glance', 'What remains uncertain', 'Questions still unanswered', 'What we found', 'Limitations', 'Sources',
    ])
    await expect(brief.getByRole('heading', { name: 'More context' })).toHaveCount(0)
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('brief-long-opening.png') })
    await brief.screenshot({ path: testInfo.outputPath('brief-long-content.png') })

    latest = { ...latest, title: 'Inconclusive study', assessment: 'INCONCLUSIVE',
      content: { ...finalBriefFixture.content, title: 'Inconclusive study', summary: { text: 'No conclusion is supported.', finding_refs: [] }, findings: [] },
      sources: [{ ...finalBriefFixture.sources[0], source_url: 'javascript:alert(1)', license_url: 'https://user:password@example.org/' }],
    }
    await page.goto(`/following/${id}`); await signIn()
    await expect(brief.getByText('We could not reach a conclusion', { exact: true })).toBeVisible()
    await read.focus(); await page.keyboard.press('Enter')
    await expect(inbox).toBeFocused()
    await expect(brief.getByRole('heading', { name: 'What we found' })).toHaveCount(0)
    await expect(brief.getByRole('link')).toHaveCount(0)
    await expect(brief.getByText(finalBriefFixture.content.unresolved_requirements[0])).toBeVisible()
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
    await page.screenshot({ path: testInfo.outputPath('brief-inconclusive.png') })
    removed = true; await page.reload(); await signIn()
    await expect(page.getByRole('alert').filter({ hasText: 'This brief is no longer available.' })).toBeVisible()
    await expect(brief).toHaveCount(0)
    await read.focus(); await page.keyboard.press('Enter')
    await expect(inbox).toBeFocused()
    await page.screenshot({ path: testInfo.outputPath('brief-unavailable.png') })
  })
}
