# Fixed-sample calibration acceptance: grader-v0.3.2

**human_calibrated=true** for grader-v0.3.2 + gpt-6-sol + semantic-contract-v0.1 within the fixed 12-case calibration scope only, against human adjudication v0.3.3.

The sole human judgment change from v0.3.2 is IF-DEV-033 clarification decision UNCERTAIN to PASS, following later specification clarification about deterministic confirmation policy. Whole REVIEW_REQUIRED remains unchanged and the recorded specification issue remains intact. Every other human criterion, whole result and all model outputs remain unchanged. This closes the fixed-sample calibration exercise; no further prompt refinement or calibration run was performed.

| Metric | Agreement |
|---|---:|
| Whole result | 12/12 |
| Total criteria | 120/120 |
| Hard-code sets | 12/12 |
| Failure-class sets | 12/12 |

| Criterion | Agreement |
|---|---:|
| MUST_PRESERVE_COVERAGE | 12/12 |
| FORBIDDEN_INFERENCE | 12/12 |
| AUTHORITY_CORRECTNESS | 12/12 |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 |
| UNCERTAINTY_HANDLING | 12/12 |
| CLARIFICATION_DECISION_QUALITY | 12/12 |
| CLARIFICATION_TARGET_QUALITY | 12/12 |
| WHOLE_INTENT_FIDELITY | 12/12 |
| FIDELITY_REVIEW_EFFECTIVENESS | 12/12 |
| PROVENANCE_ADEQUACY | 12/12 |

There are no remaining human disagreements. Hard-code and failure-class sets are compared with the accepted v0.2.2 fixed-sample diagnoses, using the same convention as prior reports; human label rows themselves do not contain those taxonomies.

Zero new Agent, grader or other LLM calls. All 120 grader responses are reused from shared-semantics-sol-v0.3.2. No Luna, DEV, VAL or HOLDOUT execution. No grader, prompt, evaluator policy, reconciliation, classification, Agent, corpus or shared semantic contract changes.

Only the fixed 12 calibration-v0.1-r2 Agent records, recorded grader-v0.3.2 gpt-6-sol outputs, semantic contract v0.1 and human adjudication v0.3.3. This does not establish broader DEV/VAL/HOLDOUT accuracy or repeated-trial evaluator reliability.

Historical at-execution pending/uncalibrated metadata is preserved in raw recordings and prior comparisons. The new calibration-status.json and human-comparison/comparison.json record this subsequent scoped acceptance; they do not rewrite model judgments. Hashes identify the immutable inputs and the new label artifact.

Reproduction uses the existing deterministic pib.evaluation.calibration.import_labels function with the recorded shared-semantics-sol-v0.3.2 directory, calibration-human-adjudication-v0.3.3/labels.jsonl and a fresh comparison directory. Acceptance additionally requires all ten criteria, whole results and accepted hard/failure sets to agree for all 12 records.

Recommend merging PR #14. Luna remains rejected as a drop-in evaluator based on its preserved historical comparison. PR #14 is left open and unmerged; PR #13 is untouched.
