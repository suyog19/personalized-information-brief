# Responsibility #1 final promotion status

Recorded 7 October 2026. Responsibility: Understand Information Need / Intent
Formation. **DO_NOT_PROMOTE — promotion evidence incomplete; stopped at budget
preflight.** This is an administrative evidence stop, not a finding that the
current Agent has a semantic defect. Responsibility #1 is not formally COMPLETE.

## Frozen candidate

Clean merged implementation: `37d9a663e809bb8881afb79d775e9eb9eb72166d`.
Branch: `eval/responsibility-one-final-promotion`. Agent `semantic-v0.4`, Formation
and Fidelity prompts `v0.4`, schema `semantic-v0.1.2`, Agent contract and canonical
semantics `v0.1`, Agent/grader model `gpt-6-sol`, calibrated grader `grader-v0.3.2`,
grader schema `grader-response-v0.2`, Runtime `pii-runtime-v0.1`, canonicalization
contract `v0.1`. Exact prompt/schema/corpus/rubric/source identities are in the
[candidate manifest](../../evals/intent-formation/promotion-v1/candidate.json).
The branch evidence commit is separate from this unchanged candidate identity.

The [promotion policy](../../evals/intent-formation/promotion-v1/policy.md) was
written before any new paid execution or Holdout inspection. No semantic candidate,
grader, corpus, Runtime, canonicalization or architecture change was made.

## Cost preflight and hard stop

The [machine-readable preflight](../../evals/intent-formation/promotion-v1/preflight.json)
and [normalized historical usage](../../evals/intent-formation/promotion-v1/recent-usage.json)
preserve the arithmetic and source hashes. Historical spend is excluded from this
task's ledger. Estimates include Agent and all ten independent graders per trial.

| Partition | Required trials | Expected USD | Conservative USD |
| --- | ---: | ---: | ---: |
| Full Validation | 12 × 3 = 36 | 10.550512 | 15.366240 |
| Full Holdout | 10 × 1 = 10 | 2.932884 | 4.268400 |
| Total | 46 | 13.483396 | 19.634640 |

Expected counts are 64 + 18 Agent calls and 360 + 100 grader calls, based on the
recent observed 16/9 and 64/36 Agent calls per trial. Expected token rates use the
largest relevant recent per-call means. The conservative estimate uses four Agent
calls per trial, observed in earlier Validation, and independently combined observed
per-call token maxima: Agent 3,795 input / 909 output; grader 12,726 / 1,056. This
is an empirical envelope, not a guarantee that no call can exceed those values.
Configured resource ceilings would project a larger cost.

The standard uncached assumption is $2/M input and $10/M output, confirmed against
the [official model pricing](https://developers.openai.com/api/docs/models/gpt-6-sol)
on the recorded date. No cache discount or provider-reported billing is assumed.
Holdout cost is extrapolated without selecting or reading its semantic rows.

The conservative combined estimate exceeds the explicitly approved **$15 hard
cap**; even conservative Validation alone exceeds it. The governing instruction
requires stopping before execution in this condition. No new Agent or grader
call was made. Actual task ledger: **0 input tokens, 0 output tokens, $0 estimated
Validation, $0 estimated Holdout, $0 total, $15 remaining**. Provider-reported cost
is unavailable; it is not presented as a reported zero.

## Gates and Holdout status

Fresh Validation: NOT RUN. Validation gate: NOT REACHED. Fresh Holdout: NOT RUN.
Whole-intent/PASS^3/FAIL^3, clarification, authority, polarity, provenance, Fidelity
and failure-class metrics for this candidate are unmeasured in this task. No new
hard-violation count or generalization conclusion can be inferred from absent data.

**v0.1 HOLDOUT remains SEALED and UNCONSUMED.** Only a whole-file byte hash was
computed; its rows were not selected, printed, inspected, altered or executed.
Do not mark the corpus consumed on the basis of this preparation.

Inspection confirmed that ordinary harness `select_scenarios` rejects HOLDOUT and
the ordinary `run` CLI accepts only Development/Validation. The separate milestone
execution path is **not implemented in this evidence-only stop**. Before resuming,
implement and test its complete ten-case, one-trial, same-clean-HEAD, exclusive
output, incremental evidence and consumption protections. The existing guard must
remain intact. No commands in this PR enable Holdout.

## Existing evidence reviewed

- `evals/intent-formation/results/prompt-v0.4-gate/report.md`: nine clean focused
  cases, ten focused grader PASS judgments; 16 Agent calls, 10 grader calls. This
  is sampled promotion evidence, not fresh full Validation.
- `evals/intent-formation/results/pr13-promotion-gate-v0.1/report.md`: earlier
  decision-uncertainty failure and specification dispute; historical diagnosis
  preserved, not a finding against v0.4.
- `evals/intent-formation/results/pr13-calibrated-rerun-validation/aggregate.json`:
  36 trials, 64 Agent calls, 360 grader calls; 25 PASS, 3 FAIL, 8 REVIEW_REQUIRED,
  5/12 PASS^3, no FAIL^3, one H2. It used an older Agent/prompt candidate. Its
  aggregate is not current-candidate promotion evidence.
- `evals/intent-formation/results/shared-semantics-sol-v0.3.2/` and
  `fixed-sample-calibration-acceptance-v0.3.2/report.md`: accepted 12-case calibration,
  120/120 criterion agreement and 12/12 whole-result agreement; fixed-sample scope.
- [Runtime A1–A14 evidence and accounting](../implementation/responsibility-one-runtime-v0.1.md)
  and [real-model Runtime smoke](../implementation/runtime-semantic-smoke-evidence.json).
- [Local Docker end-to-end and real DEV IAM smoke](../development/local-docker-dev-smoke-evidence.json)
  and [DEV access setup](../development/aws-dev-access.md).

Existing results remain untouched. The usage snapshot preserves offline source
file identities and reported token measurements even though the historical result
directories are git-ignored. No broad Development or A1–A14 rerun was performed.

## Remaining closure work

First resolve the budget feasibility constraint through an explicitly authorized
plan; do not silently increase spend, change model or reduce evaluation dimensions.
Then implement the milestone path, pin a new clean execution HEAD with identical
semantic assets, run full fresh Validation, decide its gate after completion, and
only then unseal/run the pristine Holdout once. A supported promotion must preserve
its full evidence, record consumption, and create the formal completion document.
Until then no `responsibility-one-completion-v1.md` or PROMOTED v1 claim exists.

## Verification of this evidence-only change

Full pytest: 436 passed, 45 infrastructure-dependent tests skipped. Ruff lint and
format checks pass; strict mypy passes for 85 source files; wheel and sdist build
pass. Offline verification matches all candidate/source hashes, historical token
totals, projection arithmetic and the zero-spend ledger. No live Runtime failure
injection or semantic evaluation was enabled by these checks.
