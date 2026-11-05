import { fireEvent, render, screen } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { App } from './App'
beforeEach(() => {
  history.replaceState(null, '', '/')
  sessionStorage.clear()
})
test('public shell explains capture and loads no protected or third-party data', () => {
  const fetcher = vi.fn()
  vi.stubGlobal('fetch', fetcher)
  render(<App />)
  expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
    'Understand a question.'
  )
  expect(
    screen.getByText(/Saving does not start research or monitoring/)
  ).toBeVisible()
  expect(fetcher).not.toHaveBeenCalled()
  vi.unstubAllGlobals()
})
test('deep links require real sign-in again and never replay a creation', () => {
  history.replaceState(
    null,
    '',
    '/following/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
  )
  const fetcher = vi.fn()
  vi.stubGlobal('fetch', fetcher)
  render(<App />)
  expect(screen.getByText(/Refreshing requires another sign-in/)).toBeVisible()
  fireEvent.change(screen.getByLabelText('Email'), {
    target: { value: 'owner@example.test' }
  })
  expect(fetcher).not.toHaveBeenCalled()
  expect(location.pathname).toBe(
    '/following/trk_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
  )
  vi.unstubAllGlobals()
})
