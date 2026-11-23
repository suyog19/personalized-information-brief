import { act, cleanup, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { ResearchProgress, ResearchResult, ResearchSummary, SafeResearchSummaryText } from './ResearchResult'
import { researchFixture } from './research-fixtures'

afterEach(() => { cleanup(); vi.restoreAllMocks() })
function show(onExpired = vi.fn()) { render(<ResearchResult token="test-only" id="trk_fixture" etag='"version-7"' onExpired={onExpired} />) }

test.each(['token', 'id', 'etag'] as const)('publication availability clears on %s changes before another authorized response', async field => {
  const props = { token: 'test-only', id: 'trk_fixture', etag: '"version-7"' }
  let finish!: (response: Response) => void
  const pending = new Promise<Response>(resolve => { finish = resolve })
  let reads = 0
  vi.spyOn(globalThis, 'fetch').mockImplementation(async url => {
    if (String(url).endsWith('/research')) {
      reads++
      return reads === 1 ? new Response(JSON.stringify({ available: false, run: null, briefs_available: true })) : pending
    }
    return new Response(JSON.stringify({ briefs: [], next_cursor: null }))
  })
  const available = vi.fn(), expired = vi.fn()
  const view = render(<ResearchResult {...props} onExpired={expired} onBriefsAvailable={available} />)
  await waitFor(() => expect(available).toHaveBeenLastCalledWith(true))
  view.rerender(<ResearchResult {...props} {...{ [field]: 'different' }} onExpired={expired} onBriefsAvailable={available} />)
  await waitFor(() => expect(reads).toBe(2))
  expect(available).toHaveBeenLastCalledWith(false)
  view.unmount()
  const count = available.mock.calls.length
  await act(async () => { finish(new Response(JSON.stringify({ available: false, run: null, briefs_available: true }))) })
  expect(available).toHaveBeenCalledTimes(count)
  expect(available).toHaveBeenLastCalledWith(false)
})

test('published partial briefing shows citations, uncertainty and limitations', () => {
  render(<ResearchSummary run={researchFixture} />)
  expect(screen.getByText('Partial result')).toBeVisible()
  expect(screen.getByText('Missing comparative evidence')).toBeVisible()
  expect(screen.getByText('Comparison incomplete')).toBeVisible()
  expect(screen.getAllByText('Limited evidence')).toHaveLength(1)
  expect(screen.getAllByRole('link', { name: 'Inspected source' })).toHaveLength(2)
  expect(screen.getAllByRole('link', { name: 'Inspected source' })[0]).toHaveAttribute('href', 'https://example.org/source')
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
test('summary renders only exact admitted source Markdown links and escapes HTML', () => {
  render(<SafeResearchSummaryText text='Read [original source](https://example.org/source). <img src=x onerror=bad()>' run={researchFixture} />)
  expect(screen.getByRole('link', { name: 'original source' })).toHaveAttribute('href', 'https://example.org/source')
  expect(screen.getByText(/<img src=x onerror=bad\(\)>/)).toBeVisible()
  expect(document.querySelector('img')).toBeNull()
})
test.each(['https://unadmitted.example/source', 'https://example.org/source#extra', 'javascript:alert(1)', 'https://user:password@example.org/source'])('summary keeps unsafe or unadmitted link escaped text (%s)', url => {
  const text = `[<script>bad()</script>](${url})`
  render(<SafeResearchSummaryText text={text} run={researchFixture} />)
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
  expect(screen.getByText(text)).toBeVisible()
  expect(document.querySelector('script')).toBeNull()
})
test.each(['javascript:evil', 'https://user:password@example.org/source'])('unsafe observed URL cannot authorize Markdown links (%s)', url => {
  render(<SafeResearchSummaryText text={`[source](${url})`} run={{ ...researchFixture, observations: [{ ...researchFixture.observations[0], source_url: url }] }} />)
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
})
test('admitted summary link labels remain escaped text', () => {
  render(<SafeResearchSummaryText text='[<script>bad()</script>](https://example.org/source)' run={researchFixture} />)
  expect(screen.getByRole('link', { name: '<script>bad()</script>' })).toHaveAttribute('href', 'https://example.org/source')
  expect(document.querySelector('script')).toBeNull()
})
test('repeated cited windows retain per-finding links and refs but one source permission notice', async () => {
  const notice = 'Original author. Full required copyright notice retained once.'
  const source = { ...researchFixture.observations[0], attribution_notice: notice, license_url: 'https://example.org/licence' }
  const second = { ...source, observation_ref: 'observation:second-window', retrieved_at: '2026-10-13T02:00:00Z' }
  const run = { ...researchFixture, observations: [source, second], briefing: { ...researchFixture.briefing!, findings: [researchFixture.briefing!.findings[0], { finding_ref: 'finding:second', text: 'Another bounded claim', citation_observation_refs: [second.observation_ref] }] } }
  const { container } = render(<ResearchSummary run={run} />)
  expect(screen.getAllByText(notice)).toHaveLength(1)
  expect(screen.getAllByRole('link', { name: 'Source licence' })).toHaveLength(1)
  const findings = container.querySelector('.research-findings') as HTMLElement
  expect(within(findings).getAllByRole('link', { name: 'Inspected source' })).toHaveLength(2)
  expect(within(findings).getByText(source.observation_ref)).toBeInTheDocument()
  expect(within(findings).getByText(second.observation_ref)).toBeInTheDocument()
  const sources = screen.getByRole('region', { name: 'Briefing sources' })
  await userEvent.setup().click(within(sources).getByText('Inspected windows and retrieval times (2)'))
  expect(within(sources).getByText(source.observation_ref)).toBeVisible()
  expect(within(sources).getByText(second.observation_ref)).toBeVisible()
  expect(sources.querySelectorAll('time')).toHaveLength(2)
})
test('different source permissions are not merged even when source URL matches', () => {
  render(<ResearchSummary run={{ ...researchFixture, observations: [
    { ...researchFixture.observations[0], attribution_notice: 'First licence notice', license_url: 'https://example.org/licence-one' },
    { ...researchFixture.observations[0], observation_ref: 'observation:other-licence', attribution_notice: 'Second licence notice', license_url: 'https://example.org/licence-two' },
  ] }} />)
  expect(screen.getByText('First licence notice')).toBeVisible()
  expect(screen.getByText('Second licence notice')).toBeVisible()
  expect(screen.getAllByRole('link', { name: 'Source licence' })).toHaveLength(2)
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
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ available: true, run: { ...researchFixture, status, rerun_eligible: false } })))
  show(); await waitFor(() => expect(screen.queryByText('Loading research…')).not.toBeInTheDocument())
  expect(screen.queryByRole('button', { name: 'Research again' })).not.toBeInTheDocument()
})
test('server-confirmed settled failed run can explicitly start one linked successor', async () => {
  const failed = { ...researchFixture, status: 'FAILED', rerun_eligible: true, briefing: null, outcome: null, error: 'A semantic output did not satisfy the contract.' }
  const successor = { ...failed, run_id: 'res_' + '3'.repeat(32), status: 'RUNNING', rerun_eligible: false, error: null }
  let finish!: (response: Response) => void
  const fetch = vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ available: true, run: failed })))
    .mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
    .mockResolvedValue(new Response(JSON.stringify({ available: true, run: successor })))
  show()
  const again = await screen.findByRole('button', { name: 'Research again' })
  expect(screen.getByText('The server has confirmed that this failed run is settled and eligible for a new attempt.')).toBeVisible()
  await userEvent.setup().dblClick(again)
  expect(fetch.mock.calls.filter(call => call[1]?.method === 'POST')).toHaveLength(1)
  expect(JSON.parse(fetch.mock.calls[1][1]!.body as string)).toEqual({ rerun_of: researchFixture.run_id })
  expect(fetch.mock.calls[1][1]?.headers).toMatchObject({ 'If-Match': '"version-7"' })
  finish(new Response(JSON.stringify(successor), { status: 202 }))
  await screen.findByText('Research in progress')
  expect(screen.queryByRole('button', { name: 'Research again' })).not.toBeInTheDocument()
})
test.each(['COMPLETED', 'FAILED'] as const)('missing server eligibility never offers %s paid rerun', async status => {
  const { rerun_eligible: _, ...run } = researchFixture
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ available: true, run: { ...run, status } })))
  show(); await waitFor(() => expect(screen.queryByText('Loading research…')).not.toBeInTheDocument())
  expect(screen.queryByRole('button', { name: 'Research again' })).not.toBeInTheDocument()
})
test.each(['CANCELLED', 'SUPERSEDED', 'REVOKED', 'QUEUED', 'RUNNING'] as const)('unsupported %s state cannot rerun even with inconsistent eligibility flag', async status => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ available: true, run: { ...researchFixture, status, rerun_eligible: true } })))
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
  await screen.findByText('Fixture briefing', {}, { timeout: 6500 })
  expect(fetch.mock.calls).toHaveLength(2)
  expect(screen.queryByText('Research in progress')).not.toBeInTheDocument()
}, 10000)
test.each([401, 403, 404, 409, 503])('protected read error %s clears content', async status => {
  vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status }))
  const expired = vi.fn(); show(expired)
  if (status === 401) await waitFor(() => expect(expired).toHaveBeenCalledOnce())
  else await screen.findByRole('alert')
  if (status !== 401) expect(expired).not.toHaveBeenCalled()
  expect(screen.queryByText('Fixture briefing')).not.toBeInTheDocument()
})


test('reviewed findings blocked at Attention are distinguished from technical failure and silence', () => {
  render(<ResearchSummary run={{ ...researchFixture, status: 'FAILED', publication_stopped_at: 'ATTENTION', error: 'Independent Attention review rejected the communication proposal.' }} />)
  expect(screen.getByText('Reviewed research · final brief not published')).toBeVisible()
  expect(screen.queryByText('Technical failure')).not.toBeInTheDocument()
  expect(screen.queryByText('A bounded claim')).not.toBeInTheDocument()
  expect(screen.queryByText(/no news/i)).not.toBeInTheDocument()
})

test('temporary authority wait preserves an honest progress message without publication', () => {
  render(<ResearchSummary run={{ ...researchFixture, status: 'RUNNING', waiting_for_authority: true, outcome: null, briefing: null }} />)
  expect(screen.getByText('Research paused temporarily')).toBeVisible()
  expect(screen.getByText(/Your progress is preserved/)).toBeVisible()
  expect(screen.queryByText('Fixture briefing')).not.toBeInTheDocument()
  expect(screen.queryByText('Technical failure')).not.toBeInTheDocument()
})

const progress = [
  { kind: 'research.search', actor: 'tool', summary: 'received 7, kept 7', occurred_at: '2026-11-21T07:09:03Z' },
  { kind: 'research.inspect', actor: 'tool', summary: 'Authorized original-source passage inspected' },
  { kind: 'operation.completed', operation: 'propose', latency_ms: 13400 },
  { kind: 'brief.composition.started', actor: 'composer', summary: 'Final brief composition admitted.' },
  { kind: 'operation.completed', operation: 'brief:compose:0', latency_ms: 8100 },
  { kind: 'operation.completed', operation: 'brief:fidelity:0', latency_ms: 3500 },
]

test('running research shows completed steps and the current brief-writing step', () => {
  render(<ResearchProgress run={{ ...researchFixture, status: 'RUNNING', progress }} />)
  const research = screen.getByRole('heading', { name: 'Research steps' }).nextElementSibling as HTMLElement
  expect(within(research).getByText('Web search')).toBeVisible()
  expect(within(research).getByText('received 7, kept 7')).toBeVisible()
  expect(within(research).getByText('Findings drafted from inspected pages')).toBeVisible()
  expect(within(research).queryByText('Research in progress…')).toBeNull()
  const brief = screen.getByRole('heading', { name: 'Brief writing steps' }).nextElementSibling as HTMLElement
  expect(within(brief).getByText('Brief draft 1 written')).toBeVisible()
  expect(within(brief).getByText('Fidelity check of draft 1 done')).toBeVisible()
  expect(within(brief).getByText('Writing and checking the brief…')).toBeVisible()
})

test('completed published research keeps both step lists visible outside the collapsed result', async () => {
  const run = { ...researchFixture, status: 'COMPLETED', final_brief_status: 'PUBLISHED', progress: [...progress, { kind: 'brief.publication.completed', actor: 'publication', summary: 'Final brief durably published.' }] }
  vi.spyOn(globalThis, 'fetch').mockImplementation(async url => String(url).endsWith('/research')
    ? new Response(JSON.stringify({ available: true, run }))
    : new Response(JSON.stringify({ briefs: [], next_cursor: null })))
  show()
  expect(await screen.findByRole('heading', { name: 'Research steps' })).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Brief writing steps' })).toBeVisible()
  expect(screen.getByText('Brief publication')).toBeVisible()
  expect(screen.queryByText('Writing and checking the brief…')).toBeNull()
})

test('no progress is rendered for an idle run without steps', () => {
  const view = render(<ResearchProgress run={{ ...researchFixture, status: 'COMPLETED', progress: [] }} />)
  expect(view.container).toBeEmptyDOMElement()
})
