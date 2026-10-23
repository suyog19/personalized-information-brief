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
