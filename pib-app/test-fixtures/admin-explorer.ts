import type { TraceEvent, TraceListing } from '../src/admin/trace-model'
export const needId = 'trk_11111111111111111111111111111111'
export const runId = 'runtime:synthetic-journey'
export const titles = { items: [{ id: needId, state: 'saved', title: 'AI research developments', description: 'Synthetic owner-review fixture' }] }
let nextId = 0
function event(operation: string, trace: string, attempt: number, kind: string, prompt: string, extra: Record<string, unknown> = {}, tracking: string | null = needId): TraceEvent {
 const id = ++nextId
 return { id, attempt, trace_id: trace, runtime_run_ref: runId, tracking_ref: tracking,
   title: tracking ? 'AI research developments' : null, operation_ref: operation, prompt_version: prompt, schema_version: 'synthetic-schema:v1', execution_kind: 'RUNTIME',
   event: { event: kind, at: new Date(Date.UTC(2026, 10, 5, 6, 0, id)).toISOString(), provider: 'openai', model: 'fixture-model', ...extra } }
}
export const events = [
 event('understand', 'trace-a', 1, 'REQUEST', 'formation-v0.12', { capture_status: 'COMPLETE' }),
 event('understand', 'trace-a', 1, 'RESPONSE', 'formation-v0.12', { capture_status: 'COMPLETE', provider_usage: { input_tokens: 140, output_tokens: 60 } }),
 event('understand', 'trace-a', 1, 'ACCOUNTED', 'formation-v0.12', { settled_accounting_usd: 0.004, status: 'SUCCEEDED' }),
 event('investigate', 'trace-b', 1, 'REQUEST', 'research-v0.14', { capture_status: 'COMPLETE' }),
 event('investigate', 'trace-b', 1, 'NO_RESPONSE_RECEIVED', 'research-v0.14', { financial_exposure: 'UNKNOWN' }),
 event('investigate', 'trace-b', 1, 'RETRY_SCHEDULED', 'research-v0.14'),
 event('investigate', 'trace-b', 2, 'REQUEST', 'research-v0.14', { capture_status: 'COMPLETE' }),
 event('investigate', 'trace-b', 2, 'RESPONSE', 'research-v0.14', { capture_status: 'COMPLETE', provider_usage: { input_tokens: 800, output_tokens: 320 } }),
 event('investigate', 'trace-b', 2, 'PROVIDER_RETURNED', 'research-v0.14', { usage: { input_tokens: 800, output_tokens: 320, cost_usd: 0.01 } }),
 event('review', 'trace-c', 1, 'REQUEST', 'independent-research-review-v0.8', { capture_status: 'COMPLETE' }),
 event('review', 'trace-c', 1, 'RESPONSE', 'independent-research-review-v0.8', { capture_status: 'COMPLETE', provider_usage: { input_tokens: 240, output_tokens: 80 } }),
 event('presentation', 'trace-d', 1, 'REQUEST', 'intent-presentation-renderer-v0.1', { capture_status: 'COMPLETE' }),
 event('presentation', 'trace-d', 1, 'RESPONSE', 'intent-presentation-renderer-v0.1', { capture_status: 'COMPLETE' }),
 event('presentation', 'trace-d', 1, 'LOCAL_LEDGER_OUTCOME', 'intent-presentation-renderer-v0.1', { settled_accounting_usd: 0.02906, financial_outcome: 'SETTLED', cost_basis: 'USAGE_TARIFF' }),
 event('unknown', 'trace-e', 1, 'REQUEST', 'future-capability-v1', { capture_status: 'DISABLED' }),
 event('unknown', 'trace-e', 1, 'RESPONSE', 'future-capability-v1', { capture_status: 'WITHHELD_BY_POLICY' }),
 event('other', 'trace-unbound', 1, 'REQUEST', 'unknown:v1', { capture_status: 'COMPLETE' }, null),
 event('other', 'trace-unbound', 1, 'RESPONSE', 'unknown:v1', { capture_status: 'COMPLETE' }, null),
]
export function listing(items = events, next: string | null = null): TraceListing {
 const cards = [...new Set(items.map(e => e.tracking_ref || 'unbound'))].map(ref => ({
   owner_scope: 'synthetic-scope', ref, title: ref === 'unbound' ? null : 'AI research developments',
   user_id: 'synthetic-user', attempted_at: items.at(-1)?.event.at ?? '', time_basis: 'FIRST_REQUEST', journeys: 1,
 }))
 return { cards, items, next, settings: { enabled: true, version: 2 }, completeness: 'GAPS_PRESENT', capture_failure_count: 0,
 gaps: [{ runtime_run_ref: runId, operation_ref: 'missing-operation', status: 'RAW_CAPTURE_UNAVAILABLE' }],
 totals: { known_settled_accounting_usd: 0.004, known_tariff_estimates_usd: 0.01, unknown_exposure_events: 1, actual_provider_billed_usd: null },
 financial: { summary: { known_currently_reserved_usd: 0.5, known_unresolved_reservation_ceiling_usd: 0.3, unknown_reserved_operations: 1, unknown_unresolved_ceiling_operations: 1 }, operations: [], more_operations: false, research_run_ledger_including_tools: { known_settled_accounting_usd: 0.02 } } }
}
export const requestOriginal = '\ufeff{"instructions":"Use only supported evidence.", "input":[{"role":"user","content":"Find AI research developments"}], "text":{"format":{"type":"json_schema","schema":{"type":"object"}}}, "model":"fixture-model"}\n'
export const responseOriginal = '{ "output": [{"type":"message","content":[{"type":"output_text","text":"Supported synthetic finding"}]}], "validation": {"decision":"fixture only"} }\n'
export const largeOriginal = '{ "content": "' + 'x'.repeat(300000) + '", "tail":"EXACT-TAIL" }\n'
export const malformedOriginal = '{ malformed JSON\n exact-original-tail'
export function artifact(id: number, body?: string | Uint8Array) {
 const e = events.find(e => e.id === id)
 const content = body ?? (e?.event.event === 'REQUEST' ? requestOriginal : responseOriginal)
 const bytes = typeof content === 'string' ? Buffer.from(content, 'utf8') : Buffer.from(content)
 return { capture_status: e?.event.capture_status ?? 'COMPLETE', base64: bytes.toString('base64'), byte_length: bytes.length, sha256: 'synthetic-capture-digest', representation: e?.event.event === 'REQUEST' ? 'http-request-body' : 'http-response-body' }
}
