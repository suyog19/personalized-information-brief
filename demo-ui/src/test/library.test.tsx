import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from '../App'
import type { Assumption, LibraryAnswer, LibraryDocument } from '../library/api'

// TEST-ONLY synthetic data: made-up documents, answers and statements. No real model or provider is called.
const DOC = 'doc_' + 'd'.repeat(32)
const ANS = 'ans_' + 'a'.repeat(32)
const ASM = 'asm_' + '1'.repeat(32)
const OWN = 'asm_' + '2'.repeat(32)
const TRK = 'trk_' + '3'.repeat(32)

type Reply = { status?: number; body?: unknown }
type Handler = (url: URL, method: string, body: unknown) => Reply | undefined
let calls: { method: string; path: string; body: unknown }[] = []
let capabilities: Record<string, unknown> = {}

function install(handler: Handler) {
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo, init: RequestInit = {}) => {
    const url = new URL(String(input), 'http://localhost')
    const method = init.method ?? 'GET'
    const body = typeof init.body === 'string' ? JSON.parse(init.body) : init.body ?? null
    calls.push({ method, path: url.pathname, body })
    const own = handler(url, method, body)
    const reply = (r: Reply) => new Response(JSON.stringify(r.body ?? {}), { status: r.status ?? 200, headers: { 'content-type': 'application/json' } })
    if (own) return reply(own)
    if (url.pathname === '/auth/local/login') return reply({ body: { accessToken: 'tok-lib' } })
    if (url.pathname === '/me') return reply({ body: { user: { emailId: 'a@b.test', status: 'ACTIVE', roles: ['USER'] } } })
    if (url.pathname === '/api/v1/capabilities') return reply({ body: { research_workbench: true, ...capabilities } })
    if (url.pathname === '/api/v1/tracking') return reply({ body: { items: [] } })
    if (url.pathname === '/api/v1/library/answers' && method === 'GET') return reply({ body: { answers: [] } })
    return reply({ status: 404, body: { error: { code: 'NOT_FOUND', message: 'Not found.' } } })
  }))
}

const doc = (over: Partial<LibraryDocument> = {}): LibraryDocument => ({
  id: DOC, title: 'Supplier plan', searchable: true, collections: [], created_at: '2026-11-20T00:00:00Z', updated_at: '2026-11-20T00:00:00Z',
  assumptions: { watched: 1, challenged: 1, proposed: 1 },
  latest: { version: 1, filename: 'supplier-plan.md', media_type: 'text/markdown', byte_size: 2048, status: 'READY', failure_code: null,
    pages_or_slides: null, passages: 3, uploaded_at: '2026-11-20T00:00:00Z', processed_at: '2026-11-20T00:00:00Z' },
  ...over,
})
const overview = (documents = [doc()], challenged = 1) => ({
  usage: { bytes: 2048, byte_limit: 500_000_000, documents: documents.length, document_limit: 200, file_byte_limit: 25_000_000 },
  documents, collections: [], answers: { max_calls: 200, max_usd: 5, used_calls: 2, used_usd: 0.01, approximate_questions_left: 99 },
  assumption_watch: { watched: 1, challenged },
})
const assumption = (over: Partial<Assumption> = {}): Assumption => ({
  id: ASM, document_id: DOC, document_title: 'Supplier plan', version: 1, kind: 'ASSUMPTION', statement: 'The steel tariff stays at 10 percent',
  quote: 'the tariff stays at 10 percent', location: 'section Market', origin: 'EXTRACTED',
  proposed_queries: [{ text: 'EU steel import tariff', flags: [] }], status: 'PROPOSED', approved_queries: null, tracking_id: null,
  watched_at: null, checks: 0, search_cadence: null, compare_cadence: 'IMMEDIATE', paused: false, watch_until: null, ended: false,
  last_compared_at: null, latest_check: null, ...over,
})
const watched = (over: Partial<Assumption> = {}) => assumption({
  status: 'WATCHED', approved_queries: ['EU steel import tariff'], tracking_id: TRK, search_cadence: 'WEEKLY', checks: 2,
  latest_check: { brief_id: 'brf_' + '9'.repeat(32), verdict: 'CHANGES', challenged: true, finding_quote: 'The tariff rose to 25 percent.',
    statement_quote: 'the tariff stays at 10 percent', explanation: 'The brief reports a higher tariff.', checked_at: '2026-11-25T00:00:00Z' },
  ...over,
})
const answer: LibraryAnswer = {
  id: ANS, question: 'What tariff does the plan assume?', outcome: 'ANSWERED', failure_code: null,
  sentences: [{ text: 'The plan assumes the steel tariff stays at 10 percent.', citations: [1] }], unanswered_part: null,
  citations: [{ number: 1, deleted: false, document_id: DOC, title: 'Supplier plan', version: 1, passage: 1, location: 'section Market', quote: 'the tariff stays at 10 percent' }],
  removed_sentences: 0, previous_answer_id: null, scope: {}, cost: { status: 'KNOWN', usd: 0.003, model_calls: 2 }, created_at: '2026-11-26T00:00:00Z',
}
const watchList = (items: Assumption[]) => ({
  assumptions: items, watched: items.length, challenged: items.filter(a => a.latest_check?.challenged).length, watch_limit: 20,
  label: 'Automatic comparison by PIB, not part of the reviewed brief.', preferences: { paused_all: false, alert_only_challenged: false },
  monthly: { max_usd: 5, used_usd: 0.02 }, check_estimate_usd: 0.004,
})
const documentView = (items: Assumption[]) => ({
  document_id: DOC, ready: true, current_version: 1, assumptions: items, watch_limit: 20, watched_total: 0, note: 'Only approved words are searched.',
  check_estimate_usd: 0.004, own_limit: 30,
  extraction: { outcome: 'EXTRACTED', failure_code: null, version: 1, passages_read: 3, passages_total: 3, proposed: 1, rejected: 0, created_at: '2026-11-25T00:00:00Z' },
})

async function signIn() {
  const user = userEvent.setup()
  render(<App />)
  await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Sign out' })
  return user
}
const open = (path: string) => history.pushState(null, '', path)

beforeEach(() => { calls = []; capabilities = { library: true }; open('/') })
afterEach(() => { vi.unstubAllGlobals() })

describe('Ask My Knowledge in the demo UI', () => {
  it('offers My documents only when the Library capability is on', async () => {
    capabilities = {}
    install(() => undefined)
    await signIn()
    expect(screen.queryByRole('link', { name: 'My documents' })).not.toBeInTheDocument()
    expect(calls.some(c => c.path.startsWith('/api/v1/library'))).toBe(false)
  })

  it('shows documents and the review bar, and asking opens the answer with its sources', async () => {
    install((url, method) => {
      if (url.pathname === '/api/v1/library') return { body: overview() }
      if (url.pathname === '/api/v1/library/watch') return { body: watchList([watched()]) }
      if (url.pathname === '/api/v1/library/answers' && method === 'POST') return { body: answer }
      if (url.pathname === `/api/v1/library/answers/${ANS}`) return { body: answer }
    })
    const user = await signIn()
    await user.click(screen.getByRole('link', { name: 'My documents' }))
    expect(await screen.findByText('Supplier plan')).toBeInTheDocument()
    expect(await screen.findByText(/may change a statement you watch/)).toBeInTheDocument()
    expect(screen.getByText(/About 99 questions left/)).toBeInTheDocument()
    await user.type(screen.getByLabelText('Ask your documents'), 'What tariff does the plan assume?')
    await user.click(screen.getByRole('button', { name: 'Ask' }))
    expect(await screen.findByRole('heading', { name: 'What tariff does the plan assume?' })).toBeInTheDocument()
    expect(location.pathname).toBe(`/documents/answers/${ANS}`)
    expect(calls.find(c => c.method === 'POST' && c.path === '/api/v1/library/answers')!.body).toEqual({ question: 'What tariff does the plan assume?' })
    expect(within(screen.getByRole('complementary', { name: 'Sources' })).getByText(/the tariff stays at 10 percent/)).toBeInTheDocument()
  })

  it('watches a cited answer sentence in one step: adds it with its quote, screens the words, then watches', async () => {
    install((url, method, body) => {
      if (url.pathname === '/api/v1/library') return { body: overview([doc({ assumptions: { watched: 0, challenged: 0, proposed: 0 } })], 0) }
      if (url.pathname === `/api/v1/library/answers/${ANS}`) return { body: answer }
      if (url.pathname === `/api/v1/library/documents/${DOC}/assumptions/own`) {
        const b = body as { statement: string; queries: string[] }
        return { body: documentView([assumption({ id: OWN, origin: 'OWNER', statement: b.statement, proposed_queries: b.queries.map(text => ({ text, flags: [] })) })]) }
      }
      if (url.pathname === `/api/v1/library/assumptions/${OWN}/screen`) return { body: { queries: [{ text: 'EU steel import tariff', flags: [] }] } }
      if (url.pathname === `/api/v1/library/assumptions/${OWN}/watch` && method === 'POST') return { body: { ...watched({ id: OWN }), created_tracking_id: TRK } }
    })
    open(`/documents/answers/${ANS}`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: /^Watch: The plan assumes/ }))
    const dialog = screen.getByRole('dialog', { name: 'Watch this statement' })
    expect(within(dialog).getByLabelText('Statement')).toHaveValue('The plan assumes the steel tariff stays at 10 percent.')
    await user.type(within(dialog).getByLabelText('Add search words'), 'EU steel import tariff{Enter}')
    await user.click(within(dialog).getByRole('button', { name: 'Monthly' }))
    await user.click(within(dialog).getByRole('button', { name: 'Start watching' }))
    expect(await screen.findByText(/^Watching\. PIB follows your search words/)).toBeInTheDocument()
    const writes = calls.filter(c => c.method === 'POST' && c.path.includes('/assumptions'))
    expect(writes.map(c => c.path.split('/').pop())).toEqual(['own', 'screen', 'watch'])
    expect(writes[0].body).toEqual({ statement: 'The plan assumes the steel tariff stays at 10 percent.', kind: 'ASSUMPTION', queries: ['EU steel import tariff'], quote: 'the tariff stays at 10 percent' })
    expect(writes[2].body).toEqual({ queries: ['EU steel import tariff'], search_cadence: 'MONTHLY', compare_cadence: 'IMMEDIATE' })
  })

  it('blocks watching when search words may reveal private details, and never sends the watch', async () => {
    install(url => {
      if (url.pathname === '/api/v1/library') return { body: overview([doc()], 0) }
      if (url.pathname === `/api/v1/library/documents/${DOC}/assumptions`) return { body: documentView([assumption()]) }
      if (url.pathname === `/api/v1/library/assumptions/${ASM}/screen`) return { body: { queries: [{ text: 'Supplier plan pricing', flags: ['DOCUMENT_NAME'] }] } }
    })
    open(`/documents/${DOC}`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: 'Watch' }))
    const dialog = screen.getByRole('dialog', { name: 'Watch this statement' })
    expect(within(dialog).getByText('EU steel import tariff')).toBeInTheDocument()
    await user.click(within(dialog).getByRole('button', { name: 'Start watching' }))
    expect(await within(dialog).findByText(/uses words from the document’s name/)).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Start watching' })).toBeDisabled()
    expect(calls.some(c => c.path.endsWith('/watch'))).toBe(false)
  })

  it('marks a found statement not relevant without any AI call', async () => {
    install((url, method) => {
      if (url.pathname === '/api/v1/library') return { body: overview([doc()], 0) }
      if (url.pathname === `/api/v1/library/documents/${DOC}/assumptions`) return { body: documentView([assumption()]) }
      if (url.pathname === `/api/v1/library/assumptions/${ASM}` && method === 'PATCH') return { body: assumption({ status: 'DISMISSED' }) }
    })
    open(`/documents/${DOC}`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: 'Not relevant' }))
    expect(await screen.findByText('Marked as not relevant.')).toBeInTheDocument()
    expect(calls.find(c => c.method === 'PATCH')!.body).toEqual({ status: 'DISMISSED' })
    expect(calls.some(c => c.method === 'POST' && c.path.endsWith('/assumptions'))).toBe(false)
  })

  it('puts what needs review first on Watching, with the document beside the brief, and pauses from the list', async () => {
    const quiet = watched({ id: OWN, statement: 'Lithium stays below 12,000 dollars', latest_check: null, checks: 0 })
    install((url, method) => {
      if (url.pathname === '/api/v1/library/watch') return { body: watchList([quiet, watched()]) }
      if (url.pathname === `/api/v1/library/assumptions/${OWN}/settings` && method === 'PATCH') return { body: { ...quiet, paused: true } }
      if (url.pathname === '/api/v1/library/watch/preferences') return { body: { paused_all: true, alert_only_challenged: false } }
    })
    open('/documents/watching')
    const user = await signIn()
    const review = await screen.findByRole('region', { name: /Needs your review/ })
    expect(within(review).getByText('“The tariff rose to 25 percent.”')).toBeInTheDocument()
    expect(within(review).getByText('“the tariff stays at 10 percent”')).toBeInTheDocument()
    expect(within(review).getByRole('link', { name: 'Open brief' })).toHaveAttribute('href', `/r/${TRK}?tab=brief`)
    const row = screen.getByText('Lithium stays below 12,000 dollars').closest('li')!
    expect(within(row).getByText('No news yet')).toBeInTheDocument()
    await user.click(within(row).getByRole('button', { name: 'Pause' }))
    expect(await screen.findByText('Paused.')).toBeInTheDocument()
    expect(calls.find(c => c.method === 'PATCH' && c.path.endsWith('/settings'))!.body).toEqual({ paused: true })
    await user.click(screen.getByLabelText('Pause all watching'))
    expect(calls.find(c => c.path.endsWith('/watch/preferences'))!.body).toEqual({ paused_all: true })
  })

  it('ends the session when a Library call returns 401', async () => {
    install(url => { if (url.pathname === '/api/v1/library') return { status: 401, body: { error: { code: 'UNAUTHENTICATED', message: 'Sign in.' } } } })
    open('/documents')
    await signIn().catch(() => undefined)
    expect(await screen.findByText('Please sign in to continue.')).toBeInTheDocument()
  })
})
