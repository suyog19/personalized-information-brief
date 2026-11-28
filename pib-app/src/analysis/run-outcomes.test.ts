import { describe, expect, it } from 'vitest'
import type { RunOutcomeItem } from '../types'
import { costEfficiency, compareOutcomeRuns, comparisonToMarkdown, contextGrowth, outcomesToCsv, reasonText, runGrowth, shortPromptVersions, stepSeries, summarizeOutcomes, topicOf, topics } from './run-outcomes'

function item(run: string, decide: (number | null)[], extra: Partial<RunOutcomeItem> = {}): RunOutcomeItem {
  return {
    research_run_ref: run, runtime_run_ref: `rt:${run}`, tracking_ref: 'trk_1', created_at: '2026-11-27T10:00:00Z', updated_at: '2026-11-27T10:05:00Z',
    runtime_status: 'COMPLETED', outcome: 'PUBLISHED', stage: 'published', reason: { code: 'ALL_PUBLICATION_GATES_PASSED', category: 'SUPPORTED' },
    usage: { model_calls: decide.length + 1 },
    trace_coverage: { status: 'COMPLETE', expected_model_attempts: 1, captured_model_attempts: 1, usage_input_tokens: null, captured_input_tokens: null, missing_stages: [] },
    model_operations: [
      // receipts arrive in step order from the server; a proposal is not a research step
      ...decide.map((t, step) => ({ step, stage: 'research step', input_tokens: t, output_tokens: 10, latency_ms: 1000 })),
      { step: decide.length - 1, stage: 'proposal', input_tokens: 99999, output_tokens: 10, latency_ms: 3000 },
    ],
    captured_prompt_versions: [],
    ...extra,
  }
}

describe('run outcomes helpers', () => {
  it('takes research-decision input in step order and ignores other stages and missing usage', () => {
    expect(stepSeries(item('r1', [100, 150, null, 230]))).toEqual([100, 150, 230])
  })

  it('computes per-step medians across runs with the number of runs reaching each step', () => {
    const rows = contextGrowth([item('a', [100, 200, 300]), item('b', [120, 220]), item('c', [140])])
    expect(rows).toEqual([
      { step: 1, runs: 3, medianInput: 120, changeFromPrevious: null },
      { step: 2, runs: 2, medianInput: 210, changeFromPrevious: 90 },
      { step: 3, runs: 1, medianInput: 300, changeFromPrevious: 90 },
    ])
  })

  it('summarises growth per run and handles single-step runs', () => {
    expect(runGrowth(item('a', [18000, 19500, 21000, 24000]))).toEqual({ first: 18000, last: 24000, steps: 4, perStep: 2000, pct: expect.closeTo(33.33, 2) })
    expect(runGrowth(item('b', [18000]))).toEqual({ first: 18000, last: 18000, steps: 1, perStep: null, pct: null })
    expect(runGrowth(item('c', []))).toBeNull()
  })

  it('describes reasons from codes only', () => {
    expect(reasonText(item('a', [1]))).toBe('ALL_PUBLICATION_GATES_PASSED · SUPPORTED')
    expect(reasonText(item('w', [1], { outcome: 'WITHHELD', reason: { code: 'WITHHELD_BY_REVIEW', category: 'REJECT', top_issue: { category: 'coverage', severity: 'CRITICAL' } } })))
      .toBe('Review verdict REJECT · top issue: coverage (critical)')
    expect(reasonText(item('f', [1], { outcome: 'FAILED', reason: { code: 'RESEARCH_OUTPUT_INVALID', category: null } }))).toBe('RESEARCH_OUTPUT_INVALID')
    expect(reasonText(item('n', [1], { reason: null }))).toBe('—')
  })

  it('labels runs by topic and groups topics with run counts', () => {
    const a = item('a', [1], { title: 'Cricket final', tracking_ref: 'trk_c' }), b = item('b', [1], { title: 'Cricket final', tracking_ref: 'trk_c' })
    const c = item('c', [1], { title: null, tracking_ref: 'trk_x' })
    expect(topicOf(c)).toBe('trk_x')
    expect(topics([a, b, c])).toEqual([{ ref: 'trk_c', title: 'Cricket final', runs: 2 }, { ref: 'trk_x', title: 'trk_x', runs: 1 }])
  })

  it('summarises a filtered selection the same way the server does', () => {
    const failed = (run: string, stage: string) => item(run, [1], { outcome: 'FAILED', stage, reason: { code: 'local_schema_validation', category: 'INVALID_STRUCTURED_OUTPUT' } })
    const summary = summarizeOutcomes([failed('f1', 'research step'), failed('f2', 'research step'), failed('f3', 'proposal'), item('p', [1])])
    expect(summary.outcomes).toEqual({ FAILED: 3, PUBLISHED: 1 })
    expect(summary.failure_groups).toEqual([
      { code: 'local_schema_validation', category: 'INVALID_STRUCTURED_OUTPUT', stage: 'research step', runs: 2 },
      { code: 'local_schema_validation', category: 'INVALID_STRUCTURED_OUTPUT', stage: 'proposal', runs: 1 },
    ])
    expect(summary.trace_coverage).toEqual({ COMPLETE: 4 })
  })

  it('compares two runs from the runtime record with deltas and exports them', () => {
    const a = item('a', [1000, 1200], { title: 'Topic A', usage: { model_calls: 4, tool_calls: 1, input_tokens: 4000, cost_usd: 0.01 }, captured_prompt_versions: ['research-prompt-v0.16-guard-v0.1'] })
    const b = item('b', [1000, 1500, 2000], { title: 'Topic B', usage: { model_calls: 5, tool_calls: 2, input_tokens: 5000, cost_usd: 0.012 } })
    const lines = Object.fromEntries(compareOutcomeRuns(a, b).map(l => [l.label, l]))
    expect(lines['Topic']).toMatchObject({ a: 'Topic A', b: 'Topic B' })
    expect(lines['Input tokens']).toEqual({ label: 'Input tokens', a: '4,000', b: '5,000', delta: '+25.0%' })
    expect(lines['Avg input added per research step']).toMatchObject({ a: '200', b: '500', delta: '+150.0%' })
    expect(lines['Median model call latency']).toMatchObject({ a: '1.0 s', b: '1.0 s' })
    expect(lines['Total model time']).toMatchObject({ a: '5.0 s', b: '6.0 s' })
    expect(lines['Prompt versions (captured)']).toMatchObject({ a: 'research-prompt-v0.16', b: 'Unknown' })
    expect(comparisonToMarkdown(a, b)).toContain('| Input tokens | 4,000 | 5,000 | +25.0% |')
    const csv = outcomesToCsv([a])
    expect(csv.split('\n')[0]).toContain('topic,research_run_ref')
    expect(csv).toContain('Topic A,a,')
    expect(shortPromptVersions(['research-prompt-v0.16-x-v0.2', 'research-prompt-v0.16-y'])).toEqual(['research-prompt-v0.16'])
  })

  it('splits run cost into model and paid tools and prices a published brief', () => {
    const pub = item('p', [1], { usage: { cost_usd: 0.02 }, costs: { model_usd: 0.012, tool_usd: 0.008 } })
    const failed = item('f', [1], { outcome: 'FAILED', usage: { cost_usd: 0.01 }, costs: { model_usd: 0.01, tool_usd: null } })
    const e = costEfficiency([pub, failed])
    expect(e).toMatchObject({ published: 1, perPublished: 0.02, modelPerPublished: 0.012, allInPerPublished: 0.03, wasted: 0.01, tools: 0.008 })
    const lines = Object.fromEntries(compareOutcomeRuns(pub, failed).map(l => [l.label, l]))
    expect(lines['Paid tool cost']).toMatchObject({ a: 'USD 0.008000', b: 'USD 0.000000' })
    expect(lines['Total cost (model + paid tools)'].delta).toBe('-50.0%')
  })
})
