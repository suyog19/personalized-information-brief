import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ResearchResult, ResearchSummary } from './ResearchResult'
import { researchFixture } from './research-fixtures'

afterEach(() => { cleanup(); vi.restoreAllMocks() })
function show(onExpired = vi.fn()) { render(<ResearchResult token="test-only" id="trk_fixture" etag='"version-7"' onExpired={onExpired} />) }

test('published partial briefing shows citations, uncertainty and limitations', () => {
  render(<ResearchSummary run={researchFixture} />)
  expect(screen.getByText('Partial result')).toBeVisible()
  expect(screen.getByText('Missing comparative evidence')).toBeVisible()
  expect(screen.getByText('Comparison incomplete')).toBeVisible()
  expect(screen.getAllByText('Limited evidence')).toHaveLength(1)
  expect(screen.getByRole('link', { name: 'Inspected source' })).toHaveAttribute('href', 'https://example.org/source')
})
test('withheld fully-supported proposal is not displayed as supported publication', () => {
  render(<ResearchSummary run={{ ...researchFixture, outcome: { ...researchFixture.outcome!, assessment: 'SUFFICIENT' }, publication: { eligible: false, disposition: 'WITHHELD', reason: 'Material objection' } }} />)
  expect(screen.getByText('Research completed · publication withheld')).toBeVisible()
  expect(screen.queryByText('Supported result')).not.toBeInTheDocument()
  expect(screen.queryByText('A bounded claim')).not.toBeInTheDocument()
  expect(screen.getByText(/Material objection/)).toBeVisible()
})
test('source URLs cannot execute scripts and source text stays plain text', () => {
  render(<ResearchSummary run={{ ...researchFixture, observations: [{ ...researchFixture.observations[0], source_url: 'javascript:alert(1)', source_title: '<script>bad()</script>' }] }} />)
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
  expect(document.querySelector('script')).toBeNull()
})
test('required source attribution renders as escaped plain text', () => {
  render(<ResearchSummary run={{ ...researchFixture, observations: [{ ...researchFixture.observations[0], attribution_notice: 'Source copyright <script>bad()</script>; attribution required' }] }} />)
  expect(screen.getByText('Source copyright <script>bad()</script>; attribution required')).toBeVisible()
  expect(document.querySelector('script')).toBeNull()
})
test('independent source licence and mapping links are safe while acquisition internals stay diagnostic', () => {
  render(<ResearchSummary run={{ ...researchFixture, observations: [{ ...researchFixture.observations[0], license_url: 'https://creativecommons.org/licenses/by/4.0/', source_mapping_url: 'https://github.com/example/docs/blob/main/content.md', acquisition_origin: 'INDEPENDENT_ORIGINAL' }] }} />)
  expect(screen.getByRole('link', { name: 'Source licence' })).toHaveAttribute('href', 'https://creativecommons.org/licenses/by/4.0/')
  expect(screen.getByRole('link', { name: 'Original-source mapping' })).toHaveAttribute('href', 'https://github.com/example/docs/blob/main/content.md')
  expect(screen.queryByText(/Acquisition:/)).not.toBeInTheDocument()
})
test('unsafe source licence and mapping URLs do not become links', () => {
  render(<ResearchSummary run={{ ...researchFixture, observations: [{ ...researchFixture.observations[0], license_url: 'javascript:alert(1)', source_mapping_url: 'https://secret:password@example.org/' }] }} />)
  expect(screen.queryByRole('link', { name: 'Source licence' })).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Original-source mapping' })).not.toBeInTheDocument()
})
test('completed publication without retained briefing does not assert a supported result', () => {
  render(<ResearchSummary run={{ ...researchFixture, briefing: null }} />)
  expect(screen.getByText('Research completed · briefing unavailable')).toBeVisible()
  expect(screen.queryByText('Supported result')).not.toBeInTheDocument()
  expect(screen.queryByText('Partial result')).not.toBeInTheDocument()
})
test.each(['SUPERSEDED', 'REVOKED', 'CANCELLED', 'FAILED'] as const)('terminal %s cannot render old semantic result fields', status => {
  render(<ResearchSummary run={{ ...researchFixture, status }} />)
  expect(screen.queryByText('Fixture briefing')).not.toBeInTheDocument()
  expect(screen.queryByText('Limited evidence')).not.toBeInTheDocument()
  expect(screen.queryByText('Missing comparative evidence')).not.toBeInTheDocument()
})
test('start binds etag and repeated clicks dispatch a single command then restore retained run', async () => {
  let finish!: (value: Response) => void
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: null })))
    .mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
    .mockResolvedValue(new Response(JSON.stringify({ available: true, run: researchFixture })))
  show()
  const user = userEvent.setup()
  const start = await screen.findByRole('button', { name: 'Research now' })
  await user.dblClick(start)
  expect(fetch.mock.calls.filter(call => call[1]?.method === 'POST')).toHaveLength(1)
  expect(fetch.mock.calls[1][1]?.headers).toMatchObject({ 'If-Match': '"version-7"' })
  finish(new Response(JSON.stringify(researchFixture), { status: 202 }))
  await screen.findByText('Fixture briefing')
  expect(screen.queryByRole('button', { name: 'Research now' })).not.toBeInTheDocument()
})
test('explicit rerun links completed predecessor and duplicate clicks dispatch one command', async () => {
  let finish!: (value: Response) => void
  const successor = { ...researchFixture, run_id: 'res_' + '3'.repeat(32), status: 'RUNNING', briefing: null, outcome: null }
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: researchFixture })))
    .mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
    .mockResolvedValue(new Response(JSON.stringify({ available: true, run: successor })))
  show()
  const again = await screen.findByRole('button', { name: 'Research again' })
  expect(again).toHaveAccessibleDescription('This starts a new research run within your approved budget.')
  await userEvent.setup().dblClick(again)
  expect(fetch.mock.calls.filter(call => call[1]?.method === 'POST')).toHaveLength(1)
  expect(JSON.parse(fetch.mock.calls[1][1]!.body as string)).toEqual({ rerun_of: researchFixture.run_id })
  expect(fetch.mock.calls[1][1]?.headers).toMatchObject({ 'If-Match': '"version-7"' })
  finish(new Response(JSON.stringify(successor), { status: 202 }))
  await screen.findByText('Research in progress')
  expect(screen.queryByRole('button', { name: 'Research again' })).not.toBeInTheDocument()
})
test.each(['FAILED', 'CANCELLED', 'RUNNING', 'QUEUED', 'SUPERSEDED', 'REVOKED'] as const)('does not offer paid rerun for %s', async status => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ available: true, run: { ...researchFixture, status } })))
  show(); await waitFor(() => expect(screen.queryByText('Loading research…')).not.toBeInTheDocument())
  expect(screen.queryByRole('button', { name: 'Research again' })).not.toBeInTheDocument()
})
test('unavailable gate does not offer a billable action', async () => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ available: false, run: null })))
  show(); await screen.findByText('Not researched yet.')
  expect(screen.queryByRole('button', { name: 'Research now' })).not.toBeInTheDocument()
})
test('cancellation addresses the retained opaque run and terminal state removes ongoing controls', async () => {
  const running = { ...researchFixture, status: 'RUNNING', briefing: null, outcome: null }
  const cancelled = { ...running, status: 'CANCELLED' }
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: running })))
    .mockResolvedValueOnce(new Response(JSON.stringify(cancelled)))
    .mockResolvedValue(new Response(JSON.stringify({ available: true, run: cancelled })))
  show()
  await userEvent.setup().click(await screen.findByRole('button', { name: 'Cancel research' }))
  await screen.findByText('cancelled')
  expect(fetch.mock.calls[1][0]).toBe(`/api/v1/tracking/trk_fixture/research/${researchFixture.run_id}/cancel`)
  expect(fetch.mock.calls[1][1]?.method).toBe('POST')
  expect(screen.queryByText('Research in progress')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Cancel research' })).not.toBeInTheDocument()
})
test('polls retained active run and stops showing progress when it completes', async () => {
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: { ...researchFixture, status: 'RUNNING', briefing: null, outcome: null } })))
    .mockResolvedValue(new Response(JSON.stringify({ available: true, run: researchFixture })))
  show(); await screen.findByText('Research in progress')
  await screen.findByText('Fixture briefing', {}, { timeout: 2500 })
  expect(fetch.mock.calls).toHaveLength(2)
  expect(screen.queryByText('Research in progress')).not.toBeInTheDocument()
})
test.each([401, 403, 404, 409, 503])('protected read error %s clears content', async status => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status }))
  const expired = vi.fn(); show(expired)
  if (status === 401) await waitFor(() => expect(expired).toHaveBeenCalledOnce())
  else await screen.findByRole('alert')
  expect(screen.queryByText('Fixture briefing')).not.toBeInTheDocument()
})
