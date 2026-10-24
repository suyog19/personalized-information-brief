# PR #125 minimal CI integration partition

Local-only CI organization change from `0d0098f517590180644a206b6e9c561886942e37`.
The final revision is the commit containing this report, supplied in the handoff.
The CI partition revealed one independently confirmed production privacy false
positive, corrected under the task's reported-new-defect exception below. Product
test behavior, schema, migration, provider and switch semantics remain unchanged. Historical evidence remains unchanged.

## Why three jobs

The complete previous local command passed 626 tests with one expected opt-in skip
in 2,297.50 seconds. Its 627-case population is preserved. PostgreSQL integration
accounted for 1,043.115 seconds; Runtime for 1,243.707 seconds. The two recurring
Runtime modules account for five cases / 259.370 seconds, leaving 151 Runtime
cases / 984.337 seconds before browser setup and regression.

The retained exact-head hosted run 40091956857 used 48 seconds for checkout,
Python/dependency and PostgreSQL/Dapr setup, then its pytest step was cancelled
after 1,763 seconds. Browser preparation was never reached in that failed run.
Those observations support three explicit jobs, without a sharding framework.

## Workflow and coverage

- `postgres-integration`: `python -m pytest tests/integration`.
- `durable-runtime`: `python -m pytest tests/runtime` with explicit `--ignore`
  options for `test_recurring_fulfilment_workflow.py` and
  `test_admin_recurring_workflow.py`; then browser preparation and the unchanged
  regression, including explicit synthetic-consent opt-in and readiness check.
- `recurring-runtime`: those two recurring Runtime modules, including the Admin
  OFF/restart/ON/no-duplicate/no-backlog control.

Each hosted job uses Python 3.11, the existing startup helper and a separate
hosted VM with its own actual PostgreSQL, Dapr processes and state. Identical
localhost ports/container names are private to each VM. No setup is repeated
inside a job. All three retain their 30-minute limit. JUnit and worker/Dapr logs
have separate artifact names, uploaded with `always()`; cleanup also uses
`always()`. Pytest failures remain fatal. No continue-on-error or gate bypass exists.

Foundation directly depends on all three partitions and the separate cohort.
Each selected result must equal success; failure, cancellation, timeout and
unexpected skip cannot produce a green gate. When integration is unselected,
all four results must equal skipped. Scope, FAST Python/web, eight-user cohort,
Onboarding, workflow permissions/triggers and concurrency remain unchanged.
Browser regression and consent commands remain mandatory in
Runtime; they were not duplicated into the other partitions. Preparation adds a
repository-local system-site-packages venv for the Admin browser fixture, which
launches .venv/bin/python. The old global pip installation did not create that
path; this reuses installed dependencies without another pip installation.

## Local verification and evidence

The [versioned evidence manifest](evidence/epic117-pr125-ci-partition-v0.1.json)
records exact population digests, results, timings, commands and artifact hashes.
Each partition was executed independently against a new labelled PostgreSQL 17
container and fresh Dapr placement/scheduler/sidecar processes with a new scheduler
data directory, using the existing isolated Python 3.11 TEST image. Runs were
sequential to avoid competing Dapr endpoints. The 627 integration/runtime test sources remain unchanged
from the previous full green suite; the privacy correction has separate unit and
fresh Runtime evidence.

Local provisioning uses Dapr state tables in public and application tables in pii
within each fresh TEST database. The unchanged hosted helper separates Dapr's pib
and the application's pib_runtime_tests databases. The local runs establish fresh
partition isolation, not byte-for-byte replay of hosted provisioning.

Private raw logs, JUnit, collections and worker logs are retained under
local-dev-private/epic117-integration-remediation/ci-partition. Original failure
logs, hashes and acceptance records were not rewritten. Only task-owned resources
were started/stopped; owner DEV resources and unrelated Atlas work were untouched.

## Results, timing and budget

The successful partition JUnit identities match the previous full suite exactly:
**627 collected / 626 PASS / one expected opt-in SKIP / zero failures, errors or
unknown outcomes**, with no duplicate or omitted case. PostgreSQL evidence predates
the narrow privacy correction and is reused with that attribution; fresh Runtime,
recurring, deterministic guard replay and privacy-unit results cover the correction.
Independent review accepted this reuse rather than repeating the 19-minute SQL matrix.

| Local partition | Cases and result | Pytest time | Setup + collection + process wall |
|---|---|---:|---:|
| PostgreSQL integration | 470 PASS / 1 SKIP | 19m21.28s | 19m38.15s |
| Runtime excluding recurring | 151 PASS | 13m19.23s | 13m29.02s |
| Recurring fulfilment and Admin control | 5 PASS | 3m12.14s | 3m23.86s |

The sole Python skip is
`tests/integration/test_developer_stack.py::test_developer_stack_login_owner_isolation_and_zero_paid_configuration`,
which requires its existing explicit isolated-launcher opt-in. All 27 former failures
and 11 formerly unfinished identities remain in the reconciled passing population.

Browser regression passed **26 tests / four expected opt-in skips / zero failures
or flakes**, 45.19s reported / 46.54s process wall, using two workers and bundled
Chromium. The real nine-switch Admin UI/API/PostgreSQL case and normal HTTP,
PostgreSQL/Dapr synthetic-consent journey both PASS. The four unchanged opt-ins are
capability-behavior-local, final-brief-local, encrypted-store provider credentials
and research-local; their dedicated servers were not enabled. This does not imply
new acceptance for those dedicated fixtures.

Measured browser preparation: npm ci 7.77s, frontend build 5.58s, Playwright Chromium
and system dependencies 160.36s, totaling 173.71s. Venv creation/tool extraction and
tracked-file copying precede these command timers. Browser checks used another fresh
TEST stack, adding 58.18s total including stack startup and consent-server readiness.
Runtime plus browser measured active components total about 17m21s, plus the small
untimed venv/copy preparation; these were separate local phases, not a measured
continuous hosted job. The auxiliary fresh browser stack makes this conservative
for the workflow's shared Runtime/browser stack. Local binaries/images were cached;
hosted checkout, Python/pip and downloads are included in the forecast below.

| Linux CI job estimate | Expected duration | Headroom below 30m |
|---|---:|---:|
| PostgreSQL | 20-23m | 7-10m |
| Runtime followed by browser | 20-24m | 6-10m |
| Recurring | 6-8m | 22-24m |

Keep the existing 30-minute limits. Three partitions reserve browser cold-start
margin and isolate the historically slow recurring journeys. The existing startup
helper runs once in each VM; the forecast includes three setup rounds and rounds
each job separately. Prior jobs total 14 rounded minutes: scope 8s, FAST web 42s,
FAST Python 115s, cohort 459s, gate 3s and Onboarding 17s. Overall planning is
**60-70 rounded Linux runner-minutes / USD 0.44-0.50**, including USD 0.08 conservative
artifact/cache/storage allowance, at the published
[USD 0.006 Linux planning rate](https://docs.github.com/en/billing/reference/actions-runner-pricing).
Parallelism does not imply lower total runner-minute charges.

Propose **80 rounded Linux runner-minutes / USD 0.60 maximum** for one subsequent
normal Foundation/Onboarding cycle, without automatic reruns, dispatch, FULL or merge.
80 x 0.006 + 0.08 = USD 0.56, leaving USD 0.04 additional reserve. This exceeds the
previous cycle's ceiling and requires fresh owner exact-head/budget authorization.
No hosted expenditure occurred in this local task. Hosted performance remains an
estimate until that separately authorized cycle; cold caches/network and real runner
variation remain risks.

Complete Windows FAST Python: **2,917 PASS / 67 SKIP / 10 warnings in 125.28s**.
The skips comprise the prior 51 platform cases plus 16 new Linux Bash-gate cases;
all 16 were executed on Linux. Linux focused checks: **58 PASS in 3.53s** (16 actual
gate cases / 32 selected-unselected Bash executions and 42 privacy cases).
Ruff check/format and mypy (274 source files) PASS. Actionlint 1.7.12 PASS; external
shellcheck/pyflakes were unavailable and disabled, with all workflow run blocks
independently checked using bash -n. Registry remains VALID, zero errors / 33 unchanged
warnings. Final onboarding PASS: 4,823 tracked paths, 1,800 relative links, six reviewed
non-secret patterns and 40 copied-source links. Staged whitespace check PASS.

Warnings retained: the ten existing Python/Dapr/Pydantic/JUnit warnings; npm's
esbuild install-script allowScripts notice despite successful build and zero reported
vulnerabilities; Vite mock-UI proxy ECONNREFUSED messages for unserved port 8123.
The mandatory real HTTP consent/Admin cases use their isolated fixture ports and pass.
FAST web and the separate cohort wiring remain unchanged; prior green receipts retain
their original revisions and were not relabelled as new exact-head executions.

Independent read-only review covered selectors/population, fail/cancel/skip gating,
resource isolation, timing/cost, evidence preservation and the new privacy correction:
**zero Critical/Major findings**. No human GitHub approval is implied.

## Changed files

Only checks.yml, its existing CI gate unit module, CI execution policy, this report
and manifest, plus the narrow research_privacy.py correction and its existing privacy
unit module changed. Exact seven-path inventory is in the manifest. No SQL, migration,
dependency metadata, frontend code, unrelated Atlas or CI trigger/permission change.

## Newly established privacy defect

The first independent Runtime run completed **150 PASS / 1 FAIL in 846.53s**.
The unsupported-certainty platform-policy case failed with
RESEARCH_EVENT_PRIVACY_DENIED before its independent evaluation. Read-only diagnosis
of the retained TEST operation proved the rejected leaf was selection_operation_ref.
Runtime generates it as specialization: plus a 64-character SHA-256. That field was
missing technical-reference handling, so card-like digits inside a hash were scanned
as prose. The exact retained value was rejected in this field and accepted as the
existing operation_ref type. Only its SHA-256, shape and diagnostic field are
reported; raw records remain in private TEST evidence.

The defect was reported to the owner before correction under this task's explicit
new-defect exception. The narrow production change recognizes only a complete
specialization:[a-f0-9]{64} in selection_operation_ref. It adds no blanket exemption
for arbitrary text or other fields. Literal cards, credential assignments, prose,
URLs and malformed references remain scanned. Existing receipt validation,
independent publication vetoes, IAM, privacy, consent, source and funding checks
remain intact. A generic existing Luhn-triggering HASH fixture (not a run identifier)
provides the regression and negative cases; all 42 privacy-unit cases pass.
Independent security review reported zero Critical/Major findings.

The initial failed Runtime run and the interrupted recurring attempt (two passes
before stopping for a consistent post-fix run) remain preserved. Fresh post-fix
Runtime and recurring results are separately recorded, not substituted into the
original failure evidence. The PostgreSQL result remains attributed to its actual
pre-fix source; the complete 627-case identity population is unchanged.

## Acceptance and authorization

This is engineering execution evidence, not full semantic acceptance. Experimental
Attention remains quarantined; Feedback effectiveness remains unproven. Privacy,
consent, IAM, source rights, financial checks and independent evaluation remain.
Independent agent review is not human GitHub approval.

No push, PR update, hosted CI/rerun, paid provider/model call or merge was performed.
A further hosted cycle needs separate exact-head authorization and a fresh budget.

All six newly created labelled TEST PostgreSQL containers and the task test
container were stopped after evidence capture. Their data, volumes and logs remain
retained; owner DEV resources were not stopped or modified.
