import { test, expect } from '@playwright/test'

// Real HTTP + PostgreSQL + Dapr + React. Explicit synthetic policies/semantics only.
test('C6 integrated briefing conversation, investigation, feedback and reload', async ({ page, request }) => {
  test.setTimeout(180000)
  const headers = { Authorization: 'Bearer owner' }
  const created = await request.post('/api/v1/tracking', { headers, data: { message: 'direct' } })
  expect(created.status()).toBe(202)
  const id = (await created.json()).id
  let etag = ''
  await expect.poll(async () => {
    const reply = await request.get(`/api/v1/tracking/${id}`, { headers })
    etag = reply.headers()['etag']
    return (await reply.json()).state
  }, { timeout: 60000, intervals: [1000] }).toBe('saved')
  const started = await request.post(`/api/v1/tracking/${id}/research`, { headers: { ...headers, 'If-Match': etag }, data: {} })
  expect(started.status()).toBe(202)
  await expect.poll(async () => {
    const reply = await request.get(`/api/v1/tracking/${id}/briefs`, { headers })
    return reply.ok() ? (await reply.json()).briefs.length : 0
  }, { timeout: 60000, intervals: [1000] }).toBeGreaterThan(0)
  await page.goto(`/following/${id}`)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('synthetic@example.test')
  await page.getByRole('button', { name: 'Send code' }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code' }).click()
  const panel = page.getByRole('region', { name: 'Conversation about this brief' })
  await expect(panel).toBeVisible({ timeout: 30000 })
  await panel.getByRole('button', { name: 'New conversation', exact: true }).click()
  await expect(panel.getByLabel('Message', { exact: true })).toBeEnabled()
  await panel.getByLabel('Message', { exact: true }).fill('Explain the measured result')
  await panel.getByRole('button', { name: 'Send', exact: true }).dblclick()
  await expect(panel.getByText('The inspected source reports a measured result of 42. This is synthetic test evidence.', { exact: false })).toBeVisible({ timeout: 30000 })
  await panel.getByLabel('Message', { exact: true }).fill('What does that mean?')
  await panel.getByRole('button', { name: 'Send', exact: true }).click()
  await expect(panel.getByText('You:', { exact: false })).toHaveCount(2)
  await expect(panel.getByLabel('Message', { exact: true })).toBeEnabled({ timeout: 30000 })
  await panel.getByLabel('Request', { exact: true }).selectOption('INVESTIGATE')
  await panel.getByLabel('Message', { exact: true }).fill('Investigate the measured result')
  await panel.getByRole('button', { name: 'Send', exact: true }).click()
  const result = panel.getByRole('region', { name: 'Focused investigation result' })
  await expect(result.getByRole('heading', { name: 'Focused investigation: completed' })).toBeVisible({ timeout: 60000 })
  await expect(result.getByRole('listitem').filter({ hasText: /^Measured result 42\.$/ })).toBeVisible()
  await expect(result.getByRole('link', { name: 'Source', exact: true })).toHaveAttribute('href', 'https://source.example/measurement')
  await panel.getByLabel('Request', { exact: true }).selectOption('FEEDBACK')
  await panel.getByLabel('Message', { exact: true }).fill('I prefer concise explanations')
  await panel.getByRole('button', { name: 'Send', exact: true }).click()
  await expect(panel.getByText('Feedback recorded. Learning integration is unavailable.', { exact: false })).toBeVisible({ timeout: 30000 })
  await panel.getByRole('button', { name: 'Refresh conversation', exact: true }).click()
  await expect(result.getByRole('heading', { name: 'Focused investigation: completed' })).toBeVisible()
  await expect(panel.getByRole('list', { name: 'Conversation messages' }).locator(':scope > li')).toHaveCount(4)
  await page.setViewportSize({ width: 360, height: 900 })
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true)
  // Fault only the network after real content has been delivered. No synthetic
  // API response replaces the actual PostgreSQL/Dapr path above.
  await page.route('**/conversations/**', route => route.abort('failed'))
  await panel.getByRole('button', { name: 'Refresh conversation', exact: true }).click()
  await expect(panel.getByRole('list', { name: 'Conversation messages' })).toHaveCount(0, { timeout: 20000 })
  await page.unroute('**/conversations/**')
  await panel.getByRole('button', { name: 'Refresh conversation', exact: true }).click()
  await expect(result.getByRole('heading', { name: 'Focused investigation: completed' })).toBeVisible({ timeout: 30000 })
  await panel.getByRole('button', { name: 'Close conversation', exact: true }).click()
  await expect(panel.getByText('This conversation is closed. Its available history remains readable.')).toBeVisible()
  await panel.getByRole('button', { name: 'Remove conversation', exact: true }).click()
  await expect(panel.getByRole('list', { name: 'Conversation messages' })).toHaveCount(0)
})
