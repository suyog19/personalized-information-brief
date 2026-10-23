import { act, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { BriefContent, BriefInbox } from './BriefInbox'
import { finalBriefFixture } from './brief-fixtures'


const old = { ...finalBriefFixture, brief_id: 'brf_' + 'b'.repeat(32), title: 'Earlier study',
  current_need: false, need_version: 1, published_at: '2026-10-13T05:00:00Z',
      evidence_cutoff: '2026-10-13T04:00:00Z',
      sources: finalBriefFixture.sources.map(source => ({ ...source, retrieved_at: '2026-10-13T04:00:00Z' })),
  content: { ...finalBriefFixture.content, title: 'Earlier study' } }
const headers = [finalBriefFixture, old].map(({ content, sources, ...rest }) => rest)

beforeEach(() => history.replaceState(null, '', '/'))
afterEach(() => vi.unstubAllGlobals())
function mockFetch(status = 200) {
  const fetch = vi.fn(async (url: string) => new Response(JSON.stringify(status === 200 ?
    url.endsWith('/conversations') ? { threads: [], execution_available: false } :
    url.endsWith(finalBriefFixture.brief_id) ? finalBriefFixture : url.endsWith(old.brief_id) ? old :
      { briefs: headers, next_cursor: null } : {}), { status, headers: { 'content-type': 'application/json' } }))
  vi.stubGlobal('fetch', fetch)
  return fetch
}

test('latest and previous briefs retain qualifications and citations', async () => {
  mockFetch()
  const user = userEvent.setup()
  render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  const article = await screen.findByRole('article', { name: 'Published brief' })
  expect(within(article).getByText('Other populations were not studied.')).toBeVisible()
  expect(within(article).getByText('The requested geography remains unstudied.')).toBeVisible()
  expect(within(article).getAllByRole('link', { name: 'Original study' })[0]).toHaveAttribute('href', 'https://example.org/study')
  await user.click(screen.getByText('Previous briefs'))
  await user.click(screen.getByRole('button', { name: 'Earlier study' }))
  expect(await screen.findByText('This brief answers an earlier version of this information need.')).toBeVisible()
  expect(location.search).toContain(old.brief_id)
})

test('saved brief selection survives remount', async () => {
  mockFetch(); history.replaceState(null, '', '/?brief=' + old.brief_id)
  const view = render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  await screen.findByText('This brief answers an earlier version of this information need.')
  view.unmount()
  render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  expect(await screen.findByRole('heading', { name: 'Earlier study' })).toBeVisible()
})

test.each([false, true])('reselecting the current brief preserves content and bookmark (historical=%s)', async historical => {
  const fetch = mockFetch()
  const selected = historical ? old : finalBriefFixture
  if (historical) history.replaceState(null, '', '/?brief=' + selected.brief_id)
  const user = userEvent.setup()
  render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  const article = await screen.findByRole('article', { name: 'Published brief' })
  await user.click(screen.getByRole('button', { name: selected.title }))
  expect(article).toBeInTheDocument()
  expect(within(article).getByRole('heading', { name: selected.title })).toBeVisible()
  expect(screen.queryByText('Loading selected brief…')).not.toBeInTheDocument()
  expect(location.search).toContain(selected.brief_id)
  expect(fetch).toHaveBeenCalledTimes(3) // brief list + selected brief + conversation list; no reselection fetch
})

test('expired authentication clears content and invokes login handling', async () => {
  mockFetch(401); const expired = vi.fn()
  render(<BriefInbox token="test" id="trk_test" onExpired={expired} />)
  await act(async () => {})
  expect(expired).toHaveBeenCalled()
  expect(screen.queryByRole('article')).not.toBeInTheDocument()
})

test('removed or unavailable brief shows an error without old content', async () => {
  mockFetch(404)
  render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  expect(await screen.findByRole('alert')).toHaveTextContent('This brief is no longer available.')
  expect(screen.queryByRole('article')).not.toBeInTheDocument()
})

test('inconclusive wording and unsafe source URLs are handled honestly', () => {
  render(<BriefContent brief={{ ...finalBriefFixture, assessment: 'INCONCLUSIVE',
    content: { ...finalBriefFixture.content, findings: [], summary: { text: 'No conclusion is supported.', finding_refs: [] } },
    sources: [{ ...finalBriefFixture.sources[0], source_url: 'javascript:alert(1)', license_url: 'https://user:password@example.org/' }],
  }} />)
  expect(screen.getByText('We could not reach a conclusion')).toBeVisible()
  expect(screen.queryByRole('link')).not.toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'More context' })).not.toBeInTheDocument()
})

test('empty history does not display a successful brief', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({ briefs: [], next_cursor: null }), { status: 200 })))
  render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  expect(await screen.findByText('No published briefs are available.')).toBeVisible()
  expect(screen.queryByRole('article')).not.toBeInTheDocument()
})

test('a page filtered by rights checks still permits browsing older authorized briefs', async () => {
  const fetch = vi.fn(async (url: string) => new Response(JSON.stringify(
    url.includes('?before=') ? { briefs: [headers[1]], next_cursor: null } :
      url.endsWith(old.brief_id) ? old : { briefs: [], next_cursor: finalBriefFixture.brief_id }
  ), { status: 200 }))
  vi.stubGlobal('fetch', fetch)
  const user = userEvent.setup()
  render(<BriefInbox token="test" id="trk_test" onExpired={vi.fn()} />)
  await user.click(await screen.findByRole('button', { name: 'Show older briefs' }))
  await user.click(await screen.findByRole('button', { name: 'Earlier study' }))
  expect(await screen.findByRole('article', { name: 'Published brief' })).toBeVisible()
  expect(fetch.mock.calls.some(([url]) => url.includes('?before=' + finalBriefFixture.brief_id))).toBe(true)
})
