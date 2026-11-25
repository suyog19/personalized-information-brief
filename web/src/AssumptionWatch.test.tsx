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
  status: 'PROPOSED', approved_queries: null, tracking_id: null, watched_at: null, checks: 0, latest_check: null, ...extra,
})
const value = (items: Assumption[], extraction: Value['extraction'] = null): Value => ({
  document_id: DOC, ready: true, current_version: 1, extraction, assumptions: items,
  watch_limit: 10, watched_total: 0, note: 'Finding statements uses one paid model call.',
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
  await user.click(screen.getByRole('button', { name: 'Approve and watch' }))
  const watch = calls.find(c => c.url.endsWith('/watch'))
  expect(JSON.parse(String(watch?.init.body))).toEqual({ queries: ['EU steel import tariff changes'] })
  expect(await screen.findByText(/A new followed item was created/)).toBeVisible()
})

test('a brief shows checks of the owner’s documents labelled as PIB’s own check', async () => {
  mock(() => ({
    brief_id: BRF, checked: 1, label: "PIB's automatic check of your document against this brief. It is not part of the reviewed brief.",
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
  mock(() => ({ brief_id: BRF, checked: 2, label: 'x', checks: [] }))
  const { container } = render(<BriefChecks token="t" trackingId={TRK} briefId={BRF} onExpired={vi.fn()} />)
  await new Promise(resolve => setTimeout(resolve, 20))
  expect(container).toBeEmptyDOMElement()
})
