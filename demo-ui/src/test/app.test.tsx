import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from '../App'
import { run } from './fixtures'
import type { FinalBrief, ResearchView } from '../types'

const TRK = 'trk_' + '1'.repeat(32)
type Handler = (url: URL, init: RequestInit) => { status?: number; body?: unknown; headers?: Record<string, string> } | undefined
let handlers: Handler[] = []; let calls: { method: string; path: string; headers: Record<string, string> }[] = []

function reply(h: ReturnType<Handler>) {
  const status = h?.status ?? 200
  return new Response(status === 204 ? null : JSON.stringify(h?.body ?? {}), { status, headers: { 'content-type': 'application/json', ...(h?.headers ?? {}) } })
}
function install(extra: Handler) {
  handlers = [extra]
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo, init: RequestInit = {}) => {
    const url = new URL(String(input), 'http://localhost')
    calls.push({ method: init.method ?? 'GET', path: url.pathname + url.search, headers: (init.headers ?? {}) as Record<string, string> })
    const own = handlers[0](url, init); if (own) return reply(own)
    if (url.pathname === '/auth/local/login') return reply({ body: { accessToken: 'tok-123' } })
    if (url.pathname === '/me') return reply({ body: { user: { emailId: 'a@b.test', status: 'ACTIVE', roles: ['USER', 'ADMIN'] } } })
    if (url.pathname === '/api/v1/capabilities') return reply({ body: { research_workbench: true } })
    if (url.pathname === '/api/v1/tracking') return reply({ body: { items: [{ id: TRK, state: 'saved', title: 'AI coding assistants', summary: 'Saved summary' }] } })
    return reply({ status: 404 })
  }))
}
const brief: FinalBrief = {
  brief_id: 'brf_' + '2'.repeat(32), title: 'Published brief', published_at: '2026-01-02T00:00:00Z', evidence_cutoff: '2026-01-01T00:00:00Z', retention_until: '2027-01-01T00:00:00Z',
  need_version: 2, current_need: true, assessment: 'PARTIAL', feedback_available: true,
  content: { title: 'Published brief', summary: { text: 'Answer summary', finding_refs: ['f1'] }, explanation: [], findings: [{ finding_ref: 'f1', text: 'Finding text', citation_observation_refs: ['o1', 'gone'] }],
    uncertainties: ['Uncertain thing'], limitations: ['A limit'], unresolved_requirements: ['Open question'] },
  sources: [{ observation_ref: 'o1', source_url: 'https://example.org/a', source_title: 'Source A', retrieved_at: '2026-01-01T00:00:00Z' }],
}
function saved(research: { available?: boolean; run: ResearchView | null; briefs?: boolean; sel?: boolean }) {
  return install((url, init) => {
    if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'AI coding assistants', description: 'Accepted description' }, headers: { etag: '"abc"' } }
    if (url.pathname === `/api/v1/tracking/${TRK}/research` && (init.method ?? 'GET') === 'GET') return { body: { available: research.available ?? true, run: research.run, briefs_available: research.briefs ?? false, source_selection: research.sel } }
    if (url.pathname === `/api/v1/tracking/${TRK}/briefs`) return { body: { briefs: [{ ...brief }], next_cursor: null } }
    if (url.pathname === `/api/v1/tracking/${TRK}/briefs/${brief.brief_id}`) return { body: brief }
    if (url.pathname === `/api/v1/tracking/${TRK}/monitoring`) return { body: { status: 'NOT_MONITORED', reason: 'Not monitoring', next_investigation: null, history: [] } }
  })
}
async function signIn() {
  const user = userEvent.setup()
  render(<App />)
  await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('button', { name: 'Sign out' })
  return user
}
const open = (path: string) => history.pushState(null, '', path)

beforeEach(() => { calls = []; open('/') })
afterEach(() => { vi.unstubAllGlobals(); sessionStorage.clear(); localStorage.clear() })

describe('standalone demo UI', () => {
  it('signs in via the existing demo login and never touches browser storage', async () => {
    const set = vi.spyOn(Storage.prototype, 'setItem')
    install(() => undefined)
    await signIn()
    expect(calls.find(c => c.path === '/auth/local/login')!.method).toBe('POST')
    expect(set).not.toHaveBeenCalled()
    expect(localStorage.length + sessionStorage.length).toBe(0)
    expect(calls.filter(c => c.path.startsWith('/api')).every(c => c.headers.Authorization === 'Bearer tok-123')).toBe(true)
  })

  it('requests no admin trace data for an ordinary user and shows an explicit denial', async () => {
    install(() => undefined); open('/admin')
    await signIn()
    expect(await screen.findByText(/available only to administrators/)).toBeInTheDocument()
    expect(calls.some(c => c.path.includes('/admin/'))).toBe(false)
  })

  it('shows the published partial brief with its unanswered questions up front, never as fully answered', async () => {
    saved({ run: run({ outcome: { ...run().outcome!, assessment: 'PARTIAL' } }), briefs: true }); open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText('Answer summary')).toBeInTheDocument()
    expect(screen.getByText(/Partial — some questions remain/)).toBeInTheDocument()
    expect(screen.getByText('Open question')).toBeInTheDocument()
    expect(screen.getAllByText('Source unavailable').length).toBeGreaterThan(0)
    expect(screen.queryByText(/fully (resolved|answered)/i)).toBeNull()
  })

  it('withheld research shows the reason and NO published answer', async () => {
    saved({ run: run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Material veto reason' }, final_brief_status: undefined }) }); open(`/r/${TRK}`)
    await signIn()
    expect((await screen.findAllByText(/Research review withheld publication/)).length).toBeGreaterThan(0)
    expect(screen.getByText('Material veto reason')).toBeInTheDocument()
    expect(screen.queryByLabelText('Published brief')).toBeNull()
  })

  it('an older brief is labelled as earlier and does not make a withheld latest run look published', async () => {
    saved({ run: run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'x' }, final_brief_status: undefined }), briefs: true }); open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText(/is an earlier publication and is not the result of this run/)).toBeInTheDocument()
  })

  it('offers Research now only when the backend allows it, and requires explicit cost confirmation', async () => {
    saved({ run: null }); open(`/r/${TRK}`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: 'Research now' }))
    expect(screen.getByText(/starts a real research run/)).toBeInTheDocument()
    expect(calls.some(c => c.method === 'POST' && c.path.endsWith('/research'))).toBe(false)
    await user.click(screen.getByRole('button', { name: 'Not now' }))
    expect(calls.some(c => c.method === 'POST' && c.path.endsWith('/research'))).toBe(false)
  })

  it('does not offer Research now when the backend says research is unavailable', async () => {
    saved({ run: null, available: false }); open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText(/Research is unavailable under the current/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Research now' })).toBeNull()
  })

  it('confirmed start posts with If-Match and never auto-starts', async () => {
    saved({ run: null }); open(`/r/${TRK}`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: 'Research now' }))
    await user.click(screen.getByRole('button', { name: 'Yes, start research' }))
    await waitFor(() => expect(calls.some(c => c.method === 'POST' && c.path === `/api/v1/tracking/${TRK}/research`)).toBe(true))
    expect(calls.find(c => c.method === 'POST' && c.path.endsWith('/research'))!.headers['If-Match']).toBe('"abc"')
  })

  it('run analysis shows recorded stages honestly and a replay label that says not live', async () => {
    saved({ run: run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Vetoed' }, final_brief_status: undefined, composition: null }) }); open(`/r/${TRK}?tab=analysis`)
    const user = await signIn()
    expect(await screen.findByText('Observed journey')).toBeInTheDocument()
    const pub = screen.getByRole('button', { name: /Publication/ })
    expect(within(pub).getByText('Withheld')).toBeInTheDocument()
    expect(within(screen.getByRole('button', { name: /Attention/ })).getByText(/not enabled/)).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /Replay saved history/ }))
    expect(screen.getByText(/Replaying saved history/)).toBeInTheDocument()
    expect(screen.getByText(/Not live/)).toBeInTheDocument()
  })

  it('shows Unknown rather than zero when usage is missing', async () => {
    saved({ run: run({ usage: {} as never }) }); open(`/r/${TRK}?tab=analysis`)
    await signIn()
    const tile = (await screen.findByText('Model calls')).closest('.tile') as HTMLElement
    expect(within(tile).getByText('Unknown')).toBeInTheDocument()
  })

  it('a requested saved run that does not match is an error, with no neighbouring run substituted', async () => {
    const other = 'res_' + 'b'.repeat(32)
    install((url, init) => {
      if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'T' }, headers: { etag: '"abc"' } }
      if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, run: run(), briefs_available: false } }
      if (url.pathname === `/api/v1/tracking/${TRK}/workbench`) return { body: { tracking_id: TRK, research_status: 'COMPLETED', research: run(), canonical: {} } }
    })
    open(`/r/${TRK}?tab=analysis&run=${other}`)
    await signIn()
    expect(await screen.findByText(/No other attempt was substituted/)).toBeInTheDocument()
    expect(screen.queryByText('Observed journey')).toBeNull()
  })

  it('a 401 anywhere clears the session and protected content', async () => {
    saved({ run: run() }); open(`/r/${TRK}`)
    install((url, init) => {
      if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { status: 401 }
    })
    render(<App />)
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByText('Please sign in to continue.')).toBeInTheDocument()
    expect(screen.queryByText('AI coding assistants')).toBeNull()
  })

  it('sign out drops protected data', async () => {
    install(() => undefined)
    const user = await signIn()
    expect(await screen.findByText('AI coding assistants')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    expect(await screen.findByText('Academic demo sign in')).toBeInTheDocument()
    expect(screen.queryByText('AI coding assistants')).toBeNull()
  })
})
