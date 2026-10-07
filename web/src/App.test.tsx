import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from './App'

const identity = 'trk_' + '1'.repeat(32)
const question = { id: 'q_' + '2'.repeat(64), text: 'Which city?', options: [{ id: 'pune', label: 'Pune' }, { id: 'mumbai', label: 'Mumbai' }], allow_text: true, allow_skip: false, multiple: false }
let responseState: unknown
let failLogin = false
let failCreate = false
let failMeOnce = false
let failPollAuth = false
let calls: { path: string; body?: Record<string, unknown>; headers: Record<string, string> }[]

beforeEach(() => {
  history.replaceState(null, '', '/')
  responseState = { id: identity, state: 'needs_input', question }
  failLogin = false; failCreate = false; failMeOnce = false; failPollAuth = false; calls = []
  vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
    const body = init.body ? JSON.parse(init.body as string) : undefined
    calls.push({ path, body, headers: init.headers as Record<string, string> })
    let status = 200
    let value: unknown = {}
    if (path === '/auth/otp/request') status = 202
    if (path === '/auth/otp/verify') {
      status = failLogin ? 401 : 200
      value = { accessToken: 'test-only-token', user: { emailId: 'test@example.com' } }
    }
    if (path === '/me') {
      value = { user: { emailId: 'test@example.com', status: 'ACTIVE', roles: ['USER'] } }
      if (failMeOnce) { status = 503; failMeOnce = false }
    }
    if (path === '/api/v1/tracking') {
      status = failCreate ? 503 : 202
      value = { id: identity, state: 'working' }
    }
    if (path === `/api/v1/tracking/${identity}`) { value = responseState; if (failPollAuth) status = 401 }
    if (path.endsWith('/responses')) {
      responseState = { id: identity, state: 'saved', title: 'Local theatre', description: 'Marathi plays in Pune' }
      value = { id: identity, state: 'working' }
    }
    return new Response(JSON.stringify(value), { status })
  }))
})

async function login() {
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await user.type(screen.getByLabelText('Email'), 'test@example.com')
  await user.click(screen.getByRole('button', { name: 'Send code' }))
  await user.type(await screen.findByLabelText('Email code'), '123456')
  await user.click(screen.getByRole('button', { name: 'Verify code' }))
  await screen.findByRole('heading', { name: 'What would you like to follow?' })
  return user
}

async function submit() {
  const user = await login()
  await user.type(screen.getByLabelText('Tell me what you’re interested in'), 'Follow Marathi plays near me')
  await user.click(screen.getByRole('button', { name: 'Continue' }))
  return user
}

describe('local product journey', () => {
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
    expect(screen.getByText('Something went wrong. Please try again.')).toBeVisible()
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
