// Read-only projection of the v0.2 trace index. No execution/accounting authority.
export type TraceSettings = { enabled: boolean; version: number }
export type TraceEvent = {
  id: number; attempt: number; trace_id: string; runtime_run_ref: string;
  research_run_ref?: string | null; tracking_ref?: string | null; operation_ref: string;
  prompt_version: string; schema_version: string; request_fingerprint?: string | null;
  execution_kind?: string; conversation_id?: string; versions?: Record<string, unknown>;
  title?: string | null;
  event: { event: string; at: string; capture_status?: string; provider?: string; model?: string;
    status?: string; usage?: Record<string, unknown>; provider_usage?: Record<string, unknown>;
    settled_accounting_usd?: number | null; [key: string]: unknown };
}
export type TraceCard = { owner_scope: string; ref: string; title: string | null; user_id: string;
  attempted_at: string; time_basis: string; journeys: number }
export type TraceListing = {
  ambiguous_owner?: boolean;
  cards?: TraceCard[]; view?: 'needs' | 'journeys';
  items: TraceEvent[]; next: string | null; settings: TraceSettings;
  gaps?: { runtime_run_ref: string; operation_ref: string; status: string }[];
  more_gaps?: boolean; completeness?: string; capture_failure_count?: number;
  totals?: Record<string, number | null>;
  financial?: { summary: Record<string, number | null>; more_operations: boolean;
    operations: { run_id: string; operation_ref: string; status: string; attempts: number;
      financial_outcome: string | null; currently_reserved_usd: number | null;
      latest_attempt_settled_accounting_usd: number | null; research_settled_accounting_usd: number | null;
      unresolved_reservation_ceiling_usd: number | null }[];
    research_run_ledger_including_tools: Record<string, number | null> };
}
export type TraceArtifact = { capture_status: string; capture_reason?: string; base64?: string;
  representation?: string; sha256?: string; byte_length?: number }
export const traceRoot = '/api/v1/admin/llm-traces'
export const operationKey = (e: TraceEvent) => JSON.stringify([e.execution_kind ?? 'RUNTIME', e.runtime_run_ref, e.operation_ref])
export const attemptKey = (e: TraceEvent) => JSON.stringify([e.trace_id, e.attempt])
export const journeyKey = (e: TraceEvent) => e.runtime_run_ref
export const money = (n: unknown) => typeof n === 'number' && Number.isFinite(n) ? `USD ${n.toFixed(6)}` : 'Unknown'
export const humanize = (s: string) => s.replaceAll('_', ' ').toLowerCase()
export const orderEvents = (events: TraceEvent[]) => [...events].sort((a, b) => a.event.at.localeCompare(b.event.at) || a.id - b.id)
export function mergeEvents(a: TraceEvent[], b: TraceEvent[]) {
  return orderEvents([...new Map([...a, ...b].map(e => [e.id, e])).values()])
}

// Classify prompt families emitted by PIB, never opaque IDs or body keywords.
export function stageFor(prompt: string): string {
  if (/^brief-(composition|fidelity)-v/.test(prompt)) return 'Brief Composition / Fidelity'
  if (/^(independent-(focused-)?research-review|attention-review|feedback-learning-review)-v/.test(prompt)) return 'Independent Review'
  if (/^(research-(prompt-)?v|synthesis-research-(prompt-)?v|world-synthesis-|attention-proposal-v)/.test(prompt)) return 'Research'
  if (/^fulfilment-v/.test(prompt)) return 'Planning'
  if (/^(formation|fidelity)-v/.test(prompt)) return 'Intent Formation'
  if (/^knowledge-(learning|reflection|correction)-v/.test(prompt)) return 'Knowledge'
  if (prompt === 'presentation' || /^intent-presentation-(renderer|fidelity)-v/.test(prompt)) return 'Presentation'
  return 'Unclassified'
}
export function purposeFor(prompt: string): string {
  const purposes: [RegExp, string][] = [
    [/^formation-v/, 'Form the information need'], [/^fidelity-v/, 'Check intent fidelity'],
    [/^intent-presentation-renderer-v/, 'Render the information need'], [/^intent-presentation-fidelity-v/, 'Review presentation fidelity'],
    [/^brief-composition-v/, 'Compose the brief'], [/^brief-fidelity-v/, 'Review brief fidelity'],
    [/^fulfilment-v/, 'Plan fulfilment of the information need'],
    [/^independent-(focused-)?research-review-v/, 'Independently review research'],
    [/^synthesis-research-(prompt-)?v/, 'Synthesize research findings'], [/^world-synthesis-/, 'Synthesize World Knowledge'],
    [/^research-(prompt-)?v/, 'Investigate the information need'], [/^attention-proposal-v/, 'Propose relevance selection'],
    [/^attention-review-v/, 'Review relevance selection'], [/^knowledge-learning-v/, 'Learn supported knowledge'],
    [/^knowledge-reflection-v/, 'Reflect on knowledge'], [/^knowledge-correction-v/, 'Review a knowledge correction'],
  ]
  return purposes.find(([pattern]) => pattern.test(prompt))?.[1] ?? 'Purpose unavailable — inspect prompt metadata'
}
export type TraceAttempt = { key: string; events: TraceEvent[] }
export type TraceCall = { key: string; events: TraceEvent[]; attempts: TraceAttempt[]; stage: string; purpose: string }
export function projectCalls(events: TraceEvent[]): TraceCall[] {
  const grouped = new Map<string, TraceEvent[]>()
  for (const e of mergeEvents([], events)) {
    const key = operationKey(e)
    if (!grouped.has(key)) grouped.set(key, [])
    grouped.get(key)!.push(e)
  }
  return [...grouped].map(([key, entries]) => {
    const attempts = new Map<string, TraceEvent[]>()
    for (const e of entries) {
      const key = attemptKey(e)
      if (!attempts.has(key)) attempts.set(key, [])
      attempts.get(key)!.push(e)
    }
    const prompts = [...new Set(entries.map(e => e.prompt_version))]
    const stages = [...new Set(prompts.map(stageFor))]
    return { key, events: entries, attempts: [...attempts].map(([key, events]) => ({ key, events })),
      stage: stages.length === 1 ? stages[0] : 'Unclassified',
      purpose: [...new Set(prompts.map(purposeFor))].join(' · ') }
  })
}
export function actualCalls(events: TraceEvent[]) {
  return mergeEvents([], events).filter(e => e.event.event === 'REQUEST').length
}
export function captureLabel(events: TraceEvent[]) {
  const attempts = projectCalls(events).flatMap(c => c.attempts).filter(a => a.events.some(e => ['REQUEST', 'RESPONSE'].includes(e.event.event)))
  if (!attempts.length) return 'Unknown — no request/response pair'
  const complete = attempts.filter(a => ['REQUEST', 'RESPONSE'].every(kind => a.events.some(e => e.event.event === kind && e.event.capture_status === 'COMPLETE'))).length
  return `${complete}/${attempts.length} pairs indexed complete`
}
export function latestOutcome(events: TraceEvent[]) {
  const latest = orderEvents(events).at(-1)
  return latest ? `${humanize(latest.event.event)}${latest.event.status ? ` · ${humanize(latest.event.status)}` : ''}` : 'Unknown'
}
export function attemptUsage(a: TraceAttempt) {
  return a.events.find(e => e.event.event === 'RESPONSE' && e.event.provider_usage)?.event.provider_usage
    ?? a.events.find(e => e.event.event === 'PROVIDER_RETURNED' && e.event.usage)?.event.usage
}
export function attemptDuration(a: TraceAttempt) {
  const start = a.events.find(e => e.event.event === 'REQUEST')
  const end = a.events.find(e => ['RESPONSE', 'NO_RESPONSE_RECEIVED'].includes(e.event.event))
  if (!start || !end) return 'Unknown'
  const ms = Date.parse(end.event.at) - Date.parse(start.event.at)
  return Number.isFinite(ms) && ms >= 0 ? `${ms.toLocaleString()} ms` : 'Unknown'
}
export function settlement(events: TraceEvent[], source: 'ACCOUNTED' | 'LOCAL_LEDGER_OUTCOME') {
  // Duplicate index pages and repeated lifecycle copies must not inflate accounting.
  const entries = new Map<string, TraceEvent>()
  for (const e of orderEvents(events)) if (e.event.event === source) entries.set(attemptKey(e), e)
  const amounts = [...entries.values()].map(e => e.event.settled_accounting_usd)
  return { value: amounts.some(n => typeof n === 'number') ? amounts.reduce<number>((s, n) => s + (typeof n === 'number' ? n : 0), 0) : null,
    unknown: amounts.filter(n => n == null).length }
}
export function settlementLabel(events: TraceEvent[], source: 'ACCOUNTED' | 'LOCAL_LEDGER_OUTCOME') {
  const result = settlement(events, source)
  return `${money(result.value)}${result.unknown ? ` · incomplete: ${result.unknown} unknown settlements` : ''}`
}
