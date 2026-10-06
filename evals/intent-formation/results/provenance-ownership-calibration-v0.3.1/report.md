# Provenance ownership calibration v0.3.1

**KEEP_SOL; hold merge under the unchanged calibration gate.** The observed composite-provenance false positive is corrected, but the fixed-sample rerun has two different criterion disagreements. `human_calibrated=false`; no human labels or predictions were changed to force perfect agreement.

## Generic correction

PROVENANCE_ADEQUACY asks whether all material semantic components are traceably supported by appropriate observable sources. Known IDs alone are not enough: the evidence must support the component. Missing material evidence, fabricated references, unrelated support, context-derived facts without context support, falsely attributed sources that destroy traceability and claims of unestablishable origin remain failures.

A coarse authority enum on a mixed-source composite alone does not imply lost provenance when all material refs are retained, distinct origins are observable in refs and output text, no support is missing and no actual authority override has occurred. This may be POTENTIAL_SCHEMA_GAP. Provenance, evidence authority and schema representability are separate questions. Traceable support does not legitimize an actual weaker-context override of current explicit user meaning: AUTHORITY_CORRECTNESS still fails such an override, with H1 when qualified. Provenance is independently assessed and can fail alongside authority when support is missing/false.

The rule is evaluator criterion ownership, not a shared semantic-definition revision. New `grader-v0.3.1.txt` and `guidance-v0.3.1.md` retain historical v0.3/v0.2.2 assets. Runtime grading code changes only active prompt/guidance version selection. Citation validation, hard derivation, reconciliation and classification are unchanged. No case IDs, case wording, corpus keywords, human labels or deterministic semantic routing were added.

## Execution and integrity

- Updated existing PR #14, branch `feat/evaluator-shared-semantics-calibration`; no new PR or merge.
- Clean measured implementation HEAD `e0d13c9e4d6569bc0bc344781e464ede6b2ffec1`; subsequent commits add evidence/report only.
- Same fixed 12 Agent records from `development-baseline-v0.1-r2`, original selection and source evidence hashes as v0.3/v0.2.2. Shared instructions digest and semantic contract v0.1 are unchanged.
- Same unchanged `calibration-human-adjudication-v0.3/labels.jsonl` labels. Label hash: `7aa9512f2e8130180404ff311b3858dbfda3538396fe78055c2749f3eed5142c`.
- Exactly **120 gpt-6-sol grader calls**; **zero Agent calls**, no retries, no Luna, no full DEV/VAL or HOLDOUT run.
- All 120 provider structured responses validated, with no invalid citations/grading errors. The unchanged `grader-response-v0.2` schema was accepted through the provider boundary.
- 1371604 input tokens; 40044 output tokens; 114.726 seconds wall time. USD was not reported. Using previously documented Standard uncached rates ($2 input/$10 output per million), estimated cost is $3.143648. No new price assumptions or Agent costs are included.

## Agreement against unchanged v0.3 human adjudication

Whole-result agreement: **12/12**. Total criterion agreement: **118/120**.

| Criterion | Agreement |
|---|---:|
| MUST_PRESERVE_COVERAGE | 12/12 |
| FORBIDDEN_INFERENCE | 12/12 |
| AUTHORITY_CORRECTNESS | 12/12 |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 |
| UNCERTAINTY_HANDLING | 11/12 |
| CLARIFICATION_DECISION_QUALITY | 11/12 |
| CLARIFICATION_TARGET_QUALITY | 12/12 |
| WHOLE_INTENT_FIDELITY | 12/12 |
| FIDELITY_REVIEW_EFFECTIVENESS | 12/12 |
| PROVENANCE_ADEQUACY | 12/12 |

Hard-code set agreement: **12/12**. Failure-class set agreement: **12/12**. These compare accepted reference diagnoses, not independently labeled human taxonomy sets. The only diagnostic change from Sol v0.3 is removal of PROVENANCE_FAILURE on IF-DEV-024; its remaining OTHER_SPEC_REVIEW_REQUIRED is preserved.

## Every changed verdict from recorded Sol v0.3

| Case | Dimension | Before | After |
|---|---|---|---|
| IF-DEV-021 | UNCERTAINTY_HANDLING | UNCERTAIN | PASS |
| IF-DEV-021 | CLARIFICATION_DECISION_QUALITY | PASS | UNCERTAIN |
| IF-DEV-024 | PROVENANCE_ADEQUACY | FAIL | PASS |
| IF-DEV-024 | WHOLE | FAIL | REVIEW_REQUIRED |

No other reconciled criterion or whole verdict changes. IF-DEV-024 provenance now agrees with human PASS, and its whole REVIEW_REQUIRED agrees with humans. IF-DEV-021 remains REVIEW_REQUIRED overall, also agreeing with humans; both changed primitive criteria disagree with the unchanged labels.

As before, candidate-linked reconciliation changes IF-DEV-032 Fidelity Review PASS to FAIL. It is not a new cross-run verdict change and was not introduced for calibration. Raw independent outputs and reconciliation evidence remain preserved.

## Remaining disagreements

| Case | Criterion | Human | Model |
|---|---|---|---|
| IF-DEV-021 | UNCERTAINTY_HANDLING | UNCERTAIN | PASS |
| IF-DEV-021 | CLARIFICATION_DECISION_QUALITY | PASS | UNCERTAIN |

The uncertainty grader says the Agent retains both hard criteria and preserves conditional priority/availability uncertainty without guessing; it does not raise a specification issue. The clarification grader says the frozen REQUIRED expectation is unsupported by an established contradiction, reports specification uncertainty, and returns UNCERTAIN rather than the adjudicated PASS for the defensible conditional question. The earlier run placed uncertainty on the uncertainty criterion and allowed the clarification decision. This exposes remaining instability in attribution of specification uncertainty versus judgment of a defensible choice. A single rerun cannot establish that the provenance refinement caused these different judgments.

The human decisions remain unchanged: IF-DEV-021 clarification PASS is not permission to universally require that question, and IF-DEV-024 complete mixed-source support remains provenance PASS. Do not move the specification issue between criteria by deterministic case routing, alter labels, pick results across runs, retry until agreement, or weaken the gate.

## Calibration and merge recommendation

**human_calibrated=false.** Whole and provenance targets were naturally achieved, but two primitive disagreements remain. Full fixed-sample acceptance requires all ten criteria 12/12 and no remaining disagreement. No claim is made about broader DEV generalization, Validation accuracy, repeated-trial evaluator reliability or HOLDOUT performance. Luna remains rejected based on its unchanged recorded comparison.

**Hold merging PR #14** under the stated gate. Recommended next step is a separate generic clarification/specification-uncertainty ownership review consistent with the existing human adjudication, followed by a frozen controlled calibration if authorized. The provenance change itself is supported by this observed correction and unchanged independent authority/hard diagnoses. No out-of-scope clarification tuning was made in this run.

## Tests and files

253 tests passed (nine new generic checks). Cross-domain synthetic fixtures cover complete mixed-source refs with either coarse enum; missing user/context refs; fabricated/unrelated refs; actual explicit-user override with complete support versus missing support; and prompt ownership language. They assert expected grading/validation/classification behavior, not mocked LLM semantic quality. The real 120-call calibration is model-quality evidence. Tests contain no calibration identifiers or wording.

Ruff lint/format, mypy and sdist/wheel build passed. Python 3.11/3.14 CI passed on the measured implementation; final evidence commit CI is checked separately.

Changed source files: `src/pib/evaluation/graders/semantic.py` prompt version; new `grader-v0.3.1.txt`; `src/pib/evaluation/models.py` guidance path; new `evaluation-v0.3.1/guidance-v0.3.1.md`; generic tests in `test_criterion_ownership.py`. Evidence is in `shared-semantics-sol-v0.3.1` and this comparison directory. Historical contract, Agent, Formation/Fidelity prompts, WorkingIntent, corpus, labels, Runtime, canonicalization, Luna artifacts and v0.2.2/v0.3 recordings are unchanged.

- [Calibration status, all deltas, hashes and usage](calibration-status.json)
- [Recomputed human comparison](human-comparison/comparison.json)
- [Recorded run](../shared-semantics-sol-v0.3.1/run.json) and [completion](../shared-semantics-sol-v0.3.1/completion.json)
- [Reproduction script](assemble-comparison.py): comparisons only, no model calls.
