// TEST-ONLY synthetic data. These fixtures are never imported by production code and never shipped as results.
import type { ResearchView, TraceEvent } from '../types'

export function run(overrides: Partial<ResearchView> = {}): ResearchView {
  return {
    run_id: 'res_' + 'a'.repeat(32), status: 'COMPLETED', canonical_ref: 'canon_1', canonical_version: 2,
    usage: { cost_usd: 0.12, reserved_cost_usd: 1, model_calls: 9, tool_calls: 4, input_tokens: 1000, output_tokens: 200 },
    outcome: { assessment: 'SUFFICIENT', stop_reason: 'sufficient', findings: [{ finding_ref: 'f1', claim: 'Claim one' }], unmet_requirements: [], limitations: [] },
    briefing: { title: 'Fixture brief', summary: 'Summary', findings: [{ finding_ref: 'f1', text: 'Claim one', citation_observation_refs: ['o1'] }], limitations: [], observed_through: '2026-01-02T00:00:00Z' },
    observations: [{ observation_ref: 'o1', source_url: 'https://example.org/a', source_title: 'Source A', retrieved_at: '2026-01-01T00:00:00Z' }],
    evaluation: { verdict: 'ACCEPT', criteria_version: 'c1', evaluated_at: '2026-01-02T00:00:00Z', issues: [], checkpoints: [] },
    publication: { eligible: true, disposition: 'PUBLISHED', reason: 'Eligible' },
    final_brief_status: 'PUBLISHED',
    composition: { composer_version: 'v', prompt_version: 'p', schema_version: 's', fidelity_version: 'f', disposition: 'PUBLISHED',
      attempts: [{ attempt: 0, operation_ref: 'op', fidelity: { review_ref: 'r', version: 'f', reviewed_at: '2026-01-02T00:00:00Z', verdict: 'ACCEPT', summary: 'ok', objections: [] } }] },
    events: [
      { sequence: 2, event_ref: 'e2', occurred_at: '2026-01-01T00:00:02Z', actor: 'tool', kind: 'SOURCE_INSPECTED', summary: 'Inspected', data: {} },
      { sequence: 1, event_ref: 'e1', occurred_at: '2026-01-01T00:00:01Z', actor: 'researcher', kind: 'DECISION', summary: 'Chose to inspect', data: {} },
    ],
    ...overrides,
  }
}

let id = 0
export function trace(event: string, at: string, over: { event?: Partial<TraceEvent['event']>; prompt_version?: string; tracking_ref?: string } = {}, attempt = 1, trace_id = 't1'): TraceEvent {
  const { event: eventOver, ...rest } = over
  return { id: ++id, attempt, trace_id, runtime_run_ref: 'run_1', operation_ref: 'op_' + trace_id, prompt_version: 'research-v3',
    event: { event, at, ...eventOver }, ...rest } as TraceEvent
}
