# CI ten-minute target v0.1

**16 November 2026 update:** The owner authorized generous Runtime CI headroom
after PR #207 run 43878477710 shard 2 passed all 50 tests in 427 seconds but exceeded
the eight-minute whole-job limit after setup and completion overhead. Each Dapr
Runtime shard now has a 15-minute safety timeout. Other job limits, shard counts,
tests and Foundation requirements are unchanged. The configured worst-case ceiling
is now 132 runner-minutes (`2+5+5+6*8+3*15+8+8+9+2`). The ten-minute normal-run target
remains a scheduling goal, not a forced cancellation deadline. The original design
and historical 111-minute bound below describe the 14 November configuration.
See the [current CI policy](ci-execution-policy.md).

14 November 2026. Owner-requested improvement to PR #186 before merge. This changes
CI scheduling and evidence completeness, not application semantics or evaluation
acceptance. The required public check remains **Foundation gate** on the latest
head. No deployment, provider calls, paid semantic work or larger runner is added.

## Evidence and target

The main baseline's PostgreSQL job succeeded in 29.32 minutes under a 30-minute
limit. A later attempt reached 96% before cancellation. Retrying at that boundary
cannot provide reliable feedback. The complete earlier JUnit artifact records
763 integration cases in 99 modules totaling 29.05 minutes; the largest module,
review acquisition, accounts for 67 cases and 9.30 minutes. Runtime JUnit records
179 cases totaling 11.36 minutes, before browser/setup overhead. The cohort's full
journey/restart/browser step took 363 seconds in the latest successful run.

Use a normal execution target below ten minutes, with individual test shards
targeted around 6–8 minutes including setup. This is not a promise that GitHub
will assign runners immediately: account-wide concurrency, queueing and cold-start
variation remain outside this workflow's control. Keep measuring total trigger-to-
completion and individual job times; do not equate an estimated schedule with an
observed pass or a guarantee.

## Parallel layout and resource bounds

| Group | Jobs | Job limit | Recorded test-only estimate per job |
| --- | --- | --- | --- |
| FAST Python/web | 2 | 5 min | Existing checks unchanged |
| PostgreSQL integration | 6 | 8 min | Approximately 4.85 min |
| Dapr Runtime | 3 | 8 min | Approximately 3.81 min |
| Recurring Runtime | 1 | 8 min | Existing atomic modules |
| Browser/HTTP consent | 1 | 8 min | Moved from the serial Runtime tail |
| Eight-user cohort | 1 | 9 min | Existing complete 64-session witness |
| Scope and final gate | Sequential bookends | 2 min each | Existing scope; gate also checks receipts |

All work starts after scope, without waiting for FAST. The final gate still vetoes
any selected FAST or integration failure. This trades some wasted work on a bad
FAST result for a shorter normal critical path. Peak Foundation parallelism is
14 jobs (15 including separate onboarding), below the standard Free concurrency
limit of 20. Other repositories/PRs share the account's capacity. The matrix's
platform limit is 256 jobs; it is not the practical constraint here. Current plan
details were not exposed by the account token, so the design assumes no Pro/Team
increase. [GitHub limits](https://docs.github.com/en/actions/reference/limits).

The configured Foundation ceiling is 111 runner-minutes: `2+5+5+6*8+3*8+8+8+9+2`,
versus the former 119 (`2+5+5+30+30+30+15+2`). Onboarding's separate three-minute
bound is unchanged. Actual billed time can include additional repeated bootstrap
work and rounding; no claim of lower cost is inferred from parallel wall time.
No new paid provider allowance or automatic FULL run is authorized.

## Test assignment and isolation

**15 November scheduling correction:** PostgreSQL estimates now use the complete
771-case JUnit collection from run 43719067601 attempt 1. Before longest-first
placement, shard 0 reserves 90 estimated seconds for its unchanged serial
source-policy/restore/academic-demo operator command (48.824 seconds in that
attempt). The current assignments contain 122/130/130/130/129/130 cases, with
approximately 322.6 estimated seconds per shard including the reserve. These are
estimates, not hosted passes. Runtime timing inputs, job counts, timeouts, the
111 runner-minute ceiling and Foundation requirements are unchanged. The counts
and estimates below describe the original layout. See the
[investigation and verification](../implementation/pr196-ci-scheduling.md).

Each shard receives its own runner, PostgreSQL, Dapr sidecar/placement/scheduler
and filesystem. Never run these mutable installation-level fixtures concurrently
inside one shared database. Each pytest item, including its longitudinal sequence
and parameter value, stays atomic. Module fixtures can be initialized separately
on different shards; all ordinary test bodies and assertions remain intact.

The planner uses deterministic longest-estimated-first placement with stable
SHA-256 tie ordering. Scheduling inputs are per-case module averages derived from
the retained JUnit artifacts and versioned in `scripts/ci-timings-v1.json`, with
run/revision/file digests. A conservative default assigns new tests too. There is
no historical allowlist that can omit new tests. Estimates are operational data,
not semantic evaluation criteria or evidence of passing a test.

Six current PostgreSQL assignments contain 125/133/126/127/126/126 cases; the three
Runtime assignments contain 60/50/69. Those are measured current collection counts,
not frozen expected counts: new current tests must also be assigned. Recurring
modules remain excluded from ordinary Runtime and execute once in their separate
job. Privileged source-policy/restore/academic-demo checks remain once on shard 0
with the same operator and independent witness protections. Browser runs once in
its dedicated job; the existing cohort witness is not split or simulated away.

## Evidence and final gate

Each shard uploads JUnit/logs and a content-only manifest with full collection,
selection and pytest phases. It records original environment skips as skips.
The manifest also pins PR head, tested merge revision, workflow run/attempt,
planner digest and timing-data digest. No provider key or raw application data is
included. Artifact names and manifest filenames include shard and attempt, so
successful siblings and failed/earlier attempts remain distinguishable.

The required gate first checks every group's GitHub result, including the new
browser group. It then downloads all nine partition manifests and verifies:

1. Head, tested revision, run and implementation/timing digests match.
2. All expected partitions exist and their full collections agree.
3. Selected cases match the deterministic assignment for this current collection.
4. Every selected case has complete, non-failed pytest phases, with explicit skips
   preserved and never counted as successful calls.
5. The union of selections equals the full current collection exactly once.

Partial reruns may reuse successful siblings from the same run/head, but a newer
failed receipt cannot be hidden by an older success. Every prior artifact remains
retained. Matrix fail-fast is disabled to collect independent diagnostics; failure
is never tolerated with `continue-on-error` or by the final gate.

## Validation and rollback

Unit checks use real tiny pytest subprocesses for all nine partitions, plus negative
cases for missing/duplicate tests, wrong source/run/digests, failed/missing/duplicate
phases and partial rerun history. Native Bash tests reject every unsuccessful or
unexpectedly skipped required group, including browser. Local collection confirms
763 PostgreSQL and 179 Runtime cases are fully assigned. YAML, Ruff, source typing,
full Python regression and the actual hosted run remain required evidence; hosted
elapsed time is recorded separately from estimates. Local final validation passed
Ruff/format (1715 files), mypy (320 source files), YAML/matrix checks, 4163 Windows
unit/evaluation-fixture/cloud tests (182 skips, 27 passing subtests), and 39 native
Linux partition/Bash gate checks. See the [implementation report](../implementation/teammate-demo-setup.md)
for commands and limits; hosted verification remains pending at this checkpoint.

Rollback restores the prior CI scheduling via a reviewed source change, preserving
historical reports/artifacts and all original tests. Do not drop heavy modules,
weaken assertion/privacy/publication checks, merge with missing receipts or convert
timeouts into success to meet the time target.
