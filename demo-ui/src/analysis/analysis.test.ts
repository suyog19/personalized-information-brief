import { describe, expect, it } from 'vitest'
import { buildEvidenceGraph, highlight, tooLargeForGraph } from './evidence-graph-model'
import { DISPOSITION_TEXT, deriveStages, disposition, isKeyEvent, orderedEvents, qualifiers, stageOfActor, stageOfEvent, usageTiles } from './run-view-model'
import { loadedMetrics, mergeEvents, settlement, stageFor } from './trace-metrics'
import { safeSourceUrl, num, usd, sentence } from './formatters'
import { STUDIES } from './historical-study-metadata'
import { run, trace } from '../test/fixtures'

const PUBLISHED_EVENT = { sequence: 5, event_ref: 'p', occurred_at: '2026-01-01T00:00:00Z', actor: 'publication', kind: 'brief.publication.completed', summary: 's', data: {} }
const status = (r: ReturnType<typeof run>, id: string) => deriveStages(r).find(s => s.id === id)!

describe('run stages', () => {
  it('does not paint every stage green from COMPLETED alone', () => {
    const r = run({ evaluation: null, composition: null, final_brief_status: undefined, publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' } })
    expect(status(r, 'review').status).toBe('NOT_OBSERVED')
    expect(status(r, 'composer').status).toBe('NOT_OBSERVED')
    expect(status(r, 'fidelity').status).toBe('NOT_OBSERVED')
    expect(status(r, 'publication').status).toBe('NOT_REACHED')
  })
  it('keeps WITHHELD visible even when the reviewer accepted', () => {
    const r = run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'Material veto' }, final_brief_status: undefined })
    expect(status(r, 'review').status).toBe('COMPLETED')
    expect(status(r, 'publication')).toMatchObject({ status: 'WITHHELD', detail: 'Material veto' })
    expect(disposition(r)).toBe('RESEARCH_WITHHELD')
  })
  it('final-brief WITHHELD is never a published answer', () => {
    const r = run({ final_brief_status: 'WITHHELD' })
    expect(status(r, 'composer').status).toBe('WITHHELD')
    expect(disposition(r)).toBe('FINAL_WITHHELD')
  })
  it('active run shows only recorded progress and later stages as not reached', () => {
    const r = run({ status: 'RUNNING', outcome: null, briefing: null, evaluation: null, composition: null, final_brief_status: undefined, publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' } })
    expect(status(r, 'research').status).toBe('IN_PROGRESS')
    expect(['review', 'composer', 'fidelity', 'publication'].every(id => status(r, id).status === 'NOT_REACHED')).toBe(true)
    expect(disposition(r)).toBe('ACTIVE')
  })
  it('technical failure invents no review or publication', () => {
    const r = run({ status: 'FAILED', outcome: null, briefing: null, evaluation: null, composition: null, final_brief_status: undefined, error: 'boom', publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' } })
    expect(status(r, 'research').status).toBe('FAILED')
    expect(status(r, 'review').status).toBe('NOT_REACHED')
    expect(status(r, 'publication').status).toBe('FAILED')
    expect(disposition(r)).toBe('FAILED')
  })
  describe('attention stage', () => {
    const ev = (sequence: number, actor: string, kind: string, data: Record<string, unknown> = {}) =>
      ({ sequence, event_ref: `e${sequence}`, occurred_at: '2026-01-01T00:00:00Z', actor, kind, summary: 's', data })
    const call = (n: number) => ev(n, 'model', 'operation.completed', { prompt_version: 'attention-proposal-v0.4', status: 'SUCCEEDED' })
    const failedEv = ev(9, 'attention', 'attention.failed', { stage: 'attention' })
    const comp = (selection?: { decision_ref?: string | null } | null) => ({ ...run().composition!, selection })
    const att = (r: ReturnType<typeof run>) => status(r, 'attention').status

    it('completed when the composition retains an Attention selection', () => {
      expect(att(run({ events: [call(1), call(2)], composition: comp({ decision_ref: 'd1' }) }))).toBe('COMPLETED')
    })
    it('completed Attention followed by composition withholding stays completed', () => {
      const r = run({ final_brief_status: 'WITHHELD', composition: comp({ decision_ref: 'd1' }) })
      expect(att(r)).toBe('COMPLETED'); expect(status(r, 'composer').status).toBe('WITHHELD')
    })
    it('research review withholding means Attention was not reached', () => {
      const r = run({ final_brief_status: undefined, composition: null, events: [], publication: { eligible: false, disposition: 'WITHHELD', reason: 'veto' } })
      expect(att(r)).toBe('NOT_REACHED')
    })
    it('failure before model dispatch is FAILED', () => {
      expect(att(run({ events: [failedEv], composition: null }))).toBe('FAILED')
    })
    it('failure after two successful model calls without a decision is FAILED', () => {
      expect(att(run({ events: [call(1), call(2), failedEv], composition: null }))).toBe('FAILED')
    })
    it('stopped at Attention with a documented error is FAILED; without one stays WITHHELD', () => {
      expect(att(run({ status: 'FAILED', publication_stopped_at: 'ATTENTION', error: 'x' }))).toBe('FAILED')
      expect(att(run({ status: 'FAILED', publication_stopped_at: 'ATTENTION' }))).toBe('WITHHELD')
    })
    it('successful calls without completion evidence are NOT_OBSERVED, never completed', () => {
      expect(att(run({ events: [call(1), call(2)], composition: null }))).toBe('NOT_OBSERVED')
      expect(att(run({ events: [call(1)], composition: comp(null) }))).toBe('NOT_OBSERVED')
    })
    it('no Attention evidence is NOT_OBSERVED, not "not enabled"', () => {
      expect(att(run({ events: [], composition: null }))).toBe('NOT_OBSERVED')
      expect(att(run())).not.toBe('NOT_ENABLED')
    })
    it('reduced-detail views stay NOT_EXPOSED', () => {
      const r = run({ events: [], composition: null })
      expect(deriveStages(r, false).find(s => s.id === 'attention')!.status).toBe('NOT_EXPOSED')
    })
    it('other stage statuses are unaffected by the Attention evidence', () => {
      const base = deriveStages(run({ events: [] })).filter(s => s.id !== 'attention').map(s => [s.id, s.status])
      const withAtt = deriveStages(run({ events: [call(1), failedEv] })).filter(s => s.id !== 'attention').map(s => [s.id, s.status])
      expect(withAtt).toEqual(base)
    })
  })
  describe('publication and composer stages', () => {
    const ev = (kind: string) => ({ sequence: 5, event_ref: 'p', occurred_at: '2026-01-01T00:00:00Z', actor: 'publication', kind, summary: 's', data: {} })
    const pub = (r: ReturnType<typeof run>, detail = true) => deriveStages(r, detail).find(s => s.id === 'publication')!.status
    const comp = (r: ReturnType<typeof run>) => status(r, 'composer').status
    const noComp = { composition: null, final_brief_status: 'NOT_COMPOSED' as const }
    it('publication COMPLETED only with a published receipt plus the recorded publication event', () => {
      expect(pub(run({ events: [ev('brief.publication.completed')] }))).toBe('COMPLETED')
      expect(pub(run({ events: [] }), false)).toBe('COMPLETED')   // reduced owner view: receipt status is authoritative
      expect(pub(run({ events: [] }))).toBe('NOT_OBSERVED')       // eligible + receipt, but no recorded final publication
    })
    it('research eligible but not composed is not a completed publication', () => {
      expect(pub(run(noComp))).toBe('NOT_REACHED')
      expect(pub(run(noComp), false)).toBe('NOT_REACHED')
    })
    it('research review withheld, final publication withheld, and not-yet-evaluated stay as before', () => {
      expect(pub(run({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'veto' }, ...noComp }))).toBe('WITHHELD')
      expect(pub(run({ final_brief_status: 'WITHHELD' }))).toBe('WITHHELD')
      expect(pub(run({ publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' }, ...noComp }))).toBe('NOT_REACHED')
      expect(pub(run({ status: 'FAILED', publication: { eligible: false, disposition: 'NOT_EVALUATED', reason: '' }, ...noComp }))).toBe('FAILED')
    })
    it('composer: completed, withheld, explicit failure, never started, upstream block', () => {
      expect(comp(run())).toBe('COMPLETED')
      expect(comp(run({ final_brief_status: 'WITHHELD' }))).toBe('WITHHELD')
      expect(comp(run({ ...noComp, events: [ev('brief.composition.failed')] }))).toBe('FAILED')
      expect(comp(run({ ...noComp, events: [] }))).toBe('NOT_REACHED')
      expect(comp(run({ ...noComp, publication: { eligible: false, disposition: 'WITHHELD', reason: 'veto' } }))).toBe('NOT_REACHED')
    })
    it('a composition receipt outranks a stale failure event', () => {
      expect(comp(run({ events: [ev('brief.composition.failed')] }))).toBe('COMPLETED')
    })
    it('intent, research, review and fidelity are unchanged by these events', () => {
      const ids = ['intent', 'research', 'review', 'fidelity']
      const pick = (r: ReturnType<typeof run>) => deriveStages(r).filter(s => ids.includes(s.id)).map(s => s.status)
      expect(pick(run({ events: [ev('brief.composition.failed'), ev('brief.publication.completed')] }))).toEqual(pick(run({ events: [] })))
    })
  })
  it('classifies PARTIAL as qualified, never as sufficient', () => {
    const r = run({ outcome: { ...run().outcome!, assessment: 'PARTIAL', unmet_requirements: ['x'] }, events: [PUBLISHED_EVENT] })
    expect(disposition(r)).toBe('PUBLISHED_PARTIAL')
    expect(qualifiers(r).join(' ')).toMatch(/PARTIAL/)
  })
  it('overall disposition agrees with the Publication stage (eligibility is not publication)', () => {
    const stage = (r: ReturnType<typeof run>) => status(r, 'publication').status
    const eligibleNotComposed = run({ composition: null, final_brief_status: 'NOT_COMPOSED' })
    expect(disposition(eligibleNotComposed)).toBe('COMPLETED_UNPUBLISHED'); expect(stage(eligibleNotComposed)).toBe('NOT_REACHED')
    const finalWithheld = run({ final_brief_status: 'WITHHELD' })
    expect(disposition(finalWithheld)).toBe('FINAL_WITHHELD'); expect(stage(finalWithheld)).toBe('WITHHELD')
    const withEv = run({ events: [PUBLISHED_EVENT] })
    expect(disposition(withEv)).toBe('PUBLISHED_SUFFICIENT'); expect(stage(withEv)).toBe('COMPLETED')
    expect(disposition(run({ events: [{ ...PUBLISHED_EVENT, kind: 'other' }] }))).toBe('COMPLETED_UNPUBLISHED');
    // reduced owner view (no events): the published receipt is authoritative, as in the stage
    expect(disposition(run({ events: [] }))).toBe('PUBLISHED_SUFFICIENT')
    expect(disposition(run({ events: [], final_brief_status: undefined }))).toBe('COMPLETED_UNPUBLISHED')
    for (const st of ['FAILED', 'CANCELLED', 'REVOKED', 'SUPERSEDED'] as const) expect(disposition(run({ status: st, events: [PUBLISHED_EVENT] }))).toBe(st === 'FAILED' ? 'FAILED' : st)
  })
  it('a published final brief with omitted outcome is PUBLISHED_FINAL, never unavailable or assessed', () => {
    const r = run({ outcome: null, briefing: null, events: [] })
    expect(disposition(r)).toBe('PUBLISHED_FINAL')
    expect(disposition(run({ outcome: null, briefing: null, events: [], final_brief_status: 'NOT_COMPOSED' }))).toBe('COMPLETED_UNPUBLISHED')
    expect(disposition(run({ outcome: null, briefing: null, events: [], knowledge_commit: 'CONFLICT' }))).toBe('COMPLETED_UNPUBLISHED')
    expect(disposition(run({ briefing: null, events: [PUBLISHED_EVENT] }))).toBe('PUBLISHED_SUFFICIENT')  // outcome present: its own assessment
  })
  it('a prior published brief state cannot make superseded/revoked/cancelled look published', () => {
    for (const s of ['SUPERSEDED', 'REVOKED', 'CANCELLED'] as const) expect(disposition(run({ status: s }))).toBe(s)
  })
  it('maps only named actors to a stage', () => {
    expect(stageOfActor('Researcher')).toBe('research'); expect(stageOfActor('tool')).toBe('research')
    expect(stageOfActor('runtime')).toBeNull(); expect(stageOfActor('something-new')).toBeNull()
  })
  it('orders events by sequence then time, stably', () => {
    expect(orderedEvents(run()).map(e => e.event_ref)).toEqual(['e1', 'e2'])
  })
  it('shows unknown, not zero, for missing usage', () => {
    const tiles = usageTiles({ ...run(), usage: {} as never })
    expect(tiles.every(t => t.value === 'Unknown')).toBe(true)
    expect(usageTiles(run({ usage: { ...run().usage, tool_calls: 0 } })).find(t => t.label === 'Tool calls')!.value).toBe('0')
  })
})

describe('reduced owner view (detail not exposed)', () => {
  const reduced = (over = {}) => run({ events: [], evaluation: null, composition: null, ...over })
  const st = (r: ReturnType<typeof run>, id: string) => deriveStages(r, false).find(s => s.id === id)!
  it('reports hidden detail as NOT_EXPOSED, never as "not observed" or "not enabled"', () => {
    const r = reduced()
    expect(st(r, 'review').status).toBe('NOT_EXPOSED'); expect(st(r, 'attention').status).toBe('NOT_EXPOSED')
    expect(st(r, 'fidelity').status).toBe('NOT_EXPOSED')
    expect(st(r, 'research').status).toBe('COMPLETED')     // outcome IS visible to owners
    expect(st(r, 'publication').status).toBe('COMPLETED')  // publication receipt IS visible to owners
  })
  it('still uses owner-visible facts: a withheld final brief and a publication veto stay visible', () => {
    expect(st(reduced({ final_brief_status: 'WITHHELD' }), 'composer').status).toBe('WITHHELD')
    expect(st(reduced({ publication: { eligible: false, disposition: 'WITHHELD', reason: 'veto' }, final_brief_status: 'NOT_COMPOSED' }), 'publication')).toMatchObject({ status: 'WITHHELD', detail: 'veto' })
  })
  it('NOT_COMPOSED means composer and fidelity were not reached, with or without detail', () => {
    for (const detail of [true, false]) {
      const r = reduced({ final_brief_status: 'NOT_COMPOSED', publication: { eligible: false, disposition: 'WITHHELD', reason: 'x' } })
      expect(deriveStages(r, detail).find(s => s.id === 'composer')!.status).toBe('NOT_REACHED')
      expect(deriveStages(r, detail).find(s => s.id === 'fidelity')!.status).toBe('NOT_REACHED')
    }
  })
  it('a finished run whose outcome is hidden (unpublished) is NOT_EXPOSED, not "not observed"', () => {
    const r = reduced({ outcome: null, briefing: null, publication: { eligible: false, disposition: 'WITHHELD', reason: 'x' }, final_brief_status: 'NOT_COMPOSED' })
    expect(st(r, 'research').status).toBe('NOT_EXPOSED')
    expect(deriveStages(r, true).find(s => s.id === 'research')!.status).toBe('NOT_OBSERVED')   // full detail: genuinely absent
    expect(deriveStages(reduced({ status: 'FAILED', outcome: null, error: 'boom' }), false).find(s => s.id === 'research')!.status).toBe('FAILED')
  })
  it('with full detail an absent review is still reported as not observed', () => {
    expect(deriveStages(reduced(), true).find(s => s.id === 'review')!.status).toBe('NOT_OBSERVED')
  })
})


describe('event attribution and key steps', () => {
  const ev = (actor: string, kind: string, data: Record<string, unknown> = {}) => ({ sequence: 1, event_ref: 'x', occurred_at: '2026-01-01T00:00:00Z', actor, kind, summary: '', data })
  it('attributes a model-call receipt by its exact prompt family, not by its actor', () => {
    expect(stageOfEvent(ev('model', 'operation.completed', { prompt_version: 'research-prompt-v0.16-inspection' }))).toBe('research')
    expect(stageOfEvent(ev('model', 'operation.completed', { prompt_version: 'independent-research-review-v0.7' }))).toBe('review')
    expect(stageOfEvent(ev('model', 'operation.completed', { prompt_version: 'brief-composition-v0.1' }))).toBe('composer')
    expect(stageOfEvent(ev('model', 'operation.completed', { prompt_version: 'brief-fidelity-v0.13' }))).toBe('fidelity')
  })
  it('falls back to the actor, and never guesses for unknown prompts, runtime or application', () => {
    expect(stageOfEvent(ev('evaluator', 'evaluation.completed'))).toBe('review')
    expect(stageOfEvent(ev('publication', 'publication.decision'))).toBe('publication')
    expect(stageOfEvent(ev('model', 'operation.completed', { prompt_version: 'formation-v1' }))).toBeNull()
    expect(stageOfEvent(ev('runtime', 'action.started'))).toBeNull()
    expect(stageOfEvent(ev('application', 'research.correction.admission'))).toBeNull()
  })
  it('hides only routine bookkeeping from the key view', () => {
    expect(isKeyEvent(ev('runtime', 'action.started', { iteration: 1 }))).toBe(false)
    expect(isKeyEvent(ev('runtime', 'execution.allowance', { remaining_actions: 3 }))).toBe(false)
    expect(isKeyEvent(ev('runtime', 'curated-directory.lookup', { status: 'DISABLED' }))).toBe(false)
    expect(isKeyEvent(ev('runtime', 'curated-directory.lookup', { status: 'OK' }))).toBe(false)
    expect(isKeyEvent(ev('model', 'operation.completed', { status: 'SUCCEEDED' }))).toBe(false)
    expect(isKeyEvent(ev('tool', 'operation.completed', { status: 'SUCCEEDED' }))).toBe(false)
    expect(isKeyEvent(ev('researcher', 'research.decision'))).toBe(true)
    expect(isKeyEvent(ev('evaluator', 'evaluation.completed'))).toBe(true)
    expect(isKeyEvent(ev('application', 'research.correction.admission'))).toBe(true)
  })
  it('never hides a runtime failure, limit or block (the runtime actor really emits these)', () => {
    expect(isKeyEvent(ev('runtime', 'curated-directory.lookup', { status: 'FAILED', attempted: true }))).toBe(true)   // backend: status "FAILED"
    expect(isKeyEvent(ev('runtime', 'curated-directory.lookup', { status: 'unavailable' }))).toBe(true)
    expect(isKeyEvent(ev('runtime', 'curated-directory.lookup'))).toBe(true)                                         // status missing: unknown, so shown
    expect(isKeyEvent(ev('runtime', 'curated-directory.gap-search-limited', { dispatched: false }))).toBe(true)
    expect(isKeyEvent(ev('runtime', 'curated-source.blocked', { condition: 'REVOKED' }))).toBe(true)
    expect(isKeyEvent(ev('runtime', 'some.future.kind'))).toBe(true)                                                // unknown runtime kinds default to visible
    expect(isKeyEvent(ev('runtime', 'action.failed', { status: 'FAILED' }))).toBe(true)
  })
  it('a model/tool receipt is hidden only when its status is exactly SUCCEEDED', () => {
    for (const status of ['FAILED', 'CANCELLED', 'UNKNOWN', undefined, null, 'succeeded']) expect(isKeyEvent(ev('model', 'operation.completed', { status })), String(status)).toBe(true)
    expect(isKeyEvent(ev('model', 'operation.completed'))).toBe(true)
  })
  it('does not assert who withheld publication, and separates the researcher assessment from the review', () => {
    expect(DISPOSITION_TEXT.RESEARCH_WITHHELD.label).toBe('Publication withheld')
    const r = run({ evaluation: { verdict: 'QUALIFY', criteria_version: 'c', evaluated_at: '2026-01-02T00:00:00Z', issues: [], checkpoints: [] } })
    expect(deriveStages(r).find(s => s.id === 'research')!.detail).toMatch(/Researcher's own assessment SUFFICIENT.*separate from the independent review/)
  })
  it('formats event kinds readably', () => { expect(sentence('action.started')).toBe('Action started'); expect(sentence('research.correction.admission')).toBe('Research correction admission'); expect(sentence('SOURCE_INSPECTED')).toBe('Source inspected') })
})

describe('evidence graph', () => {
  it('draws only exact ref matches and stubs unavailable sources without a URL', () => {
    const g = buildEvidenceGraph(
      [{ ref: 'f1', text: 'one', citations: ['o1', 'gone'] }, { ref: 'f2', text: 'two', citations: [] }],
      [{ ref: 'o1', title: 'A', url: 'https://example.org' }, { ref: 'o2', title: 'B' }])
    expect(g.edges.map(e => e.id)).toEqual(['c:f1->s:o1', 'c:f1->s:gone'])
    expect(g.uncitedClaims).toEqual(['c:f2'])
    expect(g.unavailableRefs).toEqual(['gone'])
    expect(g.sources.find(s => s.ref === 'gone')!.input).toBeUndefined()
    expect(g.sources.find(s => s.ref === 'o2')!.claimIds).toEqual([])
  })
  it('dedupes repeated claims, citations and sources', () => {
    const g = buildEvidenceGraph([{ ref: 'f1', text: 'a', citations: ['o1', 'o1'] }, { ref: 'f1', text: 'dup', citations: ['o1'] }], [{ ref: 'o1' }, { ref: 'o1' }])
    expect(g.claims).toHaveLength(1); expect(g.sources).toHaveLength(1); expect(g.edges).toHaveLength(1)
  })
  it('highlights a selection and its neighbours only', () => {
    const g = buildEvidenceGraph([{ ref: 'a', text: '', citations: ['o1'] }, { ref: 'b', text: '', citations: ['o2'] }], [{ ref: 'o1' }, { ref: 'o2' }])
    const h = highlight(g, 's:o1')
    expect([...h.nodes].sort()).toEqual(['c:a', 's:o1']); expect([...h.edges]).toEqual(['c:a->s:o1'])
  })
  it('falls back to a list above the node limit', () => {
    const claims = Array.from({ length: 21 }, (_, i) => ({ ref: `f${i}`, text: '', citations: [] }))
    expect(tooLargeForGraph(buildEvidenceGraph(claims, []))).toBe(true)
  })
})

describe('trace metrics', () => {
  const req = (at: string, t: string, a = 1) => trace('REQUEST', at, { event: { provider: 'openai', model: 'm1', capture_status: 'COMPLETE' } }, a, t)
  const res = (at: string, t: string, a = 1) => trace('RESPONSE', at, { event: { capture_status: 'COMPLETE' } }, a, t)
  const none: Parameters<typeof loadedMetrics>[0] = { next: null }
  it('dedupes overlapping pages by event id', () => {
    const a = req('2026-01-01T00:00:00Z', 'x'); const b = res('2026-01-01T00:00:01Z', 'x')
    expect(mergeEvents([a, b], [b, a])).toHaveLength(2)
    expect(loadedMetrics(none, mergeEvents([a, b], [a, b])).requestAttempts).toBe(1)
  })
  it('repeated lifecycle events for one attempt count one request', () => {
    const a = req('2026-01-01T00:00:00Z', 'x'); const dup = { ...a, id: a.id + 1000 }
    expect(loadedMetrics(none, [a, dup]).requestAttempts).toBe(1)
  })
  it('fabricates no latency without a valid pair', () => {
    const m = loadedMetrics(none, [req('2026-01-01T00:00:00Z', 'x'), req('2026-01-01T00:00:00Z', 'y'), res('2026-01-01T00:00:02Z', 'y')])
    expect(m.latency).toMatchObject({ n: 1, missingPairs: 1, medianMs: 2000 })
  })
  it('rejects non-positive spans', () => {
    const m = loadedMetrics(none, [req('2026-01-01T00:00:05Z', 'x'), res('2026-01-01T00:00:01Z', 'x')])
    expect(m.latency.n).toBe(0); expect(m.latency.medianMs).toBeUndefined()
  })
  it('keeps unclassified prompts and reports partial pagination', () => {
    const odd = trace('REQUEST', '2026-01-01T00:00:00Z', { prompt_version: 'mystery-v1' }, 1, 'z')
    const m = loadedMetrics({ next: 'cursor', gaps: [{ runtime_run_ref: 'r', operation_ref: 'o', status: 's' }], capture_failure_count: 0 }, [odd])
    expect(m.byStage).toEqual([{ label: 'Unclassified', value: 1 }])
    expect(m.capture).toMatchObject({ next: true, gaps: 1, failures: 0, pairsComplete: 0, pairsTotal: 1 })
    expect(loadedMetrics(none, []).capture.failures).toBeNull()
  })
  it('counts unknown settlements and never adds the two ledgers', () => {
    const accounted = trace('ACCOUNTED', '2026-01-01T00:00:00Z', { event: { settled_accounting_usd: 0.5 } }, 1, 'a')
    const unknown = trace('ACCOUNTED', '2026-01-01T00:00:00Z', { event: { settled_accounting_usd: null } }, 1, 'b')
    const ledger = trace('LOCAL_LEDGER_OUTCOME', '2026-01-01T00:00:00Z', { event: { settled_accounting_usd: 0.25 } }, 1, 'c')
    expect(settlement([accounted, unknown, ledger], 'ACCOUNTED')).toEqual({ value: 0.5, unknown: 1 })
    expect(settlement([unknown], 'ACCOUNTED')).toEqual({ value: null, unknown: 1 })
    const m = loadedMetrics(none, [accounted, unknown, ledger])
    expect(m.runtimeAccounted.value).toBe(0.5); expect(m.localLedger.value).toBe(0.25)
  })
  it('classifies known prompt families only', () => {
    expect(stageFor('research-v9')).toBe('Research'); expect(stageFor('brief-fidelity-v2')).toBe('Brief Composition / Fidelity')
    expect(stageFor('anything else')).toBe('Unclassified')
  })
})

describe('formatters and history', () => {
  it('never links unsafe or synthetic snapshot hosts', () => {
    expect(safeSourceUrl('https://pib-snapshot.invalid/x')).toBeUndefined()
    expect(safeSourceUrl('javascript:alert(1)')).toBeUndefined()
    expect(safeSourceUrl('https://u:p@example.org')).toBeUndefined()
    expect(safeSourceUrl('https://example.org/a')).toBe('https://example.org/a')
  })
  it('unknown is not zero', () => { expect(num(undefined)).toBe('Unknown'); expect(num(0)).toBe('0'); expect(usd(null)).toBe('Unknown') })
  it('every historical study carries source, caveat and denominators that are consistent', () => {
    for (const s of STUDIES) {
      expect(s.source.url).toMatch(/^https:\/\//); expect(s.caveat.length).toBeGreaterThan(20)
      for (const p of s.parts) if (p.denominator !== undefined) expect(p.numerator).toBeLessThanOrEqual(p.denominator)
    }
    // The staged protocol is partly executed (Development only); it must not claim a completed study or any Validation outcome.
    const staged = STUDIES.find(s => s.id === 'personalization-staged-18')!
    expect(staged.kind).toBe('PARTIALLY_EXECUTED'); expect(staged.parts).toEqual([])
    expect(staged.headline).toMatch(/Stage C.*not executed/); expect(staged.caveat).toMatch(/no untouched Validation result/)
    const round = STUDIES.find(s => s.id === 'product-round-2')!
    expect(round.parts[0].numerator + round.parts[1].numerator + round.parts[2].numerator).toBe(10)
  })
})
