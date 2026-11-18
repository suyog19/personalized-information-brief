// @vitest-environment node
// Self-test for the live acceptance verdict. The reports here are SYNTHETIC fixtures (no demo is contacted).
// They prove that a known-false comparison, a missing prerequisite, a page error or a write each yield a
// failing verdict and a non-zero process exit, so `npm run acceptance:live` cannot report a false green.
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { evaluate } from '../../acceptance/lib/verdict.mjs'

const MODULE = fileURLToPath(new URL('../../acceptance/lib/verdict.mjs', import.meta.url))
const runReport = (n: number, over: Record<string, unknown> = {}) => ({
  n, id: `trk_${n}`, hasRun: true,
  outcome: { fullRecordShown: true, publishedLabelCorrect: true, findingCountAndTextMatch: true, causeNotAssertedByUi: true, publicationReasonShown: true },
  stages: { Research: true, 'Independent review': true, Attention: true, Composer: true, Fidelity: true, Publication: true },
  reviewerVerdictShown: true,
  evaluation: { verdict: true, summary: true, allIssuesShown: true, issueSeverities: true, checkpointCount: true, reviewAcceptNotEqualPublication: true },
  composition: { composerVersion: true, attempts: true, withholdingReasonShown: true },
  keySteps: { count: true, orderMatchesRecordedSequence: true, summaryLine: true, noHiddenFailedOperation: true, detailPaneNotEmpty: true },
  allEvents: { count: true, orderMatchesRecordedSequence: true, stageAttributionMismatches: 0, attributedRows: 21, unattributedRows: 17 },
  eventDetail: { sequenceShown: true, stageShown: true, toolFactShown: true },
  replay: { labelSaysNotLive: true, advancedWhilePlaying: true, pausedHoldsPosition: true, stepAdvancesByOne: true, rowsRevealedMatchCounter: true, paneFollowsNewest: true, noExecutionStarted: true, showAllRestoresKeySteps: true },
  ...over,
})
const good = (over: Record<string, unknown> = {}) => ({
  workbenchCapability: true, requests: [runReport(1), runReport(2), { n: 3, id: 'trk_3', hasRun: false }],
  reducedMotion: { stepButtonOffered: true, noAutoplayPauseButton: true, positionHeldAfter2s: true, advancesOnlyOnRequest: true },
  writesIssued: [], pageErrors: [], ...over,
})
const cli = (report: unknown) => spawnSync(process.execPath, [MODULE], { input: JSON.stringify(report), encoding: 'utf8' })

describe('live acceptance verdict (no false green)', () => {
  it('a complete, all-true report passes; a request with no run is a listed skip, not a failure', () => {
    const v = evaluate(good()); expect(v.failures).toEqual([]); expect(v.ok).toBe(true); expect(v.checked).toBeGreaterThan(40)
    expect(v.skipped.some(s => s.includes('request 3'))).toBe(true)
  })
  it.each([
    ['outcome', 'outcome.publishedLabelCorrect'], ['stages', 'stages.Publication'], ['evaluation', 'evaluation.verdict'], ['composition', 'composition.attempts'],
    ['keySteps', 'keySteps.orderMatchesRecordedSequence'], ['allEvents', 'allEvents.orderMatchesRecordedSequence'], ['eventDetail', 'eventDetail.toolFactShown'],
    ['replay', 'replay.pausedHoldsPosition'], ['replay', 'replay.noExecutionStarted'],
  ])('a false %s comparison fails (%s)', (section, path) => {
    const [, key] = path.split('.'); const r = runReport(1) as Record<string, any>
    r[section] = { ...r[section], [key]: false }
    const v = evaluate(good({ requests: [r] })); expect(v.ok).toBe(false); expect(v.failures.join()).toContain(`${path} is false`)
  })
  it('a nonzero stage-attribution mismatch count fails', () => {
    const r = runReport(1, { allEvents: { count: true, orderMatchesRecordedSequence: true, stageAttributionMismatches: 2 } })
    const v = evaluate(good({ requests: [r] })); expect(v.ok).toBe(false); expect(v.failures.join()).toContain('stageAttributionMismatches = 2')
  })
  it('a false reduced-motion comparison fails', () => {
    const v = evaluate(good({ reducedMotion: { stepButtonOffered: true, noAutoplayPauseButton: false } })); expect(v.ok).toBe(false); expect(v.failures.join()).toContain('reducedMotion.noAutoplayPauseButton is false')
  })
  it('missing Workbench access is a failure: the check did not test Run analysis', () => {
    const v = evaluate({ workbenchCapability: false, requests: [], writesIssued: [], pageErrors: [] }); expect(v.ok).toBe(false); expect(v.failures.join()).toMatch(/Workbench access is required.*NOT tested/)
  })
  it('no retained run is a failure, not a pass', () => {
    const v = evaluate(good({ requests: [{ n: 1, id: 'trk_1', hasRun: false }] })); expect(v.ok).toBe(false); expect(v.failures.join()).toContain('at least one retained run is required')
  })
  it('a section that is absent is a failure, because it was not checked', () => {
    const r = runReport(1) as Record<string, unknown>; delete r.replay
    const v = evaluate(good({ requests: [r] })); expect(v.ok).toBe(false); expect(v.failures.join()).toContain('section "replay" is missing')
    expect(evaluate(good({ reducedMotion: undefined })).failures.join()).toContain('reduced-motion check did not run')
  })
  it('page errors and write requests fail', () => {
    expect(evaluate(good({ pageErrors: ['pageerror: boom'] })).ok).toBe(false)
    const w = evaluate(good({ writesIssued: ['POST /api/v1/tracking'] })); expect(w.ok).toBe(false); expect(w.failures.join()).toContain('write requests were issued')
  })
  it('a not-applicable string is skipped, not counted as a pass or a failure', () => {
    const v = evaluate(good({ requests: [runReport(1, { reviewerVerdictShown: 'no evaluation recorded', evaluation: undefined })] }))
    expect(v.ok).toBe(true); expect(v.skipped.join()).toContain('no evaluation recorded')
  })

  describe('process exit code (what npm run acceptance:live sees)', () => {
    it('exits 0 for a passing report', () => { const r = cli(good()); expect(r.status, r.stdout + r.stderr).toBe(0); expect(r.stdout).toContain('PASS') })
    it('exits 1 for a known false comparison', () => {
      const r = runReport(1) as Record<string, any>; r.keySteps = { ...r.keySteps, orderMatchesRecordedSequence: false }
      const out = cli(good({ requests: [r] })); expect(out.status).toBe(1); expect(out.stdout).toContain('FAILED: request 1.keySteps.orderMatchesRecordedSequence is false')
    })
    it('exits 1 without Workbench access and with no run', () => {
      expect(cli({ workbenchCapability: false, requests: [], writesIssued: [], pageErrors: [] }).status).toBe(1)
      expect(cli(good({ requests: [] })).status).toBe(1)
    })
    it('exits 1 on a write request even when every comparison is true', () => { expect(cli(good({ writesIssued: ['POST /api/v1/x'] })).status).toBe(1) })
  })
})
