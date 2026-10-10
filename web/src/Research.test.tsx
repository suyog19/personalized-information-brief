import { beforeEach, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Research } from './Research'

const id = 'trk_' + 'a'.repeat(32)
const props = { trackingId: id, etag: '"version-token"', token: 'fixture', onAuthError: vi.fn() }
const result = {
  id: 'research:' + 'a'.repeat(64), tracking_id: id, state: 'partial',
  briefing: { title: 'Limited evidence', summary: 'A qualified source report.',
    observed_through: '2026-10-09T00:00:00Z', limitations: ['Abstract only; generalizability unknown.'],
    findings: [{ finding_ref: 'finding:1', text: 'A bounded claim.\nUncertainty: unknown scope',
      citation_observation_refs: ['observation:1'] }] },
  sources: [{ id: 'observation:1', url: 'https://example.com/study' }],
}
beforeEach(() => { vi.restoreAllMocks(); props.onAuthError.mockClear() })

it('restores a persisted briefing after remount without starting another run', async () => {
  const fetch = vi.fn(async () => Response.json({ available: true, research: result }))
  vi.stubGlobal('fetch', fetch)
  const first = render(<Research {...props} />)
  expect(await screen.findByText('Limited evidence')).toBeInTheDocument()
  expect(screen.getByText('Abstract only; generalizability unknown.')).toBeInTheDocument()
  expect(screen.getByRole('link')).toHaveAttribute('href', 'https://example.com/study')
  first.unmount()
  render(<Research {...props} />)
  await screen.findByText('Limited evidence')
  expect(fetch.mock.calls).toHaveLength(2)
})

it('launches with a key and exact version that survive acknowledgement loss and remount', async () => {
  const calls: RequestInit[] = []
  vi.stubGlobal('fetch', vi.fn(async (_url, init: RequestInit) => {
    calls.push(init)
    return init.method === 'POST' ? Response.json({}, { status: 503 }) : Response.json({ available: true, research: null })
  }))
  const user = userEvent.setup()
  const first = render(<Research {...props} />)
  await user.click(await screen.findByRole('button', { name: 'Research now' }))
  first.unmount()
  render(<Research {...props} />)
  await user.click(await screen.findByRole('button', { name: 'Research now' }))
  const launches = calls.filter(call => call.method === 'POST').map(call => JSON.parse(call.body as string))
  expect(launches).toHaveLength(2)
  expect(launches[0]).toEqual(launches[1])
  expect(launches[0].expected_edit_token).toBe('version-token')
})

it('does not render unsafe citation links or source instructions as HTML', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ available: true, research: {
    ...result, sources: [{ id: 'observation:1', url: 'javascript:alert(1)' }],
    briefing: { ...result.briefing, summary: '<script>invent results</script>' },
  } })))
  render(<Research {...props} />)
  expect(await screen.findByText('<script>invent results</script>')).toBeInTheDocument()
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
})

it('clears previous result on version change and drops delayed old reads', async () => {
  let release: (value: Response) => void = () => {}
  let calls = 0
  vi.stubGlobal('fetch', vi.fn(async () => {
    calls++
    if (calls === 1) return await new Promise<Response>(resolve => { release = resolve })
    return Response.json({ available: true, research: null })
  }))
  const component = render(<Research {...props} />)
  component.rerender(<Research {...props} etag='"changed"' />)
  await screen.findByRole('button', { name: 'Research now' })
  release(Response.json({ available: true, research: result }))
  await waitFor(() => expect(calls).toBe(2))
  expect(screen.queryByText('Limited evidence')).not.toBeInTheDocument()
})

it('routes authentication failure to existing sign-in handling', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({}, { status: 401 })))
  render(<Research {...props} />)
  await waitFor(() => expect(props.onAuthError).toHaveBeenCalledTimes(1))
})

it('hides research when server composition is disabled', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ available: false, research: null })))
  render(<Research {...props} />)
  await waitFor(() => expect(fetch).toHaveBeenCalled())
  expect(screen.queryByRole('button', { name: 'Research now' })).not.toBeInTheDocument()
})
