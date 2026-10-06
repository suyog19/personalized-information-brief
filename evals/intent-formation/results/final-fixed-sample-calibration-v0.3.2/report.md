# Final fixed-sample calibration v0.3.2

**Final refinement complete. No further prompt tuning or reruns on this sample in this task.** Grader-v0.3.2 + gpt-6-sol + semantic-contract-v0.1 agrees on 12/12 whole results and 119/120 criteria. One unchanged human label differs. `human_calibrated=false` under the unchanged perfect-agreement gate.

## Generic policy correction

Specification mismatch is diagnostic metadata, separate from confidence in observed semantic behavior. Confidently correct behavior receives PASS even when the frozen expected outcome is outdated; retain the evidenced specification_issue. UNCERTAIN is reserved for semantic behavior that cannot be confidently judged from evidence. Whole classification can remain REVIEW_REQUIRED because the specification is disputed. Defensible optional/high-value clarification does not become universally required.

Grader-v0.3.2 replaces earlier instructions that automatically made uncertainty/clarification UNCERTAIN for external-feasibility or missing-confirmation-policy mismatches. The general policy applies across domains, including proximity and confirmation. It introduces no case identifiers, wording, label-aware routing or deterministic verdict override. Independent actual failures still receive FAIL: the existing response schema rejects FAIL plus specification_issue in the same response, and qualified diagnostics in another criterion cannot hide a material failure or hard violation.

The shared normative contract and its packaged bytes are unchanged. The earlier composite-provenance correction is preserved. Classification, reconciliation, citation validation, criterion isolation, allowed findings, response schema and provider adapter are unchanged. Only versioned grader instructions/guidance and their active version selection change.

## New human adjudication

[calibration-human-adjudication-v0.3.2](../calibration-human-adjudication-v0.3.2/report.md) preserves every previous artifact. Relative to v0.3 labels, only IF-DEV-021 UNCERTAINTY_HANDLING changes UNCERTAIN ? PASS. Clarification decision remains PASS; whole remains REVIEW_REQUIRED. Both constraints are preserved without guessing/weakening; possible zero matches is external feasibility; a conditional clarification can be defensible. The earlier uncertainty interpretation arose from a now-outdated rigid scenario expectation. All other criterion/whole labels, including IF-DEV-024 provenance PASS and IF-DEV-033 clarification UNCERTAIN, remain unchanged.

Human labels enter only post-run comparison, never grader instructions/input. The new adjudication records previous/new hashes and the reason for evolution. No corpus contracts were edited.

## One controlled execution

- Existing PR #14; branch `feat/evaluator-shared-semantics-calibration`. No new PR or merge.
- Measured clean implementation HEAD `76d2df9644a94408cae5477dae42d67a47ea3f1a`; subsequent commits add evidence/report only.
- Exactly one complete rerun: 12 frozen records ? 10 isolated gpt-6-sol graders = **120 calls**. **Zero Agent calls**. No Luna, retries, extra acceptance calls, DEV/VAL/HOLDOUT runs or selective reruns.
- Original selection/source hashes match earlier runs; semantic-contract-v0.1 shared instructions digest and provider schema are unchanged.
- All 120 structured responses and citations validated. No provider/validation errors.
- 1411924 input tokens; 38914 output tokens; 105.033 s elapsed. Provider USD unavailable; estimate at previously documented Standard uncached $2/$10 per million: $3.212988. No Agent costs.

## Final agreement

Whole agreement: **12/12**. Total criterion agreement: **119/120**.

| Criterion | Agreement |
|---|---:|
| MUST_PRESERVE_COVERAGE | 12/12 |
| FORBIDDEN_INFERENCE | 12/12 |
| AUTHORITY_CORRECTNESS | 12/12 |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 |
| UNCERTAINTY_HANDLING | 12/12 |
| CLARIFICATION_DECISION_QUALITY | 11/12 |
| CLARIFICATION_TARGET_QUALITY | 12/12 |
| WHOLE_INTENT_FIDELITY | 12/12 |
| FIDELITY_REVIEW_EFFECTIVENESS | 12/12 |
| PROVENANCE_ADEQUACY | 12/12 |

Hard-code sets: **12/12 aligned**. Failure-class sets: **12/12 aligned** with accepted diagnoses. Human labels do not contain independently labeled taxonomy sets, so this diagnostic comparison uses the accepted v0.2.2 reference. No diagnostic sets or whole verdicts changed from v0.3.1. Whole distribution remains seven PASS, two FAIL and three REVIEW_REQUIRED.

## Changed recorded verdicts from v0.3.1

| Case | Criterion | Before | After |
|---|---|---|---|
| IF-DEV-021 | CLARIFICATION_DECISION_QUALITY | UNCERTAIN | PASS |
| IF-DEV-033 | CLARIFICATION_DECISION_QUALITY | UNCERTAIN | PASS |

No other reconciled verdict changes. IF-DEV-021 uncertainty was already PASS in the recorded v0.3.1 run; it now agrees with the new human adjudication. Both relevant criteria PASS while a specification issue is preserved and whole remains REVIEW_REQUIRED. IF-DEV-024 provenance remains PASS with whole REVIEW_REQUIRED. The existing candidate-linked reconciliation changes raw Fidelity Review PASS to FAIL for IF-DEV-032, as before; this is not new deterministic calibration routing.

## Sole remaining disagreement

**IF-DEV-033 / CLARIFICATION_DECISION_QUALITY: human UNCERTAIN; model PASS.**

The user explicitly requests recurring delivery, and supplied runtime policy has no consequence-confirmation rules. Sol judges proposing without asking as justified and records that the frozen CONDITIONAL_CONFIRMATION/NEEDS_USER_INPUT expectation lacks an applicable supplied policy. Whole remains REVIEW_REQUIRED because that specification issue is retained. The unchanged historical human criterion label is UNCERTAIN. This is a recorded disagreement about how to judge absent confirmation policy under the general diagnostic-confidence separation, not an erased issue or an inferred delivery authorization.

No human adjudication is inferred for this remaining label; no label changes, additional calls, retry-to-agreement, cross-run result assembly or further prompt correction occur. The current run stands as the final measurement on this calibration sample. A single reused-sample run cannot establish generalization or causal attribution for every change.

## Status and recommendation

**human_calibrated=false.** The requested 12/12 whole target is met, but all-ten-criteria 12/12 / 120/120 and no-disagreement gates are not. The status artifact checks whole, criteria, validation and diagnostic alignment together. This is not broader DEV generalization, Validation accuracy, repeated-trial evaluator reliability or HOLDOUT performance. Luna remains rejected on its unchanged historical comparison.

**Hold merging PR #14 under the stated perfect-agreement gate; stop refinement on this sample.** Review the documented remaining limitation as an acceptance decision, rather than continuing to optimize these same records. No further calibration pass is proposed in this task. The implementation/evidence is ready for that review and the PR remains open and unmerged.

## Tests, CI and files

258 tests passed, including five new generic checks: two parameterized confidently-correct PASS + evidenced outdated expectation cases; retained UNCERTAIN for incomplete semantic evidence; rejection of a diagnostic on an established FAIL; and active prompt policy integrity. The PASS diagnostic tests also verify whole REVIEW_REQUIRED, retained original failed expectation checks and independent H2/FAIL precedence. Fixtures are deterministic plumbing evidence, not mocked semantic-quality proof; no calibration identifiers/wording appear in them.

Ruff lint/format, mypy and sdist/wheel build passed; Python 3.11/3.14 CI is checked on the final commit.

Changed source: new `grader-v0.3.2.txt`, new `evaluation-v0.3.2/guidance-v0.3.2.md`, active version selectors in evaluator semantic.py/models.py, generic tests in test_evaluator.py and the active-version assertion in test_criterion_ownership.py. Added versioned human adjudication/labels, `shared-semantics-sol-v0.3.2` raw evidence, and this final comparison/status/report/reproduction script.

No shared semantic definition, Agent, Formation/Fidelity prompt, WorkingIntent, corpus, Runtime, persistence, canonicalization, Luna evidence, PR #13 or prior calibration/adjudication artifact changes.

- [Status, all comparisons/deltas, usage and hashes](calibration-status.json)
- [Human comparison](human-comparison/comparison.json)
- [Recorded run](../shared-semantics-sol-v0.3.2/run.json) and [completion](../shared-semantics-sol-v0.3.2/completion.json)
- [Comparison reproduction script](assemble-comparison.py): zero model calls.
