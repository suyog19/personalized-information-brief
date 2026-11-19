import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { App } from './App'
const current = { user: { emailId: 'owner@example.test', status: 'ACTIVE', roles: ['USER'] }, session: { expiresAt: '2099-01-01T00:00:00Z' } }
const id = 'trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
function response(body: unknown, status = 200) { return new Response(JSON.stringify(body), { status }) }
beforeEach(() => { vi.stubGlobal('navigator', { locks: { request: async (_name: string, action: () => Promise<unknown>) => action() } }); history.replaceState(null, '', '/'); sessionStorage.clear(); localStorage.clear() })
afterEach(() => vi.unstubAllGlobals())

function interrupted(revision = 4) {
  return { id, state: 'error', recovery: {
    version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision',
    run_id: 'run:synthetic', revision, actions: ['refresh', 'edit_request'],
    draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:synthetic', revision }
  } }
}

test.each([400, 409, 429, 503, 'network'] as const)('failed change %s requires visible reconciliation before another save', async failure => {
  history.replaceState(null, '', `/following/${id}`)
  let posts = 0
  const fetcher = vi.fn(async (url: string) => {
    if (url === '/browser/me') return response(current)
    if (url.endsWith('/changes')) {
      posts++
      if (failure === 'network') throw new TypeError('synthetic unavailable transport')
      return response({}, failure)
    }
    return new Response(JSON.stringify(interrupted()), { headers: { ETag: '"revision-four"' } })
  })
  vi.stubGlobal('fetch', fetcher); render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Edit retained request' }))
  const input = screen.getByLabelText('Describe your request in your own words')
  fireEvent.change(input, { target: { value: 'Keep my typed correction' } })
  fireEvent.submit(input.closest('form')!)
  await screen.findByRole('alert')
  expect(screen.getByRole('button', { name: 'Save changes' })).toBeDisabled()
  expect(screen.getByRole('status')).toHaveTextContent('Refresh to check the latest request')
  fireEvent.submit(input.closest('form')!)
  expect(posts).toBe(1)
  fireEvent.click(screen.getByRole('button', { name: 'Refresh' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Edit retained request' }))
  expect(screen.getByLabelText('Describe your request in your own words')).toHaveValue('Keep my typed correction')
  expect(screen.getByRole('button', { name: 'Save changes' })).toBeEnabled()
  expect(posts).toBe(1)
})

test.each(['same-owner', 'new-owner', 'new-revision'])('focus revalidates edit ownership and revision: %s', async transition => {
  history.replaceState(null, '', `/following/${id}`)
  let changed = false, ownedChecks = 0, posts = 0
  const fetcher = vi.fn(async (url: string) => {
    if (url === '/browser/me') return response(current) // Same public email is not an ownership proof.
    if (url.endsWith('/changes')) { posts++; return response({ id, state: 'working' }, 202) }
    if (changed) ownedChecks++
    if (changed && transition === 'new-owner') return response({}, 404)
    const revision = changed && transition === 'new-revision' ? 5 : 4
    return new Response(JSON.stringify(interrupted(revision)), { headers: { ETag: `"revision-${revision}"` } })
  })
  vi.stubGlobal('fetch', fetcher); render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Edit retained request' }))
  fireEvent.change(screen.getByLabelText('Describe your request in your own words'), { target: { value: 'Owner A private unsaved edit' } })
  changed = true
  fireEvent(window, new Event('focus')) // Deliberately no BroadcastChannel notification.
  await waitFor(() => expect(ownedChecks).toBeGreaterThan(0))
  if (transition === 'same-owner') {
    expect(await screen.findByLabelText('Describe your request in your own words')).toHaveValue('Owner A private unsaved edit')
    expect(screen.getByRole('button', { name: 'Save changes' })).toBeEnabled()
  } else {
    await waitFor(() => expect(screen.queryByDisplayValue('Owner A private unsaved edit')).toBeNull())
    expect(screen.queryByLabelText('Describe your request in your own words')).toBeNull()
    if (transition === 'new-revision') {
      fireEvent.click(await screen.findByRole('button', { name: 'Edit retained request' }))
      expect(screen.getByLabelText('Describe your request in your own words')).toHaveValue('Compare local cycling routes')
    }
  }
  expect(posts).toBe(0)
})

test('focus owner revalidation invalidates a pending change response without a broadcast', async () => {
  history.replaceState(null, '', `/following/${id}`)
  let switched = false, release!: (value: Response) => void
  const pendingChange = new Promise<Response>(resolve => { release = resolve })
  vi.stubGlobal('fetch', vi.fn(async (url: string) => {
    if (url === '/browser/me') return response(current)
    if (url.endsWith('/changes')) return pendingChange
    return switched ? response({}, 404) : new Response(JSON.stringify(interrupted()), { headers: { ETag: '"revision-four"' } })
  }))
  render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Edit retained request' }))
  const input = screen.getByLabelText('Describe your request in your own words')
  fireEvent.change(input, { target: { value: 'Owner A pending private edit' } })
  fireEvent.submit(input.closest('form')!)
  switched = true; fireEvent(window, new Event('focus'))
  await waitFor(() => expect(screen.queryByDisplayValue('Owner A pending private edit')).toBeNull())
  await act(async () => { release(response({ id, state: 'working' }, 202)); await pendingChange })
  expect(screen.queryByRole('heading', { name: 'Working on your request' })).toBeNull()
  expect(screen.queryByLabelText('Describe your request in your own words')).toBeNull()
})

test('interrupted deep link retains draft and edits through the exact ETag route once', async () => {
  history.replaceState(null, '', `/following/${id}`)
  let changes = 0
  const fetcher = vi.fn(async (url: string, init?: RequestInit) => {
    if (url === '/browser/me') return response(current)
    if (url.endsWith('/changes')) {
      changes++
      expect((init?.headers as Record<string, string>)['If-Match']).toBe('"revision-four"')
      expect(init?.body).toBe(JSON.stringify({ message: 'Compare local cycling routes and distances' }))
      return response({ id, state: 'working' }, 202)
    }
    return new Response(JSON.stringify({ id, state: changes ? 'working' : 'error', message: 'Saving was interrupted.',
      recovery: { version: 'formation-recovery-v0.1', phase: 'interrupted', reason: 'needs_revision',
        run_id: 'run:synthetic', revision: 4, actions: ['refresh', 'edit_request'],
        draft: { kind: 'user_input', text: 'Compare local cycling routes', run_id: 'run:synthetic', revision: 4 } }
    }), { headers: { ETag: '"revision-four"' } })
  })
  vi.stubGlobal('fetch', fetcher); render(<App />)
  expect(await screen.findByText('Compare local cycling routes')).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Start research' })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Edit retained request' }))
  const input = screen.getByLabelText('Describe your request in your own words')
  expect(input).toHaveValue('Compare local cycling routes')
  fireEvent.change(input, { target: { value: 'Compare local cycling routes and distances' } })
  fireEvent.submit(input.closest('form')!)
  fireEvent.submit(input.closest('form')!)
  await screen.findByRole('heading', { name: 'Working on your request' })
  expect(changes).toBe(1)
  expect(location.pathname).toBe(`/following/${id}`)
})
test('public shell checks session without loading protected content anonymously', async () => {
  const fetcher = vi.fn().mockResolvedValue(response({}, 401)); vi.stubGlobal('fetch', fetcher)
  render(<App />)
  expect(await screen.findByRole('heading', { level: 1 })).toHaveTextContent('Understand a question.')
  expect(fetcher).toHaveBeenCalledTimes(1)
  expect(fetcher.mock.calls[0][0]).toBe('/browser/me')
})
test('restores a protected deep link without OTP or credentials in JavaScript', async () => {
  history.replaceState(null, '', `/following/${id}`)
  const fetcher = vi.fn(async (url: string) => url === '/browser/me' ? response(current) : response({ id, state: 'working' }))
  vi.stubGlobal('fetch', fetcher); render(<App />)
  expect(await screen.findByRole('heading', { name: 'Working on your request' })).toBeVisible()
  expect(location.pathname).toBe(`/following/${id}`)
  expect(fetcher.mock.calls.every(([url]) => !url.includes('/otp/'))).toBe(true)
})
test('expired sessions preserve the deep link and require sign-in', async () => {
  history.replaceState(null, '', `/following/${id}`)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({}, 401))); render(<App />)
  expect(await screen.findByLabelText('Email')).toBeVisible()
  expect(location.pathname).toBe(`/following/${id}`)
})
test('session restoration fails closed when authority is unavailable', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response({}, 503))); render(<App />)
  expect(await screen.findByRole('alert')).toHaveTextContent('could not be confirmed')
  expect(screen.queryByRole('heading', { name: 'Home' })).toBeNull()
})
test('focus revalidates authority and removes previous protected content on revocation', async () => {
  let revoked = false
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url === '/browser/me' ? response(revoked ? {} : current, revoked ? 401 : 200) : response({ items: [] })))
  render(<App />); expect(await screen.findByRole('heading', { name: 'Home' })).toBeVisible()
  revoked = true; fireEvent(window, new Event('focus'))
  await waitFor(() => expect(screen.queryByRole('heading', { name: 'Home' })).toBeNull())
  expect(await screen.findByRole('button', { name: 'Sign in' })).toBeVisible()
})
test('failed logout hides content, survives reload state, and retries revocation before allowing login', async () => {
  let logoutCalls = 0
  const fetcher = vi.fn(async (url: string) => url === '/browser/me' ? response(current) : url.endsWith('/logout') ? response({}, ++logoutCalls === 1 ? 503 : 200) : response({ items: [] }))
  vi.stubGlobal('fetch', fetcher); render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Sign out' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Retry sign-out')
  expect(localStorage.getItem('pib-consumer-logout-pending-v1')).toBe('1')
  expect(screen.queryByRole('heading', { name: 'Home' })).toBeNull()
  const count = fetcher.mock.calls.length; fireEvent(window, new Event('focus'))
  expect(fetcher).toHaveBeenCalledTimes(count)
  fireEvent.click(screen.getByRole('button', { name: 'Retry sign-out' }))
  await waitFor(() => expect(localStorage.getItem('pib-consumer-logout-pending-v1')).toBeNull())
  expect(logoutCalls).toBe(2)
})
test('another tab logout invalidates in-flight content and suppresses restoration', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => response(url === '/browser/me' ? current : { items: [] })))
  render(<App />); await screen.findByRole('button', { name: 'Sign out' })
  localStorage.setItem('pib-consumer-logout-pending-v1', '1')
  act(() => window.dispatchEvent(new StorageEvent('storage', { key: 'pib-consumer-logout-pending-v1', newValue: '1' })))
  expect(await screen.findByRole('heading', { name: 'Finish signing out' })).toBeVisible()
  expect(screen.queryByRole('heading', { name: 'Home' })).toBeNull()
})

test('a returning tab with unconfirmed logout never restores its retained cookie', async () => {
  localStorage.setItem('pib-consumer-logout-pending-v1', '1')
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher); render(<App />)
  expect(await screen.findByRole('heading', { name: 'Finish signing out' })).toBeVisible()
  expect(fetcher).not.toHaveBeenCalled()
})
test('a late restoration response cannot undo cross-tab logout', async () => {
  let finish!: (value: Response) => void
  vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>((resolve) => { finish = resolve })))
  render(<App />)
  localStorage.setItem('pib-consumer-logout-pending-v1', '1')
  act(() => window.dispatchEvent(new StorageEvent('storage', { key: 'pib-consumer-logout-pending-v1', newValue: '1' })))
  await act(async () => finish(response(current)))
  expect(screen.getByRole('heading', { name: 'Finish signing out' })).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Sign out' })).toBeNull()
})
test('browsers without mutation locking cannot start an unsafe OTP verification', async () => {
  vi.stubGlobal('navigator', {})
  const fetcher = vi.fn(async (url: string) => response({}, url === '/browser/me' ? 401 : 200))
  vi.stubGlobal('fetch', fetcher); render(<App />)
  fireEvent.click(await screen.findByRole('button', { name: 'Sign in' }))
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'owner@example.test' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send code' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Web Locks')
  expect(fetcher).not.toHaveBeenCalled()
})

test('unavailable site storage fails closed before restoration or OTP request', async () => {
  vi.stubGlobal('localStorage', { getItem: () => null, setItem: () => { throw new Error('disabled') }, removeItem: () => {} })
  const fetcher = vi.fn(); vi.stubGlobal('fetch', fetcher); render(<App />)
  expect(await screen.findByRole('alert')).toHaveTextContent('allow site storage')
  expect(fetcher).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'owner@example.test' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send code' }))
  expect(fetcher).not.toHaveBeenCalled()
})
