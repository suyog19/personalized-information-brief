import { test, expect, type Page } from '@playwright/test'
const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
  runId = 'res_bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb'
const briefId = 'brf_cccccccccccccccccccccccccccccccc',
  olderId = 'brf_dddddddddddddddddddddddddddddddd'
const saved = {
  id,
  state: 'saved',
  title: 'Synthetic topic',
  description: 'A synthetic information need.'
}
const header = {
  brief_id: briefId,
  title: 'A retained published brief',
  published_at: '2026-11-01T12:00:00Z',
  evidence_cutoff: '2026-11-01T10:00:00Z',
  retention_until: '2099-01-01T00:00:00Z',
  need_version: 1,
  current_need: true,
  assessment: 'PARTIAL'
}
const brief = {
  ...header,
  content: {
    title: header.title,
    summary: {
      text: 'A qualified supported summary.',
      finding_refs: ['f:one']
    },
    findings: [
      {
        finding_ref: 'f:one',
        text: 'The supported finding.',
        citation_observation_refs: ['o:one']
      }
    ],
    explanation: [
      { text: 'Additional supported context.', finding_refs: ['f:one'] }
    ],
    uncertainties: ['An uncertainty remains.'],
    limitations: ['Limited evidence window.'],
    unresolved_requirements: ['A requirement remains unmet.']
  },
  sources: [
    {
      observation_ref: 'o:one',
      source_url: 'https://example.test/report',
      source_title: 'Original report',
      retrieved_at: header.evidence_cutoff,
      attribution_notice: 'Synthetic attribution',
      license_url: 'https://example.test/license',
      source_mapping_url: 'javascript:alert(1)'
    }
  ]
}
const run = (status = 'COMPLETED', extra: object = {}) => ({
  run_id: runId,
  status,
  publication: {
    eligible: false,
    disposition: 'WITHHELD',
    reason: 'Independent review withheld publication.'
  },
  final_brief_status: 'WITHHELD',
  outcome: {
    assessment: 'PARTIAL',
    unmet_requirements: ['A research requirement remains unmet.'],
    limitations: ['Research evidence is limited.']
  },
  ...extra
})
async function fixture(
  page: Page,
  options: {
    available?: boolean
    run?: ReturnType<typeof run> | null
    published?: boolean
    emptyPage?: boolean
    exactStatus?: number
    commandStatus?: number
    lost?: boolean
    noEtag?: boolean
  } = {}
) {
  let current = options.run ?? null,
    denied = options.exactStatus || 0
  const writes: { path: string; body: unknown; etag?: string }[] = [],
    unexpected: string[] = [],
    reads: string[] = []
  await page.route('**/*', async (route) => {
    const url = new URL(route.request().url()),
      path = url.pathname,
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
      writes.push({
        path,
        body: route.request().postDataJSON(),
        etag: route.request().headers()['if-match']
      })
    else reads.push(path + url.search)
    let body: unknown = {},
      status = 200
    const headers: Record<string, string> = {}
    if (path === '/auth/otp/request' || path === '/auth/logout') body = {}
    else if (path === '/auth/otp/verify')
      body = { accessToken: 'synthetic-fixture-token' }
    else if (path === '/me')
      body = {
        user: {
          emailId: 'fixture@example.test',
          roles: ['USER'],
          status: 'ACTIVE'
        }
      }
    else if (path === '/api/v1/tracking') body = { items: [saved] }
    else if (path === `/api/v1/tracking/${id}`) {
      body = saved
      if (!options.noEtag) headers.etag = '"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"'
    } else if (path === `/api/v1/tracking/${id}/research` && method === 'GET')
      body = {
        available: options.available ?? true,
        briefs_available: true,
        run: current
      }
    else if (
      path.startsWith(`/api/v1/tracking/${id}/research`) &&
      method === 'POST'
    ) {
      if (options.commandStatus) {
        status = options.commandStatus
        body = {}
      } else {
        current = run(path.endsWith('/cancel') ? 'CANCELLED' : 'QUEUED')
        if (options.lost) {
          await route.abort()
          return
        }
        status = 202
        body = current
      }
    } else if (path === `/api/v1/tracking/${id}/briefs`)
      body = {
        briefs:
          options.emptyPage && !url.search
            ? []
            : options.published
              ? [
                  {
                    ...header,
                    ...(url.search
                      ? {
                          brief_id: olderId,
                          title: 'Older brief',
                          current_need: false
                        }
                      : {})
                  }
                ]
              : [],
        next_cursor: options.emptyPage && !url.search ? briefId : null
      }
    else if (path.startsWith(`/api/v1/tracking/${id}/briefs/`)) {
      if (denied) status = denied
      else
        body = {
          ...brief,
          ...(path.endsWith(olderId)
            ? { brief_id: olderId, current_need: false }
            : {})
        }
    } else {
      unexpected.push(path)
      status = 404
    }
    await route.fulfill({
      status,
      contentType: 'application/json',
      headers,
      body: JSON.stringify(body)
    })
  })
  return {
    writes,
    reads,
    unexpected,
    deny: (status: number) => {
      denied = status
    }
  }
}
async function signIn(page: Page, path = `/following/${id}`) {
  await page.goto(path)
  await page.getByLabel('Email', { exact: true }).fill('fixture@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
}
test('Home preserves a saved request after research fails without claiming a research state or restarting it', async ({
  page
}) => {
  const f = await fixture(page, { run: run('FAILED') })
  await signIn(page)
  await expect(page.getByText('Research failed', { exact: true })).toBeVisible()
  const researchReads = () => f.reads.filter((path) => path.includes('/research'))
  const beforeHome = researchReads().length
  await page.getByRole('link', { name: 'Home', exact: true }).click()
  await expect(
    page.getByRole('heading', { name: 'Home', exact: true })
  ).toBeVisible()
  const savedRequest = page.getByRole('link', {
    name: /^Synthetic topic/
  })
  await expect(
    savedRequest.getByText('Saved request', { exact: true })
  ).toBeVisible()
  expect(researchReads()).toHaveLength(beforeHome)
  await savedRequest.click()
  await expect(page.getByText('Research failed', { exact: true })).toBeVisible()
  expect(f.writes.filter((write) => write.path.startsWith('/api'))).toEqual([])
  expect(f.unexpected).toEqual([])
})
test('opening research never starts it; deliberate duplicate click preserves If-Match and queued resource', async ({
  page
}) => {
  const f = await fixture(page)
  await signIn(page)
  await expect(page.getByText('Not researched yet.')).toBeVisible()
  expect(f.writes.filter((w) => w.path.includes('/research'))).toHaveLength(0)
  await page
    .getByRole('button', { name: 'Research now', exact: true })
    .dblclick()
  await expect(page.getByText('Research queued', { exact: true })).toBeVisible()
  expect(f.writes.filter((w) => w.path.includes('/research'))).toEqual([
    {
      path: `/api/v1/tracking/${id}/research`,
      body: {},
      etag: '"eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"'
    }
  ])
  expect(f.unexpected).toEqual([])
})
test('lost research acknowledgement requires explicit read recovery, never automatic command replay', async ({
  page
}) => {
  const f = await fixture(page, { lost: true })
  await signIn(page)
  await page.getByRole('button', { name: 'Research now', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText(
    'last action may have reached PIB'
  )
  await page
    .getByRole('button', { name: 'Refresh research', exact: true })
    .click()
  await expect(page.getByText('Research queued', { exact: true })).toBeVisible()
  expect(f.writes.filter((w) => w.path.includes('/research'))).toHaveLength(1)
})
test('cancel targets the current run, and only backend-eligible attempts expose retry', async ({
  page
}) => {
  const f = await fixture(page, { run: run('RUNNING') })
  await signIn(page)
  await page
    .getByRole('button', { name: 'Cancel research', exact: true })
    .click()
  await expect(
    page.getByText('Research cancelled', { exact: true })
  ).toBeVisible()
  expect(f.writes.find((w) => w.path.endsWith('/cancel'))).toEqual({
    path: `/api/v1/tracking/${id}/research/${runId}/cancel`,
    body: {},
    etag: undefined
  })
  await expect(
    page.getByRole('button', { name: 'Research again', exact: true })
  ).toHaveCount(0)
})
test('an eligible rerun binds the predecessor and saved version', async ({
  page
}) => {
  const f = await fixture(page, {
    run: run('FAILED', { rerun_eligible: true })
  })
  await signIn(page)
  await page
    .getByRole('button', { name: 'Research again', exact: true })
    .click()
  await expect(page.getByText('Research queued', { exact: true })).toBeVisible()
  expect(f.writes.find((w) => w.path.endsWith('/research'))?.body).toEqual({
    rerun_of: runId
  })
})
test('availability and missing ETag cannot become execution permission', async ({
  page
}) => {
  await fixture(page, { available: false })
  await signIn(page)
  await expect(page.getByText(/Starting research is unavailable/)).toBeVisible()
  await expect(
    page.getByRole('button', { name: 'Research now', exact: true })
  ).toHaveCount(0)
})
test('start is disabled without an authoritative ETag', async ({ page }) => {
  await fixture(page, { noEtag: true })
  await signIn(page)
  await expect(
    page.getByRole('button', { name: 'Research now', exact: true })
  ).toBeDisabled()
})
for (const status of [409, 429, 503])
  test(`research command ${status} preserves a truthful error and does not retry`, async ({
    page
  }) => {
    const f = await fixture(page, { commandStatus: status })
    await signIn(page)
    await page
      .getByRole('button', { name: 'Research now', exact: true })
      .click()
    await expect(page.getByRole('alert')).toBeVisible()
    expect(f.writes.filter((w) => w.path.includes('/research'))).toHaveLength(1)
    await expect(
      page.getByRole('button', { name: 'Research now', exact: true })
    ).toHaveCount(0)
  })
test('withheld and partial research never render a draft as a published brief', async ({
  page
}) => {
  await fixture(page, { run: run() })
  await signIn(page)
  await expect(page.getByText(/Partial result/)).toBeVisible()
  await expect(page.getByText(/Publication withheld/)).toBeVisible()
  await expect(
    page.getByText('No published briefs are currently available.')
  ).toBeVisible()
  await expect(
    page.getByRole('article', { name: 'Published brief', exact: true })
  ).toHaveCount(0)
})
test('published brief list and exact deep link preserve citations, qualifications and refresh/relogin', async ({
  page
}) => {
  await page.setViewportSize({ width: 360, height: 900 })
  const f = await fixture(page, { published: true, available: false })
  await signIn(page)
  await page.getByRole('link', { name: header.title, exact: true }).click()
  await expect(page).toHaveURL(new RegExp(`/briefs/${briefId}$`))
  await expect(
    page.getByRole('article', { name: 'Published brief', exact: true })
  ).toBeVisible()
  for (const text of [
    'A qualified supported summary.',
    'The supported finding.',
    'An uncertainty remains.',
    'Limited evidence window.',
    'A requirement remains unmet.',
    'Synthetic attribution'
  ])
    await expect(page.getByText(text, { exact: true })).toBeVisible()
  await expect(
    page.getByRole('link', { name: 'Original report', exact: true }).first()
  ).toHaveAttribute('href', 'https://example.test/report')
  await expect(page.locator('a[href^="javascript:"]')).toHaveCount(0)
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth
    )
  ).toBe(true)
  await page.screenshot({
    path: 'test-results/published-brief-360.png',
    fullPage: true
  })
  await page.reload()
  await expect(
    page.getByText('A qualified supported summary.', { exact: true })
  ).toHaveCount(0)
  await page.getByLabel('Email', { exact: true }).fill('fixture@example.test')
  await page.getByRole('button', { name: 'Send code', exact: true }).click()
  await page.getByLabel('Email code').fill('123456')
  await page.getByRole('button', { name: 'Verify code', exact: true }).click()
  await expect(
    page.getByText('A qualified supported summary.', { exact: true })
  ).toBeVisible()
  await page.getByRole('link', { name: 'Back to saved request' }).click()
  await page.goBack()
  await expect(
    page.getByText('A qualified supported summary.', { exact: true })
  ).toBeVisible()
  expect(
    f.reads.filter((p) => p.endsWith(`/briefs/${briefId}`)).length
  ).toBeGreaterThanOrEqual(2)
  expect(f.unexpected).toEqual([])
})
test('an empty authorized page with a cursor can reveal an older retained brief', async ({
  page
}) => {
  const f = await fixture(page, { published: true, emptyPage: true })
  await signIn(page)
  await expect(page.getByText(/No readable briefs on this page/)).toBeVisible()
  await page.getByRole('button', { name: 'Show older briefs' }).dblclick()
  await page.getByRole('link', { name: 'Older brief', exact: true }).click()
  await expect(
    page.getByText(
      'This brief answers an earlier version of your information need.'
    )
  ).toBeVisible()
  expect(f.reads.filter((path) => path.includes('?before='))).toEqual([
    `/api/v1/tracking/${id}/briefs?before=${briefId}`
  ])
})
for (const status of [401, 403, 404, 503])
  test(`exact brief read ${status} never exposes a retained preview`, async ({
    page
  }) => {
    await fixture(page, { exactStatus: status })
    await signIn(page, `/following/${id}/briefs/${briefId}`)
    await expect(page.getByRole('alert')).toBeVisible()
    await expect(
      page.getByText('A qualified supported summary.', { exact: true })
    ).toHaveCount(0)
  })
test('source-rights loss clears the visible published brief on focus revalidation', async ({
  page
}) => {
  await page.setViewportSize({ width: 320, height: 900 })
  const f = await fixture(page, { published: true })
  await signIn(page, `/following/${id}/briefs/${briefId}`)
  await expect(
    page.getByText('A qualified supported summary.', { exact: true })
  ).toBeVisible()
  f.deny(404)
  await page.evaluate(() => dispatchEvent(new Event('focus')))
  await expect(page.getByRole('alert')).toBeVisible()
  await expect(
    page.getByText('A qualified supported summary.', { exact: true })
  ).toHaveCount(0)
})
