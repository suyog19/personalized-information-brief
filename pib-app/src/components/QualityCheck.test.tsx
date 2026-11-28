import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import type { ReactNode } from 'react'
import { createApi } from '../api'
import { AuthContext } from '../hooks'
import type { Auth } from '../hooks'
import type { FinalBrief, JudgeOverview, Judgment } from '../types'
import { QualitySummaryLine, QualityTab } from './QualityCheck'

afterEach(() => { cleanup(); vi.restoreAllMocks() })

const TRK = 'trk_' + '1'.repeat(32)
const BRF = 'brf_' + '2'.repeat(32)
const dim = (score: string, defect = '') => ({ score, defect, evidence: defect ? ['Quoted evidence'] : [], failure_source: defect ? 'RETRIEVAL' : 'NONE' })
const judgment = (over: Partial<Judgment> = {}): Judgment => ({
  id: 'bjg_' + 'a'.repeat(32), brief_id: BRF, status: 'COMPLETED', failure_code: null, rubric_version: 'brief-judge-v0.2-20261122',
  model: 'claude-opus-5-5', validation_errors: [], cost_status: 'KNOWN', cost_usd: '0.1188',
  started_at: '2026-11-28T03:30:00Z', completed_at: '2026-11-28T03:31:00Z',
  assessment: {
    rubric_version: 'brief-judge-v0.2-20261122', summary: 'Grounded but narrow.', overall_failure_source: 'RETRIEVAL', withholding_assessment: 'NOT_APPLICABLE',
    findings: [{ finding_ref: 'f1', grounding: 'SUPPORTED', citations_appropriate: true, note: 'The excerpt states it.' }],
    dimensions: {
      factual_grounding: dim('5'), citation_correctness: dim('5'), source_sufficiency: dim('2', 'Only two pages were read.'),
      recency_fit: dim('5'), intent_coverage: dim('2', 'Hosting is missing.'), overall_usefulness: dim('2', 'A team cannot choose.'),
      uncertainty_honesty: dim('4', 'One limitation is confusing.'), clarity_structure: dim('4', 'Caveat repeated.'),
    },
  } as Judgment['assessment'],
  ...over,
})
const overview = (over: Partial<JudgeOverview> = {}): JudgeOverview => ({
  available: true, unavailable_reason: null, model: 'claude-opus-5-5', rubric_version: 'brief-judge-v0.2-20261122',
  budget: { max_usd: 5, spent_usd: 0.12, remaining_usd: 4.88, checks_left: 13, max_total_usd: 100, top_up_range_usd: [1, 20], increases: [{ at: '2026-11-28T03:00:00Z', usd: 5 }] },
  can_add_budget: true,
  estimate: { typical_usd: '0.0812', max_usd: '0.3611' }, findings: 1, sources: 1, sources_with_text: 1, judgments: [], ...over,
})
const brief = {
  brief_id: BRF, title: 'Dapr vs Temporal', published_at: '2026-11-22T05:50:00Z',
  content: { title: 'Dapr vs Temporal', summary: { text: 'Partial.' }, explanation: [], uncertainties: [], limitations: [], unresolved_requirements: [],
    findings: [{ finding_ref: 'f1', text: 'Dapr runs workflows in a sidecar.', citation_observation_refs: ['obs_2'] }] },
  sources: [{ observation_ref: 'obs_1', source_url: 'https://docs.temporal.io/workflows', retrieved_at: '2026-11-22T05:40:00Z' },
    { observation_ref: 'obs_2', source_url: 'https://docs.dapr.io/workflow', retrieved_at: '2026-11-22T05:41:00Z' }],
} as unknown as FinalBrief

function wrap(children: ReactNode, expire = vi.fn()) {
  const auth = { api: createApi('fixture'), session: { accessToken: 'fixture' }, expire,
    capabilities: { workbench: false, admin: false, trace: false, library: false, judge: true, issue: '' } } as unknown as Auth
  return <AuthContext.Provider value={auth}>{children}</AuthContext.Provider>
}
const reply = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status })

describe('QualitySummaryLine', () => {
  it('invites a first check and then summarises the latest result', async () => {
    const open = vi.fn()
    vi.stubGlobal('fetch', vi.fn(async () => reply(overview())))
    const first = render(wrap(<QualitySummaryLine trackingId={TRK} briefId={BRF} onOpen={open} />))
    fireEvent.click(await screen.findByRole('button', { name: 'Check this brief →' }))
    expect(open).toHaveBeenCalledOnce()
    first.unmount()
    vi.stubGlobal('fetch', vi.fn(async () => reply(overview({ judgments: [judgment()] }))))
    render(wrap(<QualitySummaryLine trackingId={TRK} briefId={BRF} onOpen={open} />))
    expect(await screen.findByRole('button', { name: 'See details →' })).toBeInTheDocument()
    expect(screen.getByRole('img', { name: '2 out of 5' })).toBeInTheDocument()
    expect(screen.getByText('Retrieval')).toBeInTheDocument()
  })
})

describe('QualityTab', () => {
  it('shows the estimate, runs one check, and renders the grouped scorecard and findings', async () => {
    let checked = false
    const fetcher = vi.fn(async (url: string, init?: RequestInit) => {
      expect(url).toBe(`/api/v1/tracking/${TRK}/briefs/${BRF}/judgments`)
      if (init?.method === 'POST') { expect(init.body).toBe('{}'); checked = true; return reply(judgment()) }
      return reply(overview(checked ? { judgments: [judgment()] } : {}))
    })
    vi.stubGlobal('fetch', fetcher)
    const source = vi.fn()
    render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={source} />))
    expect(await screen.findByText('about $0.08')).toBeInTheDocument()
    expect(screen.getByText(/at most \$0.36/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Run quality check' }))
    expect(await screen.findByText('Grounded but narrow.')).toBeInTheDocument()
    expect(fetcher.mock.calls.filter(([, init]) => init?.method === 'POST')).toHaveLength(1)
    for (const group of ['Truth', 'Evidence', 'Meets the need', 'Presentation']) expect(screen.getByRole('heading', { name: group })).toBeInTheDocument()
    expect(screen.getByText('Hosting is missing.')).toBeInTheDocument()
    expect(screen.getByText('Supported')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'S2 →' }))
    expect(source).toHaveBeenCalledWith('obs_2')
    expect(screen.getByText(/Earlier checks of this brief \(1\)/)).toBeInTheDocument()
  })

  it('creates the budget from the tab after a confirmation, then enables checks', async () => {
    let budget: JudgeOverview['budget'] = null
    const fetcher = vi.fn(async (url: string, init?: RequestInit) => {
      if (url === '/api/v1/brief-judge/budget') {
        expect(init?.body).toBe('{"usd":10}')
        budget = { max_usd: 10, spent_usd: 0, remaining_usd: 10, checks_left: 27, max_total_usd: 100, top_up_range_usd: [1, 20], increases: [{ at: '2026-11-28T03:00:00Z', usd: 10 }] }
        return reply(budget)
      }
      return reply(overview(budget ? { budget } : { budget: null, available: false, unavailable_reason: 'NOT_ENABLED' }))
    })
    vi.stubGlobal('fetch', fetcher)
    render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />))
    expect(await screen.findByText(/need a budget first/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Run quality check' })).toBeDisabled()
    fireEvent.click(screen.getByRole('button', { name: 'Add $10' }))
    expect(fetcher.mock.calls.some(([url]) => url === '/api/v1/brief-judge/budget')).toBe(false)
    fireEvent.click(screen.getByRole('button', { name: 'Confirm $10' }))
    expect(await screen.findByText('$10.00')).toBeInTheDocument()
    expect(screen.getByText(/about 27 checks/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Run quality check' })).toBeEnabled()
  })

  it('warns before a run when page text is missing for some sources', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => reply(overview({ sources: 2, sources_with_text: 0 }))))
    render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />))
    expect(await screen.findByText('Page text is available for 0 of 2 sources.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Run quality check' })).toBeEnabled()
  })

  it('blocks a run when the budget is low and hides top-ups from non-admins and simulation', async () => {
    const low = { max_usd: 5, spent_usd: 4.9, remaining_usd: 0.1, checks_left: 0, max_total_usd: 100, top_up_range_usd: [1, 20] as [number, number], increases: [] }
    vi.stubGlobal('fetch', vi.fn(async () => reply(overview({ available: false, unavailable_reason: 'ALLOWANCE_LOW', budget: low, can_add_budget: false }))))
    const view = render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />))
    expect(await screen.findByText(/too low for another check/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Run quality check' })).toBeDisabled()
    expect(screen.queryByRole('button', { name: /^Add \$/ })).not.toBeInTheDocument()
    view.unmount()
    vi.stubGlobal('fetch', vi.fn(async () => reply(overview({ available: false, unavailable_reason: 'SIMULATED', budget: null }))))
    render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />))
    expect(await screen.findByText(/unavailable with simulated providers/)).toBeInTheDocument()
    expect(screen.queryByText('Quality-check budget')).not.toBeInTheDocument()
  })

  it('shows an invalid answer as recorded with its broken rules, and failed checks honestly', async () => {
    const invalid = judgment({ id: 'bjg_' + 'b'.repeat(32), status: 'INVALID', validation_errors: ['intent_coverage: score below 5 needs a defect and evidence'] })
    const failed = judgment({ id: 'bjg_' + 'c'.repeat(32), status: 'FAILED', failure_code: 'JUDGE_ALLOWANCE_EXHAUSTED', assessment: null, cost_status: 'NONE', cost_usd: '0' })
    vi.stubGlobal('fetch', vi.fn(async () => reply(overview({ judgments: [invalid, failed] }))))
    render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />))
    expect(await screen.findByText(/broke a marking rule/)).toBeInTheDocument()
    expect(screen.getByText('intent_coverage: score below 5 needs a defect and evidence')).toBeInTheDocument()
    const history = screen.getByText(/Earlier checks of this brief \(2\)/).closest('details')!
    fireEvent.click(within(history).getAllByRole('button')[1])
    expect(await screen.findByText(/allowance is used up/)).toBeInTheDocument()
  })

  it('reports a busy brief and ends the session on 401', async () => {
    const expire = vi.fn()
    vi.stubGlobal('fetch', vi.fn(async (_: string, init?: RequestInit) => init?.method === 'POST'
      ? reply({ error: { code: 'JUDGE_BUSY' } }, 409) : reply(overview())))
    const view = render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />, expire))
    fireEvent.click(await screen.findByRole('button', { name: 'Run quality check' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('already being checked')
    view.unmount()
    vi.stubGlobal('fetch', vi.fn(async () => reply({}, 401)))
    render(wrap(<QualityTab trackingId={TRK} brief={brief} onOpenSource={vi.fn()} />, expire))
    await waitFor(() => expect(expire).toHaveBeenCalled())
  })
})
