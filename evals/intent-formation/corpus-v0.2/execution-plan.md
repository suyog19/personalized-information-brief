# Broader baseline execution plan

Run from one clean committed implementation HEAD, unchanged Agent v0.1,
formation-v0.1 and fidelity-v0.1, gpt-6-sol for Agent and ten isolated graders.
Keep grader-v0.2.2 and grader-response-v0.2; corpus support v0.2 adds only outcome
interpretation guidance, independently hashed with the rubric. Result schema v0.1
is unchanged. Accepted human calibration covers only the original fixed sample;
new corpus/outcome support and broader judgments are generalization evidence.

Before execution, estimated paid calls:

| Partition | Scenarios/trials | Typical Agent calls | Agent ceiling | Grader calls |
|---|---:|---:|---:|---:|
| DEVELOPMENT | 35 x 1 | 70 | 280 | 350 |
| VALIDATION | 12 x 3 | 72 | 288 | 360 |
| Total | 71 records | 142 | 568 | 710 |

Typical Agent estimate assumes one formation plus one review. Clarification may
need one call; authorized context lookup/revision may add calls. Four cycles and
configured call limits bound each run. Previous 34-case Agent baseline used 69
calls; these are estimates, not quotas. No schema/provider probe is necessary:
provider-bound Agent and grader schemas and adapter are byte-unchanged.

Agent scenarios execute serially; each scenario's ten isolated graders run with
concurrency 10. No semantic retries. Development completes before Validation starts.
Do not inspect partial Validation judgments or change expectations/implementation.
Incremental exclusive Agent/evidence/result artifacts preserve completed work.
Do not pool versions; correction of a contract/harness bug requires a fresh full
Development baseline. HOLDOUT is absent and execution is rejected before loading.

Record calls, normalized tokens, cumulative model latency and elapsed wall time
separately for each partition. Provider cost is reported only if returned; otherwise
cost remains unknown, not zero. No invented dollar estimate from unavailable pricing.
Each result retains scenario, policy, subject versions, raw and reconciled graders,
schema/rubric hashes, implementation HEAD and clean-worktree attribution.

Validation reliability uses PASS^3, never majority success. Report all three trials,
any-pass, FAIL^3, mixed outcomes and criterion-level stochastic judgments. Missing
trials cannot count as consistent pass. Analyze failures only after execution;
do not tune Agent/evaluator in response to partial scores. Document surprising
grader/schema behavior for human spot review before any Agent change.
