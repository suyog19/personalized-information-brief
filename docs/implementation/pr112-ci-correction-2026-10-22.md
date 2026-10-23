# PR #112: disposable CI authentication and restart witness correction

Date: 22 October 2026. Base revision: `c296f99b65da69e9ee0d8c816b3f485e6bc1ebb8`.
Branch: `feat/admin-operator-provider-controls`. The initial correction was local;
the subsequent owner-authorized hosted verification is scoped below.

## Failure evidence and diagnosis

[Foundation run 39621109666, attempt 1](https://github.com/suyog19/personalized-information-brief/actions/runs/39621109666)
failed both integration and cohort jobs. The original artifacts and failed-job log
were downloaded unchanged into ignored `.local/pr112-ci/run-39621109666/`.
The local `hosted-evidence-sha256.json` inventories all 168 preserved files.
GitHub's archive digests are:

| Artifact | ID | SHA-256 |
| --- | --- | --- |
| cohort-evidence-39621109666-1 | 12355181868 | a8195ab3c3af7b7ca51e720cadd7232a5ac4a5d7ac9e74d23fffb840e561caf4 |
| runtime-evidence-39621109666-1 | 12355239759 | 2710759f2dfb2a6cbe091dfb58512645bf8e2287ec72af228af7b6d72001df56 |

The integration log reports password authentication failure for `pii_app` in all
18 new privilege tests. `scripts/start_runtime_tests.sh` created that role with
`NOLOGIN` and no password. The tests deliberately make real application-role
connections using the disposable database password, consistent with DEV bootstrap.
After correcting login alone, local verification exposed a second fixture gap:
the negative `pg_has_role(..., 'pii_migrator', 'MEMBER')` assertion references a
role absent from the vanilla CI cluster. That first local result (17 passed,
1 failed) and its JUnit remain preserved as `auth-first.*`.

The hosted cohort artifact records eight successful journeys and 64 interactions.
Restart setup and teardown passed; the test call failed in **0.11238381 seconds**.
The XML deliberately omits the exception. Its timing does not prove the failing
line: the test call began about 0.161 seconds after `worker_ready`, which only
records return from worker startup, not an HTTP-listener readiness guarantee.
The historical hosted exception cannot be recovered from this artifact.

A local replay of the original health loop, with only content-free stage
instrumentation, isolated the failure to **readiness**, raising
`httpx.ConnectError` on the initial request before any persisted-state read.
Evidence loading and database-client construction passed. A separately labeled
warm invocation of the unchanged witness passed all eight owners' persisted
tracking, knowledge, research status, conversation digest and foreign-owner 404
assertions. It does not replace the failed immediate invocation. This establishes
the local startup race and supports that explanation for the hosted failure;
it is not retrospective proof of the suppressed hosted exception.

The original `/healthz` request is also a poor TEST readiness witness: the TEST
surface serves the SPA fallback there. The existing `/__test/identity` endpoint
is the Compose healthcheck and identifies the exact owned runner.

## Minimal correction

- Disposable CI creates `pii_app` with LOGIN, the existing public synthetic
  password, and explicit NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOREPLICATION and
  NOBYPASSRLS. Bootstrap/migrations continue to control all table/column grants.
- A restricted NOLOGIN `pii_migrator` role exists solely as the DEV-named target
  of negative membership assertions, with no memberships or added grants.
  CI migrations still use their existing `postgres` principal; this fixture does
  not claim to reproduce DEV migrator ownership.
- The restart witness polls `/__test/identity` within one 50-second deadline,
  retrying only connection errors, HTTP timeouts and non-200 readiness responses.
  It requires the exact manifest project and application ID before reading owners.
- Every original persisted-state and cross-owner assertion remains, with no
  post-readiness retries. A `finally` closes the database after failures as well
  as success. Bounded observer events record fixed stage names, outcomes and
  exception categories, without messages, bearer values, DSNs, payloads or traces.

No production authentication, Provider Administration functionality, migration,
financial model, canonical contract, IAM permission or semantic behavior changed.
The original privilege assertion file is unchanged.

## Local verification

All commands use the worktree's Python 3.11 `.venv` and unpaid TEST fixtures.
Command logs and JUnit are retained under ignored `.local/pr112-ci/`.

| Verification | Result |
| --- | --- |
| Baseline focused cohort/lifecycle unit tests | 83 passed, 5 POSIX-only skips on Windows |
| Focused tests including `tests/unit/test_cohort_restart.py` | 105 passed, same 5 skips |
| Independent reviewer's restart regressions | 22 passed; no blocking findings |
| `python -m pytest tests/integration/test_provider_administration_privileges.py -q` | 18 passed after both fixture corrections |
| Real TCP/SCRAM login, wrong-password rejection, restricted flags and non-membership | Passed |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | 1,363 files already formatted |
| `python -m mypy` | Passed, 255 source files |
| `python -m pytest tests/unit tests/evaluation -q` | 2,593 passed, 5 POSIX-only skips, 9 warnings |
| `npm run build` | Passed, including TypeScript |
| `npm test -- --run` | 140 passed across 11 files |
| Original-loop immediate restart diagnostic | Failed at readiness with connection category |
| Original-loop warmed persisted-state diagnostic | Passed, all eight owners |
| Fresh corrected full cohort and browser | 8 journeys, 64 interactions, 1 restart and 2 browser tests passed; no skips |

The corrected run is `a96e8065c6534ff58f6d01cf25a8b4b8`, with consumed source-context
SHA-256 `ec0c25a9723882923e96e53e03af8ed0e330d6183cf39167c047b3fe478bf23f`.
The original `require_native`, `require_sessions` and `require_browser` gates
accepted its exact selectors, phases, counts and outcomes. Journey calls totaled
277.052 seconds; both browser tests completed in 2.642 seconds. Every restart
stage passed, including exact runner identity and all eight retained owners.
`corrected-cohort-summary.json`, phase/JUnit files, fingerprints and local run
archives remain under `.local/pr112-ci/`; no payloads are copied into this report.

The first local full cohort's host Docker-exec deadline elapsed at 420 seconds.
Its container pytest process subsequently completed all eight journeys successfully.
The manifest retains **TIMEOUT**. Its immediate and warmed restart diagnostics
have separate phase/JUnit files and are not Foundation acceptances.
The fresh corrected cohort uses a documented local-only 900-second host deadline;
the tracked CI deadline remains unchanged.

The local Docker daemon had exhausted automatic network pools. Two failed setup
attempts are retained. Local-only replay scripts select verified non-overlapping
explicit subnets and recompute the generated Compose digest while retaining
ownership, private networks, immutable resource IDs and source fingerprints.
No shared or unrelated network was removed. User-authorized cleanup removed
134 unrelated containers and 157 unrelated image IDs; unrelated volumes remain.
After evidence retention, the 13 exercise containers, four owned disposable
volumes and two exercise image IDs were also removed. No containers remain;
six prerequisite image IDs remain available for this exercise. Source-context
and evidence archives have separate SHA-256 receipts.

Independent agent review covered the final code, role restrictions, exact owner
identity, every persistence assertion, retry scope and secret-safe diagnostics.
It found no blocking issues and independently ran the 22 new regressions.

## Initial remaining verification and hosted decision

Native Linux ACL lifecycle coverage and the complete hosted Foundation orchestration
have not been rerun. Other PostgreSQL/Dapr failure-injection suites were not rerun
locally for this test-harness-only correction. No paid model/provider calls, workflow
dispatches, CI reruns, pushes, PR creation or merge were performed.

A new hosted cycle is necessary eventually to satisfy the latest-head Foundation
gate and exercise the unchanged Linux CI deadlines, native ACLs and browser path.
Local results alone do not make PR #112 green. That cycle requires a later
authorized push; it was explicitly excluded from this task.

## Owner-authorized latest-head verification

On 22 October 2026, the owner approved an additional **USD 0.40** for exactly one
latest-head PR verification cycle. Authorization covers committing the reviewed
six-file correction and this report on the existing branch, one non-force push
to existing PR #112 targeting `sj-integrated`, and inspecting its normal triggered
workflows. It does not authorize a rerun, dispatch, paid model/search call,
additional cleanup or merge. A failed cycle must retain evidence and stop.

Preflight confirms the three reviewed code-file SHA-256 values still match the
independent review receipt. Production source, migrations and the original
privilege assertion file are unchanged from `c296f99`. The only expected triggered
workflows are Foundation and Onboarding, as in the original run.

All seven expected jobs use `ubuntu-latest`. Their configured timeout sum is
55 runner-minutes. At the [published Linux x64 rate](https://docs.github.com/en/billing/reference/actions-runner-pricing)
of USD 0.006/minute, that is USD 0.330. A conservative additional rounded minute
per job yields 62 minutes / USD 0.372, leaving USD 0.028 for storage or accounting
margin. Monitoring records rounded elapsed job minutes and preserves exposure;
it does not claim an invoice or assume that included minutes reduce the charge.

The final HEAD, workflow IDs, actual results/skips, job durations, artifact hashes
and estimated expenditure will be retained in ignored
`.local/pr112-ci/latest-head-verification/` and reported to the owner. That result
record is not pushed, avoiding a second CI cycle. This report does not predeclare
the hosted result or grant merge approval.
