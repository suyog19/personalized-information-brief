import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { BriefConversation } from './BriefConversation'

const base = '/api/v1/tracking/trk_fixture/briefs/brf_fixture/conversations'
function reply(value: unknown, status = 200) {
  return new Response(JSON.stringify(value), { status, headers: { 'content-type': 'application/json' } })
}
afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers() })

test('invalid conversation list fails safely without rendering a guessed thread', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => reply({ briefs: [] })))
  render(<BriefConversation token="fixture" trackingId="trk_fixture" briefId="brf_fixture" onExpired={vi.fn()} />)
  expect(await screen.findByRole('alert')).toHaveTextContent('unavailable')
  expect(screen.queryByLabelText('Message')).not.toBeInTheDocument()
})

test('finite response lease clears protected conversation when refresh is unavailable', async () => {
  vi.useFakeTimers()
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url === base ? reply({
    threads: [{ id: 'cvt_fixture', state: 'ACTIVE', revision: 1, created_at: new Date().toISOString() }], execution_available: true,
  }) : reply({ id: 'cvt_fixture', state: 'ACTIVE', revision: 1, sources: [],
    valid_until: new Date(Date.now() + 1000).toISOString(), valid_for_seconds: 1,
    historical: false, execution_available: true,
    turns: [{ id: 'ctn_fixture', expression: 'Protected original turn', state: 'COMPLETED',
      responses: [{ kind: 'ACKNOWLEDGMENT', text: 'Protected answer', claims: [] }], effects: [] }],
  })))
  render(<BriefConversation token="fixture" trackingId="trk_fixture" briefId="brf_fixture" onExpired={vi.fn()} />)
  await act(async () => { await Promise.resolve(); await Promise.resolve(); await Promise.resolve() })
  expect(screen.getByText('Protected answer', { exact: false })).toBeVisible()
  await act(async () => { await vi.advanceTimersByTimeAsync(1001) })
  expect(screen.queryByText('Protected answer', { exact: false })).not.toBeInTheDocument()
  expect(screen.queryByLabelText('Message')).not.toBeInTheDocument()
  expect(screen.getByRole('alert')).toHaveTextContent('Refresh')
})

test('refresh reselects and reloads the existing thread without invalidating its list request', async () => {
  let reads = 0
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url === base ? reply({
    threads: [{ id: 'cvt_fixture', state: 'ACTIVE', revision: 0, created_at: new Date().toISOString() }], execution_available: true,
  }) : reply({ id: 'cvt_fixture', state: 'ACTIVE', revision: 0, sources: [],
    valid_until: new Date(Date.now() + 15000).toISOString(), valid_for_seconds: 15,
    historical: false, execution_available: true,
    turns: [{ id: 'ctn_fixture', expression: 'Original', state: 'COMPLETED',
      responses: [{ kind: 'ACKNOWLEDGMENT', text: `Read ${++reads}`, claims: [] }], effects: [] }],
  })))
  render(<BriefConversation token="fixture" trackingId="trk_fixture" briefId="brf_fixture" onExpired={vi.fn()} />)
  expect(await screen.findByText('Read 1', { exact: false })).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Refresh conversation' }))
  expect(await screen.findByText('Read 2', { exact: false })).toBeVisible()
})
