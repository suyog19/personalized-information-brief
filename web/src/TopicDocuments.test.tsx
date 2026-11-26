import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { RelatedDocuments, TopicDocuments } from './TopicDocuments'
import type { RelatedPassages, TopicLinks } from './library-api'

afterEach(() => vi.restoreAllMocks())

const TRK = 'trk_' + '1'.repeat(32)
const BRF = 'brf_' + '2'.repeat(32)
const DOC = 'doc_' + 'a'.repeat(32)
const COL = 'col_' + 'c'.repeat(32)
const links = (documents: TopicLinks['documents'] = [], collections: TopicLinks['collections'] = []): TopicLinks =>
  ({ tracking_id: TRK, documents, collections, document_limit: 20, collection_limit: 5 })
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

test('links library documents and collections to a followed item', async () => {
  let saved = links()
  const calls = mock((url, init) => {
    if (url === `/api/v1/tracking/${TRK}/library` && init.method === 'PUT') {
      const body = JSON.parse(String(init.body))
      saved = links(body.document_ids.map((id: string) => ({ id, title: 'Strategy plan' })),
        body.collection_ids.map((id: string) => ({ id, name: 'Planning' })))
      return saved
    }
    if (url === `/api/v1/tracking/${TRK}/library`) return saved
    if (url === '/api/v1/library') return {
      usage: {}, documents: [{ id: DOC, title: 'Strategy plan', collections: [] }],
      collections: [{ id: COL, name: 'Planning', documents: 1 }],
    }
  })
  const user = userEvent.setup()
  render(<TopicDocuments token="t" trackingId={TRK} onExpired={vi.fn()} />)
  expect(await screen.findByText(/No documents are linked/)).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Link documents' }))
  expect(screen.getByText(/their text is not sent to search tools or the AI/)).toBeVisible()
  await user.click(screen.getByRole('checkbox', { name: 'Strategy plan' }))
  await user.click(screen.getByRole('checkbox', { name: 'Planning' }))
  await user.click(screen.getByRole('button', { name: 'Save' }))
  const put = calls.find(c => c.init.method === 'PUT')
  expect(JSON.parse(String(put?.init.body))).toEqual({ document_ids: [DOC], collection_ids: [COL] })
  const section = screen.getByRole('region', { name: 'Your documents' })
  expect(await within(section).findByText('Strategy plan')).toBeVisible()
  expect(within(section).getByText('(collection)')).toBeVisible()
  expect(within(section).getByRole('button', { name: 'Change documents' })).toBeVisible()
})

test('shows related passages beside a brief only when documents are linked', async () => {
  const related: RelatedPassages = {
    related_version: 'library-related-v0.1', linked_documents: 1, reranker: 'x',
    groups: [{ finding_ref: 'fnd_1', passages: [{ document_id: DOC, title: 'Strategy plan', version: 1, passage: 3,
      text: 'The plan assumes the EU tariff stays at ten percent.', locator: { page_start: 7, page_end: 7 } }] }],
  }
  const calls = mock(url => url.endsWith(`/briefs/${BRF}/library`) ? related : links([{ id: DOC, title: 'Strategy plan' }]))
  const user = userEvent.setup()
  render(<RelatedDocuments token="t" trackingId={TRK} briefId={BRF}
    findings={[{ finding_ref: 'fnd_1', text: 'The EU raised the tariff to 25 percent.' }]} onExpired={vi.fn()} />)
  await user.click(await screen.findByText('Relevant to your documents'))
  expect(await screen.findByText('The plan assumes the EU tariff stays at ten percent.')).toBeVisible()
  expect(screen.getByText('Strategy plan, page 7')).toBeVisible()
  expect(screen.getByText(/The EU raised the tariff/)).toBeVisible()
  expect(screen.getByText(/not part of the reviewed brief/)).toBeVisible()
  // The related search runs only when opened.
  expect(calls.filter(c => c.url.endsWith(`/briefs/${BRF}/library`))).toHaveLength(1)
})

test('shows nothing beside a brief when no documents are linked', async () => {
  const calls = mock(() => links())
  const { container } = render(<RelatedDocuments token="t" trackingId={TRK} briefId={BRF} findings={[]} onExpired={vi.fn()} />)
  await waitFor(() => expect(calls).toHaveLength(1))
  expect(container).toBeEmptyDOMElement()
})
