import { useState } from 'react'
import { beforeEach, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ExecutionTraceAdmin, explorerUrl } from './ExecutionTraceAdmin'
import { TraceSettingsAdmin } from './TraceSettingsAdmin'
import { artifact, events, largeOriginal, listing, malformedOriginal, needId, requestOriginal, runId, titles } from '../test-fixtures/admin-explorer'
import { operationKey } from './trace-model'
const expired = vi.fn()
const navigate = vi.fn()
let bytes: string | Uint8Array | undefined
let denied = 0
let paged = false
let requests: string[]
beforeEach(() => {
 bytes = undefined; denied = 0; paged = false; requests = []; expired.mockReset(); navigate.mockReset()
 vi.stubGlobal('fetch', vi.fn(async (path: string, init: RequestInit) => {
  requests.push(path)
  if (denied) return new Response('{}', { status: denied })
  if (path === '/api/v1/tracking') return Response.json(titles)
  if (path.endsWith('/settings')) return Response.json(init.method === 'PATCH' ? { enabled: false, version: 3 } : { enabled: true, version: 2 })
  if (path.includes('/artifacts/')) return Response.json(artifact(Number(path.split('/').at(-1)), bytes))
  return Response.json(paged ? (path.includes('after=') ? listing([events[0], ...events.slice(4)]) : listing(events.slice(0, 5), 'opaque|cursor')) : listing())
 }))
})
function Router({ initial, token }: { initial: string; token: string }) {
 const [path, setPath] = useState(initial)
 return <ExecutionTraceAdmin token={token} onExpired={expired} location={path} navigate={(url, replace) => { if (replace === undefined) navigate(url); else navigate(url, replace); setPath(url) }} />
}
function open(path = explorerUrl(), token = 'synthetic') { return render(<Router initial={path} token={token} />) }
const callPath = (index = 0) => explorerUrl(needId, '*', operationKey(events[index]))
it('uses titles, scopes totals, keeps unbound records and selects a need journey', async () => {
 const user = userEvent.setup(); open()
 await screen.findByRole('link', { name: 'AI research developments' })
 expect(screen.getByText(/USD 0.029060 presentation-settlement discrepancy/)).toBeInTheDocument()
 expect(screen.getByRole('link', { name: 'Unbound executions' })).toBeInTheDocument()
 await user.type(screen.getByRole('searchbox'), 'missing title')
 expect(screen.getByText(/No matching execution events/)).toBeInTheDocument()
 await user.clear(screen.getByRole('searchbox'))
 await user.click(screen.getByRole('link', { name: 'AI research developments' }))
 expect(navigate).toHaveBeenCalledWith(explorerUrl(needId, '*'))
})
it('deduplicates paginated events without summing repeated full-selection totals', async () => {
 paged = true; const user = userEvent.setup(); open()
 await user.click(await screen.findByRole('button', { name: 'Load more execution events' }))
 expect(await screen.findByText(/18 lifecycle events loaded/)).toBeInTheDocument()
 expect(requests.filter(p => p.includes('after='))).toHaveLength(1)
 expect(screen.getByRole('region', { name: 'Accounting and exposure' })).toHaveTextContent('USD 0.004000')
 expect(screen.queryByRole('button', { name: 'Load more execution events' })).toBeNull()
})
it('shows unknown calls, retries and a chronological view; links exact older attempt', async () => {
 const user = userEvent.setup(); open(explorerUrl(needId, '*'))
 await screen.findByText(/5 logical operations/)
 expect(screen.getByRole('link', { name: /Unclassified call/ })).toBeInTheDocument()
 const research = screen.getByRole('link', { name: /Investigate the information need/ }).closest('article')!
 await user.click(within(research).getByText(/2 attempt \/ lifecycle/))
 await user.selectOptions(screen.getByLabelText('View'), 'time')
 expect(screen.getByRole('heading', { name: /^Chronological calls/ })).toBeVisible()
 const retry = screen.getByRole('link', { name: /Investigate the information need/ }).closest('article')!
 await user.click(within(retry).getByRole('button', { name: 'Inspect attempt 1' }))
 expect(navigate).toHaveBeenCalledWith(explorerUrl(needId, '*', operationKey(events[3]), JSON.stringify(['trace-b', 1])))
})
it('lazily loads both originals and copies exact text including BOM', async () => {
 const user = userEvent.setup(); const copy = vi.fn().mockResolvedValue(undefined)
 Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: copy } })
 open(callPath())
 await screen.findByText(/Purpose metadata: Form/)
 expect(requests.some(p => p.includes('/artifacts/'))).toBe(false)
 await user.click(screen.getByRole('button', { name: 'Load request and response originals' }))
 await screen.findByRole('button', { name: 'Copy request original' })
 expect(screen.getByRole('region', { name: 'Response original' })).toBeInTheDocument()
 await user.click(screen.getByRole('button', { name: 'Copy request original' }))
 expect(copy).toHaveBeenCalledWith(requestOriginal)
 await user.selectOptions(screen.getByLabelText('Presentation mode'), 'raw')
 expect(screen.getByLabelText('Request original segment').textContent).toBe(requestOriginal)
})
it('bounds large previews but searches and copies the complete original', async () => {
 bytes = largeOriginal; const user = userEvent.setup(); const copy = vi.fn().mockResolvedValue(undefined)
 Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: copy } })
 open(callPath()); await user.click(await screen.findByRole('button', { name: 'Load request and response originals' }))
 await screen.findByRole('button', { name: 'Copy response original' })
 await user.selectOptions(screen.getByLabelText('Presentation mode'), 'raw')
 expect(screen.getByLabelText('Response original segment').textContent!.length).toBe(16384)
 const panel = screen.getByRole('region', { name: 'Response original' })
 await user.type(within(panel).getByLabelText('Search response content'), 'EXACT-TAIL')
 await user.click(within(panel).getByRole('button', { name: /^Find$/ }))
 expect(within(panel).getByText('EXACT-TAIL', { selector: 'mark' })).toBeVisible()
 await user.click(within(panel).getByRole('button', { name: 'Copy response original' }))
 expect(copy).toHaveBeenCalledWith(largeOriginal)
})
it('handles malformed and binary payloads without lossy exact-copy actions', async () => {
 bytes = malformedOriginal; const user = userEvent.setup(); const view = render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} location={callPath()} navigate={navigate} />)
 await user.click(await screen.findByRole('button', { name: 'Load request and response originals' }))
 expect(await screen.findAllByText(/Unstructured or malformed JSON/)).toHaveLength(2)
 view.unmount(); bytes = new Uint8Array([255, 0, 128]); open(callPath())
 await user.click(await screen.findByRole('button', { name: 'Load request and response originals' }))
 await screen.findAllByText(/Non-UTF-8 body/)
 expect(screen.queryByRole('button', { name: 'Copy request original' })).toBeNull()
 expect(screen.getByRole('button', { name: 'Download request original' })).toBeEnabled()
})
it.each([401, 403, 404])('clears all sensitive content on artifact authorization failure %s', async status => {
 const user = userEvent.setup(); open(callPath())
 await screen.findByText(/Purpose metadata: Form/); denied = status
 await user.click(screen.getByRole('button', { name: 'Load request and response originals' }))
 await screen.findByRole('alert')
 expect(screen.queryByRole('region', { name: 'Request original' })).toBeNull()
 expect(screen.queryByText(/Purpose metadata: Form/)).toBeNull()
 if (status === 401) expect(expired).toHaveBeenCalled()
})
it('persists trace settings with optimistic version and dirty navigation state', async () => {
 const navigation = vi.fn(); const user = userEvent.setup()
 render(<TraceSettingsAdmin token="synthetic" onExpired={expired} onNavigationState={navigation} />)
 await user.click(await screen.findByRole('checkbox'))
 expect(navigation).toHaveBeenLastCalledWith('dirty')
 await user.click(screen.getByRole('button', { name: 'Save trace setting' }))
 await waitFor(() => expect(screen.getByText('OFF')).toBeInTheDocument())
 const fetcher = vi.mocked(fetch)
 expect(fetcher.mock.calls.find(([p, i]) => String(p).endsWith('/settings') && i?.method === 'PATCH')?.[1]?.body).toBe('{"enabled":false,"expected_version":2}')
})

it('never shows stale scope responses after a concurrent information-need switch', async () => {
 let release: (response: Response) => void = () => {}
 const delayed = new Promise<Response>(resolve => { release = resolve })
 vi.stubGlobal('fetch', vi.fn((path: string) => {
  if (path === '/api/v1/tracking') return Promise.resolve(Response.json(titles))
  if (path.includes('first-need')) return delayed
  return Promise.resolve(Response.json(listing([], null)))
 }))
 const view = render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} location={explorerUrl('first-need', '*')} navigate={navigate} />)
 view.rerender(<ExecutionTraceAdmin token="synthetic" onExpired={expired} location={explorerUrl('second-need', '*')} navigate={navigate} />)
 await screen.findByText(/No matching logical calls/)
 release(Response.json(listing(events.map(e => ({ ...e, tracking_ref: 'first-need' })))))
 await waitFor(() => expect(screen.queryByRole('link', { name: /Form the information need/ })).toBeNull())
 expect(screen.getByText(/No matching logical calls/)).toBeInTheDocument()
})
it('aborts delayed title enrichment when the trace index denies access', async () => {
 let release: (response: Response) => void = () => {}
 const delayed = new Promise<Response>(resolve => { release = resolve })
 vi.stubGlobal('fetch', vi.fn((path: string) => path === '/api/v1/tracking' ? delayed : Promise.resolve(new Response('{}', { status: 403 }))))
 open(explorerUrl(needId, '*'))
 await screen.findByRole('alert')
 release(Response.json(titles))
 await new Promise(resolve => setTimeout(resolve, 0))
 expect(screen.queryByText('AI research developments')).toBeNull()
})
it('does not offer original bytes when the artifact access check withholds them', async () => {
 const user = userEvent.setup(); open(callPath(14))
 await user.click(await screen.findByRole('button', { name: 'Load request and response originals' }))
 await screen.findByText('WITHHELD_BY_POLICY')
 expect(screen.queryByRole('button', { name: 'Download response original' })).toBeNull()
 expect(screen.queryByRole('button', { name: 'Copy request original' })).toBeNull()
})
it('clears a prior session inspector and ignores artifacts arriving after token change', async () => {
 let release: (response: Response) => void = () => {}
 const delayed = new Promise<Response>(resolve => { release = resolve })
 const fetcher = vi.mocked(fetch).getMockImplementation()!
 vi.stubGlobal('fetch', vi.fn((path: RequestInfo | URL, init?: RequestInit) => String(path).includes('/artifacts/') ? delayed : fetcher(path, init)))
 const user = userEvent.setup(); const view = render(<ExecutionTraceAdmin token="synthetic" onExpired={expired} location={callPath()} navigate={navigate} />)
 await user.click(await screen.findByRole('button', { name: 'Load request and response originals' }))
 view.rerender(<ExecutionTraceAdmin token="different-session" onExpired={expired} location={callPath()} navigate={navigate} />)
 release(Response.json(artifact(1)))
 await waitFor(() => expect(screen.queryByRole('region', { name: 'Request original' })).toBeNull())
 expect(screen.queryByRole('button', { name: 'Copy request original' })).toBeNull()
})
