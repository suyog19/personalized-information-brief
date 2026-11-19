import { describe, expect, it } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import { createElement } from 'react'
import { CALIBRATION, INTENT_EVALUATION, PERSONALIZATION, PUBLICATION_QUALITY } from './historical-evidence'
import { STUDIES } from './historical-study-metadata'
import { HistoricalEvidence } from '../pages/Evidence'
import { buildEvidenceGraph, citationIntegrity } from './evidence-graph-model'
import { LATENCY_BOUNDS_S, latencyHistogram, loadedMetrics, mergeEvents, percentile, stageFor, tokenFamily, tokenSummary } from './trace-metrics'
import { trace } from '../test/fixtures'

const total = (xs: { count: number }[]) => xs.reduce((n, x) => n + x.count, 0)

describe('historical evidence: denominators and separation', () => {
  it('Development and Validation keep separate denominators and outcome categories sum to them', () => {
    expect(total(INTENT_EVALUATION.development.outcomes)).toBe(INTENT_EVALUATION.development.total)
    expect(total(INTENT_EVALUATION.validation.outcomes)).toBe(INTENT_EVALUATION.validation.total)
    expect(INTENT_EVALUATION.development.total).toBe(35); expect(INTENT_EVALUATION.validation.total).toBe(36)
    expect(INTENT_EVALUATION.development.outcomes[0].count).toBe(28); expect(INTENT_EVALUATION.validation.outcomes[0].count).toBe(25)
  })
  it('Validation trials are 12 scenarios × 3, and repeatability is a scenario-level result of 5/12', () => {
    const v = INTENT_EVALUATION.validation
    expect(v.scenarios * v.trialsEach).toBe(v.total)
    expect(total(INTENT_EVALUATION.repeatability.groups)).toBe(INTENT_EVALUATION.repeatability.scenarios)
    expect(INTENT_EVALUATION.repeatability.groups[0]).toMatchObject({ label: 'All three trials PASS', count: 5 })
  })
  it('publication categories are mutually exclusive and total exactly the cohort; 7/10 is only an annotation', () => {
    expect(PUBLICATION_QUALITY.categories).toHaveLength(3)
    expect(total(PUBLICATION_QUALITY.categories)).toBe(PUBLICATION_QUALITY.total)
    expect(PUBLICATION_QUALITY.categories.some(c => c.count === 7)).toBe(false)
    expect(PUBLICATION_QUALITY.categories[0].count + PUBLICATION_QUALITY.categories[1].count).toBe(PUBLICATION_QUALITY.publishedAnnotation.published)
  })
  it('calibration agreement counts stay within the sample and name the exact criteria', () => {
    expect(CALIBRATION.records).toBe(12); expect([CALIBRATION.wholeBefore, CALIBRATION.wholeAfter]).toEqual([9, 12])
    expect(CALIBRATION.criteria).toHaveLength(10)
    for (const k of CALIBRATION.criteria) { expect(k.before).toBeLessThanOrEqual(12); expect(k.after).toBeLessThanOrEqual(12) }
    expect(CALIBRATION.criteria.filter(k => k.after === 11).map(k => k.name)).toEqual(CALIBRATION.remaining.criteria)
    expect(CALIBRATION.limits).toMatch(/does not prove the evaluator is generally reliable/)
  })
  it('personalization stays three separate groups with no pooled uplift and honest causal status', () => {
    expect(PERSONALIZATION.map(g => g.id)).toEqual(['pers-a', 'pers-b', 'pers-c'])
    const b = PERSONALIZATION[1]; const c = PERSONALIZATION[2]
    expect(b.journeys).toHaveLength(8); expect(b.journeys.every(j => j.result === 'PARTIAL')).toBe(true)
    expect(b.journeys.reduce((n, j) => n + (j.calls ?? 0), 0)).toBe(149)
    expect(Math.round(b.journeys.reduce((n, j) => n + (j.usd ?? 0), 0) * 1e6) / 1e6).toBe(3.244614)
    expect(c.journeys.filter(j => j.result === 'SUFFICIENT')).toHaveLength(3); expect(c.journeys.filter(j => j.result === 'PARTIAL')).toHaveLength(3)
    expect(Math.round(c.journeys.reduce((n, j) => n + (j.usd ?? 0), 0) * 1e6) / 1e6).toBe(2.299612)
    expect(c.causal).toMatch(/cannot be established/i); expect(PERSONALIZATION.every(g => g.causal !== 'Established')).toBe(true)
  })
  it('the staged protocol is no longer described as entirely unexecuted, nor as a completed study', () => {
    const s = STUDIES.find(x => x.id === 'personalization-staged-18')!
    expect(s.kind).toBe('PARTIALLY_EXECUTED'); expect(s.headline).not.toMatch(/Planned, not executed/)
    expect(s.headline).toMatch(/Stage C.*Holdout were not executed/)
  })
})

describe('historical evidence page', () => {
  it('renders all four improvements with their limits, and no uplift claim', () => {
    render(createElement(HistoricalEvidence))
    expect(screen.getAllByText(/not 36 independent scenarios/).length).toBeGreaterThan(0)
    expect(screen.getByText(/Only 5 of 12 scenarios passed all three trials/)).toBeInTheDocument()
    expect(screen.getByText(/Whole-result agreement: 9\/12 before, 12\/12 after/)).toBeInTheDocument()
    expect(screen.getByText(/7 of 10 were published, but only 3 were fully supported/)).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Personalization evidence' })).toBeInTheDocument()
    expect(screen.getAllByText(/Development evidence|Development, /i).length).toBeGreaterThan(0)
    expect(document.body.textContent).not.toMatch(/uplift of|% (better|improvement)/i)
    const pers = within(screen.getByRole('region', { name: 'Personalization evidence' }) as HTMLElement)
    expect(pers.getAllByRole('article')).toHaveLength(3)
  })
})

describe('latency percentile and histogram', () => {
  it('uses linear interpolation on sorted values', () => {
    expect(percentile([], 0.95)).toBeUndefined()
    expect(percentile([5], 0.95)).toBe(5)
    expect(percentile([40, 10, 30, 20], 0.5)).toBe(25)
    expect(percentile([1, 2, 3, 4, 5], 0.95)).toBeCloseTo(4.8)
  })
  it('buckets are half-open, fixed and account for every valid span', () => {
    const spans = [999, 1000, 2999, 3000, 59_999, 60_000, 120_000]
    const h = latencyHistogram(spans)
    expect(h).toHaveLength(LATENCY_BOUNDS_S.length)
    expect(h.reduce((n, b) => n + b.count, 0)).toBe(spans.length)
    expect(h[0].count).toBe(1); expect(h[1].count).toBe(1)   // 999 -> [0,1); 1000 -> [1,2)
    expect(h.at(-1)).toMatchObject({ hiMs: null, count: 2 })
  })
  it('invalid or incomplete pairs and duplicate pages stay out of the statistics', () => {
    const t = (id: string) => [trace('REQUEST', '2026-01-01T00:00:00.000Z', { event: { provider: 'p', model: 'm' } }, 1, id)]
    const good = [...t('g'), trace('RESPONSE', '2026-01-01T00:00:02.000Z', {}, 1, 'g')]
    const noEnd = t('n')
    const zero = [...t('z'), trace('RESPONSE', '2026-01-01T00:00:00.000Z', {}, 1, 'z')]
    const back = [...t('b'), trace('RESPONSE', '2025-12-31T23:59:59.000Z', {}, 1, 'b')]
    const m = loadedMetrics({ next: null }, mergeEvents(good, noEnd, zero, back, good))   // good repeated: a duplicate page
    expect(m.latency.n).toBe(1); expect(m.latency.missingPairs).toBe(3)
    expect(m.latency.medianMs).toBe(2000); expect(m.latency.p95Ms).toBe(2000)
    expect(m.latency.histogram.reduce((n, b) => n + b.count, 0)).toBe(1)
  })
  it('a partial page is flagged through the existing next-cursor indicator', () => {
    expect(loadedMetrics({ next: 'cursor' }, []).capture.next).toBe(true)
    expect(loadedMetrics({ next: null }, []).latency.p95Ms).toBeUndefined()
  })
})

describe('token aggregation', () => {
  const req = (id: string, prompt = 'research-v3', attempt = 1) => trace('REQUEST', '2026-01-01T00:00:00Z', { prompt_version: prompt, event: { provider: 'p', model: 'm' } }, attempt, id)
  const res = (id: string, usage: Record<string, unknown> | undefined, prompt = 'research-v3', attempt = 1) =>
    trace('RESPONSE', '2026-01-01T00:00:01Z', { prompt_version: prompt, event: usage ? { provider_usage: usage } : {} }, attempt, id)
  it('sums one authoritative observation per attempt and does not add cached or reasoning tokens again', () => {
    const a = [req('a'), res('a', { input_tokens: 100, output_tokens: 40, reasoning_tokens: 30, cached_tokens: 60 })]
    const t = tokenSummary(mergeEvents(a, a))   // duplicated page
    expect(t).toMatchObject({ attempts: 1, complete: 1, incomplete: 0, inputTokens: 100, outputTokens: 40 })
  })
  it('missing usage is incomplete and never zero; partial figures are not guessed', () => {
    const events = mergeEvents(
      [req('a'), res('a', { input_tokens: 10, output_tokens: 5 })],
      [req('b'), res('b', undefined)],
      [req('c'), res('c', { input_tokens: 7 })],
      [req('d')],
    )
    const t = tokenSummary(events)
    expect(t).toMatchObject({ attempts: 4, complete: 1, incomplete: 3, inputTokens: 10, outputTokens: 5 })
    expect(t.byStage[0]).toMatchObject({ label: 'research', attempts: 4, complete: 1, incomplete: 3 })
  })
  it('keeps attention-proposal, attention-review, research and composition/fidelity distinguishable', () => {
    const pair = (id: string, prompt: string, i: number) => [req(id, prompt), res(id, { input_tokens: i, output_tokens: 1 }, prompt)]
    const t = tokenSummary(mergeEvents(
      pair('a', 'attention-proposal-v0.8', 1), pair('b', 'attention-review-v0.7', 2), pair('c', 'research-v3', 4),
      pair('d', 'brief-composition-v0.12', 8), pair('e', 'brief-fidelity-v0.14', 16), pair('f', 'independent-research-review-v1', 32),
    ))
    const by = Object.fromEntries(t.byStage.map(r => [r.label, r.inputTokens]))
    expect(by).toEqual({ 'attention-proposal': 1, 'attention-review': 2, research: 4, 'brief-composition': 8, 'brief-fidelity': 16, 'independent-research-review': 32 })
    expect(tokenFamily('attention-proposal-v0.8')).not.toBe(stageFor('attention-proposal-v0.8'))   // stage view merges them; token view must not
    expect(tokenFamily('mystery-v1')).toBe('Unclassified'); expect(tokenFamily('')).toBe('Unclassified')
  })
  it('groups by prompt family, keeps Unclassified, and counts a response without a request', () => {
    const t = tokenSummary(mergeEvents(
      [req('a', 'brief-composition-v0.2'), res('a', { input_tokens: 3, output_tokens: 1 }, 'brief-composition-v0.2')],
      [req('b', 'mystery-v9'), res('b', { input_tokens: 2, output_tokens: 2 }, 'mystery-v9')],
      [res('c', { input_tokens: 4, output_tokens: 4 })],
    ))
    expect(t.byStage.map(r => r.label).sort()).toEqual(['Unclassified', 'brief-composition', 'research'])
    expect(t.responseWithoutRequest).toBe(1); expect(t.inputTokens).toBe(9)
  })
  it('attempts are keyed by trace and attempt number', () => {
    const t = tokenSummary(mergeEvents([req('a', 'research-v3', 1), res('a', { input_tokens: 1, output_tokens: 1 }, 'research-v3', 1), req('a', 'research-v3', 2), res('a', { input_tokens: 2, output_tokens: 2 }, 'research-v3', 2)]))
    expect(t.attempts).toBe(2); expect(t.inputTokens).toBe(3)
  })
})

describe('citation-link integrity', () => {
  const src = (ref: string) => ({ ref, title: ref })
  it('counts exact links, de-duplicates repeated pairs and keeps unresolved references visible', () => {
    const g = buildEvidenceGraph([
      { ref: 'f1', text: 'one', citations: ['o1', 'o1', 'o2'] }, { ref: 'f2', text: 'two', citations: ['gone'] }, { ref: 'f3', text: 'three', citations: [] },
    ], [src('o1'), src('o2')])
    expect(citationIntegrity(g)).toEqual({ findings: 3, citedFindings: 2, links: 3, resolvedLinks: 2, unresolvedLinks: 1, citedShare: 2 / 3 })
  })
  it('a duplicated finding reference is one finding', () => {
    const g = buildEvidenceGraph([{ ref: 'f1', text: 'a', citations: ['o1'] }, { ref: 'f1', text: 'a', citations: ['o1'] }], [src('o1')])
    expect(citationIntegrity(g)).toMatchObject({ findings: 1, links: 1 })
  })
  it('zero findings gives N/A rather than 100%', () => {
    expect(citationIntegrity(buildEvidenceGraph([], [src('o1')])).citedShare).toBeNull()
  })
  it('references are matched exactly (case and whitespace matter)', () => {
    const g = buildEvidenceGraph([{ ref: 'f1', text: 'a', citations: ['O1', 'o1 '] }], [src('o1')])
    expect(citationIntegrity(g)).toMatchObject({ resolvedLinks: 0, unresolvedLinks: 2 })
  })
})

describe('citation panel with no findings', () => {
  it('still renders and shows N/A instead of a percentage', async () => {
    const { EvidenceExplorer } = await import('../components/EvidenceGraph')
    render(createElement(EvidenceExplorer, { claims: [], sources: [] }))
    const panel = screen.getByLabelText('Citation-link integrity')
    expect(within(panel).getByText('Findings with a citation reference').nextSibling).toHaveTextContent('N/A')
    expect(within(panel).queryByText(/100%/)).toBeNull()
  })
})
