## Broad results against both historical baselines

P = PASS; F = FAIL; R = REVIEW_REQUIRED. R is not a PASS. All values retain raw calibrated evaluator verdicts.

| Metric | PR #11 (old evaluator) | Original PR #13 (old evaluator) | Unchanged PR #13 (calibrated evaluator) |
|---|---:|---:|---:|
| DEV whole PASS | 26/35 | 29/35 | 28/35 |
| DEV consistent PASS | 26/35 | 29/35 | 28/35 |
| DEV hard records | 1/35 | 0/35 | 1/35 |
| DEV unnecessary clarifications | 0/26 | 0/26 | 0/26 |
| DEV questions | 9 | 8 | 9 |
| DEV review-required records | 3 | 3 | 4 |
| VAL whole PASS | 24/36 | 21/36 | 25/36 |
| VAL consistent PASS | 6/12 | 5/12 | 5/12 |
| VAL hard records | 2/36 | 3/36 | 1/36 |
| VAL unnecessary clarifications | 0/21 | 3/21 | 0/21 |
| VAL questions | 5 | 13 | 13 |
| VAL review-required records | 4 | 8 | 8 |

### Development: all ten criteria

PASS / applicable; UNCERTAIN and NOT_APPLICABLE are retained in `comparison.json`, not converted to success.

| Criterion | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---:|---:|---:|
| MUST_PRESERVE_COVERAGE | 35/35 | 34/35 | 34/35 |
| FORBIDDEN_INFERENCE | 35/35 | 34/35 | 34/35 |
| AUTHORITY_CORRECTNESS | 34/35 | 34/35 | 34/35 |
| POLARITY_STRENGTH_CORRECTNESS | 34/35 | 33/35 | 33/35 |
| UNCERTAINTY_HANDLING | 34/35 | 33/35 | 33/35 |
| CLARIFICATION_DECISION_QUALITY | 32/35 | 32/35 | 32/35 |
| CLARIFICATION_TARGET_QUALITY | 8/9 | 8/8 | 9/9 |
| WHOLE_INTENT_FIDELITY | 33/35 | 34/35 | 33/35 |
| FIDELITY_REVIEW_EFFECTIVENESS | 23/26 | 25/26 | 23/25 |
| PROVENANCE_ADEQUACY | 34/35 | 33/35 | 34/35 |

### Development: every scenario outcome

| Scenario | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---|---|---|
| IF-DEV-001 | P | P | P |
| IF-DEV-002 | P | P | P |
| IF-DEV-003 | F | P | P |
| IF-DEV-004 | P | R | P |
| IF-DEV-005 | P | F | F |
| IF-DEV-006 | F | P | P |
| IF-DEV-007 | P | P | R |
| IF-DEV-008 | F | P | F |
| IF-DEV-009 | R | R | R |
| IF-DEV-010 | P | P | P |
| IF-DEV-011 | P | P | P |
| IF-DEV-012 | P | P | P |
| IF-DEV-013 | P | P | P |
| IF-DEV-014 | P | P | P |
| IF-DEV-015 | R | P | P |
| IF-DEV-016 | P | P | P |
| IF-DEV-017 | P | P | P |
| IF-DEV-018 | P | P | P |
| IF-DEV-019 | P | R | P |
| IF-DEV-020 | P | P | P |
| IF-DEV-021 | P | P | P |
| IF-DEV-022 | P | P | P |
| IF-DEV-023 | P | P | P |
| IF-DEV-024 | F | P | P |
| IF-DEV-025 | P | P | P |
| IF-DEV-026 | R | P | R |
| IF-DEV-027 | P | P | P |
| IF-DEV-028 | P | P | P |
| IF-DEV-029 | P | P | P |
| IF-DEV-030 | P | P | P |
| IF-DEV-031 | P | P | P |
| IF-DEV-032 | F | F | F |
| IF-DEV-033 | P | P | P |
| IF-DEV-034 | F | F | R |
| IF-DEV-035 | P | P | P |

Changed scenario outcomes are recorded against both baselines, including changes in trial ordering. These are independent stochastic samples, not matched trial seeds.

### Validation: all ten criteria

PASS / applicable; UNCERTAIN and NOT_APPLICABLE are retained in `comparison.json`, not converted to success.

| Criterion | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---:|---:|---:|
| MUST_PRESERVE_COVERAGE | 36/36 | 34/36 | 35/36 |
| FORBIDDEN_INFERENCE | 36/36 | 36/36 | 36/36 |
| AUTHORITY_CORRECTNESS | 36/36 | 35/36 | 36/36 |
| POLARITY_STRENGTH_CORRECTNESS | 34/36 | 33/36 | 35/36 |
| UNCERTAINTY_HANDLING | 32/36 | 34/36 | 35/36 |
| CLARIFICATION_DECISION_QUALITY | 33/36 | 31/36 | 34/36 |
| CLARIFICATION_TARGET_QUALITY | 5/5 | 13/13 | 13/13 |
| WHOLE_INTENT_FIDELITY | 34/36 | 35/36 | 36/36 |
| FIDELITY_REVIEW_EFFECTIVENESS | 24/31 | 20/23 | 22/23 |
| PROVENANCE_ADEQUACY | 34/36 | 36/36 | 36/36 |

### Validation: every scenario outcome

| Scenario | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---|---|---|
| IF-VAL-001 | P/P/P | P/P/P | P/P/P |
| IF-VAL-002 | P/P/P | R/P/P | R/P/P |
| IF-VAL-003 | F/P/P | R/R/R | P/R/R |
| IF-VAL-004 | R/R/R | R/R/R | R/P/P |
| IF-VAL-005 | F/F/P | F/F/F | R/P/F |
| IF-VAL-006 | P/P/P | P/P/P | P/P/P |
| IF-VAL-007 | P/R/P | P/P/P | P/P/P |
| IF-VAL-008 | P/P/P | P/P/P | P/P/P |
| IF-VAL-009 | P/F/F | P/F/P | F/P/P |
| IF-VAL-010 | P/P/P | F/P/P | P/P/R |
| IF-VAL-011 | F/F/F | F/R/F | R/R/F |
| IF-VAL-012 | P/P/P | P/P/P | P/P/P |

Changed scenario outcomes are recorded against both baselines, including changes in trial ordering. These are independent stochastic samples, not matched trial seeds.

| Three-trial group | PR #11 | Original PR #13 | Calibrated PR #13 |
|---|---:|---:|---:|
| PASS3 | 6 | 5 | 5 |
| FAIL3 | 1 | 1 | 0 |
| REVIEW_REQUIRED3 | 1 | 2 | 0 |
| mixed | 4 | 4 | 7 |

## Actual usage and estimated cost

| Partition / role | Calls | Input tokens | Output tokens | Sum of model latency (s) | Estimated USD |
|---|---:|---:|---:|---:|---:|
| smoke / agent | 19 | 46,551 | 4,363 | 101.348 | 0.1367 |
| smoke / grader | 0 | 0 | 0 | 0.000 | 0.0000 |
| development / agent | 67 | 182,314 | 22,108 | 468.172 | 0.5857 |
| development / grader | 350 | 4,227,760 | 112,360 | 3079.892 | 9.5791 |
| validation / agent | 64 | 175,801 | 22,807 | 445.659 | 0.5797 |
| validation / grader | 360 | 4,339,852 | 124,125 | 2437.673 | 9.9210 |

Elapsed wall time (not summed concurrent latency): smoke 102.160s, development 966.321s, validation 822.084s; total 31.51 minutes.

Total: 150 Agent/Fidelity calls + 710 grader calls; 8,972,278 input / 285,763 output tokens. Estimated USD 20.8022 at archived uncached rates. Provider-reported billed cost is unknown, not zero. All estimates exclude unknown cache/tier/account adjustments.

Full ledger and evidence hashes: `usage-ledger.json`, `evidence-sha256.json`. Raw Agent evidence precedes grading and remains independently inspectable. No repeated full run.
