import { afterEach, expect, it, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'

afterEach(() => { cleanup(); vi.unstubAllEnvs(); vi.unstubAllGlobals(); vi.resetModules() })

it.each(['admin', 'user'])('signs in the local %s without OTP or external requests', async persona => {
  vi.resetModules()
  vi.stubEnv('VITE_PIB_LOCAL_AUTH', '1')
  vi.stubEnv('VITE_PIB_SIMULATED', '1')
  const calls: string[] = []
  vi.stubGlobal('fetch', vi.fn(async (path: string) => {
    calls.push(path)
    const value = path === '/auth/local/login' ? { accessToken: 'ephemeral-test-only' } :
      path === '/me' ? { user: { status: 'ACTIVE', roles: persona === 'admin' ? ['USER', 'ADMIN'] : ['USER'] } } :
      path === '/api/v1/admin/providers' ? { items: [] } : { items: [] }
    return new Response(JSON.stringify(value), { status: 200, headers: { 'Content-Type': 'application/json' } })
  }))
  const { App } = await import('./App')
  render(<App />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(screen.queryByLabelText('Email code')).toBeNull()
  await user.click(screen.getByRole('button', { name: persona === 'admin' ? 'Local Admin' : 'Local User' }))
  await screen.findByRole('button', { name: 'Sign out' })
  expect(calls).toContain('/auth/local/login')
  expect(calls.every(path => path.startsWith('/') && !path.includes('/otp'))).toBe(true)
  expect(screen.getByRole('button', { name: 'Continue' })).toBeDisabled()
  expect(localStorage.length).toBe(0)
  expect(sessionStorage.length).toBe(0)
})

it('uses email-only academic login and shows the missing-provider diagnostic', async () => {
  vi.resetModules()
  vi.stubEnv('VITE_PIB_LOCAL_AUTH', '1')
  vi.stubEnv('VITE_PIB_ACADEMIC_DEMO', '1')
  vi.stubEnv('VITE_PIB_SIMULATED', '0')
  const calls: { path: string; body?: string }[] = []
  vi.stubGlobal('fetch', vi.fn(async (path: string, options?: RequestInit) => {
    calls.push({ path, body: options?.body as string | undefined })
    const value = path === '/auth/local/login' ? { accessToken: 'random-academic-session' } :
      path === '/me' ? { user: { emailId: 'alice@example.test', status: 'ACTIVE', roles: ['USER', 'ADMIN'] } } :
      path === '/api/v1/capabilities' ? { provider_administration: true, research_workbench: false, execution_issue: 'Add your own provider API key in Administration before creating a request.' } :
      path === '/api/v1/knowledge' ? { status: 'EMPTY', generation: 0, narratives: [], controls: { learning_enabled: false, personalization_enabled: false, revision: 0 } } : { items: [] }
    return new Response(JSON.stringify(value), { status: 200 })
  }))
  const { App } = await import('./App')
  render(<App />)
  const user = userEvent.setup()
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(screen.queryByRole('button', { name: 'Local Admin' })).toBeNull()
  expect(screen.queryByLabelText('Email code')).toBeNull()
  await user.type(screen.getByLabelText('Email'), 'alice@example.test')
  await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Administration' })
  await screen.findByText('Add your own provider API key in Administration before creating a request.')
  expect(JSON.parse(calls.find(c => c.path === '/auth/local/login')!.body!)).toEqual({ emailId: 'alice@example.test' })
  expect(calls.every(c => c.path.startsWith('/') && !c.path.includes('/otp'))).toBe(true)
  expect(localStorage.length).toBe(0)
  expect(sessionStorage.length).toBe(0)
})
