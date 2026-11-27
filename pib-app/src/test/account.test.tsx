import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from '../App'
import type { Narrative } from '../types'

const knowledge = '/api/v1/knowledge'
const id = 'trk_' + '1'.repeat(32)
const request = `/api/v1/tracking/${id}`
const item: Narrative = { id: 'narrative:one', version: 4, prose: 'Prefers short summaries.', basis: 'EXPLICIT', applicability: 'Travel reports' }
const empty = "You haven't saved any personal knowledge yet."
const invite = 'Make your experience more personal'
const status = (code: number, error?: string) => Response.json({ error: { code: error } }, { status: code })

function mock({
  unavailable = false, narratives = [] as Narrative[], revision = 0, learning = false, use = false,
  override = (_path: string, _init: RequestInit): Response | Promise<Response> | undefined => undefined,
} = {}) {
  let generation = 5
  let email = ''
  const calls: { path: string; method: string; body: Record<string, unknown>; headers: Headers }[] = []
  const view = () => ({
    status: narratives.length ? 'AVAILABLE' : 'EMPTY',
    generation,
    controls: { revision, learning_enabled: learning, personalization_enabled: use },
    narratives,
  })
  const fetch = vi.fn(async (path: string, init: RequestInit) => {
    const method = init.method ?? 'GET'
    const body = init.body ? JSON.parse(String(init.body)) : {}
    const headers = new Headers(init.headers)
    calls.push({ path, method, body, headers })
    const custom = override(path, init)
    if (custom) return custom
    if (path === '/auth/local/login') { email = body.emailId; return Response.json({ accessToken: email }) }
    if (path === '/me') return Response.json({ user: { emailId: email, status: 'ACTIVE', roles: ['USER'] } })
    if (path === '/auth/logout') return Response.json({})
    if (path === '/api/v1/capabilities') return Response.json({})
    if (path === '/api/v1/tracking') return Response.json({ items: [] })
    if (path === knowledge) return Response.json(unavailable ? { status: 'UNAVAILABLE' } : view())
    if (path === `${knowledge}/controls`) {
      if (body.expected_generation !== generation) return status(409)
      learning = body.learning_enabled; use = body.personalization_enabled; revision++; generation++
      return Response.json(view())
    }
    if (path === `${knowledge}/delete` || path === `${knowledge}/clear`) {
      if (body.expected_generation !== generation) return status(409)
      narratives = path.endsWith('/clear') ? [] : narratives.filter(n => n.id !== body.narrative_id)
      generation++
      return Response.json({ knowledge: view(), deletion: {} })
    }
    return status(404)
  })
  vi.stubGlobal('fetch', fetch)
  return {
    calls, view, replace: (items: Narrative[]) => { narratives = items; generation++ },
    external: (enabled: boolean) => { use = enabled; generation++; revision++ },
  }
}

async function login(user = userEvent.setup(), email = 'alice@example.test') {
  await user.type(screen.getByLabelText('Email'), email)
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Sign out' })
  return user
}

async function open(path = '/') {
  history.replaceState(null, '', path)
  render(<App />)
  return login()
}

beforeEach(() => history.replaceState(null, '', '/'))
afterEach(() => vi.unstubAllGlobals())

describe('personalization and knowledge', () => {
  it.each([true, false])('persists the initial choice (%s) without repeating the invitation', async enabled => {
    const api = mock()
    const user = await open()
    expect(await screen.findByRole('heading', { name: invite })).toBeVisible()
    await user.click(screen.getByRole('button', { name: enabled ? 'Enable personalization' : 'Not now' }))
    await screen.findByText('Personalization settings saved.')
    expect(api.calls.find(c => c.path.endsWith('/controls'))?.body).toMatchObject({
      learning_enabled: enabled, personalization_enabled: enabled, expected_generation: 5,
      idempotency_key: expect.any(String),
    })
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    await login(user)
    await user.click(screen.getByRole('link', { name: 'My knowledge' }))
    expect(await screen.findByRole('switch', { name: 'Learn from conversations', checked: enabled })).toBeVisible()
    expect(screen.getByRole('switch', { name: 'Use my knowledge', checked: enabled })).toBeVisible()
    await user.click(screen.getByRole('link', { name: 'My requests' }))
    expect(screen.queryByRole('heading', { name: invite })).toBeNull()
    expect(api.calls.filter(c => c.path.endsWith('/controls'))).toHaveLength(1)
  })

  it('shows unavailable settings without switches, an invitation or an empty-account result', async () => {
    mock({ unavailable: true })
    const user = await open()
    await user.click(screen.getByRole('link', { name: 'My knowledge' }))
    expect(await screen.findByText('Knowledge and personalization settings are unavailable.')).toBeVisible()
    expect(screen.queryByRole('switch')).toBeNull()
    expect(screen.queryByText(empty)).toBeNull()
    expect(screen.queryByRole('heading', { name: invite })).toBeNull()
  })

  it('takes one independent control at a time through all four combinations and refreshes from the backend', async () => {
    const api = mock({ revision: 1 })
    const user = await open('/knowledge')
    for (const [name, learning, use] of [
      ['Learn from conversations', true, false],
      ['Use my knowledge', true, true],
      ['Learn from conversations', false, true],
      ['Use my knowledge', false, false],
    ] as const) {
      await user.click(await screen.findByRole('switch', { name }))
      await screen.findByRole('switch', { name: 'Learn from conversations', checked: learning })
      await screen.findByRole('switch', { name: 'Use my knowledge', checked: use })
      expect(api.view().controls).toMatchObject({ learning_enabled: learning, personalization_enabled: use })
    }
    expect(api.calls.filter(c => c.path === knowledge)).toHaveLength(5)
    expect(await screen.findByText(empty)).toBeVisible()
  })

  it('refreshes after a generation conflict and preserves an external setting on the next edit', async () => {
    const api = mock({ revision: 1 })
    const user = await open('/knowledge')
    const learning = await screen.findByRole('switch', { name: 'Learn from conversations', checked: false })
    api.external(true)
    await user.click(learning)
    expect(await screen.findByRole('alert')).toHaveTextContent('changed')
    expect(await screen.findByRole('switch', { name: 'Use my knowledge', checked: true })).toBeVisible()
    await user.click(screen.getByRole('switch', { name: 'Learn from conversations', checked: false }))
    expect(await screen.findByRole('switch', { name: 'Learn from conversations', checked: true })).toBeVisible()
    expect(api.calls.filter(c => c.path.endsWith('/controls')).map(c => c.body.expected_generation)).toEqual([5, 6])
    expect(api.view().controls.personalization_enabled).toBe(true)
  })

  it('blocks overlapping writes and retries an uncertain write with the same generation and key', async () => {
    let reject!: (error: Error) => void
    const first = new Promise<Response>((_resolve, fail) => { reject = fail })
    let attempts = 0
    const api = mock({ override: path => path.endsWith('/controls') && attempts++ === 0 ? first : undefined })
    const user = await open('/knowledge')
    await user.click(await screen.findByRole('switch', { name: 'Learn from conversations' }))
    expect(screen.getByRole('switch', { name: 'Use my knowledge' })).toBeDisabled()
    reject(new TypeError('offline'))
    expect(await screen.findByRole('alert')).toHaveTextContent('could not confirm')
    await user.click(screen.getByRole('button', { name: 'Retry same operation' }))
    expect(await screen.findByRole('switch', { name: 'Learn from conversations', checked: true })).toBeVisible()
    const writes = api.calls.filter(c => c.path.endsWith('/controls'))
    expect(writes).toHaveLength(2)
    expect(writes[1].body).toEqual(writes[0].body)
  })

  it('keeps a submitted correction pending, checks it after an interrupted poll, and waits for commit', async () => {
    const correction = `${knowledge}/corrections/${encodeURIComponent('knowledge-correction:one')}`
    let polls = 0
    const api = mock({ narratives: [item], override: path => {
      if (path.endsWith('/corrections')) return Response.json({ id: 'knowledge-correction:one', status: 'QUEUED' }, { status: 202 })
      if (path === correction) {
        if (polls++ === 0) return Response.json({ status: 'RUNNING' })
        if (polls === 2) return status(503)
        api.replace([{ ...item, version: 5, prose: 'Prefers detailed summaries.' }])
        return Response.json({ status: 'COMPLETED', outcome: 'COMMITTED' })
      }
    } })
    const user = await open('/knowledge')
    await user.click(await screen.findByRole('button', { name: 'Correct' }))
    await user.type(screen.getByLabelText('What should PIB understand instead?'), 'I prefer more detail.')
    await user.click(screen.getByRole('button', { name: 'Review correction' }))
    await screen.findByText(/Reviewing your information/)
    expect(screen.queryByText('Your information was reviewed and saved.')).toBeNull()
    expect(api.calls.find(c => c.path.endsWith('/corrections'))?.body.statement)
      .toBe('Correct narrative narrative:one at version 4. My correction: I prefer more detail.')
    await user.click(await screen.findByRole('button', { name: 'Check review status' }, { timeout: 3000 }))
    expect(await screen.findByText('Your information was reviewed and saved.')).toBeVisible()
    expect(await screen.findByText('Prefers detailed summaries.')).toBeVisible()
  })

  it.each([
    [422, 'KNOWLEDGE_PRIVACY_DENIED', 'Privacy review declined'],
    [503, 'PROVIDER_CONFIGURATION_REQUIRED', 'Configure an enabled model'],
    [400, 'INVALID_REQUEST', 'PIB declined'],
  ] as const)('explains a rejected add (%s) without claiming a save', async (code, error, message) => {
    const api = mock({ override: path => path.endsWith('/corrections') ? status(code, error) : undefined })
    const user = await open('/knowledge')
    await user.click(await screen.findByRole('button', { name: 'Add information' }))
    await user.type(screen.getByLabelText('What would you like PIB to know about you?'), 'I prefer tables.')
    await user.click(screen.getByRole('button', { name: 'Review information' }))
    expect(await screen.findByRole('alert')).toHaveTextContent(message)
    expect(screen.queryByText(/reviewed and saved/)).toBeNull()
    expect(api.calls.find(c => c.path.endsWith('/corrections'))?.body.statement).toBe('I prefer tables.')
  })

  it('reports a failed review without changing the visible knowledge', async () => {
    mock({ override: path => path.endsWith('/corrections') ?
      Response.json({ id: 'failed', status: 'QUEUED' }, { status: 202 }) : path.endsWith('/corrections/failed') ?
        Response.json({ status: 'FAILED' }) : undefined })
    const user = await open('/knowledge')
    await user.click(await screen.findByRole('button', { name: 'Add information' }))
    await user.type(screen.getByLabelText('What would you like PIB to know about you?'), 'I prefer maps.')
    await user.click(screen.getByRole('button', { name: 'Review information' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('did not confirm a saved change')
    expect(await screen.findByText(empty)).toBeVisible()
  })

  it('identifies a deletion target, supports cancellation, and clears active knowledge while preserving controls', async () => {
    const api = mock({ narratives: [item, { ...item, id: 'two', prose: 'Prefers maps.' }], revision: 3, use: true })
    const user = await open('/knowledge')
    const card = (await screen.findByText(item.prose)).closest('article')!
    expect(within(card).getByText(/Based on what you said.*Travel reports/)).toBeVisible()
    await user.click(within(card).getByRole('button', { name: 'Delete' }))
    expect(screen.getAllByText(item.prose)).toHaveLength(2)
    await user.click(screen.getByRole('button', { name: 'Keep knowledge' }))
    expect(api.calls.some(c => c.path.endsWith('/delete'))).toBe(false)
    await user.click(within(card).getByRole('button', { name: 'Delete' }))
    await user.click(screen.getByRole('button', { name: 'Confirm deletion' }))
    expect(await screen.findByText(/Removed from active knowledge.*backups may still be retained/)).toBeVisible()
    expect(api.view().narratives.map(n => n.id)).toEqual(['two'])
    await user.click(await screen.findByRole('button', { name: 'Clear all knowledge' }))
    await user.click(screen.getByRole('button', { name: 'Confirm clear all' }))
    expect(await screen.findByText(empty)).toBeVisible()
    expect(screen.getByRole('switch', { name: 'Use my knowledge', checked: true })).toBeVisible()
  })

  it('drops expired protected state and never displays it to the next session', async () => {
    mock({ override: (path, init) => {
      if (path !== knowledge) return undefined
      return new Headers(init.headers).get('Authorization') === 'Bearer alice@example.test' ?
        Response.json({ status: 'AVAILABLE', generation: 5,
          controls: { revision: 1, learning_enabled: false, personalization_enabled: false }, narratives: [item] }) : status(401)
    } })
    const user = await open('/knowledge')
    expect(await screen.findByText(item.prose)).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    expect(screen.queryByText(item.prose)).toBeNull()
    await login(user, 'bob@example.test')
    expect(await screen.findByText('Please sign in to continue.')).toBeVisible()
    expect(screen.queryByText(item.prose)).toBeNull()
  })
})

describe('saved intent edits', () => {
  it('cancels without writing, then submits the ETag and refreshes after clarification', async () => {
    let state = 'saved'
    let version = 1
    const api = mock({ override: path => {
      if (path === request) return Response.json({
        id, state, title: version === 1 ? 'Original intent' : 'Revised intent',
        description: version === 1 ? 'Original accepted understanding' : 'Updated accepted understanding',
        question: state === 'needs_input' ? { id: 'q', text: 'Which region?', options: [], allow_text: true } : undefined,
      }, { headers: { etag: `"${version}"` } })
      if (path === `${request}/changes`) { version++; state = 'needs_input'; return Response.json({ id, state }, { status: 202 }) }
      if (path === `${request}/responses`) { state = 'saved'; return Response.json({ id, state }, { status: 202 }) }
      if (path === `${request}/research`) return Response.json({ available: true, run: null })
    } })
    const user = await open(`/r/${id}?tab=settings`)
    await user.click(await screen.findByRole('button', { name: 'Edit intent' }))
    expect(screen.getByText('Original accepted understanding')).toBeVisible()
    await user.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(api.calls.some(c => c.path.endsWith('/changes'))).toBe(false)
    await user.click(screen.getByRole('button', { name: 'Edit intent' }))
    await user.type(screen.getByLabelText(/Describe the change/), 'Focus on public transport.')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    expect(await screen.findByRole('heading', { name: 'Which region?' })).toBeVisible()
    const edit = api.calls.find(c => c.path.endsWith('/changes'))!
    expect(edit.headers.get('If-Match')).toBe('"1"')
    expect(edit.body).toEqual({ message: 'Focus on public transport.' })
    await user.type(screen.getByLabelText('Your answer'), 'The west coast.')
    await user.click(screen.getByRole('button', { name: 'Continue' }))
    expect(await screen.findByText('Updated accepted understanding')).toBeVisible()
    expect(screen.getByText('Intent updated.')).toBeVisible()
    expect(api.calls.filter(c => c.path.endsWith('/research') && c.method === 'POST')).toHaveLength(0)
  })

  it.each([409, 404, 503])('refreshes the request after an unsuccessful or uncertain edit (%s)', async code => {
    let attempt = false
    const api = mock({ override: path => {
      if (path === request) return attempt && code === 404 ? status(404) : Response.json({
        id, state: 'saved', title: 'Request', description: attempt ? 'Refreshed understanding' : 'Old understanding',
      }, { headers: { etag: attempt ? '"new"' : '"old"' } })
      if (path === `${request}/changes`) { attempt = true; return status(code) }
    } })
    const user = await open(`/r/${id}?tab=settings`)
    await user.click(await screen.findByRole('button', { name: 'Edit intent' }))
    await user.type(screen.getByLabelText(/Describe the change/), 'Add a date range.')
    await user.click(screen.getByRole('button', { name: 'Save changes' }))
    if (code === 404) expect(await screen.findByText('This is no longer available.')).toBeVisible()
    else {
      expect(await screen.findByText('Refreshed understanding')).toBeVisible()
      expect(screen.getByText(code === 409 ? /This request changed/ : /could not confirm the edit/)).toBeVisible()
    }
    expect(screen.queryByText('Intent updated.')).toBeNull()
    await waitFor(() => expect(api.calls.filter(c => c.path === request)).toHaveLength(2))
  })
})
