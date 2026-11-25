import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { BriefChecks, DocumentAssumptions } from './AssumptionWatch'
import type { Assumption, DocumentAssumptions as Value } from './library-api'

afterEach(() => vi.restoreAllMocks())

const DOC = 'doc_' + 'a'.repeat(32)
const ASM = 'asm_' + 'b'.repeat(32)
const TRK = 'trk_' + '1'.repeat(32)
const BRF = 'brf_' + '2'.repeat(32)
const json = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } })

function mock(handler: (url: string, init: RequestInit) => unknown) {
  const calls: { url: string; init: RequestInit }[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init = {}) => {
    const url = String(input); calls.push({ url, init })
    const value = handler(url, init)
    return value instanceof Response ? value : json(value ?? {})
  })
  return calls
}

const assumption = (extra: Partial<Assumption> = {}): Assumption => ({
  id: ASM, document_id: DOC, document_title: 'Plan', version: 1, kind: 'ASSUMPTION',
  statement: 'The EU steel tariff stays at 10%', quote: 'tariff stays at 10 percent', location: 'page 3',
  proposed_queries: [{ text: 'Acme steel tariff', flags: ['DOCUMENT_NAME'] }],
  status: 'PROPOSED', approved_queries: null, tracking_id: null, watched_at: null, checks: 0, latest_check: null,
  search_cadence: null, compare_cadence: 'IMMEDIATE', paused: false, watch_until: null, ended: false, last_compared_at: null,
  origin: 'EXTRACTED', ...extra,
})
const value = (items: Assumption[], extraction: Value['extraction'] = null): Value => ({
  document_id: DOC, ready: true, current_version: 1, extraction, assumptions: items,
  watch_limit: 10, watched_total: 0, note: 'Finding statements uses one paid model call.', check_estimate_usd: 0.03,
})

test('finding statements is one explicit action with its cost stated', async () => {
  let current = value([])
  const calls = mock((url, init) => {
    if (init.method === 'POST') current = value([assumption()], {
      outcome: 'EXTRACTED', failure_code: null, version: 1, passages_read: 40, passages_total: 90,
      proposed: 1, rejected: 0, created_at: '2026-11-25T00:00:00Z' })
    return current
  })
  const user = userEvent.setup()
  render(<DocumentAssumptions token="t" documentId={DOC} onExpired={vi.fn()} />)
  expect(await screen.findByText(/one paid model call/)).toBeVisible()
  expect(calls.filter(c => c.init.method === 'POST')).toHaveLength(0)
  await user.click(screen.getByRole('button', { name: 'Find statements to watch' }))
  expect(await screen.findByText('The EU steel tariff stays at 10%', { exact: false })).toBeVisible()
  expect(screen.getByText(/Only the first 40 of 90 passages/)).toBeVisible()
})

test('flagged search words must be edited before the statement can be watched', async () => {
  const calls = mock((url, init) => {
    if (url.endsWith('/screen')) {
      const body = JSON.parse(String(init.body))
      return { queries: body.queries.map((text: string) => ({ text, flags: [] })) }
    }
    if (url.endsWith('/watch')) return { ...assumption({ status: 'WATCHED' }), created_tracking_id: TRK }
    return value([assumption()])
  })
  const user = userEvent.setup()
  render(<DocumentAssumptions token="t" documentId={DOC} onExpired={vi.fn()} />)
  await user.click(await screen.findByRole('button', { name: 'Watch…' }))
  expect(screen.getByText(/uses words from the document’s name/)).toBeVisible()
  expect(screen.getByRole('button', { name: 'Approve and watch' })).toBeDisabled()
  const input = screen.getByRole('textbox', { name: 'Search words 1' })
  await user.clear(input)
  await user.type(input, 'EU steel import tariff changes')
  await user.click(screen.getByRole('button', { name: 'Check words' }))
  await user.selectOptions(screen.getByRole('combobox', { name: 'How often to search' }), 'MONTHLY')
  await user.selectOptions(screen.getByRole('combobox', { name: 'How often to compare' }), 'WEEKLY')
  await user.click(screen.getByRole('button', { name: 'Approve and watch' }))
  const watch = calls.find(c => c.url.endsWith('/watch'))
  expect(JSON.parse(String(watch?.init.body))).toEqual({
    queries: ['EU steel import tariff changes'], search_cadence: 'MONTHLY', compare_cadence: 'WEEKLY' })
  expect(await screen.findByText(/A new followed item was created/)).toBeVisible()
})

test('a brief shows checks of the owner’s documents labelled as PIB’s own check', async () => {
  mock(() => ({
    brief_id: BRF, checked: 1, alert_only_challenged: true, label: "PIB's automatic check of your document against this brief. It is not part of the reviewed brief.",
    checks: [{ assumption_id: ASM, document_id: DOC, document_title: 'Plan', statement: 'The EU steel tariff stays at 10%',
      location: 'page 3', verdict: 'CHANGES', challenged: true, finding_id: 'fnd_1', finding_quote: 'tariff to 25 percent',
      statement_quote: 'stays at 10 percent', explanation: 'The rate moved.', checked_at: '2026-11-25T00:00:00Z' }],
  }))
  render(<BriefChecks token="t" trackingId={TRK} briefId={BRF} onExpired={vi.fn()} />)
  expect(await screen.findByText(/This brief may challenge a statement in your documents/)).toBeVisible()
  expect(screen.getByText(/It is not part of the reviewed brief/)).toBeVisible()
  expect(screen.getByText(/tariff to 25 percent/)).toBeVisible()
})

test('a brief without related checks shows nothing', async () => {
  mock(() => ({ brief_id: BRF, checked: 2, label: 'x', alert_only_challenged: true, checks: [] }))
  const { container } = render(<BriefChecks token="t" trackingId={TRK} briefId={BRF} onExpired={vi.fn()} />)
  await new Promise(resolve => setTimeout(resolve, 20))
  expect(container).toBeEmptyDOMElement()
})

test('supporting results stay quiet beside a brief until asked for', async () => {
  mock(() => ({
    brief_id: BRF, checked: 1, alert_only_challenged: true, label: 'PIB check',
    checks: [{ assumption_id: ASM, document_id: DOC, document_title: 'Plan', statement: 'Demand grows 4%',
      location: null, verdict: 'SUPPORTS', challenged: false, finding_id: 'fnd_1', finding_quote: 'demand rose 4 percent',
      statement_quote: 'grows', explanation: 'Matches.', checked_at: '2026-11-25T00:00:00Z' }],
  }))
  const user = userEvent.setup()
  render(<BriefChecks token="t" trackingId={TRK} briefId={BRF} onExpired={vi.fn()} />)
  expect(await screen.findByText(/This brief supports a statement in your documents/)).toBeVisible()
  expect(screen.queryByText(/demand rose 4 percent/)).toBeNull()
  await user.click(screen.getByRole('button', { name: 'Show' }))
  expect(await screen.findByText(/demand rose 4 percent/)).toBeVisible()
})

test('a watched statement can be paused and checked now after seeing the cost', async () => {
  let current = assumption({ status: 'WATCHED', approved_queries: ['EU steel import tariff changes'], tracking_id: TRK,
    search_cadence: 'WEEKLY', watched_at: '2026-11-25T00:00:00Z' })
  const calls = mock((url, init) => {
    if (url.endsWith('/settings')) { current = { ...current, ...JSON.parse(String(init.body)) }; return current }
    if (url.endsWith('/check')) return { assumption: current, outcome: 'COMPARED' }
    return value([current])
  })
  const user = userEvent.setup()
  render(<DocumentAssumptions token="t" documentId={DOC} onExpired={vi.fn()} />)
  await user.click(await screen.findByRole('button', { name: 'Pause' }))
  expect(await screen.findByText('Paused.', { selector: 'strong' })).toBeVisible()
  expect(JSON.parse(String(calls.find(c => c.url.endsWith('/settings'))?.init.body))).toEqual({ paused: true })
  await user.click(screen.getByRole('button', { name: 'Check now' }))
  expect(screen.getByText(/about \$0\.03 at most/)).toBeVisible()
  expect(calls.some(c => c.url.endsWith('/check'))).toBe(false)
  await user.click(screen.getByRole('button', { name: 'Compare now' }))
  expect(await screen.findByText('Compared with the newest brief.')).toBeVisible()
})

test('the owner can add a statement of their own at no AI cost', async () => {
  let current = value([])
  const calls = mock((url, init) => {
    if (url.endsWith('/assumptions/own')) {
      current = value([assumption({ statement: 'Diesel stays near 1.60 euros', quote: null, location: null, origin: 'OWNER',
        proposed_queries: [{ text: 'EU diesel price outlook', flags: [] }] })])
    }
    return current
  })
  const user = userEvent.setup()
  render(<DocumentAssumptions token="t" documentId={DOC} onExpired={vi.fn()} />)
  await user.click(await screen.findByRole('button', { name: 'Add your own statement' }))
  expect(screen.getByRole('button', { name: 'Add statement' })).toBeDisabled()
  await user.type(screen.getByRole('textbox', { name: 'Statement to watch' }), 'Diesel stays near 1.60 euros')
  await user.type(screen.getByRole('textbox', { name: 'Own search words 1' }), 'EU diesel price outlook')
  await user.selectOptions(screen.getByRole('combobox', { name: 'Type' }), 'NUMBER')
  await user.click(screen.getByRole('button', { name: 'Add statement' }))
  const added = calls.find(c => c.url.endsWith('/assumptions/own'))
  expect(JSON.parse(String(added?.init.body))).toEqual({
    statement: 'Diesel stays near 1.60 euros', kind: 'NUMBER', queries: ['EU diesel price outlook'] })
  expect(await screen.findByText(/Statement added at no AI cost/)).toBeVisible()
  expect(screen.getByText('Yours')).toBeVisible()
  expect(screen.getByText(/Your own statement, not linked to words/)).toBeVisible()
  expect(calls.filter(c => c.init.method === 'POST' && c.url.endsWith('/assumptions'))).toHaveLength(0)
})

test('a quote that is not in the document is refused with the reason', async () => {
  mock(url => url.endsWith('/own')
    ? json({ error: { code: 'ASSUMPTION_QUOTE_NOT_FOUND', message: 'Those words are not in the current version of this document.' } }, 422)
    : value([]))
  const user = userEvent.setup()
  render(<DocumentAssumptions token="t" documentId={DOC} onExpired={vi.fn()} />)
  await user.click(await screen.findByRole('button', { name: 'Add your own statement' }))
  await user.type(screen.getByRole('textbox', { name: 'Statement to watch' }), 'Tariff stays')
  await user.type(screen.getByRole('textbox', { name: 'Words from the document (optional)' }), 'made up words')
  await user.type(screen.getByRole('textbox', { name: 'Own search words 1' }), 'EU tariff')
  await user.click(screen.getByRole('button', { name: 'Add statement' }))
  expect(await screen.findByText(/not in the current version of this document/)).toBeVisible()
})

