import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from '../App'
import { run } from './fixtures'
import type { FinalBrief, ResearchView } from '../types'

const TRK = 'trk_' + '1'.repeat(32)
type Handler = (url: URL, init: RequestInit) => { status?: number; body?: unknown; headers?: Record<string, string> } | undefined
let handlers: Handler[] = []; let calls: { method: string; path: string; headers: Record<string, string>; body: RequestInit['body'] }[] = []

function reply(h: ReturnType<Handler>) {
  const status = h?.status ?? 200
  return new Response(status === 204 ? null : JSON.stringify(h?.body ?? {}), { status, headers: { 'content-type': 'application/json', ...(h?.headers ?? {}) } })
}
function install(extra: Handler) {
  handlers = [extra]
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo, init: RequestInit = {}) => {
    const url = new URL(String(input), 'http://localhost')
    calls.push({ method: init.method ?? 'GET', path: url.pathname + url.search, headers: (init.headers ?? {}) as Record<string, string>, body: init.body })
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
function saved(research: { available?: boolean; run: ResearchView | null; briefs?: boolean; sel?: boolean; bench?: ResearchView | null; onDemandRunId?: string | null }) {
  return install((url, init) => {
    if (url.pathname === `/api/v1/tracking/${TRK}/workbench`) return research.bench ? { body: { tracking_id: TRK, research_status: 'COMPLETED', research: research.bench, canonical: {} } } : { status: 404 }
    if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'AI coding assistants', description: 'Accepted description' }, headers: { etag: '"abc"' } }
    if (url.pathname === `/api/v1/tracking/${TRK}/research` && (init.method ?? 'GET') === 'GET') return { body: { available: research.available ?? true, run: research.run, briefs_available: research.briefs ?? false, source_selection: research.sel, on_demand_run_id: research.onDemandRunId } }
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

  it('sources tab shows citation-link integrity from the authorized brief, keeping the unresolved reference visible', async () => {
    saved({ run: run(), briefs: true }); open(`/r/${TRK}?tab=sources`)
    await signIn()
    const panel = await screen.findByLabelText('Citation-link integrity')
    expect(within(panel).getByText('Findings with a citation reference').nextSibling).toHaveTextContent('1 of 1')
    expect(within(panel).getByText('Unresolved references').nextSibling).toHaveTextContent('1')
    expect(within(panel).getByText(/not semantic|does not show that the source supports the claim/)).toBeInTheDocument()
  })

  it('withheld research shows the reason and NO published answer', async () => {
    saved({ run: run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Material veto reason' }, final_brief_status: undefined }) }); open(`/r/${TRK}`)
    await signIn()
    expect((await screen.findAllByText(/Publication withheld/)).length).toBeGreaterThan(0)
    expect(screen.queryByText(/independent review withheld publication/i)).toBeNull()   // the cause is the recorded reason, not asserted
    expect(screen.getByText('Material veto reason')).toBeInTheDocument()
    expect(screen.queryByLabelText('Published brief')).toBeNull()
    expect(screen.queryByText(/Review report for the latest run/)).toBeNull()
  })

  it('shows the opted-in review report for a blocked run', async () => {
    saved({ run: run({
      publication: { eligible: false, disposition: 'WITHHELD', reason: 'Material veto reason' },
      final_brief_status: 'NOT_COMPOSED',
      review_report: [
        { checkpoint: 'Research Review', verdict: 'REJECT', withheld: true, findings: ['MATERIAL'] },
        { checkpoint: 'Final Brief Fidelity', verdict: 'NOT_REACHED' },
        { checkpoint: 'Final publication', verdict: 'WITHHELD' },
      ],
    }) }); open(`/r/${TRK}`)
    await signIn()
    const report = (await screen.findByText('Review report for the latest run')).closest('details')!
    expect(report).toHaveAttribute('open')
    expect(report).toHaveTextContent(/Research Review · reject · candidate withheld/)
    expect(report).toHaveTextContent(/Final Brief Fidelity · not reached/)
    expect(screen.queryByText('Answer summary')).toBeNull()
  })

  it('shows a rejected draft and its review report in the Brief tab', async () => {
    saved({ run: run({
      publication: { eligible: false, disposition: 'WITHHELD', reason: 'Fidelity rejected the draft.' },
      final_brief_status: 'WITHHELD',
      withheld_draft: {
        title: 'Candidate title', summary: 'Candidate summary.', findings: ['Candidate finding.'],
        explanation: [], uncertainties: [], limitations: [], unresolved_requirements: [],
      },
      review_report: [{ checkpoint: 'Final Brief Fidelity', verdict: 'REJECT', withheld: true, findings: ['PRESENTATION'] }],
    }) }); open(`/r/${TRK}`)
    await signIn()
    const draft = await screen.findByRole('article', { name: 'Withheld draft' })
    expect(within(draft).getByText('Candidate summary.')).toBeInTheDocument()
    expect(within(draft).getByText('Candidate finding.')).toBeInTheDocument()
    expect(screen.getByText(/Findings: PRESENTATION/)).toBeInTheDocument()
    expect(screen.queryByRole('article', { name: 'Published brief' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Send feedback' })).toBeNull()
  })

  it('an older brief is labelled as earlier and does not make a withheld latest run look published', async () => {
    saved({ run: run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'x' }, final_brief_status: 'NOT_COMPOSED' }), briefs: true }); open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText(/is a saved publication and is not the result of this run/)).toBeInTheDocument()
  })

  describe('final brief vs internal research fields', () => {
    const screened = () => run({ outcome: null, briefing: null, observations: [], events: [], evaluation: null, composition: null })
    it('a published brief is shown, not called unavailable or earlier, when owner research fields are omitted', async () => {
      saved({ run: screened(), briefs: true }); open(`/r/${TRK}`)    // no Workbench record either
      await signIn()
      expect(await screen.findByText('Answer summary')).toBeInTheDocument()
      expect(screen.queryByText(/retained briefing is unavailable/)).toBeNull()
      expect(screen.queryByText(/saved publication and is not the result of this run/)).toBeNull()
      expect(screen.queryByText(/Supported result|Qualified result|Inconclusive result/)).toBeNull()  // no assessment inferred from absent fields
      expect(screen.getByText('Published')).toBeInTheDocument()
    })
    it('the history selector includes the current publication and is not called "earlier"', async () => {
      const second = { ...brief, brief_id: 'brf_' + '3'.repeat(32), title: 'Second brief' }
      install((url) => {
        if (url.pathname === `/api/v1/tracking/${TRK}`) return { body: { id: TRK, state: 'saved', title: 'AI coding assistants', description: 'd' }, headers: { etag: '"abc"' } }
        if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, run: screened(), briefs_available: true } }
        if (url.pathname === `/api/v1/tracking/${TRK}/briefs`) return { body: { briefs: [brief, second], next_cursor: null } }
        if (url.pathname.startsWith(`/api/v1/tracking/${TRK}/briefs/`)) return { body: brief }
      }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText(/Published briefs \(2\)/)).toBeInTheDocument()
      expect(screen.queryByText(/Earlier briefs/)).toBeNull()
    })
    it('a published run whose brief read fails says so and offers retry, without claiming it is earlier', async () => {
      install((url) => {
        if (url.pathname === `/api/v1/tracking/${TRK}`) return { body: { id: TRK, state: 'saved', title: 'AI coding assistants', description: 'd' }, headers: { etag: '"abc"' } }
        if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, run: screened(), briefs_available: true } }
        if (url.pathname === `/api/v1/tracking/${TRK}/briefs`) return { body: { briefs: [{ ...brief }], next_cursor: null } }
        if (url.pathname.startsWith(`/api/v1/tracking/${TRK}/briefs/`)) return { status: 500 }
      }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText(/selected brief could not be loaded/)).toBeInTheDocument()
      expect(screen.queryByText(/not the result of this run/)).toBeNull()
      expect(screen.queryByText('Answer summary')).toBeNull()
    })
    it('a published run with an empty brief list is not described as a delivered brief', async () => {
      install((url) => {
        if (url.pathname === `/api/v1/tracking/${TRK}`) return { body: { id: TRK, state: 'saved', title: 'AI coding assistants', description: 'd' }, headers: { etag: '"abc"' } }
        if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, run: screened(), briefs_available: true } }
        if (url.pathname === `/api/v1/tracking/${TRK}/briefs`) return { body: { briefs: [], next_cursor: null } }
      }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText(/Published, but no final brief can be listed/)).toBeInTheDocument()
    })
    const pubEvent = { sequence: 9, event_ref: 'p', occurred_at: '2026-01-01T00:00:00Z', actor: 'publication', kind: 'brief.publication.completed', summary: 's', data: { disposition: 'PUBLISHED' } }
    const notThisRun = /not the result of this run/; const neutral = /relationship to the latest run is not established/
    it('RUNNING with durable PUBLISHED evidence and a loaded brief claims neither no-publication nor another run', async () => {
      saved({ run: run({ status: 'RUNNING', events: [pubEvent] }), briefs: true }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText('Answer summary')).toBeInTheDocument()
      expect(screen.queryByText(notThisRun)).toBeNull(); expect(screen.queryByText(/no final publication/)).toBeNull()
      expect(screen.queryByText(neutral)).toBeNull()
    })
    it('lifecycle states that retain publication evidence do not warn that the brief is from another run', async () => {
      for (const status of ['SUPERSEDED', 'REVOKED', 'CANCELLED', 'FAILED'] as const) {
        saved({ run: run({ status, events: [pubEvent] }), briefs: true }); open(`/r/${TRK}`)
        const { unmount } = render(<App />)
        const user = userEvent.setup()
        await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
        expect(await screen.findByText('Answer summary')).toBeInTheDocument()
        expect(screen.queryByText(notThisRun)).toBeNull(); expect(screen.queryByText(neutral)).toBeNull()
        unmount(); sessionStorage.clear()
      }
    })
    it('revoked access (publication WITHHELD) is not read as never published', async () => {
      const withheld = { eligible: false, disposition: 'WITHHELD' as const, reason: 'Access revoked' }
      for (const over of [{ final_brief_status: 'PUBLISHED' as const, events: [pubEvent] }, { final_brief_status: 'NOT_COMPOSED' as const, events: [] }, { final_brief_status: undefined, events: [] }]) {
        saved({ run: run({ status: 'REVOKED', publication: withheld, ...over }), briefs: true }); open(`/r/${TRK}`)
        const { unmount } = render(<App />)
        const user = userEvent.setup()
        await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
        expect(await screen.findByText(neutral)).toBeInTheDocument(); expect(screen.queryByText(/recorded no final publication/)).toBeNull()
        unmount(); sessionStorage.clear()
      }
    })
    it('an active run with no publication record gets only the neutral note', async () => {
      saved({ run: run({ status: 'RUNNING', final_brief_status: 'NOT_COMPOSED', events: [], publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' } }), briefs: true }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText(neutral)).toBeInTheDocument(); expect(screen.queryByText(notThisRun)).toBeNull()
    })
    it('a terminal run with no recorded publication fields gets only the neutral note', async () => {
      saved({ run: run({ status: 'FAILED', final_brief_status: undefined, events: [], publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' } }), briefs: true }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText(neutral)).toBeInTheDocument(); expect(screen.queryByText(notThisRun)).toBeNull()
    })
    it('a failed latest run with a saved brief keeps the not-this-run warning', async () => {
      saved({ run: run({ status: 'FAILED', error: 'boom', final_brief_status: 'NOT_COMPOSED', publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' } }), briefs: true }); open(`/r/${TRK}`)
      await signIn()
      expect(await screen.findByText(/saved publication and is not the result of this run/)).toBeInTheDocument()
    })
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

  it.each([null, 'res_' + 'a'.repeat(32)])('uses the manual predecessor %s after a scheduled run', async onDemandRunId => {
    saved({ run: run({ scheduled: true, status: 'COMPLETED' }), sel: true, onDemandRunId })
    open(`/r/${TRK}`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: 'Research now' }))
    await user.click(screen.getByRole('button', { name: 'Yes, start research' }))
    const posted = calls.find(c => c.method === 'POST' && c.path.endsWith('/research'))
    expect(JSON.parse(posted!.body as string)).toEqual({ source_mode: 'LIVE', previous_run: onDemandRunId })
  })

  it('run analysis shows recorded stages honestly and a replay label that says not live', async () => {
    const w = run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Vetoed' }, final_brief_status: undefined, composition: null })
    saved({ run: { ...w, events: [], evaluation: null }, bench: w }); open(`/r/${TRK}?tab=analysis`)
    const user = await signIn()
    expect(await screen.findByText('Observed journey')).toBeInTheDocument()
    const pub = screen.getByRole('button', { name: /Publication/ })
    expect(within(pub).getByText('Withheld')).toBeInTheDocument()
    expect(within(screen.getByRole('button', { name: /Attention/ })).getByText('Not reached')).toBeInTheDocument()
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
    expect(await screen.findByRole('heading', { name: /^Sign in$/ })).toBeInTheDocument()
    expect(screen.queryByText('AI coding assistants')).toBeNull()
  })

  it('a failed email sign-in creates no session and shows an error, with no storage writes', async () => {
    const set = vi.spyOn(Storage.prototype, 'setItem')
    install(url => url.pathname === '/auth/local/login' ? { status: 401, body: { error: 'LOCAL_SESSION_REQUIRED' } } : undefined)
    const user = userEvent.setup(); render(<App />)
    await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
    expect(await screen.findByText(/Sign-in is unavailable/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Sign out' })).toBeNull()
    expect(calls.some(c => c.path === '/me')).toBe(false)
    expect(set).not.toHaveBeenCalled()
  })

  it('login needs only an email: no password or code field exists, and the body carries only emailId', async () => {
    let body = ''
    install((url, init) => { if (url.pathname === '/auth/local/login') body = String(init.body); return undefined })
    const user = userEvent.setup(); render(<App />)
    expect(screen.queryByLabelText(/password|code|otp/i)).toBeNull()
    await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
    await screen.findByRole('button', { name: 'Sign out' })
    expect(JSON.parse(body)).toEqual({ emailId: 'a@b.test' })
  })

  it('sign out calls the backend logout with the bearer, then clears the session even if logout fails', async () => {
    install(url => url.pathname === '/auth/logout' ? { status: 500 } : undefined)
    const user = await signIn()
    await user.click(screen.getByRole('button', { name: 'Sign out' }))
    expect(await screen.findByRole('heading', { name: /^Sign in$/ })).toBeInTheDocument()
    const out = calls.find(c => c.path === '/auth/logout')!
    expect(out.method).toBe('POST'); expect(out.headers.Authorization).toBe('Bearer tok-123')
    expect(screen.queryByText('AI coding assistants')).toBeNull()
  })

  it('an expired session (401 on a later write) returns to sign-in and shows no protected content', async () => {
    let expired = false
    install((url, init) => (expired && url.pathname === '/api/v1/tracking' && init.method === 'POST') ? { status: 401 } : undefined)
    const user = await signIn()
    expect(await screen.findByText('AI coding assistants')).toBeInTheDocument()
    expired = true
    await user.type(screen.getByLabelText('Your question or information need'), 'anything'); await user.click(screen.getByRole('button', { name: 'Continue' }))
    expect(await screen.findByText('Please sign in to continue.')).toBeInTheDocument()
    expect(screen.queryByText('AI coding assistants')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Sign out' })).toBeNull()
  })

  it('switching to a different request never shows the previous request data', async () => {
    const OTHER = 'trk_' + '9'.repeat(32)
    install((url, init) => {
      if (url.pathname === `/api/v1/tracking/${OTHER}` && (init.method ?? 'GET') === 'GET') return { status: 404 }
      if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'First request title', description: 'd' }, headers: { etag: '"abc"' } }
      if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, run: null, briefs_available: false } }
      return undefined
    })
    open(`/r/${TRK}`)
    await signIn()
    expect((await screen.findAllByText('First request title')).length).toBeGreaterThan(0)
    history.pushState(null, '', `/r/${OTHER}`); window.dispatchEvent(new PopStateEvent('popstate'))
    expect(await screen.findByText('This is no longer available.')).toBeInTheDocument()
    expect(screen.queryByText('First request title')).toBeNull()
  })

  it('leaving or refreshing the page revokes the session on the server', async () => {
    install(() => undefined)
    await signIn()
    calls.length = 0
    window.dispatchEvent(new PageTransitionEvent('pagehide'))
    await waitFor(() => expect(calls.some(c => c.path === '/auth/logout' && c.method === 'POST')).toBe(true))
    expect(calls.find(c => c.path === '/auth/logout')!.headers.Authorization).toBe('Bearer tok-123')
  })

  it('for an account without Workbench access, hidden detail is explained and never reported as absent', async () => {
    install((url, init) => {
      if (url.pathname === '/api/v1/capabilities') return { body: { research_workbench: false } }
      if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'T', description: 'd' }, headers: { etag: '"abc"' } }
      if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, briefs_available: false, run: run({ events: [], evaluation: null, composition: null }) } }
    })
    open(`/r/${TRK}?tab=analysis`)
    await signIn()
    expect(await screen.findByText(/Detailed run records are not available to this account/)).toBeInTheDocument()
    expect(within(screen.getByRole('button', { name: /Independent review/ })).getByText(/Detail not available to this account/)).toBeInTheDocument()
    expect(screen.queryByText(/No research actions have been recorded/)).toBeNull()
    expect(screen.queryByText(/No independent evaluation is recorded/)).toBeNull()
    expect(screen.queryByRole('button', { name: /Replay saved history/ })).toBeNull()
    expect(calls.some(c => c.path.includes('/workbench'))).toBe(false)   // never asks for what it cannot have
  })

  it('with Workbench access the latest run uses the full record (no run_id) and shows events', async () => {
    const full = run()
    saved({ run: { ...full, events: [], evaluation: null }, bench: full }); open(`/r/${TRK}?tab=analysis`)
    await signIn()
    expect(await screen.findByRole('button', { name: /Replay saved history/ })).toBeInTheDocument()
    const bench = calls.find(c => c.path.includes('/workbench'))!
    expect(bench.path).toBe(`/api/v1/tracking/${TRK}/workbench`)   // latest: no run_id substituted or forged
    expect(screen.queryByText(/Detailed run records are not available/)).toBeNull()
  })

  it('a request with earlier briefs but no retained run is not called "not researched"', async () => {
    saved({ run: null, briefs: true }); open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText(/Earlier published brief · no retained research run/)).toBeInTheDocument()
    expect(screen.queryByText('Not researched yet')).toBeNull()
  })

  it('briefs_available is only a capability: an empty brief list is NOT shown as "earlier brief" and the outcome card appears', async () => {
    install((url, init) => {
      if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'T', description: 'd' }, headers: { etag: '"abc"' } }
      if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, briefs_available: true, run: run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Vetoed here' }, final_brief_status: 'NOT_COMPOSED', outcome: null, briefing: null, events: [], evaluation: null, composition: null }) } }
      if (url.pathname === `/api/v1/tracking/${TRK}/briefs`) return { body: { briefs: [], next_cursor: null } }
    })
    open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText('Vetoed here')).toBeInTheDocument()
    expect(screen.queryByText(/Earlier published brief/)).toBeNull()
    expect(screen.queryByLabelText('Published brief')).toBeNull()
  })

  it('a failed brief-list read is shown as an error, not as a silent empty tab or a "no answer" verdict', async () => {
    install((url, init) => {
      if (url.pathname === `/api/v1/tracking/${TRK}` && (init.method ?? 'GET') === 'GET') return { body: { id: TRK, state: 'saved', title: 'T', description: 'd' }, headers: { etag: '"abc"' } }
      if (url.pathname === `/api/v1/tracking/${TRK}/research`) return { body: { available: true, briefs_available: true, run: run() } }
      if (url.pathname === `/api/v1/tracking/${TRK}/briefs`) return { status: 500 }
    })
    open(`/r/${TRK}`)
    await signIn()
    expect(await screen.findByText('This could not be loaded. Refresh to try again.')).toBeInTheDocument()
    expect(screen.queryByText(/Research review withheld/)).toBeNull()
    expect(screen.queryByLabelText('Published brief')).toBeNull()
  })

  it('findings of an unpublished run are labelled as proposals, never as supported findings', async () => {
    const w = run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Source-passage rule' }, final_brief_status: 'NOT_COMPOSED', briefing: null,
      evaluation: { verdict: 'QUALIFY', criteria_version: 'c', evaluated_at: '2026-01-02T00:00:00Z', issues: [], checkpoints: [] } })
    saved({ run: { ...w, events: [], evaluation: null }, bench: w }); open(`/r/${TRK}?tab=analysis`)
    await signIn()
    expect(await screen.findByText('Findings proposed by the research agent')).toBeInTheDocument()
    expect(screen.getByText(/Not published\./)).toBeInTheDocument()
    expect(screen.getByText('QUALIFY', { selector: 'strong' })).toBeInTheDocument()
    expect(screen.queryByText('Supported findings')).toBeNull()
  })

  it('a published run still says "Supported findings"', async () => {
    const w = run({ events: [{ sequence: 5, event_ref: 'p', occurred_at: '2026-01-01T00:00:00Z', actor: 'publication', kind: 'brief.publication.completed', summary: 's', data: {} }] }); saved({ run: { ...w, events: [], evaluation: null }, bench: w }); open(`/r/${TRK}?tab=analysis`)
    await signIn()
    expect(await screen.findByText('Supported findings')).toBeInTheDocument()
    expect(screen.queryByText('Findings proposed by the research agent')).toBeNull()
  })

  it('timeline defaults to key steps (runtime/model receipts hidden, counted), toggles to all, and the pane never starts empty', async () => {
    const ev = (n: number, actor: string, kind: string, data = {}) => ({ sequence: n, event_ref: `e${n}`, occurred_at: `2026-01-01T00:00:0${n}Z`, actor, kind, summary: `S${n}`, data })
    const w = run({ events: [ev(1, 'runtime', 'action.started'), ev(2, 'researcher', 'research.decision'), ev(3, 'model', 'operation.completed', { status: 'SUCCEEDED', prompt_version: 'research-prompt-v1', model: 'm1' }), ev(4, 'evaluator', 'evaluation.completed')] })
    saved({ run: { ...w, events: [], evaluation: null }, bench: w }); open(`/r/${TRK}?tab=analysis`)
    const user = await signIn()
    const list = await screen.findByRole('list', { name: 'Recorded research events' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(2)                       // researcher + evaluator only
    expect(screen.getByText(/Showing 2 key steps of 4 recorded events; 2 routine runtime and model-call receipts are hidden/)).toBeInTheDocument()
    expect(within(screen.getByLabelText('Selected event')).getByText('Research decision')).toBeInTheDocument()   // first event preselected
    await user.click(screen.getByRole('button', { name: 'All recorded events' }))
    expect(within(list).getAllByRole('listitem')).toHaveLength(4)
    await user.click(within(list).getByText(/model · Operation completed/))
    const pane = screen.getByLabelText('Selected event')
    expect(within(pane).getByText('Research')).toBeInTheDocument()                         // stage from the exact prompt family
    expect(within(pane).getByText('m1')).toBeInTheDocument()                               // recorded detail shown as a fact
  })

  it('replay follows the latest revealed event and can be stepped; the label says it is not live', async () => {
    const ev = (n: number, actor: string) => ({ sequence: n, event_ref: `e${n}`, occurred_at: `2026-01-01T00:00:0${n}Z`, actor, kind: `step.${n}`, summary: `S${n}`, data: {} })
    const w = run({ events: [ev(1, 'researcher'), ev(2, 'tool'), ev(3, 'evaluator')] })
    saved({ run: { ...w, events: [], evaluation: null }, bench: w }); open(`/r/${TRK}?tab=analysis`)
    const user = await signIn()
    await user.click(await screen.findByRole('button', { name: /Replay saved history/ }))
    await user.click(screen.getByRole('button', { name: 'Pause' }))
    const pane = () => screen.getByLabelText('Selected event')
    await user.click(screen.getByRole('button', { name: 'Reset' })); await user.click(screen.getByRole('button', { name: 'Pause' }))
    const label = screen.getByText(/Replaying saved history/); expect(label).toHaveTextContent('Not live')
    while (!/3 of 3/.test(label.textContent ?? '')) { await user.click(screen.getByRole('button', { name: 'Next event' })) }
    expect(within(pane()).getByText('Step 3')).toBeInTheDocument()                          // follows the newest revealed event
  })

  it('Key steps never hides a runtime failure, limit or block, and the hidden count excludes them', async () => {
    const ev = (n: number, actor: string, kind: string, data = {}) => ({ sequence: n, event_ref: `e${n}`, occurred_at: `2026-01-01T00:00:0${n}Z`, actor, kind, summary: `S${n}`, data })
    const w = run({ events: [
      ev(1, 'runtime', 'action.started', { iteration: 1 }), ev(2, 'runtime', 'execution.allowance'),
      ev(3, 'runtime', 'curated-directory.lookup', { status: 'FAILED', attempted: true }),
      ev(4, 'runtime', 'curated-source.blocked', { condition: 'REVOKED' }), ev(5, 'runtime', 'curated-directory.gap-search-limited', { dispatched: false }),
      ev(6, 'model', 'operation.completed', { status: 'SUCCEEDED' }), ev(7, 'researcher', 'research.decision')] })
    saved({ run: { ...w, events: [], evaluation: null }, bench: w }); open(`/r/${TRK}?tab=analysis`)
    await signIn()
    const list = await screen.findByRole('list', { name: 'Recorded research events' })
    expect(within(list).getAllByRole('listitem')).toHaveLength(4)                       // failed lookup, blocked source, limited search, decision
    expect(within(list).getByText(/Curated directory lookup/)).toBeInTheDocument()
    expect(within(list).getByText(/Curated source blocked/)).toBeInTheDocument()
    expect(within(list).getByText(/Curated directory gap search limited/)).toBeInTheDocument()
    expect(screen.getByText(/Showing 4 key steps of 7 recorded events; 3 routine runtime and model-call receipts are hidden/)).toBeInTheDocument()
  })
})
