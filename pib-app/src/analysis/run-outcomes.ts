// Pure helpers for the Admin run-outcome section. Inputs come from the runtime run
// record and operation receipts (authoritative), not from the trace index.
import type { OutcomeGroup, RunOutcome, RunOutcomeItem, RunOutcomeListing, TraceCoverage } from '../types'
import type { Tone } from '../components/ui'
import { median } from './formatters'

export const OUTCOME_TEXT: Record<RunOutcome, { label: string; tone: Tone }> = {
  PUBLISHED: { label: 'Published', tone: 'ok' },
  WITHHELD: { label: 'Withheld', tone: 'caution' },
  FAILED: { label: 'Failed', tone: 'bad' },
  CANCELLED: { label: 'Cancelled', tone: 'neutral' },
  COMPLETED_NO_BRIEF: { label: 'Completed, no brief', tone: 'neutral' },
  IN_PROGRESS: { label: 'In progress', tone: 'busy' },
}

export const COVERAGE_TEXT: Record<TraceCoverage, { label: string; tone: Tone }> = {
  COMPLETE: { label: 'Complete', tone: 'ok' },
  PARTIAL: { label: 'Partial', tone: 'caution' },
  NOT_CAPTURED: { label: 'Not captured', tone: 'bad' },
  NO_MODEL_CALLS: { label: 'No model calls', tone: 'neutral' },
}

export function reasonText(item: RunOutcomeItem): string {
  const r = item.reason
  if (!r) return '—'
  if (item.outcome === 'WITHHELD' && r.code === 'WITHHELD_BY_REVIEW') {
    const issue = r.top_issue ? ` · top issue: ${r.top_issue.category} (${r.top_issue.severity.toLowerCase()})` : ''
    return `Review verdict ${r.category ?? 'unknown'}${issue}`
  }
  const base = [r.code, r.category].filter(Boolean).join(' · ') || '—'
  return r.detail ? `${base} — ${r.detail}` : base
}

/** Input tokens of each research-decision call, in step order. */
export function stepSeries(item: RunOutcomeItem): number[] {
  return item.model_operations
    .filter(o => o.stage === 'research step' && o.step !== null && o.input_tokens !== null)
    .sort((a, b) => (a.step ?? 0) - (b.step ?? 0))
    .map(o => o.input_tokens as number)
}

export type StepGrowthRow = { step: number; runs: number; medianInput: number; changeFromPrevious: number | null }

/** Median research-decision input per step across runs; step is 1-based for display. */
export function contextGrowth(items: RunOutcomeItem[]): StepGrowthRow[] {
  const byStep = new Map<number, number[]>()
  for (const item of items) stepSeries(item).forEach((tokens, i) => byStep.set(i, [...(byStep.get(i) ?? []), tokens]))
  const rows: StepGrowthRow[] = []
  for (const step of [...byStep.keys()].sort((a, b) => a - b)) {
    const values = byStep.get(step) as number[]
    const medianInput = Math.round(median(values) as number)
    const previous = rows.at(-1)
    rows.push({ step: step + 1, runs: values.length, medianInput, changeFromPrevious: previous ? medianInput - previous.medianInput : null })
  }
  return rows
}

/** Per-run growth: first and last research-step input and the average added per step. */
export function runGrowth(item: RunOutcomeItem): { first: number; last: number; steps: number; perStep: number | null; pct: number | null } | null {
  const s = stepSeries(item)
  if (!s.length) return null
  const first = s[0], last = s[s.length - 1]
  return { first, last, steps: s.length, perStep: s.length > 1 ? Math.round((last - first) / (s.length - 1)) : null, pct: s.length > 1 && first > 0 ? ((last - first) / first) * 100 : null }
}

export const kTokens = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n))

// ---- Topic labels, client-side summary, A/B comparison and exports -------------------------------

export const topicOf = (item: RunOutcomeItem) => item.title?.trim() || item.tracking_ref || 'Untitled information need'
export const shortDate = (iso: string) => new Date(iso).toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })

/** Prompt identifiers cut after their own version, e.g. research-prompt-v0.16-… → research-prompt-v0.16. */
export function shortPromptVersions(versions: string[]): string[] {
  return [...new Set(versions.map(v => v.match(/^(.+?-v\d+(?:\.\d+)*)/)?.[1] ?? v))].sort()
}

export type Topic = { ref: string; title: string; runs: number }
export function topics(items: RunOutcomeItem[]): Topic[] {
  const map = new Map<string, Topic>()
  for (const i of items) {
    const t = map.get(i.tracking_ref) ?? { ref: i.tracking_ref, title: topicOf(i), runs: 0 }
    t.runs += 1; map.set(i.tracking_ref, t)
  }
  return [...map.values()].sort((a, b) => a.title.localeCompare(b.title))
}

export type OutcomeSummary = RunOutcomeListing['summary']
/** Mirrors the server summary so filtered views stay consistent with it. */
export function summarizeOutcomes(items: RunOutcomeItem[]): OutcomeSummary {
  const outcomes: OutcomeSummary['outcomes'] = {}
  const coverage: OutcomeSummary['trace_coverage'] = {}
  const failures = new Map<string, OutcomeGroup>(), withheld = new Map<string, OutcomeGroup>()
  const verdicts: Record<string, number> = {}
  const add = (map: Map<string, OutcomeGroup>, g: Omit<OutcomeGroup, 'runs'>) => {
    const key = `${g.code}|${g.category}|${g.stage}|${g.detail ?? ''}`
    map.set(key, { ...g, runs: (map.get(key)?.runs ?? 0) + 1 })
  }
  for (const i of items) {
    outcomes[i.outcome] = (outcomes[i.outcome] ?? 0) + 1
    coverage[i.trace_coverage.status] = (coverage[i.trace_coverage.status] ?? 0) + 1
    const verdict = i.review?.verdict ?? 'NOT_REVIEWED'; verdicts[verdict] = (verdicts[verdict] ?? 0) + 1
    if (i.outcome === 'FAILED') add(failures, { code: i.reason?.code ?? 'UNKNOWN', category: i.reason?.category ?? null, stage: i.stage, ...(i.reason?.detail ? { detail: i.reason.detail } : {}) })
    if (i.outcome === 'WITHHELD') add(withheld, { code: i.reason?.code ?? 'UNKNOWN', category: i.reason?.top_issue?.category ?? null, stage: i.stage })
  }
  const sorted = (map: Map<string, OutcomeGroup>) => [...map.values()].sort((a, b) => b.runs - a.runs || a.code.localeCompare(b.code) || a.stage.localeCompare(b.stage))
  return { runs: items.length, outcomes, failure_groups: sorted(failures), withheld_groups: sorted(withheld), trace_coverage: coverage, review_verdicts: verdicts }
}

const modelLatencies = (i: RunOutcomeItem) => i.model_operations.map(o => o.latency_ms).filter((v): v is number => typeof v === 'number')
export const medianCallMs = (i: RunOutcomeItem) => median(modelLatencies(i)) ?? null
export const totalModelMs = (i: RunOutcomeItem) => { const l = modelLatencies(i); return l.length ? l.reduce((a, b) => a + b, 0) : null }
export const avgInputPerCall = (i: RunOutcomeItem) => (i.usage.input_tokens != null && i.usage.model_calls ? i.usage.input_tokens / i.usage.model_calls : null)

export function pctDelta(a: number | null | undefined, b: number | null | undefined): string {
  if (a == null || b == null) return '—'
  if (a === 0) return b === 0 ? '0.0%' : '—'
  const p = ((b - a) / a) * 100
  return `${p >= 0 ? '+' : ''}${p.toFixed(1)}%`
}

export type CompareLine = { label: string; a: string; b: string; delta: string }
const intText = (v: number | null | undefined) => (v == null ? 'Unknown' : Math.round(v).toLocaleString('en-US'))
const secText = (v: number | null | undefined) => (v == null ? 'Unknown' : `${(v / 1000).toFixed(1)} s`)
const usdText = (v: number | null | undefined) => (v == null ? 'Unknown' : `USD ${v.toFixed(6)}`)
const coverageText = (i: RunOutcomeItem) => `${COVERAGE_TEXT[i.trace_coverage.status].label} (${i.trace_coverage.captured_model_attempts} of ${i.trace_coverage.expected_model_attempts})`
const growthText = (i: RunOutcomeItem) => { const g = runGrowth(i); return g ? `${kTokens(g.first)} → ${kTokens(g.last)} over ${g.steps} step(s)` : '—' }

export function compareOutcomeRuns(a: RunOutcomeItem, b: RunOutcomeItem): CompareLine[] {
  const text = (label: string, f: (i: RunOutcomeItem) => string): CompareLine => ({ label, a: f(a), b: f(b), delta: '—' })
  const n = (label: string, f: (i: RunOutcomeItem) => number | null | undefined, fmt = intText): CompareLine => ({ label, a: fmt(f(a)), b: fmt(f(b)), delta: pctDelta(f(a), f(b)) })
  return [
    text('Topic', topicOf), text('Run', i => `${i.research_run_ref} · ${shortDate(i.created_at)}`),
    text('Outcome', i => OUTCOME_TEXT[i.outcome].label), text('Stage · reason', i => `${i.stage} · ${reasonText(i)}`),
    text('Trace coverage', coverageText),
    text('Prompt versions (captured)', i => shortPromptVersions(i.captured_prompt_versions).join(', ') || 'Unknown'),
    n('Model calls', i => i.usage.model_calls), n('Tool calls', i => i.usage.tool_calls), n('Research steps', i => i.usage.steps),
    n('Input tokens', i => i.usage.input_tokens), n('Output tokens', i => i.usage.output_tokens), n('Avg input tokens / model call', avgInputPerCall),
    text('Research-step input', growthText), n('Avg input added per research step', i => runGrowth(i)?.perStep),
    n('Median model call latency', medianCallMs, secText), n('Total model time', totalModelMs, secText),
    n('Total cost (model + paid tools)', i => i.usage.cost_usd, usdText),
    n('Model cost', i => i.costs?.model_usd, usdText), n('Paid tool cost', i => i.costs?.tool_usd ?? (i.costs ? 0 : null), usdText),
    text('Source', i => i.source_mode === 'SNAPSHOT' ? 'Snapshot Library' : i.source_mode === 'LIVE' ? 'Live Internet' : 'Unknown'),
    text('Review verdict', i => i.review ? `${i.review.verdict}${Object.keys(i.review.issues).length ? ` · issues ${Object.entries(i.review.issues).map(([k, v]) => `${v} ${k.toLowerCase()}`).join(', ')}` : ''}` : 'Not reviewed'),
    text('Requirements established', i => (i.evidence?.requirements ? `${i.evidence.established} of ${i.evidence.requirements}` : '—')),
    n('Findings proposed', i => i.evidence?.findings),
    n('Searches', i => i.tools?.searches), n('Inspections', i => i.tools?.inspections), n('Inspections blocked', i => i.tools?.inspections_blocked),
    ...STAGES.filter(st => [a, b].some(i => i.model_operations.some(o => o.stage === st))).map(st => n(`Input tokens · ${st}`, i => stageInput(i, st))),
  ]
}

const csvCell = (v: unknown) => { const s = v == null ? '' : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s }
const csv = (rows: unknown[][]) => rows.map(r => r.map(csvCell).join(',')).join('\n') + '\n'

export function outcomesToCsv(items: RunOutcomeItem[]): string {
  return csv([
    ['topic', 'research_run_ref', 'tracking_ref', 'created_at', 'outcome', 'stage', 'reason', 'model_calls', 'tool_calls', 'steps', 'input_tokens', 'output_tokens', 'cost_usd',
      'trace_coverage', 'captured_attempts', 'expected_attempts', 'missing_trace_stages', 'research_step_input_tokens', 'median_call_ms', 'prompt_versions', 'model_cost_usd', 'tool_cost_usd', 'source_mode', 'review_verdict'],
    ...items.map(i => [topicOf(i), i.research_run_ref, i.tracking_ref, i.created_at, i.outcome, i.stage, reasonText(i), i.usage.model_calls, i.usage.tool_calls, i.usage.steps,
      i.usage.input_tokens, i.usage.output_tokens, i.usage.cost_usd, i.trace_coverage.status, i.trace_coverage.captured_model_attempts, i.trace_coverage.expected_model_attempts,
      i.trace_coverage.missing_stages.join('; '), stepSeries(i).join(' '), medianCallMs(i), i.captured_prompt_versions.join('; '), i.costs?.model_usd, i.costs?.tool_usd, i.source_mode, i.review?.verdict]),
  ])
}

const SOURCE_NOTE = 'Source: runtime run records and operation receipts; prompt versions and coverage from the trace index.'
export function comparisonToMarkdown(a: RunOutcomeItem, b: RunOutcomeItem): string {
  const lines = compareOutcomeRuns(a, b)
  return [`| Metric | A | B | Δ (B vs A) |`, `| --- | --- | --- | --- |`, ...lines.map(l => `| ${[l.label, l.a, l.b, l.delta].map(c => c.replace(/\|/g, '\\|')).join(' | ')} |`), '', `_${SOURCE_NOTE}_`, ''].join('\n')
}
export function comparisonToCsv(a: RunOutcomeItem, b: RunOutcomeItem): string {
  return csv([['metric', 'a', 'b', 'delta_b_vs_a'], ...compareOutcomeRuns(a, b).map(l => [l.label, l.a, l.b, l.delta])])
}

// ---- Stage breakdown, cost efficiency, evidence, tools and platform health ------------------------

export const STAGES = ['research step', 'proposal', 'independent review', 'brief composition', 'brief fidelity', 'other'] as const
const stageInput = (i: RunOutcomeItem, stage: string) => {
  const ops = i.model_operations.filter(o => o.stage === stage && o.input_tokens != null)
  return ops.length ? ops.reduce((a, o) => a + (o.input_tokens as number), 0) : null
}

export type StageRow = { stage: string; calls: number; inputTokens: number; outputTokens: number; modelMs: number; costUsd: number; runs: number }
/** Totals per stage from operation receipts (complete even when traces miss calls). */
export function stageBreakdown(items: RunOutcomeItem[]): StageRow[] {
  const rows = new Map<string, StageRow & { runSet: Set<string> }>()
  for (const i of items) for (const o of i.model_operations) {
    const stage = (STAGES as readonly string[]).includes(o.stage) ? o.stage : 'other'
    const r = rows.get(stage) ?? { stage, calls: 0, inputTokens: 0, outputTokens: 0, modelMs: 0, costUsd: 0, runs: 0, runSet: new Set<string>() }
    r.calls += 1; r.inputTokens += o.input_tokens ?? 0; r.outputTokens += o.output_tokens ?? 0
    r.modelMs += o.latency_ms ?? 0; r.costUsd += o.cost_usd ?? 0; r.runSet.add(i.research_run_ref)
    rows.set(stage, r)
  }
  return STAGES.filter(st => rows.has(st)).map(st => { const { runSet, ...r } = rows.get(st)!; return { ...r, runs: runSet.size } })
}

export function costEfficiency(items: RunOutcomeItem[]) {
  const cost = (xs: RunOutcomeItem[]) => xs.reduce((a, i) => a + (i.usage.cost_usd ?? 0), 0)
  const unknown = items.filter(i => i.usage.cost_usd == null).length
  const published = items.filter(i => i.outcome === 'PUBLISHED')
  const notPublished = items.filter(i => i.outcome === 'FAILED' || i.outcome === 'WITHHELD')
  const total = cost(items), wasted = cost(notPublished)
  const model = (xs: RunOutcomeItem[]) => xs.reduce((a, i) => a + (i.costs?.model_usd ?? 0), 0)
  const tools = items.reduce((a, i) => a + (i.costs?.tool_usd ?? 0), 0)
  return {
    total, unknown, published: published.length, tools,
    perPublished: published.length ? cost(published) / published.length : null,
    modelPerPublished: published.length ? model(published) / published.length : null,
    allInPerPublished: published.length ? total / published.length : null,
    wasted, wastedShare: total ? wasted / total : null, notPublished: notPublished.length,
  }
}

export function evidenceTotals(items: RunOutcomeItem[]) {
  const reviewed = items.filter(i => i.evidence && i.evidence.requirements > 0)
  const requirements = reviewed.reduce((a, i) => a + (i.evidence?.requirements ?? 0), 0)
  const established = reviewed.reduce((a, i) => a + (i.evidence?.established ?? 0), 0)
  const published = items.filter(i => i.outcome === 'PUBLISHED' && i.evidence)
  return { runs: reviewed.length, requirements, established, findingsPerPublished: median(published.map(i => i.evidence!.findings)) ?? null }
}

export function toolTotals(items: RunOutcomeItem[]) {
  const withTools = items.filter(i => i.tools)
  const sum = (k: keyof NonNullable<RunOutcomeItem['tools']>) => withTools.reduce((a, i) => a + (i.tools?.[k] ?? 0), 0)
  return {
    searches: sum('searches'), searchFailures: sum('search_failures'), inspections: sum('inspections'), blocked: sum('inspections_blocked'),
    medianInspections: median(withTools.map(i => i.tools!.inspections)) ?? null,
    snapshot: items.filter(i => i.source_mode === 'SNAPSHOT').length, live: items.filter(i => i.source_mode === 'LIVE').length,
  }
}

export type HealthRate = { label: string; part: number; whole: number; meaning: string }
/** Ratios that mean something from the raw audit counts; the rest are page reads, resumes or housekeeping. */
export function healthRates(counts: { event_name: string; count: number }[]): HealthRate[] {
  const c = (name: string) => counts.find(x => x.event_name === name)?.count ?? 0
  const rates: HealthRate[] = [
    { label: 'Model calls that failed', part: c('model.failed'), whole: c('model.requested'), meaning: 'model.failed ÷ model.requested' },
    { label: 'Tool calls that succeeded', part: c('tool.succeeded'), whole: c('tool.requested'), meaning: 'tool.succeeded ÷ tool.requested' },
    { label: 'Runs that ended in failure', part: c('run.failed'), whole: c('run.failed') + c('run.completed'), meaning: 'run.failed ÷ (run.completed + run.failed), all run kinds' },
    { label: 'Intent summaries that passed their fidelity check', part: c('intent.presentation.fidelity_passed'), whole: c('intent.presentation.fidelity_passed') + c('intent.presentation.fidelity_rejected'), meaning: 'fidelity_passed ÷ (passed + rejected)' },
  ]
  return rates.filter(r => r.whole > 0)
}
export const SELF_GENERATED = (name: string) => name.startsWith('llm_trace.') || name.startsWith('privacy.retention') || name === 'intent.presentation.fallback_used'
