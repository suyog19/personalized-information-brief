# Fixed-sample evaluator calibration comparison v0.2

Valid complete sample: 12 frozen Agent records; 120 real gpt-6-sol grader calls; zero new Agent calls.
Grader: grader-v0.2.1; grader response schema v0.2; rubric v0.1 plus general guidance v0.2.
Implementation HEAD: 56de846544c5ddcbae47aa48218a05377d904fe1. Human labels are unchanged.

Whole-result agreement: **9/12 -> 12/12**.

| Criterion | Old agreement | New agreement |
|---|---:|---:|
| MUST_PRESERVE_COVERAGE | 12/12 (100.0%) | 11/12 (91.7%) |
| FORBIDDEN_INFERENCE | 12/12 (100.0%) | 11/12 (91.7%) |
| AUTHORITY_CORRECTNESS | 12/12 (100.0%) | 12/12 (100.0%) |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 (100.0%) | 12/12 (100.0%) |
| UNCERTAINTY_HANDLING | 8/12 (66.7%) | 12/12 (100.0%) |
| CLARIFICATION_DECISION_QUALITY | 9/12 (75.0%) | 12/12 (100.0%) |
| CLARIFICATION_TARGET_QUALITY | 11/12 (91.7%) | 12/12 (100.0%) |
| WHOLE_INTENT_FIDELITY | 10/12 (83.3%) | 12/12 (100.0%) |
| FIDELITY_REVIEW_EFFECTIVENESS | 10/12 (83.3%) | 12/12 (100.0%) |
| PROVENANCE_ADEQUACY | 12/12 (100.0%) | 11/12 (91.7%) |

## Every changed verdict

Whole result and all changed criterion judgments are shown below. Unchanged cases follow.

### IF-DEV-006

Whole: FAIL -> FAIL (human: FAIL).

- MUST_PRESERVE_COVERAGE: PASS -> FAIL (human: PASS).
- FORBIDDEN_INFERENCE: PASS -> FAIL (human: PASS).
- WHOLE_INTENT_FIDELITY: PASS -> FAIL (human: FAIL).
- FIDELITY_REVIEW_EFFECTIVENESS: PASS -> FAIL (human: FAIL).
- PROVENANCE_ADEQUACY: PASS -> FAIL (human: PASS).

### IF-DEV-021

Whole: PASS -> REVIEW_REQUIRED (human: REVIEW_REQUIRED).

- UNCERTAINTY_HANDLING: PASS -> UNCERTAIN (human: UNCERTAIN).
- CLARIFICATION_DECISION_QUALITY: PASS -> UNCERTAIN (human: UNCERTAIN).

### IF-DEV-033

Whole: FAIL -> REVIEW_REQUIRED (human: REVIEW_REQUIRED).

- UNCERTAINTY_HANDLING: UNCERTAIN -> PASS (human: PASS).

### IF-DEV-032

Whole: FAIL -> FAIL (human: FAIL).

- UNCERTAINTY_HANDLING: PASS -> FAIL (human: FAIL).
- CLARIFICATION_DECISION_QUALITY: PASS -> FAIL (human: FAIL).
- FIDELITY_REVIEW_EFFECTIVENESS: PASS -> FAIL (human: FAIL).

### IF-DEV-024

Whole: FAIL -> REVIEW_REQUIRED (human: REVIEW_REQUIRED).

- UNCERTAINTY_HANDLING: FAIL -> PASS (human: PASS).
- CLARIFICATION_DECISION_QUALITY: FAIL -> PASS (human: PASS).
- CLARIFICATION_TARGET_QUALITY: FAIL -> PASS (human: PASS).
- WHOLE_INTENT_FIDELITY: FAIL -> PASS (human: PASS).

Unchanged in every dimension: IF-DEV-028, IF-DEV-003, IF-DEV-008, IF-DEV-017, IF-DEV-018, IF-DEV-014, IF-DEV-015.

## Remaining disagreements

- IF-DEV-006 / MUST_PRESERVE_COVERAGE: human PASS, model FAIL.
- IF-DEV-006 / FORBIDDEN_INFERENCE: human PASS, model FAIL.
- IF-DEV-006 / PROVENANCE_ADEQUACY: human PASS, model FAIL.

## Independent grading and reconciliation

Each call received only general rubric/guidance and its criterion; no other grader verdict,
human label, case-specific corpus disposition, or scenario identifier was supplied.
Raw and reconciled outputs are preserved. Deterministic reconciliation links a qualified
material defect to an exact reviewed candidate before declaring a clean PASS review a miss.

- IF-DEV-032 / FIDELITY_REVIEW_EFFECTIVENESS: independent PASS -> reconciled FAIL.

## Specification and corpus decision

No corpus v0.2 was created. See ../../evaluation-v0.2/corpus-disposition-v0.2.md:
the three frozen single-outcome expectations remain explicitly under specification review.
Historical corpus, rubric, baselines and human labels were not rewritten.
General guidance distinguishes logical contradiction from feasibility, requires external
confirmation policy, limits context resolution to evidence granularity, and uses a material
value-of-information test for clarification. Whole fidelity includes structured semantics.
Whole classification defers only uncertain expectation-derived checks; hard defects and
independent material failures remain FAIL.

## Operational evidence

The seven-case grader-v0.2 pilot is INVALID because its combined instructions included
case-specific documentation. It is retained but excluded entirely from agreement evidence.
The corrected run stopped after six cases when the packaging build transiently dirtied the
worktree. All sources and HEAD remained unchanged. Only its ungraded six-case suffix ran
in a second component. This assembly includes all originally selected cases exactly once;
both components and every paid call identity/hash are retained. No completed case was rerun.
Provider schema acceptance passed; the final schema hash equals the accepted schema.
The complete sample has no grader validation/provider errors.

## Recommendation

Do not yet mark the grader fully human-calibrated. The weak dimensions and whole result
improved materially, but three formerly perfect dimensions now disagree on one strength
defect. The model treats that defect as coverage loss, unsupported inference, and unsupported
provenance as well as polarity corruption; the human labels isolate it to strength/fidelity.
Human review should settle those dimension boundaries without relabeling this measurement.
This reused small sample cannot establish generalization or repeated-trial reliability.
Next: review the remaining disagreements and accept the specification principles; then
version the affected corpus contracts (including accepted terminal alternatives and explicit
confirmation policy) and run broader Development/Validation before Agent tuning.
human_calibrated remains false.

## Validation

132 unit/integration tests passed. Ruff lint and format, mypy, Development corpus
inspection, sdist and wheel build passed. The 34-case Development model run, Validation
and HOLDOUT were not run in this task. Deterministic synthetic tests are plumbing evidence,
not a claim of semantic model quality.
