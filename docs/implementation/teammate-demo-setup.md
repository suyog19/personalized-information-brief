# Teammate demo setup: implementation and verification

14 November 2026. Working branch: `feat/cross-platform-demo-setup`, based on
latest fetched main `3b6c2fa4d66370262f922b30914f546a7c3e504f`. This report records
local verification before PR publication. Source publication does not authorize
merge, deployment or paid acceptance. Main already contains Academic Demo Mode (#184).
The new bootstrap/download interface becomes available from main after merge.

## Scope and architecture

`pib-local.py` is a downloadable standard-library bootstrap for Windows, macOS
and Linux. It manages an installation directory with `installation.json`, a stable
OS `operation.lock` and a separate `source/` Git checkout. Fresh setup selects the
remote main branch unless explicitly overridden, pins its resolved commit and
delegates to the existing `dev.py up --demo` and protected initializer.

The bootstrap owns prerequisites, Git selection/cleanliness, initial port choices,
source/build metadata and readiness presentation. Existing application services
own demo defaults, encrypted secrets, knowledge authority, fixed funding and source
enrollment. The serving process retains read-only source-witness access. No model
semantics, Agent/Runtime boundary, independent publication authority, IAM policy,
consent, retention, migration or dependency is changed.

`dev.py` exposes initial retained web/API ports and an operator-only preparation
function for explicit source updates under the existing installation lock.
`demo_setup --check-only/--check-idle` verify retained stores without initializing
them. The idle check reuses the existing capacity-upgrade SQL fence; updates stop
web/runtime before the final check and preserve unresolved accounting. Source
replacement also holds the launcher lock, preventing direct launcher mutations
during checkout. A bootstrap-level lock covers the whole operation and serializes
separate setup processes. Interrupted source replacement remains blocked.

`developer_secrets --summary` returns only OpenAI credential presence. Calling its
existing `main()` from the runtime still ignores unrelated process arguments.
Neither diagnostics nor storing a key validates it through a provider call.

Windows uses argument arrays, native byte-range locks, explicit exclusive port
binding and Python 3.11 reparse-point checks. POSIX uses flock and symlink checks.
Managed Git configuration disables autocrlf locally so Linux bind-mounted scripts
retain repository line endings on Windows; global Git settings are untouched.
macOS uses the existing pinned Linux amd64 containers, including Docker Desktop
emulation on Apple Silicon. No native ARM image or Mac-specific service is added.

Architecture challenge: author self-review against the scenarios below; no claim
of independent review. Product & Platform is the primary review lane. Cross-lane
review of retained authority, financial/source diagnostics and update fences is
recommended. Existing five lanes and Foundation requirements remain intact.

## Requirements and evidence matrix

| Requirement/scenario | Observable behavior | Evidence |
| --- | --- | --- |
| No branch supplied; command invoked inside feature checkout | Fetch exact remote main, ignore caller's branch | Real local Git unit fixture; fresh Docker witness |
| Explicit/missing/invalid branch | Exact selection or refusal; no fallback | Real local Git unit fixtures |
| Spaces in paths, Windows process invocation | Successful source setup and Docker lifecycle | Windows native Git fixtures and Docker witness |
| Repeated setup | Keep revision/settings; verify existing authority | Unit fixture and repeated actual setup |
| First startup with no key | Healthy application; report required key; no dispatch | Fresh actual application and empty model ledger |
| Stored credential and owner consent | Preserve encrypted records/controls after restart | Actual HTTP administration/knowledge routes and byte snapshots |
| Port conflict | Refuse; do not stop another process | Real listening-socket unit test; dedicated integration ports |
| Competing setup processes | Native lock excludes competitor and releases afterward | Windows and Linux real-process tests |
| Wrong directory, modified checkout/origin, changed branch | Preserve files and refuse adoption/replacement | Unit fixtures |
| Missing/partial protected authority | Never reconstruct/refill | Existing demo regressions plus new read-only diagnostic tests |
| Source update | Require clean fast-forward history, stop serving, verify idle, rebuild | Unit ordering/refusal tests; actual new-commit Docker update |
| Accounting/authority across setup, stop/start, update | Exact retained bytes; zero calls | SHA-256 snapshots of four protected volume trees and empty ledger assertion |
| POSIX filesystem behavior | Native flock/symlink and operator/credential checks pass | Linux disposable verification container |
| macOS Intel/Apple Silicon | Shared POSIX implementation; real host acceptance pending | No Mac hardware was available; not claimed as observed |

## Commands and results

All Python host checks used `.venv-ci/Scripts/python.exe` (Python 3.11.9).
Native Windows subprocess tests ran outside the restricted tool sandbox because
it denied named-pipe/Git child-process access. This did not grant provider or
deployment authority.

| Command/check | Result |
| --- | --- |
| `python -m ruff check .` | Passed |
| `python -m ruff format --check .` | Passed: 1711 Python files |
| `python -m mypy --platform linux src` | Passed: 320 source files |
| `python -m pytest tests/unit tests/evaluation tests/cloud -q -p no:cacheprovider --tb=short --basetemp=local-dev-private/setup-regression-native` | 4143 passed, 178 platform/environment skips, 15 existing fixture warnings; 27 subtests passed |
| Focused bootstrap, diagnostic, launcher/concurrency, academic-demo and credential modules on Windows | 110 passed, eight POSIX-only skips |
| Linux Python 3.11.17 verification container: `pytest tests/unit/test_pib_local.py tests/unit/test_demo_readiness.py tests/unit/test_developer_secrets.py tests/unit/test_developer_launcher_permissions.py -q -p no:cacheprovider --tb=short` | 44 passed; actual root/POSIX permissions and process locks; workspace mounted read-only |
| `npm test --prefix web -- --reporter=dot --maxWorkers=2` | 195 passed, 16 files |
| `npm run build --prefix web`; `npm run build:admin --prefix web` | Both TypeScript/Vite builds passed |
| `npm test --prefix consumer -- --reporter=dot --maxWorkers=2`; `npm run build --prefix consumer` | 30 tests and TypeScript/Vite build passed |
| `PIB_TEST_TEAMMATE_SETUP=1 python -m pytest tests/integration/test_teammate_setup.py -q -p no:cacheprovider --tb=short --basetemp=local-dev-private/setup-docker-witness` | One complete fresh Git/Docker/PostgreSQL/Dapr/HTTP lifecycle passed in 358.11s |
| `git diff --check` | Passed |

The opt-in integration test builds a new local fixture repository from current
application/build sources, excluding all private stores and evaluation corpora.
It uses a synthetic main branch, records real Git revisions, runs the actual
production demo entrypoint (no test model override), and never submits an AI
request. The initial fixture revision was
`384d3f8447846f69e65ba6f8a391fe82ecfa3b52`; explicit update reached
`034cb472414dfe990c1634f5068a406908ab9a3b`. It used web/API ports 15184/18184 and
project `pib-dev-42456b049d9a`. Credentials were synthetic and incapable of funding
real work. The inclusive model ledger stayed empty throughout.

Before/after snapshots compared SHA-256 hashes of every file in demo state,
independent source witness, encrypted credential and key volumes. These remained
identical through repeat setup, doctor, stop/start and source update; owner consent
also persisted through real HTTP checks. Only new test containers/network were
stopped afterward. Their six volumes and private witness checkout are retained
under `local-dev-private/setup-docker-witness`; none is committed. The existing
`pib-dev-cac236f54840` installation remained running/healthy and was not modified.

Earlier verification failures are retained in tool history: restricted Windows
Git/process pipes and esbuild spawn were denied, then passed with native process
access. The first Linux verification image lacked Git (37 passed/seven setup
errors); installing Git solely inside a disposable container produced 44 passes.
These are environment prerequisites, not paid retries or changes to assertions.

## Reproducible source attribution

SHA-256 of the verified source files, before this documentation-only report:

| File | SHA-256 |
| --- | --- |
| `pib-local.py` | `d867f660f7ab596cc9f4a7f899a77d352c4a39b92268c17359903c07c723dbd1` |
| `dev.py` | `4986feffcec5f6a7bff2227d0a128bf5e693bcdea6a3f0444d4564b190adb6fe` |
| `src/pib/bootstrap/demo_setup.py` | `1858df4e4affb9152cf521ed97d4b463d766ce046fd54f73142383110219811f` |
| `src/pib/bootstrap/developer_secrets.py` | `a9fc207f731c3fee7770b0f0427b58394e18ea8f6bdbdb86a420b04e0aefbfaf` |

## Limits and recovery

No real-provider/model call, source-provider reconnaissance, paid semantic study,
sealed Holdout inspection, financial reserve release, public deployment or hosted
CI run occurred. Recorded provider operations/spend/unresolved exposure for this
verification: zero/zero/zero. Fixture success does not establish semantic quality,
provider-key validity, website permissions or a publication guarantee.

Real macOS Intel/Apple Silicon startup, own-account remote GitHub authentication,
browser automation, the complete PostgreSQL/Dapr Runtime suite and hosted
Foundation remain unrun for this candidate. Actual startup/HTTP/retention with real
PostgreSQL and Dapr was verified as described above. This change has no UI code;
the existing frontend tests/builds passed. Real-provider acceptance still needs its
own explicit scope and cost ceiling.

Rollback of this source change is ordinary source review/revert on the feature
branch. Never downgrade an initialized installation to a source-witness-unaware
binary or restore old authority/ledgers. Updates do not automatically undo schema
or protected state; interrupted updates, partial initialization, expired allowances
and uncertain charges preserve their refusal and evidence. User settings and
financial authority are not reconciled to defaults on restart. See the
[teammate guide](../development/teammate-demo-setup.md) for concrete commands.

## Agent and contributor guidance review

The follow-up documentation review updated `AGENTS.md` and `CONTRIBUTING.md`
against the implemented bootstrap and accepted #184 design. Agent guidance now
distinguishes the narrow demo identity exception from ordinary real-Platform IAM,
links the authoritative defaults, preserves retained authority and spending guards,
and separates a clean managed demo from an editable developer checkout. Contributor
guidance supplies Windows/macOS startup commands, prerequisites, unpaid simulated
development, rebuild behavior, isolated test resources and platform-evidence limits.

Removed the older stabilization owner-merge requirement that contradicted the
accepted 26 October collaboration policy. Replaced a dated individual invitation
status with the general requirement to accept one's own repository invitation;
no current GitHub account/access state was inferred or changed. The five review
lanes, latest-head Foundation gate and security/financial approval boundaries remain.

This follow-up changes documentation only. Verification checks local link targets,
documented CLI argument compatibility and `git diff --check`; implementation/test
sources retain the hashes and prior results above. No application suite is rerun
solely for these prose changes. PR publication is separate from this local
verification checkpoint; merge and deployment remain separate actions.

## First hosted Foundation failure and fixture correction

The first hosted run for head `9a0932e75ba48db18735b18cf6338ea20df55fa7`,
[Foundation 43608205733](https://github.com/suyog19/personalized-information-brief/actions/runs/43608205733),
passed fast Python/web, recurring, runtime/browser and the eight-user cohort.
PostgreSQL finished with 738 passed, 24 skipped and one failure after 1748.57s;
this was an assertion failure, not a job timeout. The independent operator step
therefore did not run and Foundation correctly vetoed merge. The failed case was
`test_completed_child_lease_uses_final_permits_after_pending_read`; its synthetic
parent Runtime returned FAILED before the test reached the permit-lease assertion.
The original logs record only that status, not the underlying proposal payload.

Investigation found a reproducible existing fixture defect: `InvestigationModel`
copied the admitted random turn ID into a model-authored `proposal_ref`. Such model
IDs are intentionally treated as narrative by the typed privacy guard. A valid
application ID containing payment-like digits therefore caused the synthetic
proposal to be correctly rejected. The adjacent conversation fixture already kept
its model-local answer IDs separate; the focused fixture now follows that same
rule. It uses a local proposal identity and preserves the exact admitted turn in
`original_turn_ref`. No production privacy rule, model semantics, rights, resource
limit, financial record or assertion is relaxed.

Extended the existing adversarial unit test to cover both answer and focused
fixtures. Before the correction, the new focused case failed deterministically
while the answer case passed. Afterward all 76 typed-privacy/conversation unit
tests passed, including the negative checks that copied IDs are still denied.
All seven focused-investigation integration cases then passed against a newly
created disposable PostgreSQL 17.6 instance in 183.09s, including the original
failed case. Provider/AWS environment variables were removed from that process;
all model/source/financial behavior was synthetic. The owned test container was
stopped after verification, preserving its data. Ruff check/format and diff checks
also passed. The new commit requires a fresh latest-head Foundation result before
merge; the original failed run and its artifact remain retained.

The next hosted fast check on `d175d57` correctly detected a stale current-source
reference for the corrected fixture: 36 dependent integrity tests failed while
4259 passed and 17 skipped. The repository's documented current-reference
reconciliation procedure was then applied to `MAP-RES05-CP1-021`, and only current
static coverage snapshots were regenerated. The [reconciliation record](../quality/pr186-registry-reconciliation-v0.1.json)
retains both old/new source and registry digests. All scenario/mapping semantics,
acceptance states, 38 existing warnings and zero current-registry passes are
unchanged. Checkpoint 1/final-validation receipts, original hashes and evidence
remain byte-exact. No frozen evaluation policy, corpus, rubric, validator or
assertion is changed to bypass this failure.

After reconciliation, 158 focused traceability/privacy checks passed. The full
Python 3.11 unit/evaluation-fixture/cloud regression then passed with 4144 tests,
178 platform/environment skips, 15 existing warnings and 27 passing subtests in
135.56s. Commands used `-q -p no:cacheprovider --tb=short` with separate private
basetemp directories `pr186-registry-checks` and `pr186-reconciled-regression`.
Source mypy (320 files), changed-test Ruff check/format and `git diff --check`
passed. Hosted Foundation must still succeed on the reconciled latest head.

## CI ten-minute target follow-up

The reconciled head's PostgreSQL job reached 96% before the 30-minute job limit;
the corrected focused-investigation cases passed. Its other Foundation groups
passed. A failed-job-only retry was cancelled when the owner requested a normal
complete CI run within ten minutes, so the superseded retry is not passing
evidence. Original attempts and their artifacts remain retained.

The [parallel scheduling design](../development/ci-ten-minute-target-v0.1.md)
uses six isolated PostgreSQL and three isolated Runtime shards, separate browser,
recurring and complete cohort jobs, and independent FAST execution after scope.
No individual test body is split, removed or relaxed. The privileged operator
checks remain once on PostgreSQL shard 0. Foundation still requires every selected
group and now verifies nine source/run-attributed manifests for exact-once current
collection and complete pytest execution phases. Explicit environment skips
remain skips; the cohort still requires all journeys, sessions, restart and
browser checks without skips.

The peak is 14 Foundation jobs and its configured bound is 111 runner-minutes,
compared with the previous 119. No larger runner, paid provider allowance or
automatic FULL dispatch is added. The normal wall-clock target is under ten
minutes; account-wide runner queues and cold-start variation prevent a hard SLA.
Current collection assigns all 763 PostgreSQL and 179 ordinary Runtime cases,
including parameter values, without relying on a historical test allowlist.

Final Linux validation used a disposable `python:3.11-slim-bookworm` container with
the repository mounted read-only: `tests/unit/test_ci_partition.py` plus
`tests/unit/test_ci_cohort.py::test_foundation_executes_every_required_partition_gate`
passed all 39 cases. These include real tiny pytest subprocesses for all nine
partitions, negative receipt tests, partial rerun history and native Bash rejection
of each failed/cancelled/skipped required group. Ruff check and format (1715 files),
mypy (320 source files), workflow YAML/matrix checks and `git diff --check` passed.
The full Python 3.11 Windows unit/evaluation-fixture/cloud regression passed:
4163 passed, 182 platform/environment skips, 22 warnings and 27 passing subtests
in 174.15 seconds. It used `-q -p no:cacheprovider --tb=short`, private basetemp
`pr186-parallel-ci-regression-final` and a private JUnit/log capture. Native Linux
gate tests are recorded separately above rather than counted as Windows passes.
Hosted matrix success and measured duration remain separate required evidence
before merge; the local fixture checks do not establish real Runtime behavior.

The first parallel hosted attempt on `d85aa11` correctly failed the Runtime
shards: the new runner passed a nested pytest `--basetemp` before creating its
parent evidence directory. Existing `tmp_path` fixtures therefore failed with
`FileNotFoundError`. The original tiny subprocess fixture did not request
`tmp_path`, so its passing result did not detect this setup defect. Extending it
to request and check a real temporary directory reproduced the same failure
locally before the correction. The runner now creates the parent before pytest
starts. The superseded hosted attempt was cancelled; its artifacts remain
retained and are not claimed as Runtime success or timing evidence.
After the correction, the expanded partition/cohort checks passed 31 cases on
Windows (21 native Linux skips), and all 39 selected Linux partition/Bash checks
passed. Ruff check/format and diff checks passed; full hosted verification is
required on the corrected latest head.
