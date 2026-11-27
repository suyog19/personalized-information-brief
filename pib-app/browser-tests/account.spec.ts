import { expect, test } from '@playwright/test'
import type { Page } from '@playwright/test'
import { brief, BRIEF, runView, TRK } from './mock-api'

const knowledge = '/api/v1/knowledge'
const tracking = `/api/v1/tracking/${TRK}`
const alice = 'alice@example.test'
const bob = 'bob@example.test'
const invited = 'Make your experience more personal'
const empty = "You haven't saved any personal knowledge yet."
const savedText = 'Prefers short summaries for city reports.'
const revisedText = 'Prefers detailed summaries for city reports.'
const state = () => ({
  generation: 0, revision: 0, learning: false, use: false,
  narratives: [] as { id: string; version: number; prose: string; basis: string; applicability: string }[],
})

async function accountApi(page: Page) {
  const accounts = new Map([[alice, state()], [bob, state()]])
  const writes: { path: string; etag?: string }[] = []
  let version = 1
  let requestState = 'saved'
  let polls = 0
  let correction = ''
  await page.route(url => url.pathname === '/me' || url.pathname.startsWith('/auth/') || url.pathname.startsWith('/api/'), async route => {
    const req = route.request()
    const path = decodeURIComponent(new URL(req.url()).pathname)
    const json = (body: unknown, status = 200, headers: Record<string, string> = {}) =>
      route.fulfill({ json: body, status, headers })
    if (path === '/auth/local/login') return json({ accessToken: req.postDataJSON().emailId })
    const owner = req.headers().authorization?.replace(/^Bearer /, '') ?? ''
    const account = accounts.get(owner)
    if (!account) return json({}, 401)
    if (path === '/auth/logout') return json({})
    if (path === '/me') return json({ user: { emailId: owner, status: 'ACTIVE', roles: ['USER', 'ADMIN'] } })
    if (path === '/api/v1/capabilities') return json({ research_workbench: false })
    if (req.method() === 'POST') writes.push({ path, etag: req.headers()['if-match'] })
    const view = () => ({
      status: account.narratives.length ? 'AVAILABLE' : 'EMPTY', generation: account.generation, narratives: account.narratives,
      controls: { learning_enabled: account.learning, personalization_enabled: account.use, revision: account.revision },
    })
    if (path === knowledge) return json(view())
    if (path === `${knowledge}/corrections/fixture`) {
      if (polls++ === 0) return json({ id: 'fixture', status: 'RUNNING' })
      account.narratives = [{
        id: 'narrative-one', version: account.narratives.length ? 2 : 1,
        prose: correction.includes('My correction:') ? revisedText : savedText,
        applicability: 'City reports', basis: 'EXPLICIT',
      }]
      account.generation++
      return json({ id: 'fixture', status: 'COMPLETED', outcome: 'COMMITTED' })
    }
    if (path.startsWith(`${knowledge}/`)) {
      const body = req.postDataJSON()
      expect(body.idempotency_key).toBeTruthy()
      if (body.expected_generation !== account.generation) return json({}, 409)
      if (path.endsWith('/corrections')) {
        correction = body.statement
        polls = 0
        return json({ id: 'fixture', status: 'QUEUED' }, 202)
      }
      account.generation++
      if (path.endsWith('/controls')) {
        account.learning = body.learning_enabled; account.use = body.personalization_enabled; account.revision++
        return json(view())
      }
      account.narratives = path.endsWith('/clear') ? [] : account.narratives.filter(n => n.id !== body.narrative_id)
      return json({ knowledge: view(), deletion: {} })
    }
    if (path === '/api/v1/tracking') return json({ items: owner === alice ? [{ id: TRK, state: 'saved', title: 'City transit report' }] : [] })
    if (owner !== alice) return json({}, 404)
    if (path === tracking) return json({
      id: TRK, state: requestState, title: version === 1 ? 'City transit report' : 'City transit report for commuters',
      description: version === 1 ? 'Compare city transit networks.' : 'Compare commuter transit in Portland.',
      question: requestState === 'needs_input' ? { id: 'region', text: 'Which city should PIB focus on?', options: [], allow_text: true } : undefined,
    }, 200, { etag: `"${version}"` })
    if (path === `${tracking}/changes`) {
      if (req.headers()['if-match'] !== `"${version}"`) return json({}, 409)
      version++; requestState = 'needs_input'
      return json({ id: TRK, state: requestState }, 202)
    }
    if (path === `${tracking}/responses`) { requestState = 'saved'; return json({ id: TRK, state: requestState }, 202) }
    if (path === `${tracking}/research`) return json({
      available: true, source_selection: true, briefs_available: true,
      run: version === 1 ? runView({ events: [] }) : runView({ status: 'SUPERSEDED', final_brief_status: undefined, observations: [], briefing: null, events: [] }),
    })
    if (path === `${tracking}/briefs`) return json({ briefs: [{ ...brief, current_need: version === 1 }], next_cursor: null })
    if (path === `${tracking}/briefs/${BRIEF}`) return json({ ...brief, current_need: version === 1 })
    if (path === `${tracking}/monitoring`) return json({ status: 'NOT_MONITORED', reason: 'Monitoring is inactive.', next_investigation: null, history: [] })
    return json({}, 404)
  })
  return writes
}

async function signIn(page: Page, email = alice) {
  await page.getByLabel('Email').fill(email)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('button', { name: 'Sign out' })).toBeVisible()
}

test('consent, independent controls, knowledge review, cleanup and owner routes', async ({ page, baseURL }, info) => {
  const writes = await accountApi(page)
  await page.goto('./')
  const fullBrand = page.getByRole('link', { name: 'Personalized Information Brief', exact: true })
  await expect(fullBrand).toBeVisible()
  const favicon = new URL('favicon.png', baseURL)
  await expect(page.locator('link[rel="icon"]')).toHaveAttribute('href', favicon.pathname)
  const icon = await page.request.get(favicon.href)
  expect(icon.ok()).toBe(true)
  expect(icon.headers()['content-type']).toContain('image/png')
  await signIn(page)
  await expect(page.getByRole('link', { name: 'PIB', exact: true })).toBeVisible()
  await expect(fullBrand).toHaveCount(0)
  await expect(page.getByRole('heading', { name: invited })).toBeVisible()
  await page.screenshot({ path: info.outputPath('my-requests.png'), fullPage: true })
  await page.getByRole('button', { name: 'Enable personalization' }).click()
  await expect(page.getByRole('heading', { name: invited })).toHaveCount(0)
  const link = page.getByRole('link', { name: 'My knowledge' })
  await expect(link).toHaveAttribute('href', new URL('knowledge', baseURL).pathname)
  await link.click()
  await expect(page).toHaveURL(new URL('knowledge', baseURL).href)
  const learn = page.getByRole('switch', { name: 'Learn from conversations' })
  const use = page.getByRole('switch', { name: 'Use my knowledge' })
  await expect(learn).toBeChecked()
  await expect(use).toBeChecked()
  await learn.click()
  await expect(learn).not.toBeChecked()
  await expect(use).toBeChecked()
  await expect(page.getByText(empty)).toBeVisible()
  await page.getByRole('button', { name: 'Add information' }).click()
  await page.getByLabel('What would you like PIB to know about you?').fill('I prefer short summaries for city reports.')
  await page.getByRole('button', { name: 'Review information' }).click()
  await expect(page.getByText(/Reviewing your information/)).toBeVisible()
  await expect(page.getByText(savedText)).toBeVisible()
  await expect(page.getByText(/Based on what you said.*City reports/)).toBeVisible()
  await page.screenshot({ path: info.outputPath('my-knowledge.png'), fullPage: true })

  await page.goBack()
  await expect(page.getByRole('heading', { name: 'Your requests' })).toBeVisible()
  await page.goForward()
  await expect(page.getByText(savedText)).toBeVisible()
  const assetErrors: string[] = []
  page.on('response', response => {
    if (response.status() >= 400 && ['script', 'stylesheet'].includes(response.request().resourceType())) assetErrors.push(response.url())
  })
  await page.reload()
  await expect(page.getByText(savedText)).toHaveCount(0)
  await signIn(page)
  await expect(page.getByText(savedText)).toBeVisible()
  await expect(use).toBeChecked()
  expect(assetErrors).toEqual([])
  await page.getByRole('button', { name: 'Correct' }).click()
  await page.getByLabel('What should PIB understand instead?').fill('I prefer details now.')
  await page.getByRole('button', { name: 'Review correction' }).click()
  await expect(page.getByText(revisedText)).toBeVisible()
  await page.getByRole('button', { name: 'Delete', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Delete this knowledge item?' })).toBeVisible()
  await page.getByRole('button', { name: 'Keep knowledge' }).click()
  expect(writes.some(w => w.path.endsWith('/delete'))).toBe(false)
  await page.getByRole('button', { name: 'Delete', exact: true }).click()
  await page.getByRole('button', { name: 'Confirm deletion' }).click()
  await expect(page.getByText(empty)).toBeVisible()
  await page.getByRole('button', { name: 'Add information' }).click()
  await page.getByLabel('What would you like PIB to know about you?').fill('I still prefer short reports.')
  await page.getByRole('button', { name: 'Review information' }).click()
  await page.getByRole('button', { name: 'Clear all knowledge' }).click()
  await page.getByRole('button', { name: 'Confirm clear all' }).click()
  await expect(page.getByText(empty)).toBeVisible()
  await expect(use).toBeChecked()
  await page.getByRole('button', { name: 'Sign out' }).click()
  await expect(page.getByRole('heading', { name: 'My knowledge' })).toHaveCount(0)
  await expect(page).toHaveURL(baseURL!)
  await signIn(page, bob)
  await page.getByRole('button', { name: 'Not now' }).click()
  await expect(page.getByRole('heading', { name: invited })).toHaveCount(0)
  await page.getByRole('link', { name: 'My knowledge' }).click()
  await expect(page.getByText(empty)).toBeVisible()
  await expect(use).not.toBeChecked()
})

test('saved edit uses the current ETag, reuses clarification and keeps the earlier brief in history', async ({ page, baseURL }, info) => {
  const writes = await accountApi(page)
  const settings = `r/${TRK}?tab=settings`
  await page.goto(settings)
  await signIn(page)
  await expect(page).toHaveURL(new URL(settings, baseURL).href)
  await page.getByRole('button', { name: 'Edit intent' }).click()
  await page.getByLabel(/Describe the change/).fill('Include commuter transit for Portland.')
  await expect(page.getByText('Compare city transit networks.')).toBeVisible()
  await page.screenshot({ path: info.outputPath('edit-intent.png'), fullPage: true })
  await page.getByRole('button', { name: 'Save changes' }).click()
  await expect(page.getByRole('heading', { name: 'Which city should PIB focus on?' })).toBeVisible()
  await page.getByLabel('Your answer').fill('Portland, Oregon.')
  await page.getByRole('button', { name: 'Continue' }).click()
  await expect(page.getByText('Compare commuter transit in Portland.')).toBeVisible()
  await expect(page.getByText('Intent updated.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Research now' })).toBeVisible()
  await page.getByRole('tab', { name: 'Brief', exact: true }).click()
  await expect(page.getByText('This research belongs to an earlier version of the request.')).toBeVisible()
  await expect(page.getByLabel('Published brief')).toHaveCount(0)
  await page.getByText('Published briefs (1)').click()
  await page.getByRole('button', { name: 'Synthetic brief' }).click()
  await expect(page.getByLabel('Published brief')).toContainText(/Earlier version of this need/i)
  await page.getByRole('tab', { name: 'Run analysis' }).click()
  await expect(page.getByText('Research from an earlier intent version')).toBeVisible()
  expect(writes).toEqual([{ path: `${tracking}/changes`, etag: '"1"' }, { path: `${tracking}/responses`, etag: undefined }])
  await page.getByRole('button', { name: 'Sign out' }).click()
  await page.goto(settings)
  await signIn(page, bob)
  await expect(page.getByText('This is no longer available.')).toBeVisible()
  await expect(page.getByText('Compare commuter transit in Portland.')).toHaveCount(0)
})
