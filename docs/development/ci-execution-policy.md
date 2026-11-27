# CI execution policy

PIB supports **Python 3.11 only** in project metadata, Docker, local verification
and GitHub Actions. Future Python upgrades require a separate evaluation and
owner decision. Historical reports of other Python versions remain evidence,
not current verification requirements.

## Verification profiles

| Profile | Verification | Trigger |
| --- | --- | --- |
| FAST | Ruff lint/format, mypy, unit and deterministic evaluation tests, Development corpus inspection; Vitest and TypeScript/Vite build | Relevant ready PRs; explicit FAST dispatch |
| INTEGRATION | Real PostgreSQL/Dapr, all integration/runtime tests including IAM/privacy/publication/research fences and A1–A14 failure injection; browser regression and synthetic consent once | Relevant ready PRs; explicit INTEGRATION dispatch |
| FULL | FAST + INTEGRATION + one sdist/wheel packaging build, all on Python 3.11 | Explicit FULL workflow_dispatch only |

The profiles compose within one run: unit/evaluation tests belong to FAST,
integration/runtime tests belong to INTEGRATION, and packaging belongs to FULL.
FULL does not repeat FAST or INTEGRATION. Hosted INTEGRATION uses six required
PostgreSQL shards (`tests/integration`), three Runtime shards (`tests/runtime`,
excluding `test_recurring_fulfilment_workflow.py` and `test_admin_recurring_workflow.py`),
and separate recurring, browser/consent and cohort jobs. Integration and FAST start
independently after scope selection. Foundation requires every selected group to
succeed; faster scheduling does not waive FAST, review or publication checks.
Each integration job starts its own disposable PostgreSQL and real Dapr stack.
The shared hosted startup script selects a free loopback port, retries if Docker
encounters a bind collision, and passes the port to both the test client and Dapr.
The explicit binding keeps the same port when a Runtime test restarts PostgreSQL.
Tests remain sequential within a stack; individual parameterized cases are atomic.
Cancellation, timeout or an unexpected job skip cannot satisfy Foundation.
Environment-gated browser fixtures
retain their existing prerequisites; synthetic consent is explicitly enabled in
hosted INTEGRATION/FULL. The separate research-local browser fixture still
requires its dedicated unpaid setup and is not claimed as coverage when skipped.

The Runtime and separate browser jobs use Ubuntu 24.04, matching the cohort's
supported browser host. The browser job installs lock-selected Chromium without
reinstalling OS libraries and runs the existing launch/render smoke with native
dependency validation. Missing browser dependencies still fail closed.

`scripts/ci_partition.py` collects all current tests and assigns them deterministically
using versioned historical timing estimates, including cases absent from those
estimates. Timing affects scheduling only. Every shard records its complete
collection, selected cases, execution phases, head/tested revision, run/attempt and
planner/timing digests. Foundation verifies the nine receipts: full collections must
agree, assignments must match, and every collected case must appear exactly once.
Missing, duplicate, failed or foreign receipts fail the gate. Explicit pytest
environment skips remain visible; no skipped case is represented as a passed call.
Successful partial reruns use the latest receipt for that shard while retaining
prior attempts and successful sibling receipts from the same head/run.

The privileged source-policy/restore and academic-demo operator partition runs
once in PostgreSQL shard 0, after its ordinary cases. The recurring modules and
the cohort's 8 journeys/64 sessions/restart/2-browser checks remain intact. No
test, fixture assertion, frozen corpus, acceptance rule or provider authorization
is removed or weakened. See the [ten-minute target design](ci-ten-minute-target-v0.1.md).

The planner reserves 90 estimated seconds on PostgreSQL shard 0 for that serial
operator command before assigning ordinary cases. PostgreSQL module averages were
refreshed from the complete JUnit files in run 43719067601 attempt 1; original
timing provenance remains retained. Execution and receipt verification use the
same reserve and timing digest. The reserve only affects test assignment. See the
[PR #196 scheduling investigation](../implementation/pr196-ci-scheduling.md).

## Routing and required checks

The workflow itself has no path filter. `scripts/ci_scope.py` routes jobs using
the complete base-to-head PR diff, including deleted files and both sides of
renames. Ordinary Markdown/image documentation gets scope + gate only; the
separate onboarding repository-integrity workflow checks tracked links/content.
Contracts, architecture, security, all backend source/tests, schemas, prompts,
migrations, dependencies, infra, scripts, workflow changes and unknown paths
receive both FAST jobs and complete INTEGRATION. Frontend-only changes receive
FAST web plus complete INTEGRATION, including the actual PostgreSQL/Dapr consent
boundary. This intentionally conservative policy avoids dropping shared-boundary
tests. Narrower routing needs dependency/coverage evidence.

Require **Foundation gate** on the latest PR head. It runs with `always()`,
rejects drafts, routing failures, cancelled/failed/missing selected jobs and
unexpected skips. Do not independently require conditional integration partition jobs or old removed
matrix checks. Fast job display names are preserved. As observed on 14 October
2026, GitHub returned “Branch not protected” for main and sj-integrated and no
repository rulesets; this change does not alter IAM or branch protection.
Owners must configure/review the required check and review policy
before merge. Require the PR branch to be up to date with its target before
merging, so the tested PR merge tree matches the integration result. Disallow
direct pushes by policy/protection. A future merge queue needs an explicitly
budgeted merge_group trigger; none is configured or added here. Unrelated
path-filtered workflows must not be globally required.

Draft events run only scope/gate (gate fails deliberately, so a draft is not
merge-authorized); readiness launches verification. There are no Foundation push
triggers, including after merge. Manual dispatch is separate from PR concurrency;
avoid dispatching alongside an active PR run. Explicit FULL requires a separately
approved hosted budget. Cancellation supersedes old runs for the same PR/event;
timeouts are 2 minutes for scope/gate, 5 for each FAST job, 15 for each PostgreSQL
or Dapr Runtime shard, 8 for recurring and browser jobs, and 12 for the cohort.
The PostgreSQL and Runtime job limits cover setup, tests, evidence upload and
cleanup. Test selection and application Runtime limits are independent of these settings.
The normal scheduling target remains ten minutes; runner queueing and variable cold starts prevent a
hard wall-clock guarantee. Peak Foundation parallelism is 14 standard Linux jobs.
Its configured maximum is now 177 runner-minutes:
`2+5+5+6*15+3*15+8+8+12+2`. This is a worst-case ceiling, not a prediction
of billed time. These bounds do not authorize paid model calls, bigger runners,
FULL dispatch or new provider spending.
Onboarding has cancellation, read-only permission and a 3-minute timeout.

## Local interface

The pinned Dapr TEST bootstrap first downloads the official release URLs. If
acquisition fails, it may use the same stable v1.18.4 release's official GitHub
asset API, validating exact tag/name/origin without new credentials. Mandatory
SHA-256 verification still precedes extraction; mismatches fail without fallback.
This changes transport recovery only, not versions, job selection or gates.

Linux FAST on an unprivileged host runs cloud-state and UID/GID ownership tests
through a required isolated-root partition using `scripts/verify_root_permissions.py`.
The same unchanged test modules run as actual root with CHOWN/SETUID/SETGID/DAC_OVERRIDE/
FOWNER capabilities, no network, read-only checkout/root filesystem and disposable
tmpfs. The normal host partition excludes precisely those modules to avoid duplicate
execution; either partition failure fails FAST. A root host runs all modules directly.
Docker is therefore a Linux non-root FAST prerequisite. No ownership check is mocked,
skipped or bypassed to accommodate hosted runners, and Foundation/timeouts are unchanged.

Install dependencies once in a Python 3.11 venv and run `npm ci` in `pib-app/`.
Install the local browser/channel per Playwright configuration. Then:

```powershell
python scripts/verify.py fast
python scripts/verify.py integration
python scripts/verify.py full
```

FAST also accepts `--part python` or `--part web`. INTEGRATION expects an explicitly
enabled disposable PostgreSQL/Dapr environment (`PIB_TEST_POSTGRES_DSN`,
`PIB_TEST_DAPR=1`, `PIB_TEST_POSTGRES_CONTAINER`, and the Dapr sidecar endpoints).
The selected disposable container is required by the fresh/upgrade migration
witness even for INTEGRATION; the standard startup script labels it as TEST-owned.
FULL additionally requires `PIB_TEST_DAPRD` and `PIB_TEST_DAPRD_PID` for
database/sidecar failure injection. Never point these at a shared DEV database.
Both integration profiles build the UI and manage the existing
`tests.standard_local_server` synthetic consent fixture; port 18145 must be free.
No model/provider credentials are needed or inherited into disposable runners.

For Windows developers, the existing helper remains available:
`./scripts/test-local-dev.ps1 -FullRuntime -TestDatabase pii_ci_tests`.
Rebuild its image with Python 3.11 first, or supply `-TestImage` with a separately
built 3.11 image. This helper's restricted subset does not enable owned-process
A12/A13 injection or the browser fixture; record those skips. The complete Linux
setup uses `bash scripts/start_runtime_tests.sh` with the workflow's explicit
disposable environment and then the profiles above. For local runs, set both
PostgreSQL DSNs to port 55432. Export the sidecar PID from
`PIB_TEST_DAPRD_PID_FILE` before FULL. Cleanup only the containers/processes you
created. The script supports an independently named test PostgreSQL container.

## Hosted cost control

No workflow-generated commits, write permissions or post-merge Foundation run.
Pip/npm downloads and Playwright binaries are cached; OS browser dependencies
remain installed and browser regression runs once. The UI must be built in the
integration workspace for its real consent server, so that second workspace
build is intentional; no package rebuild occurs there. Runtime evidence is
retained on success/failure with the repository's existing artifact retention;
worker logs are included to diagnose unresolved failures. Cache/artifact storage
can incur separate charges.

See [CI optimization assessment](ci-cost-and-speed-assessment-2026-10-14.md) for
observations, projections, local evidence and the initial paid-run approval plan.

## Required eight-user cohort witness

Issue #99 uses a separate twelve-minute `cohort` job whenever INTEGRATION is selected.
It uses `python -m scripts.ci_cohort`, the existing isolated TEST launcher, Linux
ACL prerequisites, pinned Dapr TEST images and the cohort Playwright configuration
with bundled Chromium. Foundation requires its success alongside existing jobs.
Exact 8 journey cases, 64 sessions, 1 restart case and 2 browser cases must pass
without skips; absence is a failure. Existing integration/browser checks remain.
See the [approved wiring and evidence boundaries](../quality/issue99-hosted-ci-wiring-v1.md).
This does not authorize automatic reruns, FULL or any paid semantic work.

The disposable integration application role must authenticate with the synthetic
TEST database password and retain its non-owner, non-privileged restrictions.
The cohort restart witness waits within a bounded startup deadline for the exact
owned `/__test/identity`; persisted-state and foreign-owner assertions run once.
Content-free stage/category diagnostics preserve failure localization without
publishing exception text or payloads. See the
[PR #112 CI correction and evidence](../implementation/pr112-ci-correction-2026-10-22.md).


## Owner-approved collaboration policy, 26 October 2026

`main` now has active branch protection: changes must arrive through a PR,
including for administrators; the Foundation gate is required with an up-to-date
branch. Required approving reviews are zero; code-owner and last-push approval
requirements are disabled. Force pushes and branch deletion are disabled.
Four collaborators have write access or higher; @Numinus1 has a pending write-access
invitation. After accepting, all five may merge eligible PRs.
Independent and cross-capability review remain recommended, rather than a mandatory
merge gate. `.github/CODEOWNERS` requests all five collaborators for ready PRs;
GitHub excludes the PR author. This supersedes the earlier unprotected-state
observation and mandatory independent-review policy above.

Historically, two 3 November integration attempts made normal assertion-passing
progress but exhausted the former seven-minute aggregate step before full
restart/browser evidence; its limit was then raised to ten minutes within a
15-minute job. The 14 November parallel layout reduced the aggregate limit to
eight minutes in a nine-minute job. On 20 November the cohort verified all required
cases in 7m 49s, then reached that step limit during owned TEST resource teardown.
The aggregate step now has ten minutes in a twelve-minute job. It covers stack
startup, journeys, restart, browser checks and teardown. Child test-run (420
seconds), browser and readiness deadlines still apply, along with the required
selectors, no-skip enforcement and Foundation gate.
