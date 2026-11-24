import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from './App'
import { finalBriefFixture } from './brief-fixtures'
import { researchFixture } from './research-fixtures'

const identity = 'trk_' + '1'.repeat(32)
const originalScrollIntoView = Object.getOwnPropertyDescriptor(HTMLElement.prototype, 'scrollIntoView')
afterEach(() => {
  if (originalScrollIntoView) Object.defineProperty(HTMLElement.prototype, 'scrollIntoView', originalScrollIntoView)
  else Reflect.deleteProperty(HTMLElement.prototype, 'scrollIntoView')
})
const question = { id: 'q_' + '2'.repeat(64), text: 'Which city?', options: [{ id: 'pune', label: 'Pune' }, { id: 'mumbai', label: 'Mumbai' }], allow_text: true, allow_skip: false, multiple: false }
let responseState: unknown
let failKnowledge = false
let failKnowledgeAuth = false
let loginOrdinal = 0
let currentEmail = 'test@example.com'
let failLogin = false
let failCreate = false
let failMeOnce = false
let failPollAuth = false
let listed = false
let removed = false
let editClarifies = false
let failEdit = false
let researchResponse: Promise<Response> | undefined
let publishedAvailability: boolean | undefined
let calls: { path: string; body?: Record<string, unknown>; headers: Record<string, string> }[]
let libraryCapability = false

beforeEach(() => {
  history.replaceState(null, '', '/')
  responseState = { id: identity, state: 'needs_input', question }
  failKnowledge = false
  failKnowledgeAuth = false; loginOrdinal = 0; currentEmail = 'test@example.com'
  failLogin = false; failCreate = false; failMeOnce = false; failPollAuth = false; calls = []
  listed = false; removed = false; editClarifies = false
  failEdit = false
  researchResponse = undefined; publishedAvailability = undefined
  libraryCapability = false
  vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
    const body = init.body ? JSON.parse(init.body as string) : undefined
    calls.push({ path, body, headers: init.headers as Record<string, string> })
    let status = 200
    let value: unknown = {}
    if (path.endsWith('/research') && init.method === 'GET') {
      if (researchResponse) return researchResponse
      value = { available: false, run: { ...researchFixture, final_brief_status: 'PUBLISHED' }, briefs_available: publishedAvailability }
    }
    if (path.endsWith('/briefs')) value = { briefs: [finalBriefFixture], next_cursor: null }
    if (path === '/api/v1/capabilities') value = { research_workbench: false, ...(libraryCapability ? { library: true } : {}) }
    if (path === '/api/v1/library') value = { usage: { bytes: 0, byte_limit: 524288000, documents: 0, document_limit: 1000, file_byte_limit: 26214400 }, documents: [], collections: [] }
    if (path === '/api/v1/library/answers') value = { answers: [] }
    if (path.endsWith(finalBriefFixture.brief_id)) value = finalBriefFixture
    if (path.endsWith('/conversations')) value = { threads: [], execution_available: false }
    if (path === '/auth/otp/request') { status = 202; currentEmail = body.emailId }
    if (path === '/auth/otp/verify') {
      status = failLogin ? 401 : 200
      loginOrdinal++
      value = { accessToken: loginOrdinal === 1 ? 'test-only-token' : `test-only-token-${loginOrdinal}`, user: { emailId: currentEmail } }
    }
    if (path === '/api/v1/knowledge' && failKnowledge) status = 503
    if (path === '/api/v1/knowledge' && failKnowledgeAuth) status = 401
    if (path === '/api/v1/knowledge') value = { status: 'EMPTY', generation: 1, controls: { learning_enabled: false, personalization_enabled: false, revision: 1 } }
    if (path === '/me') {
      value = { user: { emailId: currentEmail, status: 'ACTIVE', roles: ['USER'] } }
      if (failMeOnce) { status = 503; failMeOnce = false }
    }
    if (path === '/api/v1/tracking') {
      status = failCreate ? 503 : 202
      value = { id: identity, state: 'working' }
      if (init.method === 'GET') { status = 200; value = { items: listed && !removed ? [{ id: identity, state: 'saved', title: 'Local theatre', summary: 'Follow Marathi theatre.', frequency_label: 'Weekly' }] : [] } }
    }
    if (path === `/api/v1/tracking/${identity}`) { value = responseState; if (failPollAuth) status = 401 }
    if (path.endsWith('/responses')) {
      listed = true
      responseState = { id: identity, state: 'saved', title: 'Local theatre', description: 'Marathi plays in Pune' }
      value = { id: identity, state: 'working' }
    }
    if (path.endsWith('/changes')) {
      if (failEdit) return new Response(JSON.stringify({ error: { code: 'CONFLICT' } }), { status: 409 })
      responseState = editClarifies ? { id: identity, state: 'needs_input', question: { ...question, id: 'q_' + '3'.repeat(64) } } :
        { id: identity, state: 'saved', title: 'Local theatre', description: 'Research breakthroughs weekly', frequency_label: 'Weekly' }
      value = { id: identity, state: 'working' }; status = 202
    }
    if (init.method === 'DELETE') { removed = true; return new Response(null, { status: 204 }) }
    if (removed && path === `/api/v1/tracking/${identity}`) status = 404
    return new Response(JSON.stringify(value), { status, headers: { ETag: '"' + 'a'.repeat(32) + '"' } })
  }))
})

async function login(email = 'test@example.com', alreadyOpen = false, heading = 'What would you like to follow?') {
  const user = userEvent.setup()
  if (!alreadyOpen) await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await user.clear(screen.getByLabelText('Email'))
  await user.type(screen.getByLabelText('Email'), email)
  await user.click(screen.getByRole('button', { name: 'Send code' }))
  await user.type(await screen.findByLabelText('Email code'), '123456')
  await user.click(screen.getByRole('button', { name: 'Verify code' }))
  await screen.findByRole('heading', { name: heading })
  return user
}

async function submit() {
  const user = await login()
  await user.type(screen.getByLabelText('Tell me what you’re interested in'), 'Follow Marathi plays near me')
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  return user
}

describe('local product journey', () => {
  it('clears an interrupted edit when leaving and reopening a request', async () => {
    history.replaceState(null, '', `/following/${identity}`)
    responseState = { id: identity, state: 'error', recovery: {
      version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision',
      run_id: 'run:synthetic', revision: 4, actions: ['edit_request'],
      draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:synthetic', revision: 4 }
    } }
    render(<App />)
    const user = await login('test@example.com', false, 'We couldn’t save this.')
    await user.click(screen.getByRole('button', { name: 'Edit retained request' }))
    await user.clear(screen.getByLabelText('Describe the change in your own words'))
    await user.type(screen.getByLabelText('Describe the change in your own words'), 'Unsaved wording from another visit')
    await user.click(screen.getByRole('link', { name: 'Things I follow' }))
    await screen.findByRole('heading', { name: 'What would you like to follow?' })
    await user.type(screen.getByLabelText('Tell me what you’re interested in'), 'A new request')
    await user.click(screen.getByRole('button', { name: 'Continue' }))
    await screen.findByRole('heading', { name: 'We couldn’t save this.' })
    await user.click(screen.getByRole('button', { name: 'Edit retained request' }))
    expect(screen.getByLabelText('Describe the change in your own words')).toHaveValue('Compare local cycling routes')
  })
  it('keeps the interrupted resource and prefilled request through an explicit edit', async () => {
    history.replaceState(null, '', `/following/${identity}`)
    responseState = { id: identity, state: 'error', message: 'Saving was interrupted.',
      recovery: { version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision',
        run_id: 'run:synthetic', revision: 4, actions: ['refresh', 'edit_request'],
        draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:synthetic', revision: 4 } }
    }
    render(<App />)
    const user = await login('test@example.com', false, 'We couldn’t save this.')
    expect(screen.getByText('Compare local cycling routes')).toBeVisible()
    expect(screen.queryByRole('button', { name: 'Start research' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Edit retained request' }))
    const input = screen.getByLabelText('Describe the change in your own words')
    expect(input).toHaveValue('Compare local cycling routes')
    await user.type(input, ' and distances')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    const edits = calls.filter(call => call.path.endsWith('/changes'))
    expect(edits).toHaveLength(1)
    expect(edits[0].headers['If-Match']).toBe('"' + 'a'.repeat(32) + '"')
    expect(edits[0].body).toEqual({ message: 'Compare local cycling routes and distances' })
    expect(location.pathname).toBe(`/following/${identity}`)
  })
  it.each([undefined, false])('does not infer brief availability from completed published research (%s)', async available => {
    publishedAvailability = available
    history.replaceState(null, '', `/following/${identity}`)
    responseState = { id: identity, state: 'saved', title: 'Study need' }
    render(<App />); await login('test@example.com', false, 'Saved.')
    await screen.findByText('Research result')
    expect(screen.queryByRole('link', { name: 'Read published brief' })).not.toBeInTheDocument()
    expect(calls.some(call => call.path.endsWith('/briefs'))).toBe(false)
  })

  it('jumps to the owned brief by keyboard without losing historical selection or refetching', async () => {
    publishedAvailability = true
    history.replaceState(null, '', `/following/${identity}?brief=${finalBriefFixture.brief_id}`)
    responseState = { id: identity, state: 'saved', title: 'Study need' }
    const scroll = vi.fn()
    Object.defineProperty(HTMLElement.prototype, 'scrollIntoView', { configurable: true, value: scroll })
    render(<App />); const user = await login('test@example.com', false, 'Saved.')
    await screen.findByRole('article', { name: 'Published brief' })
    const detailCalls = calls.filter(call => call.path.endsWith(finalBriefFixture.brief_id))
    expect(detailCalls).toHaveLength(1)
    expect(detailCalls[0].headers.Authorization).toBe('Bearer test-only-token')
    const link = screen.getByRole('link', { name: 'Read published brief' })
    expect(link).toHaveAttribute('href', '#brief-inbox')
    link.focus(); await user.keyboard('{Enter}')
    expect(screen.getByRole('region', { name: 'Your briefs' })).toHaveFocus()
    expect(scroll).toHaveBeenCalledWith({ block: 'start' })
    expect(location.search).toBe(`?brief=${finalBriefFixture.brief_id}`)
    expect(location.hash).toBe('#brief-inbox')
    expect(calls.filter(call => call.path.endsWith(finalBriefFixture.brief_id))).toHaveLength(1)
  })

  it('clears publication availability while reopening a request and ignores an aborted status response', async () => {
    publishedAvailability = true; listed = true
    responseState = { id: identity, state: 'saved', title: 'Study need' }
    history.replaceState(null, '', `/following/${identity}`)
    render(<App />); const user = await login('test@example.com', false, 'Saved.')
    await screen.findByRole('link', { name: 'Read published brief' })
    await user.click(screen.getByRole('button', { name: '‹ Back' }))
    let finish!: (value: Response) => void
    researchResponse = new Promise(resolve => { finish = resolve })
    await user.click(await screen.findByRole('link', { name: /Local theatre/ }))
    await screen.findByText('Loading research…')
    expect(screen.queryByRole('link', { name: 'Read published brief' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    await act(async () => { finish(new Response(JSON.stringify({ available: false, run: null, briefs_available: true }))) })
    researchResponse = Promise.resolve(new Response(JSON.stringify({ available: false, run: null, briefs_available: false })))
    await login('different@example.com')
    await user.click(await screen.findByRole('link', { name: /Local theatre/ }))
    await screen.findByText('Not researched yet.')
    expect(screen.queryByRole('link', { name: 'Read published brief' })).not.toBeInTheDocument()
    expect(screen.queryByRole('article', { name: 'Published brief' })).not.toBeInTheDocument()
  })

  it('does not carry availability from one saved request to another while its status is pending', async () => {
    const other = 'trk_' + '2'.repeat(32)
    publishedAvailability = true
    responseState = { id: identity, state: 'saved', title: 'Study need' }
    history.replaceState(null, '', `/following/${identity}`)
    const originalFetch = globalThis.fetch
    vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
      if (path === '/api/v1/tracking' && init.method === 'GET') return new Response(JSON.stringify({ items: [
        { id: other, state: 'saved', title: 'Other request' },
      ] }))
      if (path === `/api/v1/tracking/${other}`) return new Response(JSON.stringify({ id: other, state: 'saved', title: 'Other request' }))
      return originalFetch(path, init)
    }))
    render(<App />); const user = await login('test@example.com', false, 'Saved.')
    await screen.findByRole('link', { name: 'Read published brief' })
    await user.click(screen.getByRole('button', { name: '‹ Back' }))
    let finish!: (value: Response) => void
    researchResponse = new Promise(resolve => { finish = resolve })
    await user.click(await screen.findByRole('link', { name: /Other request/ }))
    await screen.findByText('Loading research…')
    expect(screen.queryByRole('link', { name: 'Read published brief' })).not.toBeInTheDocument()
    expect(screen.queryByRole('article', { name: 'Published brief' })).not.toBeInTheDocument()
    await act(async () => { finish(new Response(JSON.stringify({ available: false, run: null, briefs_available: false }))) })
    await screen.findByText('Not researched yet.')
    expect(screen.queryByRole('link', { name: 'Read published brief' })).not.toBeInTheDocument()
  })

  it('recovers personalization after an outage without duplicate panels or credential keys', async () => {
    const errors = vi.spyOn(console, 'error')
    try {
      failKnowledge = true
      render(<App />); const user = await login()
      await screen.findByRole('heading', { name: 'Personalization unavailable' })
      await user.click(screen.getByRole('button', { name: 'What I know about you' }))
      await screen.findByRole('heading', { name: 'What I know about you' })
      expect(screen.getAllByRole('heading', { name: 'Personalization unavailable' })).toHaveLength(1)
      failKnowledge = false
      await user.click(screen.getByRole('button', { name: 'Retry personalization' }))
      await waitFor(() => expect(screen.queryByRole('heading', { name: 'Personalization unavailable' })).toBeNull())
      await user.click(screen.getByRole('button', { name: 'Refresh knowledge' }))
      await screen.findByRole('checkbox', { name: 'Use knowledge to personalize conversations' })
      expect(errors.mock.calls.flat().join(' ')).not.toContain('test-only-token')
      expect(errors.mock.calls).toHaveLength(0)
    } finally { errors.mockRestore() }
  })
  it('offers My documents only when the library is available and moves between pages', async () => {
    render(<App />); let user = await login()
    expect(screen.queryByRole('button', { name: 'My documents' })).toBeNull()
    cleanup(); history.replaceState(null, '', '/')
    libraryCapability = true
    render(<App />); user = await login()
    await user.click(await screen.findByRole('button', { name: 'My documents' }))
    expect(await screen.findByRole('heading', { name: 'My documents' })).toHaveFocus()
    expect(location.pathname).toBe('/documents')
    expect(screen.getByRole('button', { name: 'My documents' })).toHaveAttribute('aria-current', 'page')
    expect(await screen.findByText(/Upload your first document/)).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'What would you like to follow?' })).toBeNull()
    await user.click(screen.getByRole('button', { name: 'What I know about you' }))
    await screen.findByRole('heading', { name: 'What I know about you' })
    expect(screen.queryByRole('heading', { name: 'My documents' })).toBeNull()
    await act(async () => { history.back() })
    expect(await screen.findByRole('heading', { name: 'My documents' })).toBeVisible()
    await user.click(screen.getByRole('link', { name: /Things I follow/ }))
    expect(await screen.findByRole('heading', { name: 'What would you like to follow?' })).toBeVisible()
    expect(screen.queryByRole('heading', { name: 'My documents' })).toBeNull()
  })
  it('renders presentation details and uncertainties without synthesizing saved copy', async () => {
    listed = true
    responseState = {
      id: identity, state: 'saved', title: 'Local theatre', description: 'Follow Marathi theatre.',
      frequency_label: 'Weekly', details: [
        { key: 'cadence', label: 'How often', value: 'Weekly' },
        { key: 'sources', label: 'Preferred sources', value: 'Official venues' },
      ], unresolved_information: ['Budget has not been specified.'],
    }
    render(<App />); const user = await login()
    const link = await screen.findByRole('link', { name: /Local theatre/ })
    expect(link).toHaveTextContent('Follow Marathi theatre.')
    await user.click(link)
    await screen.findByRole('heading', { name: 'Saved.' })
    expect(screen.getByText('Preferred sources')).toBeVisible()
    expect(screen.getByText('Official venues')).toBeVisible()
    expect(screen.getAllByText('Weekly')).toHaveLength(1)
    expect(screen.getByText('Budget has not been specified.')).toBeVisible()
    expect(screen.queryByText(/CanonicalIntent|provenance|workflow/)).not.toBeInTheDocument()
  })
  it('shows a refreshable friendly edit conflict', async () => {
    render(<App />); const user = await submit()
    await user.click(await screen.findByRole('button', { name: 'Pune' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    await user.click(screen.getByRole('button', { name: 'Edit' }))
    await user.type(screen.getByLabelText('Describe the change in your own words'), 'Change it')
    failEdit = true
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('This has changed since you opened it. Please refresh and try again.')
    await user.click(screen.getByRole('button', { name: 'Refresh' }))
    await screen.findByRole('heading', { name: 'Saved.' })
  })
  it('shows unavailable details without an endless working state', async () => {
    listed = true; render(<App />); const user = await login()
    const link = await screen.findByRole('link', { name: /Local theatre/ })
    removed = true
    await user.click(link)
    expect(await screen.findByRole('heading', { name: 'Item unavailable' })).toBeVisible()
    expect(screen.getByRole('heading', { name: 'Item unavailable' })).toHaveFocus()
    expect(screen.getByRole('alert')).toHaveTextContent("We couldn't find that item.")
    expect(screen.queryByRole('heading', { name: 'Working on it…' })).not.toBeInTheDocument()
  })
  it('shows an empty collection under the composer', async () => {
    render(<App />); await login()
    expect(await screen.findByText('Nothing here yet.')).toBeVisible()
  })
  it('lists saved items, opens details, edits, and removes after confirmation', async () => {
    render(<App />); const user = await submit()
    await user.click(await screen.findByRole('button', { name: 'Pune' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    await user.click(screen.getByRole('button', { name: '‹ Back' }))
    await user.click(await screen.findByRole('link', { name: /Local theatre/ }))
    await screen.findByRole('heading', { name: 'Saved.' })
    await user.click(screen.getByRole('button', { name: 'Edit' }))
    expect(screen.getByRole('heading', { name: 'What would you like to change?' })).toHaveFocus()
    await user.type(screen.getByLabelText('Describe the change in your own words'), 'Focus weekly')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByText('Research breakthroughs weekly')).toBeVisible()
    expect(calls.find(c => c.path.endsWith('/changes'))?.headers['If-Match']).toBe('"' + 'a'.repeat(32) + '"')
    await user.click(screen.getByRole('button', { name: 'Remove' }))
    expect(screen.getByRole('heading', { name: 'Remove this?' })).toHaveFocus()
    await user.click(screen.getByRole('button', { name: 'Keep it' }))
    expect(screen.getByRole('button', { name: 'Edit' })).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Remove' }))
    await user.click(screen.getByRole('button', { name: 'Remove' }))
    expect(await screen.findByText('Nothing here yet.')).toBeVisible()
    expect(location.pathname).toBe('/')
  })
  it('continues edit clarification on the same item', async () => {
    render(<App />); const user = await submit()
    await user.click(await screen.findByRole('button', { name: 'Pune' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    editClarifies = true
    await user.click(screen.getByRole('button', { name: 'Edit' }))
    await user.type(screen.getByLabelText('Describe the change in your own words'), 'Change the city')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    await user.click(await screen.findByRole('button', { name: 'Mumbai' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    expect(location.pathname).toBe(`/following/${identity}`)
    expect(calls.filter(c => c.path.endsWith('/responses')).at(-1)?.body?.question_id).toBe('q_' + '3'.repeat(64))
  })
  it('removes a waiting item without answering its clarification', async () => {
    render(<App />); const user = await submit()
    await screen.findByRole('heading', { name: 'Which city?' })
    await user.click(screen.getByRole('button', { name: 'Remove' }))
    expect(screen.getByRole('heading', { name: 'Remove this?' })).toHaveFocus()
    expect(screen.queryByRole('button', { name: 'Pune' })).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Keep it' }))
    expect(screen.getByRole('heading', { name: 'Which city?' })).toHaveFocus()
    await user.click(screen.getByRole('button', { name: 'Remove' }))
    await user.click(screen.getByRole('button', { name: 'Remove' }))
    expect(await screen.findByText('Nothing here yet.')).toBeVisible()
    expect(calls.some(c => c.path.endsWith('/responses'))).toBe(false)
  })
  it('shows anonymous landing and examples without composer', () => {
    render(<App />)
    expect(screen.getByRole('heading', { name: 'Stay informed about what matters to you.' })).toBeVisible()
    expect(screen.getByText('Marathi plays coming to Pune')).toBeVisible()
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  })
  it('uses IAM fields, validates me, and keeps the token out of browser storage', async () => {
    render(<App />); await login()
    expect(calls.find(c => c.path === '/auth/otp/request')?.body).toEqual({ emailId: 'test@example.com' })
    expect(calls.find(c => c.path === '/auth/otp/verify')?.body).toEqual({ emailId: 'test@example.com', otp: '123456' })
    expect(calls.find(c => c.path === '/me')?.headers.Authorization).toBe('Bearer test-only-token')
    expect(localStorage.length).toBe(0); expect(sessionStorage.length).toBe(0)
  })
  it('handles an invalid OTP and lets the user retry', async () => {
    failLogin = true; render(<App />)
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    await user.type(screen.getByLabelText('Email'), 'test@example.com')
    await user.click(screen.getByRole('button', { name: 'Send code' }))
    await user.type(await screen.findByLabelText('Email code'), '123456')
    await user.click(screen.getByRole('button', { name: 'Verify code' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Check it and try again')
    expect(screen.getByRole('button', { name: 'Verify code' })).toBeEnabled()
  })
  it('submits through Product API, renders choices and saves after an option answer', async () => {
    render(<App />); const user = await submit()
    await screen.findByRole('heading', { name: 'Which city?' })
    await user.click(screen.getByRole('button', { name: 'Pune' }))
    expect(await screen.findByRole('heading', { name: 'Saved.' })).toBeVisible()
    expect(screen.getByText('Marathi plays in Pune')).toBeVisible()
    expect(calls.find(c => c.path.endsWith('/responses'))?.body).toEqual({ question_id: question.id, option_id: 'pune' })
    expect(calls.every(c => !c.path.startsWith('/v0.1'))).toBe(true)
  })
  it('accepts free text when allowed', async () => {
    render(<App />); const user = await submit()
    await user.type(await screen.findByLabelText('Or answer in your own words'), 'Nashik')
    await user.click(screen.getByRole('button', { name: 'Continue' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    expect(calls.find(c => c.path.endsWith('/responses'))?.body).toEqual({ question_id: question.id, message: 'Nashik' })
  })
  it('shows working, then a bounded user-friendly failure', async () => {
    responseState = { id: identity, state: 'working' }; render(<App />); await submit()
    expect(await screen.findByRole('heading', { name: 'Working on it…' })).toBeVisible()
    responseState = { id: identity, state: 'error' }
    expect(await screen.findByRole('heading', { name: 'We couldn’t save this.' }, { timeout: 2500 })).toBeVisible()
    expect(screen.getByRole('button', { name: 'Refresh request' })).toBeVisible()
  })
  it('sanitizes create failures and keeps input for retry', async () => {
    failCreate = true; render(<App />); await submit()
    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong')
    expect(screen.getByLabelText('Tell me what you’re interested in')).toHaveValue('Follow Marathi plays near me')
  })
  it('supports multi-select and skip without invented choices', async () => {
    responseState = { id: identity, state: 'needs_input', question: { ...question, allow_text: false, allow_skip: true, multiple: true } }
    render(<App />); const user = await submit()
    await user.click(await screen.findByLabelText('Pune'))
    await user.click(screen.getByLabelText('Mumbai'))
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Continue with selected' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    expect(calls.find(c => c.path.endsWith('/responses'))?.body?.option_ids).toEqual(['pune', 'mumbai'])
  })
  it('revokes session on sign out and returns to landing', async () => {
    render(<App />); const user = await login()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    await screen.findByRole('heading', { name: 'Stay informed about what matters to you.' })
    expect(calls.find(c => c.path === '/auth/logout')?.headers.Authorization).toBe('Bearer test-only-token')
  })
  it.each(['sign-out', 'session-expiry'])('clears the previous owner draft after %s', async mode => {
    render(<App />)
    const user = await login('first@example.com')
    await user.type(screen.getByLabelText('Tell me what you’re interested in'), 'Private first-owner draft')
    if (mode === 'sign-out') {
      await user.click(screen.getByRole('button', { name: 'Sign out' }))
      await screen.findByRole('heading', { name: 'Stay informed about what matters to you.' })
      await login('second@example.com')
    } else {
      failKnowledgeAuth = true
      await user.click(screen.getByRole('button', { name: 'What I know about you' }))
      await screen.findByRole('heading', { name: /^Sign in$/ })
      failKnowledgeAuth = false
      await login('second@example.com', true, 'What I know about you')
      await user.click(screen.getByRole('link', { name: 'Things I follow' }))
    }
    expect(screen.getByLabelText('Tell me what you’re interested in')).toHaveValue('')
    expect(calls.filter(c => c.path === '/auth/otp/request').map(c => c.body?.emailId))
      .toEqual(['first@example.com', 'second@example.com'])
    expect(calls.filter(c => c.path === '/me').at(-1)?.headers.Authorization).toBe('Bearer test-only-token-2')
  })
  it('retries a temporary account-check failure without reusing the consumed OTP', async () => {
    failMeOnce = true; render(<App />)
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    await user.type(screen.getByLabelText('Email'), 'test@example.com')
    await user.click(screen.getByRole('button', { name: 'Send code' }))
    await user.type(await screen.findByLabelText('Email code'), '123456')
    await user.click(screen.getByRole('button', { name: 'Verify code' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Something went wrong')
    await user.click(screen.getByRole('button', { name: 'Verify code' }))
    await screen.findByRole('heading', { name: 'What would you like to follow?' })
    expect(calls.filter(c => c.path === '/auth/otp/verify')).toHaveLength(1)
    expect(calls.filter(c => c.path === '/me')).toHaveLength(2)
  })
  it('returns to sign-in when a protected poll rejects the session', async () => {
    failPollAuth = true; render(<App />); await submit()
    await screen.findByRole('heading', { name: /^Sign in$/ })
    expect(screen.getByRole('alert')).toHaveTextContent('Please sign in to continue')
    expect(screen.queryByRole('button', { name: 'Sign out' })).not.toBeInTheDocument()
  })
  it('sends skip only when the question allows it', async () => {
    responseState = { id: identity, state: 'needs_input', question: { ...question, allow_skip: true } }
    render(<App />); const user = await submit()
    await user.click(await screen.findByRole('button', { name: 'Skip for now' }))
    await screen.findByRole('heading', { name: 'Saved.' })
    expect(calls.find(c => c.path.endsWith('/responses'))?.body).toEqual({ question_id: question.id, skip: true })
  })
  it('restores an opaque item URL after sign in', async () => {
    history.replaceState(null, '', `/following/${identity}`); render(<App />)
    const user = userEvent.setup()
    await user.click(screen.getByRole('button', { name: 'Sign in' }))
    await user.type(screen.getByLabelText('Email'), 'test@example.com')
    await user.click(screen.getByRole('button', { name: 'Send code' }))
    await user.type(await screen.findByLabelText('Email code'), '123456')
    await user.click(screen.getByRole('button', { name: 'Verify code' }))
    await screen.findByRole('heading', { name: 'Which city?' })
    await waitFor(() => expect(calls.some(c => c.path.endsWith(identity))).toBe(true))
  })
})
