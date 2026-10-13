import type { ResearchView } from './research-api'

// Synthetic plumbing fixtures are not semantic-quality evidence.
export const researchFixture: ResearchView = {
  run_id: 'res_' + '2'.repeat(32), status: 'COMPLETED', canonical_ref: 'intent:accepted', canonical_version: 7,
  retention_until: '2030-01-01T00:00:00Z',
  rerun_eligible: true,
  usage: { cost_usd: 0.03, reserved_cost_usd: 0, model_calls: 2, tool_calls: 1, input_tokens: 100, output_tokens: 60 },
  outcome: { assessment: 'PARTIAL', stop_reason: 'LIMIT_REACHED', findings: [{ finding_ref: 'finding:one', claim: 'A bounded claim', uncertainty: 'Comparison incomplete' }], unmet_requirements: ['Missing comparative evidence'], limitations: ['Limited evidence'] },
  briefing: { title: 'Fixture briefing', summary: 'Evidence supports a bounded finding.', findings: [{ finding_ref: 'finding:one', text: 'A bounded claim', citation_observation_refs: ['observation:one'] }], limitations: ['Limited evidence'], observed_through: '2026-10-13T01:00:00Z' },
  observations: [{ observation_ref: 'observation:one', source_url: 'https://example.org/source', source_title: 'Inspected source', retrieved_at: '2026-10-13T01:00:00Z', excerpt: 'Authorized fixture passage' }],
  publication: { eligible: true, disposition: 'PUBLISHED', reason: 'Qualified publication approved' },
  evaluation: { verdict: 'PARTIAL', criteria_version: 'fixture-v1', evaluated_at: '2026-10-13T01:01:00Z', issues: [{ severity: 'CAVEAT', message: 'Coverage incomplete', finding_refs: ['finding:one'], observation_refs: ['observation:one'] }], checkpoints: [{ name: 'res_' + '2'.repeat(32) + ':research-action:' + 'a'.repeat(60), status: 'OBSERVED', summary: 'Actual inspected passage', observation_refs: ['observation:one'] }] },
  events: [{ sequence: 1, event_ref: 'event:one', occurred_at: '2026-10-13T01:00:00Z', actor: 'inspection', kind: 'INSPECTED', summary: 'Inspected authorized passage', data: { observation_ref: 'observation:one' } }],
}
