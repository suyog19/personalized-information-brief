import { test, expect, type Page } from '@playwright/test'
const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
const saved = {
  id,
  state: 'saved',
  title: 'Balcony vegetables',
  description: 'Compare vegetables for a sunny balcony.',
  details: [{ key: 'scope', label: 'Scope', value: 'A sunny balcony' }],
  unresolved_information: ['Container size is unspecified']
}
const question = {
  id: 'q-current',
  text: 'Which vegetables interest you?',
  options: [
    { id: 'herbs', label: 'Herbs' },
    { id: 'tomatoes', label: 'Tomatoes' }
  ],
  multiple: false,
  allow_text: true,
  allow_skip: true
}
async function fixture(
  page: Page,
  options: {
    status?: number
    lost?: boolean
    slow?: boolean
    question?: typeof question
    pending?: boolean
    captureError?: boolean
  } = {}
) {
  const writes: { path: string; body: unknown }[] = [],
    unexpected: string[] = []
  let state = 'working',
    reads = 0,
    denied = 0
  let authenticated = false
  await page.route('**/*', async (route) => {
    const url = new URL(route.request().url()),
      path = url.pathname.replace(/^\/browser(?=\/)/, ''),
      method = route.request().method()
    if (url.origin !== new URL(test.info().project.use.baseURL!).origin) {
      unexpected.push(url.origin)
      await route.abort()
      return
    }
    if (
      !path.startsWith('/api') &&
      !path.startsWith('/auth') &&
      path !== '/me'
    ) {
      await route.continue()
      return
    }
    if (method === 'POST')
      writes.push({ path, body: route.request().postDataJSON() })
    let body: unknown = {},
      status = 200
    if (path === '/auth/otp/request') body = {}
    else if (path === '/auth/logout') { authenticated = false; body = {} }
    else if (path === '/auth/otp/verify') { authenticated = true; body = { user: { emailId: 'owner@example.test', status: 'ACTIVE', roles: ['USER'] }, session: { expiresAt: '2099-01-01T00:00:00Z' } } }
    else if (path === '/me') {
      status = authenticated ? 200 : 401
      body = authenticated ? { user: { emailId: 'owner@example.test', status: 'ACTIVE', roles: ['USER'] }, session: { expiresAt: '2099-01-01T00:00:00Z' } } : {}
    }
    else if (path === '/api/v1/tracking' && method === 'GET')
      body = { items: reads ? [saved] : [] }
    else if (path === '/api/v1/tracking' && method === 'POST') {
      if (options.slow) await new Promise((resolve) => setTimeout(resolve, 500))
      if (options.lost) {
        reads++
        await route.abort()
        return
      }
      status = 202
      body = { id, state: 'working' }
    } else if (path === `/api/v1/tracking/${id}`) {
      reads++
      if (denied || options.status) {
        status = denied || options.status!
        body = { error: { message: 'PRIVATE BACKEND DETAILS' } }
      } else {
        if (state === 'working' && reads > 1 && !options.pending)
          state = options.captureError ? 'error' : 'needs_input'
        body =
          state === 'saved'
            ? saved
            : {
                id,
                state,
                ...(state === 'needs_input'
                  ? { question: options.question || question }
                  : {})
              }
      }
    } else if (path === `/api/v1/tracking/${id}/research`) {
      body = { available: false, run: null }
    } else if (path === `/api/v1/tracking/${id}/briefs`) {
      body = { briefs: [], next_cursor: null }
    } else if (path === `/api/v1/tracking/${id}/responses`) {
      state = 'saved'
      body = { id, state: 'working' }
      status = 202
    } else {
      unexpected.push(path)
      status = 404
    }
    await route.fulfill({
      status,
      contentType: 'application/json',
      body: JSON.stringify(body)
    })
  })
  return {
    writes,
    unexpected,
    deny: (status: number) => {
      denied = status
    },
    setSaved: () => {
      state = 'saved'
    }
  }
}
async function login(page: Page) {
  if (await page.getByRole('button', { name: 'Sign in', exact: true }).count())
    await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('owner@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
}
test('capture exactly once, clarify same resource, review, back/forward, session restoration and sign-out', async ({
  page
}) => {
  const f = await fixture(page, { slow: true })
  await page.goto('/')
  await login(page)
  await expect(
    page.getByRole('heading', { name: 'Home', exact: true })
  ).toBeVisible()
  await page.getByRole('link', { name: 'Ask a question', exact: true }).click()
  await page
    .getByLabel('Your information need')
    .fill('Compare vegetables for my sunny balcony.')
  await page.getByRole('button', { name: 'Save my request' }).dblclick()
  await expect(page).toHaveURL(new RegExp(`/following/${id}$`))
  await expect(page.getByRole('heading', { name: question.text })).toBeVisible()
  await page.getByRole('button', { name: 'Herbs', exact: true }).click()
  await expect(
    page.getByRole('heading', { name: 'What PIB understood' })
  ).toBeVisible()
  await expect(page.getByText('Container size is unspecified')).toBeVisible()
  expect(f.writes.filter((w) => w.path === '/api/v1/tracking')).toHaveLength(1)
  expect(f.writes.find((w) => w.path.endsWith('/responses'))?.body).toEqual({
    question_id: 'q-current',
    option_id: 'herbs'
  })
  await page.getByRole('link', { name: 'Back to Home' }).click()
  await page.goBack()
  await expect(
    page.getByRole('heading', { name: 'What PIB understood' })
  ).toBeVisible()
  await page.goForward()
  await expect(
    page.getByRole('heading', { name: 'Home', exact: true })
  ).toBeVisible()
  await page.getByRole('link', { name: /Balcony vegetables/ }).click()
  await page.reload()
  await expect(page.getByRole('heading', { name: 'What PIB understood' })).toBeVisible()
  expect(
    await page.evaluate(() =>
      JSON.stringify([
        Object.entries(localStorage),
        Object.entries(sessionStorage)
      ])
    )
  ).not.toContain('synthetic-browser-token')
  await page.getByRole('button', { name: 'Sign out', exact: true }).click()
  await page.goBack()
  await expect(
    page.getByText('Compare vegetables for a sunny balcony.', { exact: true })
  ).toHaveCount(0)
  expect(f.writes.filter((w) => w.path === '/api/v1/tracking')).toHaveLength(1)
  expect(f.unexpected).toEqual([])
})
test('lost creation acknowledgement survives reload and requires checking saved requests before any separate create', async ({
  page
}) => {
  const f = await fixture(page, { lost: true })
  await page.goto('/new')
  await login(page)
  await page.getByLabel('Your information need').fill('A synthetic question')
  await page.getByRole('button', { name: 'Save my request' }).click()
  await expect(
    page.getByRole('heading', {
      name: 'Check your saved requests before creating another'
    })
  ).toBeVisible()
  await expect(
    page.getByRole('button', { name: 'Save my request' })
  ).toBeDisabled()
  await page.reload()
  await expect(
    page.getByRole('button', { name: 'Save my request' })
  ).toBeDisabled()
  await page
    .getByRole('link', { name: 'Check saved requests', exact: true })
    .click()
  await page.getByRole('link', { name: /Balcony vegetables/ }).click()
  expect(f.writes.filter((w) => w.path === '/api/v1/tracking')).toHaveLength(1)
  expect(f.unexpected).toEqual([])
})
for (const status of [401, 403, 404, 409, 429, 500, 503])
  test(`protected read ${status} remains bounded and does not replay create`, async ({
    page
  }) => {
    const f = await fixture(page, { status })
    await page.goto(`/following/${id}`)
    await login(page)
    await expect(page.getByRole('alert')).toBeVisible()
    await expect(page.getByText('PRIVATE BACKEND DETAILS')).toHaveCount(0)
    await expect(
      page.getByText('Compare vegetables for a sunny balcony.', { exact: true })
    ).toHaveCount(0)
    expect(f.writes.filter((w) => w.path === '/api/v1/tracking')).toHaveLength(
      0
    )
    expect(f.unexpected).toEqual([])
  })
test('permission removal clears the protected review on revalidation', async ({
  page
}) => {
  const f = await fixture(page)
  f.setSaved()
  await page.goto(`/following/${id}`)
  await login(page)
  await expect(
    page.getByRole('heading', { name: 'What PIB understood' })
  ).toBeVisible()
  f.deny(403)
  await page.evaluate(() => dispatchEvent(new Event('focus')))
  await expect(page.getByRole('alert')).toContainText('Access is unavailable')
  await expect(
    page.getByText('Compare vegetables for a sunny balcony.', { exact: true })
  ).toHaveCount(0)
})
for (const width of [320, 360, 1440])
  test(`Option A shell and saved review reflow at ${width}px with keyboard navigation`, async ({
    page
  }) => {
    const f = await fixture(page)
    f.setSaved()
    await page.setViewportSize({ width, height: 900 })
    await page.goto('/')
    await expect(page.locator('.collage article')).toHaveCount(8)
    await page.keyboard.press('Tab')
    await expect(
      page.getByRole('link', { name: 'Skip to content' })
    ).toBeFocused()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('main')).toBeFocused()
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth
      )
    ).toBe(true)
    await page.screenshot({
      path: `test-results/landing-${width}.png`,
      fullPage: true
    })
    await page.goto(`/following/${id}`)
    await login(page)
    await expect(
      page.getByRole('heading', { name: 'What PIB understood' })
    ).toBeVisible()
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth
      )
    ).toBe(true)
    await page.screenshot({
      path: `test-results/saved-${width}.png`,
      fullPage: true
    })
    expect(f.unexpected).toEqual([])
  })
for (const kind of ['multiple', 'text', 'skip', 'required-choice'])
  test(`backend clarification controls: ${kind}`, async ({ page }) => {
    const q = {
      ...question,
      multiple: kind === 'multiple',
      allow_text: kind === 'text',
      allow_skip: kind === 'skip'
    }
    const f = await fixture(page, { question: q })
    await page.goto(`/following/${id}`)
    await login(page)
    await expect(page.getByRole('heading', { name: q.text })).toBeVisible()
    await expect(page.getByLabel('Your answer in your own words')).toHaveCount(
      q.allow_text ? 1 : 0
    )
    await expect(
      page.getByRole('button', { name: 'Skip for now' })
    ).toHaveCount(q.allow_skip ? 1 : 0)
    let answer: unknown
    if (kind === 'multiple') {
      await page.getByLabel('Herbs', { exact: true }).check()
      await page.getByLabel('Tomatoes', { exact: true }).check()
      await page.getByRole('button', { name: 'Continue with selected' }).click()
      answer = { question_id: q.id, option_ids: ['herbs', 'tomatoes'] }
    } else if (kind === 'text') {
      await page
        .getByLabel('Your answer in your own words')
        .fill('Keep my exact wording.')
      await page.getByRole('button', { name: 'Send answer' }).click()
      answer = { question_id: q.id, message: 'Keep my exact wording.' }
    } else if (kind === 'skip') {
      await page.getByRole('button', { name: 'Skip for now' }).click()
      answer = { question_id: q.id, skip: true }
    } else {
      await page.getByRole('button', { name: 'Tomatoes', exact: true }).click()
      answer = { question_id: q.id, option_id: 'tomatoes' }
    }
    await expect(
      page.getByRole('heading', { name: 'What PIB understood' })
    ).toBeVisible()
    expect(
      f.writes.filter((w) => w.path.endsWith('/responses')).map((w) => w.body)
    ).toEqual([answer])
    expect(f.unexpected).toEqual([])
  })
test('a slow working resource remains working and never starts a second capture', async ({
  page
}) => {
  const f = await fixture(page, { pending: true })
  await page.goto(`/following/${id}`)
  await login(page)
  await expect(
    page.getByRole('heading', { name: 'Working on your request' })
  ).toBeVisible()
  await page.waitForTimeout(1800)
  await expect(
    page.getByRole('heading', { name: 'Working on your request' })
  ).toBeVisible()
  expect(f.writes.filter((w) => w.path === '/api/v1/tracking')).toHaveLength(0)
})
test('a backend capture error is not presented as a saved request or automatic retry', async ({
  page
}) => {
  const f = await fixture(page, { captureError: true })
  await page.goto(`/following/${id}`)
  await login(page)
  await expect(
    page.getByRole('heading', { name: 'This request could not be saved' })
  ).toBeVisible()
  expect(f.writes.filter((w) => w.path === '/api/v1/tracking')).toHaveLength(0)
})
test('temporary /me failure reuses the verified session without replaying a one-time code', async ({
  page
}) => {
  const f = await fixture(page)
  let first = true
  await page.route('**/me', async (route) => {
    if (first && f.writes.some((w) => w.path === '/auth/otp/verify')) {
      first = false
      await route.fulfill({ status: 503, body: '{}' })
    } else await route.fallback()
  })
  await page.goto('/')
  await login(page)
  await expect(page.getByRole('alert')).toBeVisible()
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  await expect(
    page.getByRole('heading', { name: 'Home', exact: true })
  ).toBeVisible()
  expect(f.writes.filter((w) => w.path === '/auth/otp/verify')).toHaveLength(1)
})
