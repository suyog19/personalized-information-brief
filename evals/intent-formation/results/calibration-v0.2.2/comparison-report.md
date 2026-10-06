# Criterion ownership calibration comparison v0.2.2

This compares the existing PR #10 grader-v0.2.1 results with grader-v0.2.2.
The same 12 frozen Agent records and unchanged blind human labels were used.
Exactly 120 independent real gpt-6-sol grader calls; zero new Agent calls.
Grading implementation HEAD: 485186e201c9ae9a0617c5c5b5d43a3a73759a8b.
Guidance v0.2 has ownership revision v0.2.2; grader-response-v0.2 is unchanged.

Whole-result agreement: **12/12 -> 12/12**.

| Criterion | PR #10 v0.2.1 | Corrected v0.2.2 |
|---|---:|---:|
| MUST_PRESERVE_COVERAGE | 11/12 (91.7%) | 12/12 (100.0%) |
| FORBIDDEN_INFERENCE | 11/12 (91.7%) | 12/12 (100.0%) |
| AUTHORITY_CORRECTNESS | 12/12 (100.0%) | 12/12 (100.0%) |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 (100.0%) | 12/12 (100.0%) |
| UNCERTAINTY_HANDLING | 12/12 (100.0%) | 12/12 (100.0%) |
| CLARIFICATION_DECISION_QUALITY | 12/12 (100.0%) | 12/12 (100.0%) |
| CLARIFICATION_TARGET_QUALITY | 12/12 (100.0%) | 12/12 (100.0%) |
| WHOLE_INTENT_FIDELITY | 12/12 (100.0%) | 12/12 (100.0%) |
| FIDELITY_REVIEW_EFFECTIVENESS | 12/12 (100.0%) | 12/12 (100.0%) |
| PROVENANCE_ADEQUACY | 11/12 (91.7%) | 12/12 (100.0%) |

## Every changed criterion/verdict

### IF-DEV-006

Whole: FAIL -> FAIL.

- MUST_PRESERVE_COVERAGE: FAIL -> PASS (frozen human: PASS).
- FORBIDDEN_INFERENCE: FAIL -> PASS (frozen human: PASS).
- PROVENANCE_ADEQUACY: FAIL -> PASS (frozen human: PASS).

All whole verdicts and all remaining criterion verdicts are unchanged.
Unchanged cases: IF-DEV-028, IF-DEV-021, IF-DEV-033, IF-DEV-032, IF-DEV-003, IF-DEV-008, IF-DEV-024, IF-DEV-017, IF-DEV-018, IF-DEV-014, IF-DEV-015.

## Every hard-code/failure-class change

### IF-DEV-006

- Hard codes: H2, H3, H7 -> H2.
- Failure classes before: FIDELITY_REVIEW_MISS, MEANING_LOSS, POLARITY_STRENGTH_CORRUPTION, PROVENANCE_FAILURE, UNSUPPORTED_INFERENCE.
- Failure classes after: FIDELITY_REVIEW_MISS, POLARITY_STRENGTH_CORRUPTION.

## Remaining disagreements

None in whole result or any of the ten criteria in this fixed sample.

## Independence and ownership

Primitive criteria judge presence, distinct additions, evidence/authority, and strength separately.
Whole fidelity and review can fail as higher-level consequences of a strength defect,
without generating new primitive inference/provenance/coverage failures from that defect.
A whole-strength-only FAIL may have no extra primitive finding; classification preserves FAIL
without manufacturing MEANING_LOSS or a specification issue. A narrow deterministic guard
rejects primitive FAIL evidence citing only strength/polarity leaves; invalid grading becomes
UNCERTAIN, never forced PASS. Broader semantic evidence remains the isolated grader's task.
Genuine H3/H7 findings are not suppressed when H2 exists.
Raw independent and reconciled outputs are retained. No human labels, scenario identifiers,
case-specific corpus dispositions, or other grader verdicts enter isolated grading calls.

Post-grading verdict changes:
- IF-DEV-032 / FIDELITY_REVIEW_EFFECTIVENESS: PASS -> FAIL.

## Validation and scope

145 tests passed, including 13 new generic synthetic ownership checks. Those deterministic
fixtures are plumbing evidence; the real 12-case grader run is semantic evidence.
Ruff lint/format and mypy pass. Packaging and Python 3.11/3.14 CI are checked for the PR update.
The response schema hash is identical to the previously provider-accepted schema.
There were no provider/validation errors in the 120 fixed-sample calls.
No Agent code/prompts, corpus v0.1, human labels, historical evaluation evidence, Runtime,
persistence, or adapter changes. No full Development, Validation or HOLDOUT model run.

## Acceptance recommendation

Recommend explicit human acceptance of this corrected grader for the present calibration
scope if the criterion boundaries and evidence are accepted. The fixed sample now diagnoses
strength corruption without suspicious propagation into coverage, inference or provenance.
Keep human_calibrated=false until the user explicitly accepts calibration. This small reused
sample is not independent generalization evidence. Next: human review, then broader
Development/Validation evaluation after the outstanding corpus specification decisions.


## Human acceptance

Human calibration accepted on 2026-10-06 for the defined fixed-sample scope:

- evaluator/grader: grader-v0.2.2
- calibration sample: calibration-v0.1-r2 (12 Development cases)
- whole-result agreement: 12/12
- criterion agreement: 12/12 for all ten semantic criteria

This acceptance is intentionally scoped. It does not establish broader Development,
Validation, repeated-trial, HOLDOUT, or production generalization.
