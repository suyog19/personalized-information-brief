import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { Monitoring } from './Monitoring'

afterEach(() => { cleanup(); vi.restoreAllMocks() })
const active = { status: 'ACTIVE', reason: 'Monitoring is active.', next_investigation: '2026-10-16T03:30:00Z',
  history: [{ investigation_id: 'occ_test', due_at: '2026-10-15T03:30:00Z', status: 'COMPLETED', decision: 'COMPLETED', brief_ids: ['brf_test'] }] }

describe('Monitoring', () => {
  it('shows due time, resulting briefs and owner pause/resume with concurrency token', async () => {
    let value = active
    const fetcher = vi.fn(async (url: string, options?: RequestInit) => {
      if (url.endsWith('/pause')) { expect(new Headers(options?.headers).get('if-match')).toBe('"version"'); value = { ...active, status: 'PAUSED', next_investigation: null as unknown as string } }
      if (url.endsWith('/resume')) value = active
      return new Response(JSON.stringify(value), { status: 200 })
    })
    vi.stubGlobal('fetch', fetcher)
    render(<Monitoring token="fixture" id="trk_test" etag={'"version"'} onExpired={vi.fn()} />)
    expect(await screen.findByText(/Next investigation:/)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'View resulting brief' })).toHaveAttribute('href', '/following/trk_test?brief=brf_test#brief-inbox')
    fireEvent.click(screen.getByRole('button', { name: 'Pause monitoring' }))
    expect(await screen.findByText('Paused')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Resume monitoring' }))
    expect(await screen.findByRole('button', { name: 'Pause monitoring' })).toBeInTheDocument()
  })
  it('reports an expired session and rejects malformed status', async () => {
    const expired = vi.fn()
    vi.stubGlobal('fetch', vi.fn(async () => new Response('{}', { status: 401 })))
    const view = render(<Monitoring token="fixture" id="trk_test" onExpired={expired} />)
    await waitFor(() => expect(expired).toHaveBeenCalledOnce())
    view.unmount()
    vi.stubGlobal('fetch', vi.fn(async () => new Response('{}', { status: 200 })))
    render(<Monitoring token="other" id="trk_test" onExpired={expired} />)
    expect(await screen.findByRole('alert')).toHaveTextContent('Monitoring status is unavailable')
  })
})

it('loads earlier scheduled investigations with an owner-scoped cursor', async () => {
  const cursor = 'occ_' + 'a'.repeat(32)
  vi.stubGlobal('fetch', vi.fn(async (url: string) => new Response(JSON.stringify(
    url.includes('?before=') ? { ...active, next_cursor: null, history: [{ ...active.history[0], investigation_id: 'older', status: 'MISSED', decision: 'Missed while offline', brief_ids: [] }] } : { ...active, next_cursor: cursor }
  ))))
  render(<Monitoring token="fixture" id="trk_test" onExpired={vi.fn()} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Earlier investigations' }))
  expect(await screen.findByText('Missed while offline')).toBeInTheDocument()
  expect(screen.getAllByRole('listitem')).toHaveLength(2)
})


it('distinguishes operator disable from an owner pause and preserves history', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ ...active, status: 'PAUSED', operator_enabled: false }))))
  render(<Monitoring token="fixture" id="trk_test" etag={'"version"'} onExpired={vi.fn()} />)
  expect(await screen.findByText('Paused')).toBeInTheDocument()
  expect(screen.getByText(/disabled by an administrator/)).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Resume monitoring' })).toBeDisabled()
  expect(screen.queryByText(/Next investigation:/)).toBeNull()
  expect(screen.getByRole('link', { name: 'View resulting brief' })).toBeInTheDocument()
})
