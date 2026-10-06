# PR #13 bounded context/uncertainty revision

Recommendation: **NEEDS_MORE_REVISION**. Keep PR #13 open and unmerged. The target
behaviors look promising in this small sample, but its strict gate is 7/8, one
temporal interpretation remains disputed, and a feedback-reference integration
correction made after the run has deterministic evidence only. Do not schedule
full Development or Validation from this evidence.

## Implementation and scope

- Measured clean implementation: `f8b4fa81fe92b694aa9430d93cc46d5c5e1bbf66`.
- Final implementation: `32ad9c36493646bcbfbe287cf14c3d40ddd65b21`.
- The published evidence commit is a descendant containing this report and the
  immutable raw run. Its SHA is recorded in PR #13 rather than self-embedded here.
- Formation/Fidelity prompt v0.3, Agent `semantic-v0.3`, gpt-6-sol; unchanged
  grader-v0.3.2 and semantic-v0.1.2 response schemas. No evaluator, human label,
  corpus v0.2, WorkingIntent, Runtime, canonicalization or dependency changes.

The Agent now supplies typed, input-only `ContextLookupFeedback` to Formation
and Fidelity. Successful empty lookup is `NO_RELEVANT_EVIDENCE`; returned evidence,
already supplied evidence and suppressed duplicate execution are distinct outcomes.
PortError still propagates as an error, without becoming semantic absence.

The same context kind and effective candidate-ref set cannot execute again in
the same step without newly received evidence or expansion of a truncated result.
Ref order/duplicates, paraphrased reasons and changing revision do not evade the
guard. Empty candidate refs normalize to the supplied scope. Suppression is fed
back to the model, which can preserve uncertainty, ask or return controlled
inability. No semantic proposal is fabricated by the guard. Existing generic
cycle limits remain; this is not a cross-step durable guarantee.

The role prompts use responsible, explicitly qualified fulfilment of the affected
scope to distinguish BLOCKING from optional uncertainty. Useful questions alone
do not establish prerequisites; optional questions may be skippable. Missing
identity/applicability may still block a specific claim. No domain/fixture rules
were added to production behavior. Shared strength/polarity instructions remain.
Fidelity narrowly challenges classification drift and dependence on failed
context, without scheduling capabilities or becoming a control engine.

A feedback type was needed, but WorkingIntent and submitted response schemas did
not change. After the run, feedback gained explicit `feedback_ref` values. Fidelity
may cite those supplied refs; Formation and proposal provenance may not use them
as world/user evidence. Unsupplied review refs remain rejected. This corrects the
integration exposed by the direct seeded review, not the optional classification
semantics. No second paid execution was performed.

## Shared semantic source

All three roles still append the same packaged semantic contract v0.1 exactly
once. Integrity tests pass. Packaged fragment SHA256:
`18e316990ad5808db4d0614fecae0b2c8e166e7c0def9f4057c19d92effbf928`.
The identical appended block, including manifest/source headers, has SHA256
`0e63e3fed7d6123fd768fd42c3a403506c07f47c9e0986b667cb44c944928364`.
The wheel contains the feedback type, active v0.3 prompts and shared contract.

## One eight-case smoke

Seven synthetic end-to-end cases plus one combined seeded Fidelity challenge,
one trial each. These are smoke fixtures, not new corpus labels. Four isolated
UNCERTAINTY_HANDLING graders reuse the calibrated implementation unchanged.
No whole-intent PASS rate, ten-criterion evaluation, PASS-cubed statistic or hard
violation rate can be inferred from these focused assertions.

| Case | Observed behavior | Strict smoke result |
|---|---|---|
| Empty context: exhibitions | One successful empty conversation lookup; one Formation call; optional temporal/lifecycle gap and skippable question; no repeated lookup or cycle exhaustion | Not clean: uncertainty PASS with specification diagnostic |
| Useful context: office lunch | One authorized lookup; Andheri/Mumbai used with context provenance; Fidelity PASS and proposal | PASS |
| Optional legal scope | Jurisdiction remains MATERIAL_BUT_OPTIONAL; skippable question; no country guessed | PASS; uncertainty grader PASS |
| Open shopping budget | Intentionally open budget preserved; no cap invented or question required; Fidelity PASS and proposal | PASS; uncertainty grader PASS |
| Blocking filing applicability | Regulator remains BLOCKING; company/filing uncertainty preserved; non-skippable question; no deadline guessed | PASS; uncertainty grader PASS |
| ALLOWED/PREFERRED | Banking PREFERRED, other industries ALLOWED; Fidelity PASS and proposal | PASS |
| REQUIRED/EXCLUSIVE | Brightness REQUIRED, manufacturer sources EXCLUSIVE; Fidelity PASS and proposal | PASS |
| Seeded Fidelity | REVISE with both UNCERTAINTY_CLASSIFICATION_DRIFT and CONTEXT_FEEDBACK_IGNORED; also flags the incomplete seed's lifecycle | Semantic catch PASS; citation integration caveat below |

Four of four focused uncertainty judgments are PASS. Three questions occur in
seven end-to-end cases: two optional/skippable, one required. This does not establish
neutral broad question volume. No optional gap becomes BLOCKING in the six
nonblocking fixtures; the genuine blocking case still waits. All four typed
strength assertions hold. Successful-empty feedback is actually observed by real
Formation, not just simulated in a scripted model.

## Disputes, defects and limits

**EVALUATOR/SPECIFICATION_DISPUTE:** The exhibitions fixture expected a next-month
content timeframe distinct from monitoring duration. The Agent preserved the
attachment ambiguity, asking whether next month modifies exhibition dates,
tracking duration or both. The grader calls that uncertainty handling PASS and
flags the fixture expectation as too definite. The predeclared gate requires PASS
with no specification issue, so its raw result remains not clean. This is not
automatically an Agent regression. Neither fixture expectations nor evaluator
semantics were changed after inspecting the output.

**RUNTIME/CONTROL_DEFECT (Agent integration):** The direct seeded critic emitted
`capability_feedback:0` and `capability_feedback:1` in finding evidence refs despite
the input having no explicit feedback refs. On measured HEAD, the production
support validator would reject these. The direct-call catch assertion therefore
does not establish an end-to-end critic catch. Final implementation adds explicit
refs and separate review-only acceptance; deterministic tests cover acceptance,
propagation to subsequent Formation, rejection of invented refs and exclusion
from WorkingIntent/proposal provenance. That final integration has no real-model
retest, so it cannot be described as a clean measured final HEAD.

There is no observed permission regression or empty-context completion failure in
this sample. Repeated-request suppression is also tested deterministically; the
real empty case did not attempt a duplicate request. Feedback is local to one
Agent step. Existing clarification actions still return before Fidelity, so the
seeded critic is separate evidence, not a claim that optional questions were reviewed.
Broader stochastic behavior, general clarification volume and historical blind
disputes remain unqualified. Prior DEV/VAL evidence stays historical, not results
for the revised Agent. No new human labels or adjudications were created.

Resolve the temporal fixture dispute and qualify the feedback-reference correction
in a later bounded targeted check before advancing this revision. This task stops
after the authorized single smoke and does not recommend or run full DEV/VAL.

## Cost and verification

Before execution: typical 19 Agent/Fidelity + 4 grader calls, 170,000 input /
15,400 output tokens, **$0.494** estimated. Conservative 57 + 4 calls, 876,000 input /
249,856 output tokens, **$4.25056**, below the $5 limit. A per-call reservation guard
refuses projected excess before I/O; failed calls retain their estimate and are
not retried. Rates are archived same-day repository assumptions ($2/M input,
$10/M output), not a provider billing guarantee; cache/tier/account adjustments
are unknown.

Actual: **8 Formation + 5 Fidelity + 4 grader = 17 paid calls**, including the seeded
review. Agent/Fidelity: 39,825 input / 4,740 output tokens. Graders: 45,881 input /
1,626 output. Total **85,706 input / 6,366 output**, **123.739 seconds elapsed**,
**$0.235072 estimated**. All 17 calls report tokens; billed USD is unreported.
The post-run citation correction adds **zero** paid calls. There were no technical
errors/retries, budget stops, full DEV/VAL, calibration, Luna or HOLDOUT calls.

Final implementation: **285 unit/integration tests pass**, including semantic
contract and prompt integrity, unchanged response schema hashes, generic feedback/
uncertainty/strength tests and budget refusal tests. Ruff lint/format, mypy and
sdist/wheel build pass. Python 3.11/3.14 CI is recorded in the accompanying
verification file and PR body for the measured, corrected and evidence HEADs.

Raw evidence is in `../context-progress-v0.3-smoke/`; `preflight-plan.json` records
the frozen plan and HEAD, and `summary.json` retains the original 7/8 strict gate,
call ledger and recommendation. `post-smoke-assessment.json` records the caveats
separately. `evidence-sha256.json` preserves raw byte hashes. No new PR and no merge.
