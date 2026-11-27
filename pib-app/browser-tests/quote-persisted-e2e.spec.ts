import { expect, test, type Page } from '@playwright/test'

const scenario = process.env.PIB_BROWSER_SCENARIO
if (scenario !== undefined && !['quote-partial', 'isolation-partial'].includes(scenario))
  throw new Error(`Unsupported PIB_BROWSER_SCENARIO: ${scenario}`)
const origin = process.env.PIB_BROWSER_FIXTURE_ORIGIN
if (
  scenario !== undefined &&
  !['https://localhost:18766', 'https://pib143-integration-runner:18766'].includes(origin || '')
)
  throw new Error('The synthetic browser test requires an explicit isolated HTTPS fixture origin')

const hasCredential = (value: string) => /sj_sess_|accessToken|refreshToken|Bearer /i.test(value)

// response fires at headers, before the body completes. A canceled bootstrap
// /me must not leave a body read waiting until teardown. Inspect every completed
// auth request instead, and fail separately if any completed body is unreadable.
export function observeAuthBodies(page: Page) {
  const state = {
    pending: 0,
    unreadable: 0,
    cacheable: 0,
    canceled: 0,
    failed: 0,
    credentialExposed: false,
    inspected: { otpRequest: 0, otpVerify: 0, me: 0 }
  }
  page.on('requestfailed', (request) => {
    const path = new URL(request.url()).pathname
    if (!path.startsWith('/browser/auth/') && path !== '/browser/me') return
    if (/abort|cancel/i.test(request.failure()?.errorText || '')) state.canceled++
    else state.failed++
  })
  page.on('requestfinished', (request) => {
    const path = new URL(request.url()).pathname
    if (!path.startsWith('/browser/auth/') && path !== '/browser/me') return
    state.pending++
    void (async () => {
      try {
        const response = await request.response()
        if (!response) throw new Error('Completed auth request has no response')
        const cacheControl = response.headers()['cache-control'] || ''
        if (!cacheControl.split(',').some((part) => part.trim().toLowerCase() === 'no-store'))
          state.cacheable++
        const exposed = hasCredential(await response.text())
        state.credentialExposed ||= exposed
        if (response.ok()) {
          if (path === '/browser/auth/otp/request') state.inspected.otpRequest++
          if (path === '/browser/auth/otp/verify') state.inspected.otpVerify++
          if (path === '/browser/me') state.inspected.me++
        }
      } catch {
        state.unreadable++
      } finally {
        state.pending--
      }
    })()
  })
  return state
}

// Synthetic identity and scripted providers; Product API, Dapr, and PostgreSQL
// are real disposable fixtures. No HTTP routes are intercepted by this test.
test('qualified quote recovery persists and appears truthfully in public PIB application', async ({
  page
}) => {
  test.skip(scenario === undefined, 'Requires an explicitly configured isolated Product API fixture')
  test.setTimeout(120_000)
  const researchStarts: string[] = []
  const creates: string[] = []
  const otpRequests: string[] = []
  const otpVerifications: string[] = []
  const authBodies = observeAuthBodies(page)
  let credentialExposed = false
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
  await page.getByLabel('Email', { exact: true }).fill('fixture@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  await page.getByLabel('Your question or information need').fill('direct')
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByRole('tab', { name: 'Request & settings' })).toBeVisible({
    timeout: 60_000
  })
  const savedUrl = page.url()
  await expect(page.getByRole('button', { name: 'Research now' })).toBeEnabled()
  await page.getByRole('button', { name: 'Research now' }).click()
  await page.getByRole('button', { name: 'Yes, start research' }).click()
  await expect.poll(() => terminalRuns.length, { timeout: 90_000 }).toBeGreaterThan(0)
  await page.getByText('Research result', { exact: true }).click()
  await expect(page.getByText('Partial result', { exact: true })).toBeVisible()
  await expect(page.getByText('Unresolved requirements')).toBeVisible()
  expect(researchStarts).toHaveLength(1)
  await expect.poll(() => terminalRuns.length).toBeGreaterThan(0)
  const firstRun = terminalRuns[0]
  if (scenario === 'isolation-partial') {
    expect(terminalLimitations).toContain(isolationLimitation)
    await expect(page.getByRole('heading', { name: 'Limitations' })).toBeVisible()
    await expect(page.getByText(isolationLimitation, { exact: true }).first()).toBeVisible()
  }
  expect(creates).toHaveLength(1)
  expect(otpRequests).toHaveLength(1)
  expect(otpVerifications).toHaveLength(1)
  await inspectStorage()
  await expect.poll(() => authBodies.pending).toBe(0)
  const inspectedMeBeforeReload = authBodies.inspected.me
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Sign in' })).toHaveCount(0)
  await expect(page).toHaveURL(savedUrl)
  await page.getByText('Research result', { exact: true }).click()
  await expect(page.getByText('Partial result', { exact: true })).toBeVisible()
  await expect.poll(() => authBodies.inspected.me).toBeGreaterThan(inspectedMeBeforeReload)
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
  await expect.poll(() => authBodies.pending, {
    message: 'Completed auth response bodies must finish inspection'
  }).toBe(0)
  console.info('Auth body inspection counts:', JSON.stringify(authBodies))
  expect(authBodies.unreadable, 'Completed auth response bodies must be readable').toBe(0)
  expect(authBodies.cacheable, 'Completed auth responses must enforce no-store').toBe(0)
  expect(authBodies.failed, 'Auth requests must not fail except canceled navigation requests').toBe(0)
  expect(authBodies.inspected.otpRequest, 'OTP request body must be inspected').toBe(1)
  expect(authBodies.inspected.otpVerify, 'OTP verify body must be inspected').toBe(1)
  expect(authBodies.inspected.me, 'Restored session body must be inspected')
    .toBeGreaterThan(inspectedMeBeforeReload)
  expect(authBodies.credentialExposed, 'Completed auth bodies must not expose credentials').toBe(false)
  expect(credentialExposed, 'Browser auth responses/requests must not expose credentials').toBe(false)
})
