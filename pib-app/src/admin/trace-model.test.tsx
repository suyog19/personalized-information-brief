import { describe, expect, it } from 'vitest'
import { events } from '../../test-fixtures/admin-explorer'
import { actualCalls, attemptDuration, attemptUsage, captureLabel, mergeEvents, money, projectCalls, settlement, settlementLabel, stageFor } from './trace-model'

describe('read-only execution projection', () => {
 it('groups lifecycle rows once and preserves trace-specific retries and invocation reuse', () => {
  const repeated = { ...events[0], id: 99, trace_id: 'a-new-invocation' }
  const replay = { ...events[0], id: 100, attempt: 0, event: { event: 'REPLAYED', receipt_attempt: 1, at: '2026-11-05T07:00:00Z' } }
  const calls = projectCalls([...events, events[0], repeated, replay])
  expect(calls).toHaveLength(6)
  expect(calls[0].attempts).toHaveLength(3)
  expect(calls.find(c => c.events[0].operation_ref === 'investigate')?.attempts).toHaveLength(2)
  expect(actualCalls([...events, events[0], repeated, replay])).toBe(8)
 })
 it('deduplicates pages, preserves chronology and never adds repeated usage or settlement copies', () => {
  expect(mergeEvents(events, [...events].reverse())).toHaveLength(events.length)
  const call = projectCalls(events).find(c => c.events[0].operation_ref === 'investigate')!
  expect(attemptUsage(call.attempts[1])).toEqual({ input_tokens: 800, output_tokens: 320 })
  expect(attemptDuration(call.attempts[1])).toBe('1,000 ms')
  expect(settlement([...events, events[2]], 'ACCOUNTED').value).toBe(0.004)
  expect(settlement(events, 'LOCAL_LEDGER_OUTCOME').value).toBe(0.02906)
  expect(money(null)).toBe('Unknown'); expect(money(0)).toBe('USD 0.000000')
 })
 it('keeps unknown and disabled capture visible and classifies producer-confirmed prompt families', () => {
  expect(stageFor('formation-v0.12')).toBe('Intent Formation')
  expect(stageFor('fidelity-v0.12')).toBe('Intent Formation')
  expect(stageFor('independent-focused-research-review-v0.2')).toBe('Independent Review')
  expect(stageFor('intent-presentation-fidelity-v0.1')).toBe('Presentation')
  expect(stageFor('brief-fidelity-v0.12')).toBe('Brief Composition / Fidelity')
  expect(stageFor('future-capability-v1')).toBe('Unclassified')
  expect(captureLabel(events.filter(e => e.operation_ref === 'unknown'))).toBe('0/1 pairs indexed complete')
  expect(captureLabel([])).toContain('Unknown')
 })
})

it('keeps simultaneous runs and scopes distinct, counts distinct request events only', () => {
 const a = events[0]
 const otherRun = { ...a, id: 101, runtime_run_ref: 'runtime:parallel' }
 const otherScope = { ...a, id: 102, execution_kind: 'APPLICATION' }
 expect(projectCalls([a, otherRun, otherScope])).toHaveLength(3)
 expect(actualCalls([a, a, { ...a, id: 103 }])).toBe(2)
})
it('shows missing settlements as incomplete rather than zero and leaves future semantics unknown', () => {
 const unknown = { ...events[2], id: 101, trace_id: 'unresolved', event: { ...events[2].event, settled_accounting_usd: null } }
 expect(settlementLabel([events[2], unknown], 'ACCOUNTED')).toContain('USD 0.004000')
 expect(settlementLabel([events[2], unknown], 'ACCOUNTED')).toContain('incomplete: 1 unknown')
 expect(stageFor('review-something-new-v1')).toBe('Unclassified')
})
