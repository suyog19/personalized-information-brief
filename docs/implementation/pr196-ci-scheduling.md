# PR #196 Foundation scheduling correction

15 November 2026. CI-only correction based on `main`
`a2a8f8e0e01c0db971d510633b24692797cd2411`; #196 head
`2af1c750ed9ae537f174ed7a58465d25f6c7a855`, tested merge
`b0fef3ac3759376bb4a7611cf1fd7392a3a7a6ea`.

## Confirmed failure and evidence

[Run 43719067601](https://github.com/suyog19/personalized-information-brief/actions/runs/43719067601)
exhausted the eight-minute PostgreSQL shard-0 job limit in both attempts. Its
fourteen sibling verification jobs passed. No assertion failure is established.
The gate correctly rejected the cancelled required job in each attempt.

| Attempt / job | Ordinary PostgreSQL | Operator checks | Result |
| --- | --- | --- | --- |
| [1 / 132827055757](https://github.com/suyog19/personalized-information-brief/actions/runs/43719067601/job/132827055757) | 130 selected, 123 passed / 7 existing environment skips; 394.564s JUnit elapsed | 35 passed / zero skips; 48.824s JUnit elapsed | Job cancelled at deadline after pytest summary; ordinary receipt and both JUnit files retained |
| [2 / 132829629793](https://github.com/suyog19/personalized-information-brief/actions/runs/43719067601/job/132829629793) | Cancelled after the 55% progress line; no final JUnit or manifest | Not reached | Evidence artifact contains three Dapr startup logs; missing-manifest upload failed, as required |

Attempt 1 spent about 41 seconds before ordinary pytest and had about 49 seconds
left when the operator command started. The job lasted 487 seconds including
post-cancellation artifact upload/cleanup. Attempt 2 used about 47 seconds for
setup; its ordinary command consumed the remaining approximately 433 seconds.
The progress line batches many cases: it does not identify the case running at
cancellation. Retained Dapr logs show startup, not a demonstrated application
failure or the cause of the extra elapsed time. Do not infer a stuck test from
that progress percentage.

The scheduling defect has two observable parts:

- All six shards were assigned approximately 304.2 ordinary-test seconds, while
  shard 0 alone also ran an unbudgeted serial operator command. The planner
  initialized all six loads to zero.
- Module averages came from the earlier 763-case monolithic run 43608205733.
  Current attempt-1 ordinary JUnit elapsed times were
  394.564 / 180.031 / 265.426 / 408.530 / 263.069 / 363.905 seconds. Equal old
  estimates did not yield balanced actual work. Per-case variation within modules
  and runner performance variation remain; the evidence cannot isolate CPU, disk
  or database performance as a sole underlying cause.

No timeout increase or application fix is justified by this evidence.

## Before and after #195

`git diff f39fc8e a2a8f8e -- .github/workflows/checks.yml
scripts/ci_partition.py scripts/ci-timings-v1.json` is empty. #195 changed only
`test_snapshot_demo_journey.py` in the integration tree, adding three journey
parameter cases. They require the existing isolated demo fixture and complete-T0
environment; they were skipped in these ordinary shards. Collection increased
from 768 to 771, not by 130 expensive cases.

| Retained run | Collection | Shard-0 ordinary JUnit elapsed | Operator elapsed |
| --- | --- | --- | --- |
| [Original #196, 43717900624](https://github.com/suyog19/personalized-information-brief/actions/runs/43717900624) | 768 | 244.679s | 26.430s |
| [#195, 43717318345](https://github.com/suyog19/personalized-information-brief/actions/runs/43717318345) | 771 | 370.426s | 40.696s |
| Refreshed #196, attempt 1 | 771 | 394.564s | 48.824s |

The first two runs passed Foundation. The same post-#195 collection and planner
both passed and timed out on different runs. Test growth is not the primary
explanation; the existing scheduling margin was inadequate for observed variation.

## Minimal correction

1. Refresh the 102 PostgreSQL module averages from all six complete attempt-1
   JUnit files (771 cases). For each module use the sum of testcase `time` divided
   by its case count, rounded to three decimals and floored at 0.05 seconds.
   Preserve original provenance and Runtime estimates; keep the 10-second default
   for unknown modules. Record each source run, attempt, head/tested revision,
   artifact ID/name, relative JUnit path, SHA-256, case count and summed case time
   in `scripts/ci-timings-v1.json`.
2. Initialize PostgreSQL scheduling loads with `[90, 0, 0, 0, 0, 0]`. The reserve
   covers the observed 48.824-second operator command plus startup/teardown and
   performance margin. It is scheduling data inside the existing limit. Runtime
   overhead remains zero. Validate finite, nonnegative, correctly sized values.
3. Use this same overhead in execution selection and receipt verification.
   Preserve deterministic assignment, full current collection, explicit skips,
   exact-once phase checking, source/timing digests and partial-rerun rules.

The workflow file is unchanged: six PostgreSQL jobs, three Runtime jobs, the same
root operator command once on shard 0, and the same independent witness/restore,
recurring, browser, cohort and Foundation requirements. Peak parallelism remains
14; the configured Foundation maximum remains 111 runner-minutes. No new runner,
dependency, skip, retry, provider operation or successful receipt is introduced.

## Local verification and projection

Windows, Python 3.11.9, dedicated developer worktree, source imports explicitly
bound to that worktree. Focused partition/scope/cohort checks passed 56 tests with
21 existing Linux-only skips (native ACL/Bash checks).
The fixture exercises real tiny pytest subprocesses for all nine shards with the
actual reserve, then rejects tampered/missing/duplicate/failed phases and receipts
and checks retained partial reruns. It uses 72 synthetic PostgreSQL items so every
shard remains populated after reserving serial capacity; no application fixture
or frozen scenario changes.

Current 771-case assignment: 122 / 130 / 130 / 130 / 129 / 130; total estimated
loads approximately 322.6 seconds each, including shard 0's reserve. Runtime
selection is unchanged. Replaying recorded case times over this new assignment
gives the following maxima, with the full 90-second reserve added to shard 0:

| Historical timing set | Maximum projected load |
| --- | --- |
| Original #196 | 354.093s |
| #195 | 322.528s |
| Refreshed #196 attempt 1 | 360.111s |

These are scheduling projections, not new executions or receipts. They omit
runner bootstrap, pytest process/session overhead, repeated module fixture costs
and artifact cleanup. They are not a guarantee for a slow or unhealthy runner.

Final local checks:

```text
python -m pytest tests/unit/test_ci_partition.py tests/unit/test_ci_scope.py tests/unit/test_ci_cohort.py -q -p no:cacheprovider
56 passed, 21 existing Linux-only skips in 3.89s
python -m pytest tests/unit tests/evaluation tests/cloud -q -p no:cacheprovider
4233 passed, 182 existing platform/environment skips, 27 passing subtests in 130.53s
python -m ruff check .
PASS
python -m ruff format --check .
PASS, 1753 files
python -m mypy --platform linux
PASS, 327 source files
python scripts/check_onboarding_readiness.py
PASS (tracked paths and relative links; rerun after staging new report)
python -m pib.evaluation inspect-corpus --partition development
PASS, 34 scenarios; no Holdout inspection
git diff --check
PASS
```

The aggregate `python scripts/verify.py fast --part python` stopped at default
Windows mypy: 49 POSIX-attribute errors in seven unchanged source files. Its Ruff
steps passed; the Linux-target mypy invocation above passed. Python regression
was therefore run separately. This is not a native Linux execution or an
unqualified aggregate FAST pass. Local collection covers 771 PostgreSQL and 179
Runtime items, matching retained module counts; local pytest 9.1.1 and hosted
9.2.0 render three PostgreSQL parameter IDs differently. Each invocation plans
and verifies its own exact current IDs. Runtime selection remains unchanged.

Local native Linux permissions/Bash, database/Dapr and browser execution are not
claimed. Hosted verification is pending at this source checkpoint; the correction
PR records its exact-head run and outcome. A single normal ready-PR Foundation
cycle is within the existing 111-minute bound; onboarding has its unchanged
separate three-minute bound. No FULL dispatch or automatic retry.

## Remaining boundary

Historical failed attempts and their artifacts remain untouched. A success on the
correction PR does not satisfy #196's latest-head requirement: merge the reviewed
correction through normal protection, update #196 to include it, and require its
own fresh latest-head Foundation pass before considering merge. No merge is
performed by this investigation. Product & Platform review is recommended, with
Evidence & Independent Evaluation review of preserved receipt enforcement.
