import type { TraceEvent, TraceListing } from '../types'
import { median } from './formatters'

// Prompt-family classifier (independent copy of the documented families). Opaque IDs/bodies are never inspected.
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

export const attemptKey = (e: TraceEvent) => JSON.stringify([e.trace_id, e.attempt])

// Merge pages: identity is the trace event id; repeated pages never inflate counts.
export function mergeEvents(...pages: TraceEvent[][]): TraceEvent[] {
  const byId = new Map<number, TraceEvent>()
  for (const page of pages) for (const e of page) byId.set(e.id, e)
  return [...byId.values()].sort((a, b) => a.event.at.localeCompare(b.event.at) || a.id - b.id)
}

type Attempt = { key: string; events: TraceEvent[] }
function attempts(events: TraceEvent[]): Attempt[] {
  const map = new Map<string, TraceEvent[]>()
  for (const e of events) { const k = attemptKey(e); (map.get(k) ?? map.set(k, []).get(k)!).push(e) }
  return [...map].map(([key, list]) => ({ key, events: list }))
}
const has = (a: Attempt, kind: string) => a.events.find(e => e.event.event === kind)

export type Bar = { label: string; value: number }
export type LatencyBucket = { label: string; loMs: number; hiMs: number | null; count: number }
export type LatencySummary = { n: number; missingPairs: number; medianMs?: number; p95Ms?: number; minMs?: number; maxMs?: number; histogram: LatencyBucket[]; byModel: { label: string; n: number; medianMs: number }[] }
export type TokenRow = { label: string; attempts: number; complete: number; incomplete: number; inputTokens: number; outputTokens: number }
export type TokenSummary = { attempts: number; complete: number; incomplete: number; responseWithoutRequest: number; inputTokens: number; outputTokens: number; byStage: TokenRow[] }
export type Money = { value: number | null; unknown: number }
export type LoadedMetrics = {
  loadedEvents: number; requestAttempts: number; byStage: Bar[]; byModel: Bar[]
  latency: LatencySummary; tokens: TokenSummary
  capture: { pairsComplete: number; pairsTotal: number; gaps: number; moreGaps: boolean; failures: number | null; next: boolean; completeness: string }
  runtimeAccounted: Money; localLedger: Money
}

const sortBars = (map: Map<string, number>): Bar[] =>
  [...map].map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value || a.label.localeCompare(b.label))

// Unknown settlements are counted, never treated as zero; the two ledgers are never added together.
export function settlement(events: TraceEvent[], source: 'ACCOUNTED' | 'LOCAL_LEDGER_OUTCOME'): Money {
  const byAttempt = new Map<string, TraceEvent>()
  for (const e of events) if (e.event.event === source) byAttempt.set(attemptKey(e), e)
  const amounts = [...byAttempt.values()].map(e => e.event.settled_accounting_usd)
  const known = amounts.filter((n): n is number => typeof n === 'number' && Number.isFinite(n))
  return { value: known.length ? known.reduce((s, n) => s + n, 0) : null, unknown: amounts.length - known.length }
}


// Percentile by linear interpolation between closest ranks on the sorted valid observations (h = (n-1)p; the
// common "type 7" definition). Undefined when there are no observations.
export function percentile(values: number[], p: number): number | undefined {
  if (!values.length) return undefined
  const sorted = [...values].sort((a, b) => a - b)
  const h = (sorted.length - 1) * p; const lo = Math.floor(h); const hi = Math.ceil(h)
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (h - lo)
}
// Fixed, human-readable bucket boundaries in seconds; each bucket is [lo, hi) and the last is open-ended.
export const LATENCY_BOUNDS_S = [0, 1, 2, 3, 5, 10, 20, 30, 60]
export function latencyHistogram(spansMs: number[]): LatencyBucket[] {
  const buckets: LatencyBucket[] = LATENCY_BOUNDS_S.map((lo, i) => {
    const hi = i + 1 < LATENCY_BOUNDS_S.length ? LATENCY_BOUNDS_S[i + 1] : null
    return { label: hi === null ? `${lo} s or more` : `${lo} to under ${hi} s`, loMs: lo * 1000, hiMs: hi === null ? null : hi * 1000, count: 0 }
  })
  for (const ms of spansMs) { const b = buckets.find(x => ms >= x.loMs && (x.hiMs === null || ms < x.hiMs)); if (b) b.count++ }
  return buckets
}

// Token-only prompt-family classifier. Unlike stageFor (broad workload stages, left untouched for the activity
// charts) this keeps distinct prompt families apart, e.g. attention-proposal is not Research and attention-review
// is not Independent Review. The version suffix is dropped; anything not in the known set stays Unclassified.
const TOKEN_FAMILIES = new Set([
  'research', 'research-prompt', 'synthesis-research', 'synthesis-research-prompt', 'attention-proposal', 'attention-review',
  'independent-research-review', 'independent-focused-research-review', 'feedback-learning-review', 'brief-composition', 'brief-fidelity',
  'fulfilment', 'formation', 'fidelity', 'knowledge-learning', 'knowledge-reflection', 'knowledge-correction',
  'intent-presentation-renderer', 'intent-presentation-fidelity',
])
export function tokenFamily(prompt: string): string {
  if (prompt === 'presentation') return 'presentation'
  if (prompt.startsWith('world-synthesis-')) return 'world-synthesis'
  const base = /^(.+?)-v\d/.exec(prompt)?.[1]
  return base && TOKEN_FAMILIES.has(base) ? base : 'Unclassified'
}
const tokenCount = (v: unknown): number | null => (typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : null)
// One authoritative observation per attempt: the provider usage on its RESPONSE event (the same source the server
// totals use). Cached and reasoning tokens are already inside the provider's input/output totals, so they are not
// added again. An attempt without both figures is counted as incomplete and contributes nothing — never zero.
export function tokenSummary(events: TraceEvent[]): TokenSummary {
  const rows = new Map<string, TokenRow>()
  let responseWithoutRequest = 0; let complete = 0; let inputTokens = 0; let outputTokens = 0; let total = 0
  for (const a of attempts(events)) {
    const req = has(a, 'REQUEST'); const res = has(a, 'RESPONSE')
    if (!req && !res) continue
    if (!req) responseWithoutRequest++
    const stage = tokenFamily((req ?? res)!.prompt_version)
    const row = rows.get(stage) ?? { label: stage, attempts: 0, complete: 0, incomplete: 0, inputTokens: 0, outputTokens: 0 }
    rows.set(stage, row); row.attempts++; total++
    const usage = res?.event.provider_usage
    const i = tokenCount(usage?.input_tokens); const o = tokenCount(usage?.output_tokens)
    if (i !== null && o !== null) { row.complete++; row.inputTokens += i; row.outputTokens += o; complete++; inputTokens += i; outputTokens += o } else row.incomplete++
  }
  return { attempts: total, complete, incomplete: total - complete, responseWithoutRequest, inputTokens, outputTokens,
    byStage: [...rows.values()].sort((a, b) => b.inputTokens + b.outputTokens - (a.inputTokens + a.outputTokens) || a.label.localeCompare(b.label)) }
}

export function loadedMetrics(listing: Pick<TraceListing, 'next' | 'gaps' | 'more_gaps' | 'capture_failure_count' | 'completeness'>, events: TraceEvent[]): LoadedMetrics {
  const all = attempts(events)
  const requested = all.filter(a => has(a, 'REQUEST'))
  const stage = new Map<string, number>(); const model = new Map<string, number>()
  const spans: { ms: number; model: string }[] = []
  let missing = 0; let complete = 0
  for (const a of requested) {
    const req = has(a, 'REQUEST')!
    const s = stageFor(req.prompt_version); stage.set(s, (stage.get(s) ?? 0) + 1)
    const meta = a.events.find(e => e.event.provider || e.event.model)?.event
    const label = meta ? `${meta.provider ?? 'Unknown'} / ${meta.model ?? 'Unknown'}` : 'Unknown / Unknown'
    model.set(label, (model.get(label) ?? 0) + 1)
    const end = has(a, 'RESPONSE') ?? has(a, 'NO_RESPONSE_RECEIVED')
    const ms = end ? Date.parse(end.event.at) - Date.parse(req.event.at) : NaN
    if (Number.isFinite(ms) && ms > 0) spans.push({ ms, model: label }); else missing++
    if (['REQUEST', 'RESPONSE'].every(k => has(a, k)?.event.capture_status === 'COMPLETE')) complete++
  }
  const byModelSpans = new Map<string, number[]>()
  for (const s of spans) (byModelSpans.get(s.model) ?? byModelSpans.set(s.model, []).get(s.model)!).push(s.ms)
  const ms = spans.map(s => s.ms)
  return {
    loadedEvents: events.length, requestAttempts: requested.length, byStage: sortBars(stage), byModel: sortBars(model),
    latency: {
      n: spans.length, missingPairs: missing, medianMs: median(ms), p95Ms: percentile(ms, 0.95), histogram: latencyHistogram(ms), minMs: ms.length ? Math.min(...ms) : undefined, maxMs: ms.length ? Math.max(...ms) : undefined,
      byModel: [...byModelSpans].map(([label, v]) => ({ label, n: v.length, medianMs: median(v)! })).sort((a, b) => b.n - a.n || a.label.localeCompare(b.label)),
    },
    capture: {
      pairsComplete: complete, pairsTotal: requested.length, gaps: listing.gaps?.length ?? 0, moreGaps: !!listing.more_gaps,
      failures: typeof listing.capture_failure_count === 'number' ? listing.capture_failure_count : null, next: listing.next != null, completeness: listing.completeness ?? 'Unknown',
    },
    tokens: tokenSummary(events), runtimeAccounted: settlement(events, 'ACCOUNTED'), localLedger: settlement(events, 'LOCAL_LEDGER_OUTCOME'),
  }
}
