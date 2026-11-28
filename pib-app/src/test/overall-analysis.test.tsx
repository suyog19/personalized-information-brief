import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { App } from '../App'
import type { RunOutcomeItem, RunOutcomeListing, TraceListing } from '../types'

function outcome(run: string, topic: string, tracking: string, outcome: RunOutcomeItem['outcome'], extra: Partial<RunOutcomeItem> = {}): RunOutcomeItem {
  return { research_run_ref: run, runtime_run_ref: `research-runtime:${run}`, tracking_ref: tracking, title: topic,
    created_at: '2026-11-27T10:00:00Z', updated_at: '2026-11-27T10:05:00Z', runtime_status: outcome === 'FAILED' ? 'FAILED' : 'COMPLETED',
    outcome, stage: 'published', reason: { code: 'ALL_PUBLICATION_GATES_PASSED', category: 'SUPPORTED' },
    usage: { model_calls: 4, tool_calls: 1, steps: 2, input_tokens: 4000, output_tokens: 400, cost_usd: 0.004 },
    trace_coverage: { status: 'COMPLETE', expected_model_attempts: 4, captured_model_attempts: 4, usage_input_tokens: 4000, captured_input_tokens: 4000, missing_stages: [] },
    model_operations: [
      { step: 0, stage: 'research step', input_tokens: 1000, output_tokens: 50, latency_ms: 1000 },
      { step: 1, stage: 'research step', input_tokens: 1300, output_tokens: 50, latency_ms: 1200 },
    ],
    captured_prompt_versions: ['research-prompt-v0.16-guard-v0.1'], ...extra }
}
const outcomes: RunOutcomeListing = {
  more: false, basis: 'RUNTIME_RUN_SNAPSHOT_AND_OPERATION_RECEIPTS',
  items: [
    outcome('res_pep', 'Free-threaded CPython', 'trk_pep', 'FAILED', { stage: 'proposal', reason: { code: 'RESEARCH_OUTPUT_INVALID', category: 'INVALID_STRUCTURED_OUTPUT', detail: 'briefing finding absent from outcome' },
      usage: { model_calls: 5, tool_calls: 4, steps: 5, input_tokens: 5000, output_tokens: 300, cost_usd: 0.005 },
      trace_coverage: { status: 'PARTIAL', expected_model_attempts: 5, captured_model_attempts: 4, usage_input_tokens: 5000, captured_input_tokens: 4000, missing_stages: ['brief fidelity'] } }),
    outcome('res_metr', 'METR study findings', 'trk_metr', 'PUBLISHED', { review: { verdict: 'ACCEPT', issues: {} }, evidence: { findings: 2, requirements: 2, established: 2 }, tools: { searches: 1, search_failures: 0, inspections: 2, inspections_blocked: 0 }, source_mode: 'SNAPSHOT' }),
  ],
  summary: { runs: 2, outcomes: {}, trace_coverage: {}, failure_groups: [], withheld_groups: [] }, // the page recomputes from items
}
const listing: TraceListing = { items: [], next: null, settings: { enabled: true, version: 1 }, completeness: 'KNOWN_INDEX_ONLY', totals: {}, gaps: [],
  financial: { summary: {}, more_operations: false },
  operational_telemetry: { counts: [{ event_name: 'model.requested', count: 10, otel_span_name: 'gen_ai.chat' }, { event_name: 'model.failed', count: 1, otel_span_name: 'gen_ai.chat' }], recent: [] } }
let traceCalls: string[] = []
const writeText = vi.fn(async (_text: string) => undefined)

beforeEach(() => {
  traceCalls = []; writeText.mockClear(); history.pushState(null, '', '/admin')
  vi.stubGlobal('fetch', vi.fn(async (input: RequestInfo) => {
    const url = new URL(String(input), 'http://localhost')
    const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })
    if (url.pathname === '/auth/local/login') return json({ accessToken: 'tok-123' })
    if (url.pathname === '/me') return json({ user: { emailId: 'a@b.test', status: 'ACTIVE', roles: ['USER', 'ADMIN'] } })
    if (url.pathname === '/api/v1/capabilities') return json({ provider_administration: true, llm_execution_trace: true })
    if (url.pathname === '/api/v1/admin/llm-traces/outcomes') return json(outcomes)
    if (url.pathname === '/api/v1/admin/llm-traces') { traceCalls.push(url.search); return json(listing) }
    if (url.pathname === '/api/v1/tracking') return json({ items: [] })
    return new Response('{}', { status: 404 })
  }))
})
afterEach(() => { vi.unstubAllGlobals() })

async function signIn() {
  const user = userEvent.setup() // installs its own clipboard stub, so ours goes on afterwards
  Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
  render(<App />)
  await user.type(screen.getByLabelText('Email'), 'a@b.test'); await user.click(screen.getByRole('button', { name: 'Sign in' }))
  await screen.findByRole('region', { name: 'Runs' })
  return user
}

it('orders bordered sections Runs, context growth, outcomes, then trace panels, and shows topics instead of run ids', async () => {
  await signIn()
  await screen.findByRole('region', { name: 'Model execution' })
  const order = screen.getAllByRole('region').map(r => r.getAttribute('aria-labelledby') && within(r).getAllByRole('heading')[0].textContent).filter(Boolean)
  expect(order).toEqual(['Runs', 'Context growth per research step', 'Where tokens, time and cost go', 'Outcomes, quality and failures', 'Model execution', 'Cost and accounting', 'Operational telemetry'])

  const runs = screen.getByRole('table', { name: 'Outcome per research run' })
  const pep = within(runs).getByRole('row', { name: /Free-threaded CPython/ })
  expect(pep).toHaveTextContent('Failed'); expect(pep).toHaveTextContent('RESEARCH_OUTPUT_INVALID')
  expect(pep).toHaveTextContent('4 of 5 attempts · missing: brief fidelity'); expect(pep).toHaveTextContent('1.0k → 1.3k')

  const outcomesPanel = screen.getByRole('region', { name: 'Outcomes, quality and failures' })
  const failures = within(outcomesPanel).getByRole('table', { name: /grouped by error code/ })
  expect(within(failures).getByRole('row', { name: /RESEARCH_OUTPUT_INVALID/ })).toHaveTextContent('proposal')
  expect(within(failures).getByRole('row', { name: /RESEARCH_OUTPUT_INVALID/ })).toHaveTextContent('briefing finding absent from outcome')
  expect(pep).toHaveTextContent('— briefing finding absent from outcome')
  const growth = screen.getByRole('table', { name: /Median input tokens of the research-decision call/ })
  expect(within(growth).getByRole('row', { name: /^Step 2 / })).toHaveTextContent('+300 vs previous step')
  const stages = screen.getByRole('table', { name: 'Model calls, tokens, time and cost by stage' })
  expect(within(stages).getByRole('row', { name: /research step/ })).toHaveTextContent('4,600') // 2 runs × (1,000 + 1,300)
  const verdicts = within(outcomesPanel).getByRole('img', { name: /Independent review verdict/ })
  expect(verdicts).toHaveAccessibleName(/Accept: 1 \(50%\); Not reviewed \(failed earlier\): 1 \(50%\)/)
  const telemetry = screen.getByRole('region', { name: 'Operational telemetry' })
  expect(within(telemetry).getByRole('table', { name: 'Platform health rates' })).toHaveTextContent('1 of 10 · 10.0%')
  const cost = screen.getByRole('region', { name: 'Cost and accounting' })
  expect(cost).toHaveTextContent('Cost per published brief'); expect(cost).toHaveTextContent('USD 0.0040')
  expect(screen.queryByText(/Historical research and evaluation evidence/)).not.toBeInTheDocument()
})

it('compares two runs by topic and copies the comparison', async () => {
  const user = await signIn()
  const runs = screen.getByRole('region', { name: 'Runs' })
  await user.click(within(runs).getByRole('button', { name: 'Set METR study findings (res_metr) as A' }))
  expect(within(runs).getByText('Choose B to compare.')).toBeInTheDocument()
  await user.click(within(runs).getByRole('button', { name: 'Set Free-threaded CPython (res_pep) as B' }))
  const comparator = within(runs).getByRole('region', { name: 'Run comparator' })
  expect(within(comparator).getByRole('row', { name: /^Topic/ })).toHaveTextContent('METR study findings')
  expect(within(comparator).getByRole('row', { name: /^Input tokens 4,000/ })).toHaveTextContent('+25.0%')
  expect(within(comparator).getByRole('row', { name: /^Review verdict/ })).toHaveTextContent('ACCEPT')
  expect(within(comparator).getByRole('row', { name: /^Input tokens · research step/ })).toHaveTextContent('2,300')
  expect(within(comparator).getByRole('row', { name: /^Total model time/ })).toHaveTextContent('2.2 s')
  expect(within(comparator).getByText(/trace data is incomplete/)).toBeInTheDocument()
  await user.click(within(comparator).getByRole('button', { name: 'Copy comparison as Markdown' }))
  expect(writeText.mock.calls[0][0]).toContain('| Input tokens | 4,000 | 5,000 | +25.0% |')
  expect(await within(runs).findByText(/copied to the clipboard/)).toBeInTheDocument()
})

it('topic and run selection filter every section and the trace query', async () => {
  const user = await signIn()
  await user.selectOptions(screen.getByLabelText('Topic'), 'trk_metr')
  expect(traceCalls.at(-1)).toContain('tracking=trk_metr')
  const runs = screen.getByRole('table', { name: 'Outcome per research run' })
  expect(within(runs).queryByText('Free-threaded CPython')).not.toBeInTheDocument()
  expect(screen.getByRole('region', { name: 'Outcomes, quality and failures' })).toHaveTextContent('No failed runs in this selection.')

  await user.click(screen.getByRole('button', { name: 'Clear selection' }))
  await user.click(within(screen.getByRole('table', { name: 'Outcome per research run' })).getAllByRole('button', { name: /^Show only this run/ })[0])
  expect(traceCalls.at(-1)).toContain('run=res_pep')
  expect(screen.getByLabelText('Topic')).toHaveValue('trk_pep')
  expect(screen.getByLabelText('Run')).toHaveValue('res_pep')
})

it('shows the newest 12 runs by default and offers all of them', async () => {
  const many = Array.from({ length: 15 }, (_, n) => outcome(`res_${n}`, `Topic ${n}`, `trk_${n}`, 'PUBLISHED'))
  const saved = outcomes.items; outcomes.items = many
  try {
    const user = await signIn()
    const runs = screen.getByRole('table', { name: 'Outcome per research run' })
    expect(within(runs).getAllByRole('row')).toHaveLength(1 + 12)
    await user.click(screen.getByRole('button', { name: 'Show all 15 runs' }))
    expect(within(screen.getByRole('table', { name: 'Outcome per research run' })).getAllByRole('row')).toHaveLength(1 + 15)
  } finally { outcomes.items = saved }
})
