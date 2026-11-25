import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { Library } from './Library'
import { failureText, size } from './library-api'
import type { LibraryAnswer, LibraryDocument, LibraryOverview } from './library-api'

afterEach(() => vi.restoreAllMocks())

const COL = 'col_' + 'a'.repeat(32)
const doc = (n: string, overrides: Partial<LibraryDocument['latest']> = {}, extra: Partial<LibraryDocument> = {}): LibraryDocument => ({
  id: 'doc_' + n.repeat(32), title: `Document ${n}`, searchable: true, collections: [], created_at: '2026-11-24T09:00:00Z', updated_at: '2026-11-24T09:00:00Z',
  latest: { version: 1, filename: `doc-${n}.pdf`, media_type: 'application/pdf', byte_size: 2048, status: 'READY', failure_code: null,
    pages_or_slides: 4, passages: 9, uploaded_at: '2026-11-24T09:00:00Z', processed_at: '2026-11-24T09:00:01Z', ...overrides },
  ...extra,
})
const overview = (): LibraryOverview => ({
  usage: { bytes: 3 * 1024 * 1024, byte_limit: 500 * 1024 * 1024, documents: 3, document_limit: 1000, file_byte_limit: 25 * 1024 * 1024 },
  documents: [
    doc('1', {}, { title: 'Supplier contract', collections: [COL] }),
    doc('2', { status: 'PROCESSING' }, { searchable: false, title: 'Pricing review' }),
    doc('3', { status: 'FAILED', failure_code: 'DOCUMENT_NO_TEXT' }, { searchable: false, title: 'Scanned invoice' }),
  ],
  collections: [{ id: COL, name: 'Supplier work', documents: 1 }],
  answers: { max_calls: 200, max_usd: 10, used_calls: 68, used_usd: 0.85, approximate_questions_left: 66 },
})
const answered: LibraryAnswer = {
  id: 'ans_' + 'b'.repeat(32), question: 'What is the delivery penalty?', outcome: 'ANSWERED', failure_code: null,
  sentences: [{ text: 'Late delivery costs 2% per week.', citations: [1] }, { text: 'Force majeure waives it.', citations: [2] }],
  unanswered_part: 'how penalties are invoiced',
  citations: [
    { number: 1, deleted: false, document_id: 'doc_' + '1'.repeat(32), title: 'Supplier contract', version: 1, passage: 3, location: 'page 4, Penalties', quote: '2% of the order value per week' },
    { number: 2, deleted: true },
  ],
  removed_sentences: 1, removed: [{ text: 'Penalties double in winter.', reason: 'OVERSTATED' }],
  previous_answer_id: null, scope: { collection_id: COL },
  cost: { status: 'KNOWN', usd: 0.0234, model_calls: 2 }, created_at: new Date().toISOString(),
  closest: [], searched_documents: 1, processing_documents: 1,
}

type Handler = (url: string, init: RequestInit) => unknown
function json(value: unknown, status = 200) {
  return new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } })
}
function setup(handler: Handler = () => undefined, props: { admin?: boolean } = {}) {
  const calls: { url: string; init: RequestInit }[] = []
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init = {}) => {
    const url = String(input)
    calls.push({ url, init })
    const custom = handler(url, init)
    if (custom instanceof Response) return custom
    if (custom !== undefined) return json(custom)
    if (url === '/api/v1/library') return json(overview())
    if (url === '/api/v1/library/answers' && !init.method) return json({ answers: [] })
    if (url === '/api/v1/admin/assumption-watch-limit') return json({
      max_usd_month: 1, used_usd_month: 0, version: 1, updated_at: '2026-11-25T00:00:00Z', updated_by: null,
      check_estimate_usd: 0.03, note: 'Monthly limit for Assumption Watch comparisons.', history: [] })
    return json({})
  })
  const onExpired = vi.fn()
  render(<Library token="test" onExpired={onExpired} admin={props.admin ?? false} />)
  return { calls, onExpired }
}

test('lists documents by collection with honest statuses and usage', async () => {
  setup()
  expect(await screen.findByText('Supplier contract')).toBeVisible()
  expect(screen.getByRole('heading', { name: /Supplier work/ })).toBeVisible()
  expect(screen.getByRole('heading', { name: 'Not in a collection' })).toBeVisible()
  expect(screen.getByText('Ready')).toBeVisible()
  expect(screen.getByText('Processing…')).toBeVisible()
  expect(screen.getByText("Couldn't read")).toBeVisible()
  expect(screen.getByText(/Scanned images are not supported yet/)).toBeVisible()
  expect(screen.getByText(/68 of 200 AI calls used \(\$0\.85 of \$10\.00\)/)).toBeVisible()
  expect(screen.getByText(/3\.0 MB of 500 MB used/)).toBeVisible()
  expect(screen.queryByRole('button', { name: 'Change limit' })).toBeNull()
})

test('asks within a collection and shows checked sentences, quoted sources and deleted sources', async () => {
  const user = userEvent.setup()
  const { calls } = setup((url, init) => url === '/api/v1/library/answers' && init.method === 'POST' ? answered : undefined)
  await screen.findByText('Supplier contract')
  await user.type(screen.getByLabelText('Ask a question about your documents'), 'What is the delivery penalty?')
  await user.selectOptions(screen.getByLabelText('Search in'), COL)
  await user.click(screen.getByRole('button', { name: 'Ask' }))
  const article = await screen.findByRole('article')
  expect(JSON.parse(calls.find(c => c.init.method === 'POST')!.init.body as string)).toEqual({ question: 'What is the delivery penalty?', collection_id: COL })
  expect(within(article).getByText('Late delivery costs 2% per week.')).toBeVisible()
  expect(within(article).getByText('2% of the order value per week')).toBeVisible()
  expect(within(article).getByText(/page 4, Penalties/)).toBeVisible()
  expect(within(article).getByText(/Source deleted/)).toBeVisible()
  expect(within(article).getByText(/1 unsupported sentence was removed/)).toBeVisible()
  await user.click(within(article).getByText('Removed by the check (1)'))
  expect(within(article).getByText('Penalties double in winter.')).toBeVisible()
  expect(within(article).getByText('(says more than the sources)')).toBeVisible()
  expect(within(article).getByText(/Not found in the passages searched: how penalties are invoiced/)).toBeVisible()
  expect(within(article).getByText(/1 document is still processing and was not searched/)).toBeVisible()
  expect(within(article).getByText(/Cost \$0\.02/)).toBeVisible()
  expect(within(article).getByText('Searched: Supplier work')).toBeVisible()
  await user.click(within(article).getByRole('button', { name: 'Show source 1' }))
  expect(document.getElementById(`citation-${answered.id}-1`)).toHaveFocus()
})

test('a cited answer sentence can be added to its document’s Assumption Watch', async () => {
  const user = userEvent.setup()
  const { calls } = setup((url, init) => {
    if (url === '/api/v1/library/answers' && init.method === 'POST') return answered
    if (url.endsWith('/assumptions/own')) return { assumptions: [] }
    return undefined
  })
  await screen.findByText('Supplier contract')
  await user.type(screen.getByLabelText('Ask a question about your documents'), 'What is the delivery penalty?')
  await user.click(screen.getByRole('button', { name: 'Ask' }))
  const article = await screen.findByRole('article')
  await user.click(within(article).getByRole('button', { name: 'Watch a statement…' }))
  // Only the sentence whose source still exists can be watched.
  expect(within(article).getAllByRole('button', { name: 'Watch this' })).toHaveLength(1)
  await user.click(within(article).getByRole('button', { name: 'Watch this' }))
  expect(within(article).getByRole('textbox', { name: 'Statement to watch' })).toHaveValue('Late delivery costs 2% per week.')
  expect(within(article).getByRole('textbox', { name: 'Words from the document (optional)' })).toHaveValue('2% of the order value per week')
  await user.type(within(article).getByRole('textbox', { name: 'Own search words 1' }), 'late delivery penalty rules')
  await user.click(within(article).getByRole('button', { name: 'Add statement' }))
  const added = calls.find(c => c.url.endsWith('/assumptions/own'))!
  expect(added.url).toBe(`/api/v1/library/documents/doc_${'1'.repeat(32)}/assumptions/own`)
  expect(JSON.parse(String(added.init.body))).toEqual({ statement: 'Late delivery costs 2% per week.', kind: 'ASSUMPTION',
    queries: ['late delivery penalty rules'], quote: '2% of the order value per week' })
  expect(await screen.findByText(/Added to “Supplier contract” at no AI cost/)).toBeVisible()
})

test('a follow-up keeps the previous scope and links the previous answer', async () => {
  const user = userEvent.setup()
  const { calls } = setup((url, init) => url === '/api/v1/library/answers' && init.method === 'POST' ? answered : undefined)
  await screen.findByText('Supplier contract')
  await user.type(screen.getByLabelText('Ask a question about your documents'), 'What is the delivery penalty?')
  await user.selectOptions(screen.getByLabelText('Search in'), COL)
  await user.click(screen.getByRole('button', { name: 'Ask' }))
  await user.click(await screen.findByRole('button', { name: 'Ask a follow-up' }))
  expect(screen.queryByLabelText('Search in')).toBeNull()
  await user.type(screen.getByLabelText('Your follow-up question'), 'Is it capped?')
  await user.click(screen.getByRole('button', { name: 'Ask' }))
  await waitFor(() => expect(calls.filter(c => c.init.method === 'POST')).toHaveLength(2))
  expect(JSON.parse(calls.filter(c => c.init.method === 'POST')[1].init.body as string)).toEqual({
    question: 'Is it capped?', collection_id: COL, previous_answer_id: answered.id })
})

test('not found and limit-reached answers never guess and still show passages', async () => {
  const user = userEvent.setup()
  let outcome: Partial<LibraryAnswer> = { outcome: 'NOT_FOUND' }
  setup((url, init) => url === '/api/v1/library/answers' && init.method === 'POST' ? {
    ...answered, sentences: [], citations: [], removed_sentences: 0, unanswered_part: null, processing_documents: 0,
    cost: { status: 'NONE', usd: 0, model_calls: 0 },
    closest: [{ document_id: 'd', title: 'Supplier contract', version: 1, passage: 1, text: 'Payment terms are 30 days.', locator: {} }], ...outcome,
  } : undefined)
  await screen.findByText('Supplier contract')
  await user.type(screen.getByLabelText('Ask a question about your documents'), 'Who approves discounts?')
  await user.click(screen.getByRole('button', { name: 'Ask' }))
  expect(await screen.findByText(/Not found in your documents\. Nothing was guessed/)).toBeVisible()
  expect(screen.getByText('Closest passages')).toBeVisible()
  expect(screen.getByText('Payment terms are 30 days.')).toBeVisible()
  expect(screen.getByText(/No AI cost/)).toBeVisible()
  outcome = { outcome: 'FAILED', failure_code: 'ANSWER_LIMIT_REACHED' }
  await user.type(screen.getByLabelText('Ask a question about your documents'), 'Again?')
  await user.click(screen.getByRole('button', { name: 'Ask' }))
  expect(await screen.findByText(/reached its answer limit\. An Admin can raise it\. No AI was called/)).toBeVisible()
  expect(screen.getByText('Matching passages')).toBeVisible()
})

test('shows the 5 most recent questions with their scope and can show all', async () => {
  const user = userEvent.setup()
  const past = Array.from({ length: 7 }, (_, i) => ({ id: 'ans_' + String(i).repeat(32), question: `Question ${i}`,
    outcome: i === 1 ? 'NOT_FOUND' : 'ANSWERED', scope: i === 0 ? { collection_id: COL } : {}, created_at: new Date().toISOString() }))
  setup((url, init) => url === '/api/v1/library/answers' && !init.method ? { answers: past }
    : url === `/api/v1/library/answers/${past[0].id}` ? { ...answered, id: past[0].id, question: 'Question 0' } : undefined)
  const recent = await screen.findByRole('region', { name: 'Recent questions' })
  expect(within(recent).getAllByRole('listitem')).toHaveLength(5)
  expect(within(recent).getByText(/Supplier work · today/)).toBeVisible()
  expect(within(recent).getByText(/All documents · not found · today/)).toBeVisible()
  await user.click(within(recent).getByRole('button', { name: 'Show all (7)' }))
  expect(within(recent).getAllByRole('listitem')).toHaveLength(7)
  await user.click(within(recent).getByRole('button', { name: /Question 0/ }))
  expect(await screen.findByRole('heading', { name: 'Question 0' })).toHaveFocus()
})

test('uploads several files as raw bytes into a collection and reports each result', async () => {
  const user = userEvent.setup()
  const { calls } = setup(url => url === '/api/v1/library/documents' && calls.filter(c => c.url === url).length === 2
    ? json({ error: { code: 'LIBRARY_FILE_TOO_LARGE', message: 'This file is larger than the 25 MB limit.' } }, 413) : undefined)
  await screen.findByText('Supplier contract')
  await user.selectOptions(screen.getByLabelText('Upload into'), COL)
  await user.upload(screen.getByLabelText('Choose files to upload'), [
    new File(['%PDF-1.7 a'], 'Plan ü.pdf', { type: 'application/pdf' }), new File(['big'], 'big.pdf', { type: 'application/pdf' })])
  expect(await screen.findByText(/big\.pdf: This file is larger than the 25 MB limit\./)).toBeVisible()
  expect(screen.getByText(/Plan ü\.pdf: uploaded, processing will start shortly/)).toBeVisible()
  const first = calls.find(c => c.url === '/api/v1/library/documents')!
  const headers = first.init.headers as Record<string, string>
  expect(first.init.method).toBe('POST')
  expect(first.init.body).toBeInstanceOf(File)
  expect(headers['X-PIB-Filename']).toBe('Plan%20%C3%BC.pdf')
  expect(headers['X-PIB-Collection']).toBe(COL)
})

test('deleting a document needs confirmation', async () => {
  const user = userEvent.setup()
  const { calls } = setup()
  await user.click(await screen.findByRole('button', { name: 'Manage Supplier contract' }))
  await user.click(screen.getByRole('button', { name: 'Delete' }))
  expect(calls.some(c => c.init.method === 'DELETE')).toBe(false)
  expect(screen.getByText(/citations as “source deleted”/)).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Delete document' }))
  await waitFor(() => expect(calls.find(c => c.init.method === 'DELETE')?.url).toBe('/api/v1/library/documents/doc_' + '1'.repeat(32)))
  expect(await screen.findByText('Document deleted.')).toBeVisible()
})

test('admins change the limit with its version and see why a value is refused', async () => {
  const user = userEvent.setup()
  const limit = { max_calls: 200, max_usd: 10, version: 3, updated_at: null, updated_by: null, used_calls: 68, used_usd: 0.85,
    approximate_questions_left: 66, open_reservations: 0, unknown_charges: 1,
    shared_wallet: { max_calls: 1000, max_usd: 100, used_calls: 120, used_or_held_usd: 4.5 }, history: [],
    note: 'Raising this limit does not add money.' }
  const { calls } = setup((url, init) => url !== '/api/v1/admin/library-limit' ? undefined
    : init.method === 'PATCH' ? json({ error: { code: 'LIBRARY_LIMIT_ABOVE_WALLET', message: 'The Ask My Knowledge limit cannot be higher than the shared model allowance.' } }, 409)
    : limit, { admin: true })
  await user.click(await screen.findByRole('button', { name: 'Change limit' }))
  expect(await screen.findByText('Raising this limit does not add money.')).toBeVisible()
  expect(screen.getByText(/1 uncertain charge counted at full reservation/)).toBeVisible()
  expect(screen.getByText(/120 of 1000 calls, \$4\.50 of \$100\.00 used or held/)).toBeVisible()
  const dollars = screen.getByLabelText('Dollars')
  await user.clear(dollars); await user.type(dollars, '150')
  await user.click(screen.getByRole('button', { name: 'Save limit' }))
  expect(await screen.findByText(/cannot be higher than the shared model allowance/)).toBeVisible()
  expect(JSON.parse(calls.find(c => c.init.method === 'PATCH')!.init.body as string)).toEqual({ max_calls: 200, max_usd: 150, expected_version: 3 })
})

test('an expired session hands back to sign-in', async () => {
  const { onExpired } = setup(url => url === '/api/v1/library' ? json({ error: { code: 'NOT_AUTHENTICATED', message: 'Please sign in to continue.' } }, 401) : undefined)
  await waitFor(() => expect(onExpired).toHaveBeenCalled())
})

test('an unavailable library says so instead of an empty list', async () => {
  setup(url => url === '/api/v1/library' ? json({ error: { code: 'LIBRARY_UNAVAILABLE', message: 'Your document library is not available in this installation.' } }, 503) : undefined)
  expect(await screen.findByRole('alert')).toHaveTextContent('Your document library is not available in this installation.')
})

test('every failure code the server can send has a message, and sizes start at zero', () => {
  for (const code of ['MODEL_UNAVAILABLE', 'ANSWER_BUDGET_EXHAUSTED', 'ANSWER_TIMEOUT', 'ANSWER_INVALID', 'CHECK_UNAVAILABLE',
    'ANSWER_INPUT_LIMIT', 'ANSWER_LIMIT_REACHED', 'ANSWER_UNPRICED', 'ANSWER_FAILED']) expect(failureText[code]).toBeTruthy()
  expect(size(0)).toBe('0 KB')
  expect(size(300)).toBe('1 KB')
  expect(size(3 * 1024 * 1024)).toBe('3.0 MB')
})
