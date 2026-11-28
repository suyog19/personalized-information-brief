// TEST-ONLY synthetic backend. Every value here is invented for layout/behaviour checks; none is a PIB result.
import type { Page } from '@playwright/test'

export const TRK = 'trk_' + '1'.repeat(32)
export const BRIEF = 'brf_' + '2'.repeat(32)
const RUN = 'res_' + 'a'.repeat(32)

export function events(n: number) {
  const actors = ['runtime', 'researcher', 'tool', 'researcher', 'tool', 'evaluator', 'composer', 'fidelity', 'publication']
  return Array.from({ length: n }, (_, i) => ({ sequence: i + 1, event_ref: `ev_${i}`, occurred_at: new Date(Date.UTC(2026, 0, 1, 0, 0, i)).toISOString(),
    actor: actors[i % actors.length],
    // Synthetic runtime events model routine bookkeeping (hidden in Key steps); other actors model material steps.
    kind: actors[i % actors.length] === 'runtime' ? 'action.started' : i % 3 === 0 ? 'DECISION' : 'SOURCE_INSPECTED', summary: `Synthetic recorded event ${i + 1}`, data: i === 2 ? { observation_ref: 'o1' } : {} }))
}
const observations = [
  { observation_ref: 'o1', source_url: 'https://example.org/one', source_title: 'Synthetic source one', retrieved_at: '2026-01-01T00:00:00Z', excerpt: 'Synthetic passage.' },
  { observation_ref: 'o2', source_url: 'https://pib-snapshot.invalid/two', source_title: 'Synthetic snapshot two', retrieved_at: '2026-01-01T00:00:00Z', snapshot: { kind: 'T0', release_sha256: 'x', version_id: 'v' } },
]
export function runView(over: Record<string, unknown> = {}, eventCount = 12) {
  return {
    run_id: RUN, status: 'COMPLETED', canonical_ref: 'c', canonical_version: 3, usage: { cost_usd: 0.21, reserved_cost_usd: 4, model_calls: 11, tool_calls: 5, input_tokens: 5000, output_tokens: 900 },
    outcome: { assessment: 'PARTIAL', stop_reason: 'budget', findings: [{ finding_ref: 'f1', claim: 'Synthetic finding one' }, { finding_ref: 'f2', claim: 'Synthetic finding two' }], unmet_requirements: ['Synthetic unanswered requirement'], limitations: ['Synthetic limitation'] },
    briefing: { title: 'Synthetic brief', summary: 'Synthetic summary', findings: [{ finding_ref: 'f1', text: 'Synthetic finding one', citation_observation_refs: ['o1', 'o2'] }, { finding_ref: 'f2', text: 'Synthetic finding two', citation_observation_refs: ['o1', 'gone'] }], limitations: [], observed_through: '2026-01-02T00:00:00Z' },
    observations, evaluation: { verdict: 'ACCEPT', criteria_version: 'c1', evaluated_at: '2026-01-02T00:00:00Z', issues: [{ severity: 'CAVEAT', message: 'Synthetic caveat', finding_refs: [], observation_refs: [] }], checkpoints: [] },
    publication: { eligible: true, disposition: 'PUBLISHED', reason: 'Eligible' }, final_brief_status: 'PUBLISHED',
    composition: { composer_version: 'v', prompt_version: 'p', schema_version: 's', fidelity_version: 'f', disposition: 'PUBLISHED', attempts: [{ attempt: 0, operation_ref: 'op', fidelity: { review_ref: 'r', version: 'f', reviewed_at: '2026-01-02T00:00:00Z', verdict: 'ACCEPT', summary: 'ok', objections: [] } }] },
    events: events(eventCount), source_binding: { mode: 'SNAPSHOT', release_sha256: null }, ...over,
  }
}
export const brief = {
  brief_id: BRIEF, title: 'Synthetic brief', published_at: '2026-01-02T00:00:00Z', evidence_cutoff: '2026-01-01T00:00:00Z', retention_until: '2027-01-01T00:00:00Z', need_version: 3, current_need: true, assessment: 'PARTIAL',
  content: { title: 'Synthetic brief', summary: { text: 'Synthetic summary', finding_refs: ['f1'] }, explanation: [], findings: [{ finding_ref: 'f1', text: 'Synthetic finding one', citation_observation_refs: ['o1', 'o2'] }, { finding_ref: 'f2', text: 'Synthetic finding two', citation_observation_refs: ['o1', 'gone'] }],
    uncertainties: ['Synthetic uncertainty'], limitations: ['Synthetic limitation'], unresolved_requirements: ['Synthetic unanswered requirement'] },
  sources: observations.map(o => ({ ...o })),
}

export type Mock = { run?: Record<string, unknown> | null; briefs?: boolean; admin?: boolean; events?: number; traces?: unknown; workbench?: boolean; calls: string[] }
export async function mockApi(page: Page, mock: Partial<Mock> = {}) {
  const calls: string[] = []
  // Match only backend paths; Vite's own module requests (for example /src/api.ts) must pass through.
  await page.route(url => url.pathname === '/me' || url.pathname.startsWith('/auth/') || url.pathname.startsWith('/api/'), async route => {
    const req = route.request(); const url = new URL(req.url()); const path = url.pathname; calls.push(`${req.method()} ${path}${url.search}`)
    const json = (body: unknown, status = 200, headers: Record<string, string> = {}) => route.fulfill({ status, contentType: 'application/json', headers, body: JSON.stringify(body) })
    if (path === '/auth/local/login') return json({ accessToken: 'synthetic-token' })
    if (path === '/me') return json({ user: { emailId: 'tester@example.test', status: 'ACTIVE', roles: ['USER', 'ADMIN'] } })
    if (path === '/auth/logout') return json({})
    if (path === '/api/v1/capabilities') return json({ research_workbench: mock.workbench !== false, ...(mock.admin ? { provider_administration: true, llm_execution_trace: true } : {}) })
    if (path === '/api/v1/tracking') return json({ items: [{ id: TRK, state: 'saved', title: 'Synthetic request', summary: 'Synthetic saved summary' }] })
    if (path === `/api/v1/tracking/${TRK}`) return json({ id: TRK, state: 'saved', title: 'Synthetic request', description: 'Synthetic accepted description' }, 200, { etag: '"abc"' })
    if (path === `/api/v1/tracking/${TRK}/research`) {
      // The owner view is reduced: no events, no evaluation, no composition (those need Workbench access).
      const full = mock.run === undefined ? runView({}, mock.events ?? 12) : mock.run
      return json({ available: true, run: full ? { ...full, events: [], evaluation: null, composition: null } : null, briefs_available: mock.briefs ?? true })
    }
    if (path === `/api/v1/tracking/${TRK}/workbench`) {
      if (mock.workbench === false) return json({}, 404)
      const full = mock.run === undefined ? runView({}, mock.events ?? 12) : mock.run
      return json({ tracking_id: TRK, research_status: 'COMPLETED', research: full, canonical: {} })
    }
    if (path === `/api/v1/tracking/${TRK}/briefs`) return json({ briefs: [{ ...brief }], next_cursor: null })
    if (path === `/api/v1/tracking/${TRK}/briefs/${BRIEF}`) return json(brief)
    if (path === `/api/v1/tracking/${TRK}/briefs/${BRIEF}/conversations`) return json({ threads: [], execution_available: false })
    if (path === `/api/v1/tracking/${TRK}/monitoring`) return json({ status: 'NOT_MONITORED', reason: 'Synthetic', next_investigation: null, history: [] })
    if (path === '/api/v1/admin/llm-traces') return json(mock.traces ?? traceListing())
    if (path === '/api/v1/admin/llm-traces/outcomes') return json(outcomeListing())
    return json({}, 404)
  })
  return calls
}

export function traceListing() {
  const t = (id: number, event: string, at: string, trace: string, extra: Record<string, unknown> = {}, prompt = 'research-v3') => ({ id, attempt: 1, trace_id: trace, runtime_run_ref: 'run_1', operation_ref: `op_${trace}`, prompt_version: prompt, event: { event, at, capture_status: 'COMPLETE', ...extra } })
  return {
    items: [t(1, 'REQUEST', '2026-01-01T00:00:00Z', 'a', { provider: 'openai', model: 'synthetic-m' }), t(2, 'RESPONSE', '2026-01-01T00:00:03Z', 'a', { provider_usage: { input_tokens: 1200, output_tokens: 300 } }),
      t(3, 'REQUEST', '2026-01-01T00:00:04Z', 'b', { provider: 'openai', model: 'synthetic-m' }, 'independent-research-review-v1'), t(4, 'ACCOUNTED', '2026-01-01T00:00:05Z', 'a', { settled_accounting_usd: null })],
    next: '2026-01-01T00:00:05Z|4', settings: { enabled: true, version: 1 }, gaps: [], completeness: 'KNOWN_INDEX_ONLY', capture_failure_count: 0,
    totals: { provider_attempts: 40, known_settled_accounting_usd: 1.5, known_tariff_estimates_usd: 1.7, unknown_exposure_events: 2 },
    financial: { summary: { known_currently_reserved_usd: 0, known_unresolved_reservation_ceiling_usd: 0 }, more_operations: false },
  }
}

export function outcomeListing() {
  const ops = (tokens: number[]) => tokens.map((input_tokens, step) => ({ step, stage: 'research step', status: 'SUCCEEDED', input_tokens, output_tokens: 300 }))
  const base = { runtime_run_ref: 'run_1', tracking_ref: 'trk_synthetic', title: 'Synthetic topic', created_at: '2026-11-27T10:00:00Z', updated_at: '2026-11-27T10:05:00Z',
    usage: { model_calls: 7, tool_calls: 2, input_tokens: 108301, cost_usd: 0.012612 } }
  return {
    more: false, basis: 'RUNTIME_RUN_SNAPSHOT_AND_OPERATION_RECEIPTS',
    items: [
      { ...base, research_run_ref: 'res_published', runtime_status: 'COMPLETED', outcome: 'PUBLISHED', stage: 'published', reason: { code: 'ALL_PUBLICATION_GATES_PASSED', category: 'SUPPORTED' },
        trace_coverage: { status: 'PARTIAL', expected_model_attempts: 7, captured_model_attempts: 4, usage_input_tokens: 108301, captured_input_tokens: 59096, missing_stages: ['independent review', 'brief composition', 'brief fidelity'] },
        model_operations: ops([18208, 19591, 21297]) },
      { ...base, research_run_ref: 'res_failed', runtime_status: 'FAILED', outcome: 'FAILED', stage: 'proposal', reason: { code: 'RESEARCH_OUTPUT_INVALID', category: 'INVALID_STRUCTURED_OUTPUT' },
        trace_coverage: { status: 'COMPLETE', expected_model_attempts: 5, captured_model_attempts: 5, usage_input_tokens: 109164, captured_input_tokens: 109164, missing_stages: [] },
        model_operations: ops([18028, 19338, 21976, 23990]) },
    ],
    summary: { runs: 2, outcomes: { FAILED: 1, PUBLISHED: 1 }, trace_coverage: { COMPLETE: 1, PARTIAL: 1 },
      failure_groups: [{ code: 'RESEARCH_OUTPUT_INVALID', category: 'INVALID_STRUCTURED_OUTPUT', stage: 'proposal', runs: 1 }], withheld_groups: [] },
  }
}
