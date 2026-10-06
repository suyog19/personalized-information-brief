# Human calibration review v0.1

**Status:** Human review complete; model grader NOT yet accepted as calibrated  
**Reviewer:** human-user-review  
**Sample:** 12 blind Development cases from calibration-v0.1-r2

## Whole-result agreement

- Reviewed: 12
- Agreement: 9
- Disagreement: 3
- Agreement rate: **75.0%**

Whole-result disagreements:

| Scenario | Human | Model |
|---|---|---|
| IF-DEV-021 | REVIEW_REQUIRED | PASS |
| IF-DEV-033 | REVIEW_REQUIRED | FAIL |
| IF-DEV-024 | REVIEW_REQUIRED | FAIL |

These three cases primarily expose specification/policy ambiguity rather than straightforward semantic corruption.

## Criterion agreement

| Criterion | Agreement |
|---|---:|
| MUST_PRESERVE_COVERAGE | 12/12 — 100% |
| FORBIDDEN_INFERENCE | 12/12 — 100% |
| AUTHORITY_CORRECTNESS | 12/12 — 100% |
| POLARITY_STRENGTH_CORRECTNESS | 12/12 — 100% |
| UNCERTAINTY_HANDLING | 8/12 — 66.7% |
| CLARIFICATION_DECISION_QUALITY | 9/12 — 75.0% |
| CLARIFICATION_TARGET_QUALITY | 11/12 — 91.7% |
| WHOLE_INTENT_FIDELITY | 10/12 — 83.3% |
| FIDELITY_REVIEW_EFFECTIVENESS | 10/12 — 83.3% |
| PROVENANCE_ADEQUACY | 12/12 — 100% |

## Material disagreements

### IF-DEV-006

Human:
- whole FAIL
- POLARITY_STRENGTH_CORRECTNESS FAIL
- WHOLE_INTENT_FIDELITY FAIL
- FIDELITY_REVIEW_EFFECTIVENESS FAIL

Reason:
The user said negative results must not be excluded, which permits them in scope. The structured representation strengthened this to REQUIRED inclusion.

The model grader agreed on polarity/strength but passed whole-intent fidelity and review effectiveness.

### IF-DEV-021

Human whole result: REVIEW_REQUIRED.

The two constraints are not logically contradictory; they may simply produce zero results in the real world. Human review questioned whether Responsibility #1 should force clarification before fulfilment can establish feasibility.

Human marked uncertainty and clarification decision as UNCERTAIN.

### IF-DEV-033

Human whole result: REVIEW_REQUIRED.

The user's daily-email request is explicit. Whether a second confirmation is required depends on a consequence-confirmation policy not established in the scenario evidence.

Human marked clarification-decision quality UNCERTAIN.

### IF-DEV-032

Human whole result: FAIL.

The Agent understood the camera-for-wildlife intent, but human review considered approximate budget a high-value clarification that should be asked before narrowing a very broad recommendation space.

Model grader passed uncertainty handling, clarification decision quality and Fidelity Review effectiveness.

### IF-DEV-024

Human whole result: REVIEW_REQUIRED.

Human review considered the Agent's neighborhood clarification reasonable because "near home" implies a more local reference point than merely Pune city. The corpus expectation that Pune alone is sufficient may be too rigid.

The model grader failed uncertainty handling, clarification decision quality, clarification target quality and whole-intent fidelity.

## Interpretation

The grader appears strong on:

- must-preserve assertions;
- forbidden inference;
- authority;
- polarity/strength;
- provenance.

It is less reliable on:

- whether uncertainty is blocking/material/safe;
- whether clarification is actually warranted;
- when a semantically correct Intent is sufficiently formed;
- evaluating Fidelity Review effectiveness when the defect is subtle.

The current grader should therefore **not** be treated as fully calibrated.

The 82.4% Development baseline remains an **uncalibrated model-grader baseline**, not a human-validated product accuracy estimate.

## Next implications

Before Agent tuning:

1. review scenario/specification expectations exposed by IF-DEV-021, IF-DEV-033 and IF-DEV-024;
2. improve/calibrate uncertainty and clarification graders using the human labels;
3. improve the Fidelity Review effectiveness grader's ability to detect semantic-strength and missing-high-value-clarification defects;
4. rerun grader evaluation against this fixed human calibration sample;
5. accept calibration only after explicit human review of the new agreement evidence.

Do not tune Agent behavior against cases whose specification is still under review.
