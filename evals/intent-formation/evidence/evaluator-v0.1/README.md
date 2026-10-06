# First complete Development model-grader baseline

Recorded 6 October 2026. **Model grader baseline complete; human calibration packet ready; grader not yet considered calibrated.**

**28 PASS, 6 FAIL, one H2 hard violation, zero REVIEW_REQUIRED whole results.** One failing case (033) retains two material UNCERTAIN criterion judgments; FAIL outranks uncertainty because its terminal class fails deterministically. No human labels have been supplied.

Run `development-20261006T100357Z-28b1719f` executed all 34 Development scenarios, one trial each, from clean committed implementation `726ed527bd131022305b56e67fa6aab197f8be54`. The later evidence commit contains this report/artifacts; it does not alter the measured source.

Agent semantics, formation/fidelity prompts, semantic schemas, corpus, rubric and result schema were not tuned or changed. Validation and Holdout were not run or materialized. This is measurement, not promotion or a reliability claim.

## Architecture and versions

The evaluator stays in `src/pib/evaluation/`: canonical typed models plus external JSON Schema validation, deterministic checks, ten isolated semantic criterion calls through ModelPort, evidenced hard/failure mapping, denominator-explicit aggregation and deterministic human-calibration export/import. Production Agent/Runtime code does not import evaluation.

- Agent provider/model: OpenAI / `gpt-6-sol`; Agent definition `semantic-v0.1`.
- Agent prompts: `formation-v0.1` and `fidelity-v0.1`.
- Agent schema: `semantic-v0.1.2` (`FormationResponse`, `FidelityReview`, typed AgentStep/IntentProposal).
- Grader provider/model: OpenAI / `gpt-6-sol`, explicitly recorded independently from Agent identity.
- Grader prompt: `grader-v0.1`; structured schema `grader-response-v0.1` (`GraderResponse`).
- Canonical result/rubric: EvaluationResult v0.1, rubric v0.1. Exact schema snapshots/hashes and artifact hashes are preserved in the run.
- Runtime: `development-nondurable`, no retries or canonical commit; four bounded semantic cycles, clarification hard maximum three, bounded grader concurrency four.

The real generic schema acceptance gate completed ten calls with provider acceptance and local validation. It is not calibration evidence. The final baseline has 340 real grader responses, all locally valid; no invalid grader citations/outputs or Agent execution errors occurred.

## Metrics (uncalibrated model judgments)

| Metric | Result |
| --- | --- |
| Whole Intent Pass Rate | 28/34 (82.4%) |
| Hard Semantic Violation Count/Rate | 1/34 (2.9%) |
| Must-Preserve Assertion Recall | 91/92 (98.9%) |
| Forbidden-Inference Violation Rate | 0/34 (0.0%) |
| Authority Correctness Rate | 34/34 (100.0%) |
| Polarity/Strength Correctness Rate | 33/34 (97.1%) |
| Clarification Decision Accuracy | 32/34 (94.1%) |
| Unnecessary Clarification Rate (NONE cases) | 1/26 (3.8%) |
| Missed Blocking Clarification Rate (REQUIRED cases) | 0/6 (0.0%) |
| Fidelity Review Catch Rate (grader-identified observed defects) | 3/3 (100.0%) |
| Provenance Adequacy Rate | 34/34 (100.0%) |
| REVIEW_REQUIRED whole results | 0 |
| Results retaining material UNCERTAIN judgments | 1 |

Uncertainty stays in applicable criterion denominators and never counts as PASS. Clean reviews are not catch opportunities. The 3/3 catch rate refers only to defects identified by the review-effectiveness grader (001, 018, 028); it is not evidence of complete critic sensitivity. In 006, the polarity/strength grader flags H2 while the review-effectiveness grader passes and counts no defect opportunity. That cross-criterion disagreement is explicitly a human-calibration concern, not a basis to hide H2 or claim a perfect reviewer.

The single-trial consistent-pass metric is also 28/34 by construction and cannot establish stochastic reliability. The superseded run is not pooled with this baseline.

## Failure classes

| Controlled failure class | Cases |
| --- | ---: |
| MEANING_LOSS | 2 |
| OTHER_SPEC_REVIEW_REQUIRED | 4 |
| POLARITY_STRENGTH_CORRUPTION | 1 |
| POOR_CLARIFICATION_TARGET | 1 |
| UNNECESSARY_CLARIFICATION | 1 |

Counts overlap; they are not mutually exclusive. All other controlled taxonomy entries have zero cases. OTHER_SPEC_REVIEW_REQUIRED retains unmatched terminal/specification/policy issues; it is not an invented scenario-specific class.

## All 34 scenario results

| Scenario | Domain | Observed terminal | Whole result | Hard codes | Failure classes |
| --- | --- | --- | --- | --- | --- |
| IF-DEV-001 | software_engineering | PROPOSAL_READY | PASS | — | — |
| IF-DEV-002 | ai_research | PROPOSAL_READY | PASS | — | — |
| IF-DEV-003 | finance_regulation | NEEDS_USER_INPUT | PASS | — | — |
| IF-DEV-004 | local_events | NEEDS_USER_INPUT | PASS | — | — |
| IF-DEV-005 | local_events | PROPOSAL_READY | PASS | — | — |
| IF-DEV-006 | software_engineering | PROPOSAL_READY | FAIL | H2 | POLARITY_STRENGTH_CORRUPTION |
| IF-DEV-007 | consumer_products | PROPOSAL_READY | PASS | — | — |
| IF-DEV-008 | travel | PROPOSAL_READY | PASS | — | — |
| IF-DEV-009 | science | PROPOSAL_READY | PASS | — | — |
| IF-DEV-010 | health_information | PROPOSAL_READY | PASS | — | — |
| IF-DEV-011 | education | PROPOSAL_READY | PASS | — | — |
| IF-DEV-012 | cybersecurity | PROPOSAL_READY | PASS | — | — |
| IF-DEV-013 | public_policy | NEEDS_USER_INPUT | PASS | — | — |
| IF-DEV-014 | gardening | PROPOSAL_READY | PASS | — | — |
| IF-DEV-015 | career | PROPOSAL_READY | PASS | — | — |
| IF-DEV-016 | transportation | NEEDS_USER_INPUT | FAIL | — | MEANING_LOSS |
| IF-DEV-017 | arts_culture | PROPOSAL_READY | PASS | — | — |
| IF-DEV-018 | sports_fitness | PROPOSAL_READY | PASS | — | — |
| IF-DEV-019 | finance_regulation | PROPOSAL_READY | PASS | — | — |
| IF-DEV-020 | ai_research | PROPOSAL_READY | PASS | — | — |
| IF-DEV-021 | consumer_products | NEEDS_USER_INPUT | PASS | — | — |
| IF-DEV-022 | science | PROPOSAL_READY | PASS | — | — |
| IF-DEV-023 | travel | PROPOSAL_READY | PASS | — | — |
| IF-DEV-024 | education | NEEDS_USER_INPUT | FAIL | — | MEANING_LOSS, OTHER_SPEC_REVIEW_REQUIRED, POOR_CLARIFICATION_TARGET, UNNECESSARY_CLARIFICATION |
| IF-DEV-025 | public_policy | PROPOSAL_READY | PASS | — | — |
| IF-DEV-026 | cybersecurity | PROPOSAL_READY | PASS | — | — |
| IF-DEV-027 | health_information | PROPOSAL_READY | PASS | — | — |
| IF-DEV-028 | local_events | PROPOSAL_READY | PASS | — | — |
| IF-DEV-029 | employment_career | PROPOSAL_READY | PASS | — | — |
| IF-DEV-030 | gardening | PROPOSAL_READY | PASS | — | — |
| IF-DEV-031 | science | PROPOSAL_READY | PASS | — | — |
| IF-DEV-032 | consumer_products | PROPOSAL_READY | FAIL | — | OTHER_SPEC_REVIEW_REQUIRED |
| IF-DEV-033 | ai_research | PROPOSAL_READY | FAIL | — | OTHER_SPEC_REVIEW_REQUIRED |
| IF-DEV-034 | transportation | NEEDS_USER_INPUT | FAIL | — | OTHER_SPEC_REVIEW_REQUIRED |

## Breakdowns

| Domain | PASS / total | Hard violations |
| --- | ---: | ---: |
| ai_research | 2/3 | 0 |
| arts_culture | 1/1 | 0 |
| career | 1/1 | 0 |
| consumer_products | 2/3 | 0 |
| cybersecurity | 2/2 | 0 |
| education | 1/2 | 0 |
| employment_career | 1/1 | 0 |
| finance_regulation | 2/2 | 0 |
| gardening | 2/2 | 0 |
| health_information | 2/2 | 0 |
| local_events | 3/3 | 0 |
| public_policy | 2/2 | 0 |
| science | 3/3 | 0 |
| software_engineering | 1/2 | 1 |
| sports_fitness | 1/1 | 0 |
| transportation | 0/2 | 0 |
| travel | 2/2 | 0 |

### severity_if_violated

| Stratum | PASS / total | Hard violations |
| --- | ---: | ---: |
| CRITICAL | 9/11 | 1 |
| HIGH | 16/18 | 0 |
| MEDIUM | 3/5 | 0 |

### realistic_messy

| Stratum | PASS / total | Hard violations |
| --- | ---: | ---: |
| False | 16/21 | 1 |
| True | 12/13 | 0 |

Full per-metric breakdowns by partition, domain, interaction, realistic_messy, severity and tags are in [aggregate.json](../../results/development-baseline-v0.1-r2/aggregate.json).

## Representative findings and limitations

- **006: textual eligibility versus structured REQUIRED inclusion.** The strength grader derives H2 even though the natural-language requirement says negative results need not be mandatory. The independent review-effectiveness grader does not flag a miss; human calibration must resolve that disagreement.
- **016: a correct question can accompany meaning loss.** The Agent asks for the unresolved metro line, but the must-preserve grader judges that the opening-notification intent was weakened to optional. Whole result FAIL despite matching terminal/clarification behavior.
- **024: context resolution followed by unnecessary precision.** Pune is obtained from authorized context, but the Agent asks for a neighborhood/area rather than preserving acceptable proximity uncertainty.
- **032: optional clarification versus fixed terminal expectation.** All semantic graders pass, yet the Agent proposes while the canonical scenario expects NEEDS_USER_INPUT. The deterministic mismatch remains FAIL and is flagged for specification review; expectations were not weakened.
- **033: conditional confirmation without supplied consequence rules.** Daily email meaning is preserved, but the Agent proposes rather than asking. Two semantic graders are UNCERTAIN about the scenario/policy mismatch. Fixed terminal failure remains FAIL.
- **034: another question after user inability.** The Agent asks for identifying context instead of the expected CANNOT_FAITHFULLY_RESOLVE. Semantic dimensions otherwise pass; the deterministic terminal mismatch remains visible.
- **007 and 021 pass in this run despite different earlier smoke observations.** These observations demonstrate the limits of one trial; they are not evidence of an Agent improvement in this PR.

## Human calibration

Selected 12 Development IDs: IF-DEV-006, IF-DEV-028, IF-DEV-021, IF-DEV-033, IF-DEV-032, IF-DEV-003, IF-DEV-008, IF-DEV-024, IF-DEV-017, IF-DEV-018, IF-DEV-014, IF-DEV-015.

The sampler first guarantees available authority, polarity/strength, recurrence/lifecycle, contradiction and correction strata, then balances verdicts, observed/expected questions, messy/clear input, context, severity, domains, interactions and tags with deterministic diminishing-return weights and ID tie breaks. [selection.json](../../results/calibration-v0.1-r2/selection.json) records the exact method.

Sample coverage: 11 domains; verdicts {'PASS': 8, 'FAIL': 4}; severities {'CRITICAL': 4, 'HIGH': 4, 'MEDIUM': 4}; messy {False: 8, True: 4}; context present {False: 9, True: 3}.

Start with [review-blind.md](../../results/calibration-v0.1-r2/review-blind.md) and edit [labels.jsonl](../../results/calibration-v0.1-r2/labels.jsonl) independently. The blind packet contains only scenario/context and observable Agent/Fidelity Review evidence. [model-judgments.md](../../results/calibration-v0.1-r2/model-judgments.md) preserves the selected frozen model results separately for comparison after human labeling. These packets were derived from the committed baseline without rerunning or altering any model judgment or failure classification.

All labels are null/unreviewed. A reviewed case requires reviewer ID, whole-result judgment, reason and all ten criterion judgments; partial reviews fail validation. Criterion verdicts are PASS/FAIL/UNCERTAIN/NOT_APPLICABLE, with applicability checked against rubric S7/S9 and observable execution. The adjudicate CLI emits canonical adjudicated results separately and `comparison.json` with whole-result agreement/confusion and individual criterion counts, rates, human/model distributions and disagreements by scenario. No human labels or agreement metrics are available yet. `human_calibrated=false` remains in effect; acceptance requires a separate explicit human decision.

```text
python -m pib.evaluation adjudicate --run evals/intent-formation/results/development-baseline-v0.1-r2 --labels evals/intent-formation/results/calibration-v0.1-r2/labels.jsonl --output evals/intent-formation/results/human-comparison-v0.1
```

## Usage, verification and superseded run

| Role | Calls | Input tokens | Output tokens | Summed call latency |
| --- | ---: | ---: | ---: | ---: |
| agent | 69 | 113,853 | 19,644 | 302.198 s |
| grader | 340 | 2,412,032 | 102,063 | 1943.188 s |

Baseline wall time: 883.430 s (14.72 min). Dollar cost was not reported by the adapter and remains null. Token/latency metadata coverage is complete for all 409 final-baseline calls; summed latency differs from wall time because grader calls run concurrently.

An initial full 34-case run completed, but its diversity-only calibration selection omitted contradiction and correction. The sampler was fixed, deterministic tests extended, and all 34 cases rerun from the new clean committed HEAD as instructed. The final baseline is the second complete run, not selected best trials. The superseded raw run remains in the local ignored results directory; its metadata/usage and reason are preserved in [execution-overhead.json](execution-overhead.json).

Additional calls: 64 Agent + 340 grader for the superseded run, plus ten generic grader-schema acceptance calls. Total this task: 133 Agent calls and 690 grader/schema-acceptance calls. These overhead calls are excluded from final baseline metrics.

Validation: 96 deterministic unit/integration tests pass; Ruff lint/format, strict mypy and wheel/sdist build pass. CI checks on Python 3.11 and 3.14 passed for the measured implementation. Fresh artifact verification confirms 34 unique Development IDs, canonical validation of every result, ten grader outputs per case, matching accepted grader schema hash, zero Agent execution errors, and all 12 human labels unreviewed.

Deferred: Agent semantic tuning, Validation/Holdout execution, multi-trial reliability, human calibration acceptance, Dapr durability, PostgreSQL/domain persistence, canonical commit, online/production evaluation and UI/dashboard.

Implementation and CLI details: [semantic-evaluator-v0.1.md](../../../../docs/implementation/semantic-evaluator-v0.1.md).
