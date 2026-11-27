import { expect, test } from '@playwright/test'
import { BRIEF, TRK, brief, mockApi } from './mock-api'

test('owner manages monitoring and opens an exact quoted brief and its conversation in one session', async ({ page }) => {
  await mockApi(page)
  const tracking = '/api/v1/tracking/' + TRK
  let paused = false
  const view = () => ({
    status: paused ? 'PAUSED' : 'ACTIVE',
    reason: 'Fixture decision',
    next_investigation: paused ? null : '2027-01-01T00:00:00Z',
    history: [{ investigation_id: 'fixture', due_at: '2026-01-02T00:00:00Z',
      status: 'COMPLETED', decision: 'Published', brief_ids: [BRIEF] }],
  })
  await page.route(url => url.pathname === tracking + '/monitoring' ||
    url.pathname === tracking + '/monitoring/pause', async route => {
    if (route.request().method() === 'POST') {
      expect(route.request().headers()['if-match']).toBe('"abc"')
      expect(new URL(route.request().url()).pathname).toBe(tracking + '/monitoring/pause')
      paused = true
    }
    await route.fulfill({ json: view() })
  })

  const exact = tracking + '/briefs/' + BRIEF
  await page.route('**' + exact, route => route.fulfill({ json: {
    ...brief,
    quotations: [{ finding_ref: 'f1', observation_ref: 'o1', text: 'A source-bound fixture quotation.',
      work_title: 'Fixture publication', author: 'Fixture author', is_code: false }],
  } }))
  await page.route('**' + exact + '/conversations', route => route.fulfill({
    json: { threads: [], execution_available: false },
  }))

  await page.goto('r/' + TRK + '?tab=settings')
  await page.getByLabel('Email').fill('fixture@example.test')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByRole('button', { name: 'Pause monitoring' }).click()
  await expect(page.getByRole('button', { name: 'Resume monitoring' })).toBeVisible()
  await page.getByRole('link', { name: 'View resulting brief' }).click()
  await expect(page).toHaveURL(new RegExp('/r/' + TRK + '/briefs/' + BRIEF + '$'))
  await expect(page.getByText('A source-bound fixture quotation.')).toBeVisible()
  await expect(page.getByText('Fixture publication by Fixture author')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Discuss this brief' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'New conversation' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
})
