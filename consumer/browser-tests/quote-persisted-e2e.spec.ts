import { expect, test } from '@playwright/test'

const scenario = process.env.PIB_BROWSER_SCENARIO
if (scenario !== undefined && !['quote-partial', 'isolation-partial'].includes(scenario))
  throw new Error(`Unsupported PIB_BROWSER_SCENARIO: ${scenario}`)
const origin = process.env.PIB_BROWSER_FIXTURE_ORIGIN
if (
  scenario !== undefined &&
  !['https://localhost:18766', 'https://pib143-integration-runner:18766'].includes(origin || '')
)
  throw new Error('The synthetic browser test requires an explicit isolated HTTPS fixture origin')

// Synthetic identity and scripted providers; Product API, Dapr, and PostgreSQL
// are real disposable fixtures. No HTTP routes are intercepted by this test.
test('qualified quote recovery persists and appears truthfully in consumer UI', async ({
  page
}) => {
  test.skip(scenario === undefined, 'Requires an explicitly configured isolated Product API fixture')
  test.setTimeout(120_000)
  const researchStarts: string[] = []
  const creates: string[] = []
  const otpRequests: string[] = []
  const otpVerifications: string[] = []
  const authChecks: Promise<void>[] = []
  let credentialExposed = false
  let restoredSessions = 0
  const hasCredential = (value: string) => /sj_sess_|accessToken|refreshToken|Bearer /i.test(value)
  const inspectStorage = async () => {
    const cookies = await page.context().cookies()
    const cookie = cookies.find((item) => item.name === '__Host-pib_session')
    expect(Boolean(cookie?.secure && cookie.httpOnly && cookie.sameSite === 'Strict'),
      'Session cookie must preserve production protections').toBe(true)
    const value = await page.evaluate(() => JSON.stringify({
      local: { ...localStorage }, session: { ...sessionStorage },
      cookie: document.cookie, url: location.href
    }))
    expect(hasCredential(value), 'Browser storage/URL must not expose credentials').toBe(false)
  }
  const terminalRuns: string[] = []
  const terminalLimitations: string[] = []
  const isolationLimitation =
    'Some source evidence was excluded because its quoted passage could not be verified. The remaining evidence requires independent review.'
  page.on('request', (request) => {
    const path = new URL(request.url()).pathname
    credentialExposed ||= hasCredential(request.url()) || hasCredential(request.headers()['authorization'] || '')
    if (request.method() === 'POST') {
      if (path === '/browser/api/v1/tracking') creates.push(path)
      if (path === '/browser/auth/otp/request') otpRequests.push(path)
      if (path === '/browser/auth/otp/verify') otpVerifications.push(path)
    }
    if (
      request.method() === 'POST' &&
      /\/api\/v1\/tracking\/trk_[a-f0-9]{32}\/research$/.test(
        new URL(request.url()).pathname
      )
    )
      researchStarts.push(request.url())
  })
  page.on('response', async (response) => {
    const path = new URL(response.url()).pathname
    if (path.startsWith('/browser/auth/') || path === '/browser/me') {
      authChecks.push((async () => {
        try {
          const exposed = hasCredential(await response.text())
          credentialExposed ||= exposed
          if (path === '/browser/me' && response.ok()) restoredSessions++
        } catch {
          credentialExposed = true
        }
      })())
    }
    if (
      response.request().method() !== 'GET' ||
      !/\/research$/.test(new URL(response.url()).pathname) ||
      !response.ok()
    )
      return
    try {
      const body = await response.json()
      if (body.run?.status === 'COMPLETED' && body.run?.outcome?.assessment === 'PARTIAL') {
        terminalRuns.push(body.run.run_id)
        if (!terminalLimitations.length)
          terminalLimitations.push(...body.run.outcome.limitations)
      }
    } catch {
      /* Ignore a cancelled poll; visible state remains authoritative. */
    }
  })
  await page.goto(origin || '/')
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  await page.getByLabel('Email', { exact: true }).fill('fixture@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  await page.getByRole('link', { name: 'Ask a question' }).click()
  await page.getByLabel('Your information need').fill('direct')
  await page.getByRole('button', { name: 'Save my request' }).click()
  await expect(page.getByRole('heading', { name: 'What PIB understood' })).toBeVisible({
    timeout: 60_000
  })
  const savedUrl = page.url()
  await expect(page.getByRole('button', { name: 'Research now' })).toBeEnabled()
  await page.getByRole('button', { name: 'Research now' }).click()
  await expect(page.getByText('Research completed', { exact: true })).toBeVisible({
    timeout: 90_000
  })
  await expect(page.getByText('Partial result: some questions remain.')).toBeVisible()
  await expect(page.getByText('Questions still unanswered')).toBeVisible()
  expect(researchStarts).toHaveLength(1)
  await expect.poll(() => terminalRuns.length).toBeGreaterThan(0)
  const firstRun = terminalRuns[0]
  if (scenario === 'isolation-partial') {
    expect(terminalLimitations).toContain(isolationLimitation)
    await expect(page.getByRole('heading', { name: 'Research limitations' })).toBeVisible()
    await expect(page.getByText(isolationLimitation, { exact: true }).first()).toBeVisible()
  }
  expect(creates).toHaveLength(1)
  expect(otpRequests).toHaveLength(1)
  expect(otpVerifications).toHaveLength(1)
  await inspectStorage()
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toHaveCount(0)
  await expect(page).toHaveURL(savedUrl)
  await expect(page.getByText('Partial result: some questions remain.')).toBeVisible()
  await expect.poll(() => restoredSessions).toBeGreaterThan(0)
  await expect(page.getByRole('heading', { name: 'Sign in' })).toHaveCount(0)
  if (scenario === 'isolation-partial')
    await expect(page.getByText(isolationLimitation, { exact: true }).first()).toBeVisible()
  await expect
    .poll(() => terminalRuns.filter((run) => run === firstRun).length)
    .toBeGreaterThan(1)
  expect(researchStarts).toHaveLength(1)
  expect(creates).toHaveLength(1)
  expect(otpRequests).toHaveLength(1)
  expect(otpVerifications).toHaveLength(1)
  expect(new Set(terminalRuns)).toEqual(new Set([firstRun]))
  await inspectStorage()
  await Promise.all(authChecks)
  expect(credentialExposed, 'Browser auth responses/requests must not expose credentials').toBe(false)
})
