# Responsibility #1 final promotion status

Recorded 7 October 2026. Responsibility: Understand Information Need / Intent
Formation. **DO_NOT_PROMOTE ? fresh Validation blocks the pre-Holdout gate.**
Responsibility #1 is not formally COMPLETE / PROMOTED v1.

## Frozen candidate and execution

Semantic baseline: merged main `37d9a663e809bb8881afb79d775e9eb9eb72166d`.
Clean execution HEAD: `6ff11a6ee21a7e632943e3a123d0f0711238a2fd`, unchanged throughout
all 36 trials. Branch: `eval/responsibility-one-final-promotion`; PR #23 remains
unmerged. The final evidence commit changes evidence/status only.

Agent `semantic-v0.4`, Formation/Fidelity `v0.4`, schema `semantic-v0.1.2`, Agent
contract/canonical semantics `v0.1`, gpt-6-sol Agent/grader, calibrated
`grader-v0.3.2` / `grader-response-v0.2`, Runtime `pii-runtime-v0.1`, canonicalization
contract `v0.1`. Exact hashes are in the [candidate manifest](../../evals/intent-formation/promotion-v1/candidate.json)
and [production source freeze](../../evals/intent-formation/promotion-v1/semantic-source-sha256.json).
No Agent, prompt, semantic schema, contract, Runtime or canonicalization change
was made. No post-result tuning, grader revision or paid arbitration was performed.

## Fresh evidence and decision

The [full Validation evidence](../../evals/intent-formation/promotion-v1/validation-evidence/README.md)
contains all Agent/grader evidence, raw/reconciled judgments, incremental per-call
artifacts, results, aggregate, schemas, version/hash attribution and cost ledger.
[Analysis](../../evals/intent-formation/promotion-v1/validation-evidence/validation-analysis.md)
and the [bound gate record](../../evals/intent-formation/promotion-v1/validation-evidence/validation-gate.json)
were written only after all 36 trials completed.

| Fresh Validation metric | Result |
| --- | --- |
| Whole-intent PASS / FAIL / REVIEW_REQUIRED | 24 / 7 / 5 of 36 |
| Raw whole-intent PASS rate | 66.7% |
| Consistent raw PASS^3 | 6/12 (50.0%) |
| FAIL^3 | IF-VAL-005 |
| Mixed scenarios | 003, 004, 008, 010, 011 |
| Hard-coded records | 4: H2 ? 3, H7 ? 1 |
| Authority / forbidden-inference violations | 0 / 0 |
| Missed blocking / unnecessary clarification | 0/3 / 0/21 |
| Polarity/strength / whole-fidelity criterion | 33/36 / 32/36 |
| Provenance adequacy | 35/36 |
| Fidelity Review catches / identified opportunities | 4/9 |
| Invalid grader outputs | 1/360 |

The source-supported lifecycle issue in IF-VAL-010 trial 1 encodes a notification
trigger as BOUNDED monitoring without a supported end condition; a clean Fidelity
Review misses it. The repeated IF-VAL-011 uncertainty findings concern consequential
open decision criteria disappearing when the Agent proceeds without clarification.
These require general Agent/prompt diagnosis, not Validation-specific patches.

H2 findings about qualitative quality (003) and conditional avoidance (005) require
explicit semantic/evaluator adjudication; the book case has conflicting primitive
and whole graders and an existing hard/soft specification dispute. They are retained
as unresolved raw findings, not all asserted as confirmed Agent defects. One
clarification-target grader cites a nonexistent field and becomes UNCERTAIN.
The analysis separates these evaluator/spec issues from supported semantic issues.
No metric average, specification dispute, or available budget waives the gate.

**Validation gate: BLOCK. Holdout: NOT UNSEALED / SEALED_UNCONSUMED.** No Holdout
metrics exist. There is no Holdout consumption marker and no completion document.
The [frozen promotion policy](../../evals/intent-formation/promotion-v1/policy.md)
therefore supports DO_NOT_PROMOTE, not v1 closure or a downstream promotion guarantee.

## Budget and actual cost

Preparation originally stopped because the conservative estimate exceeded USD 15.
The user then explicitly approved USD 20 total. The original preflight/policy are
preserved; [amended preflight](../../evals/intent-formation/promotion-v1/preflight-20usd.json)
retains USD 13.483396 expected / USD 19.634640 conservative, including all ten grader
dimensions. Semantic promotion thresholds were unchanged before execution.

| Actual task usage | Agent | Grader | Total |
| --- | ---: | ---: | ---: |
| Calls | 73 | 360 | 433 |
| Input tokens | 224,329 | 4,408,832 | 4,633,161 |
| Output tokens | 27,153 | 126,658 | 153,811 |
| Estimated USD | 0.720188 | 10.084244 | 10.804432 |

Validation estimated cost: **USD 10.804432**. Holdout estimated cost: **USD 0**.
Total task estimate: **USD 10.804432**; remaining **USD 9.195568** under the USD 20
cap. All calls report tokens; no provider reports billed USD, and all reservations
are settled. No extra exploratory or broad Development call was made.

## Harness and checks

The separate explicit [milestone command](../../evals/intent-formation/promotion-v1/execution.md)
is implemented and tested. Ordinary evaluator execution still rejects Holdout.
The milestone fixes complete partitions/trials, binds the same clean HEAD and
frozen assets, rejects overwrite/resume/filtering, preserves evidence incrementally,
and reserves cost before each Agent/grader call. Holdout requires a complete bound
passing Validation gate, enough remaining projected budget and a fresh output.
Consumption would be written before selecting Holdout rows, including in an
interrupted attempt. This task never reached that command.

Full pytest after the harness change: **445 passed, 45 infrastructure-dependent
tests skipped**. Ruff lint/format, strict mypy (86 source files), wheel and sdist
build passed. Tests cover cost reservations, failed-call accounting, dirty/changed
HEAD, synthetic partition counts, gate rejection, exclusive output and consumption
before synthetic unseal; no real Holdout contents enter test fixtures. Original
production hashes, archived member hashes, actual usage and cost arithmetic were
verified offline. A1?A14 were not rerun because Runtime did not change.

## Existing evidence and remaining work

Existing Development/older Validation, fixed-sample calibration and prompt-v0.4
gate evidence remain preserved. The closest prior full run used Agent/prompts v0.2
with grader-v0.3.2; other historical runs used older graders. Raw aggregate changes
do not establish equivalent comparisons or causal regressions. The focused v0.4
gate cannot replace full Validation/generalization evidence.

Existing [A1?A14 Runtime record](../implementation/responsibility-one-runtime-v0.1.md),
[Runtime semantic smoke](../implementation/runtime-semantic-smoke-evidence.json),
[local Docker end-to-end and DEV IAM smoke](../development/local-docker-dev-smoke-evidence.json)
and [DEV access setup](../development/aws-dev-access.md) remain satisfactory evidence
for their scope; they cannot override a failed semantic promotion gate.

Stop promotion work at this gate. Resolve lifecycle support and decision-uncertainty
diagnoses, adjudicate strength/specification and evaluator citation issues, then
establish fresh regression/Validation evidence before opening the still-pristine
Holdout. Do not silently reinterpret user meaning or weaken contracts to close #1.
Any future semantic change requires regression; Holdout remains available for a
future properly frozen candidate because it was not consumed here.
