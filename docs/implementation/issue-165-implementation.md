# Issue #165 Phase 2 implementation evidence

**11 November follow-up:** [engineering validation and failure reconciliation](issue-165-validation.md)
records the staged-activation correction, baseline comparisons and expanded scenario
coverage. Original results below remain historical evidence.

Recorded 10 November 2026. Baseline: `14698431a3d81fec86c6d4aba76a15c85039f92f`.
Design checkpoint: `1c291d6dc6625afc584523d761e18580a1dbe6af`, approved by the
[owner's follow-up review](https://github.com/suyog19/personalized-information-brief/pull/166#pullrequestreview-5843554067)
and explicit session GO before structural implementation.

Status: source implementation and deterministic verification for review; not release,
live-policy activation or semantic acceptance. Implementation revisions and hosted
check results belong to [PR #166](https://github.com/suyog19/personalized-information-brief/pull/166).
No merge, deployment, live enrollment/configuration/flag change, actual NOAA retirement,
real rights revocation, paid model/provider evaluation or reserve release occurred.
The owner-held Phase 1 report is unchanged; no private exports or run inventories
are copied here. This does not mark #165 complete.

## Implemented behavior

- Migrations 0060/0061 add five source-authority record families: immutable grant versions,
  immutable policy manifests, active programme bindings, immutable transitions and
  permanent revocation tombstones. Serving `pii_app` can read and stage; it cannot
  mutate active heads, transition receipts or revocations.
- An authenticated, tenant-scoped operator coordinates exact baseline enrollment,
  activation, explicit historical revocation and forward reconciliation. Staging
  through the Admin API is non-operative. There is no serving activation route.
- The independent root-owned POSIX journal durably prepares before SQL mutation,
  verifies SQL commit before advancing the external head, and rejects missing,
  pending, stale or mismatched authority. File fsync, atomic replacement, directory
  fsync, protected ancestry and nonblocking shared/exclusive guards are explicit.
  Serving does not scan historical transitions; recovery does.
- Source policy binds the original programme fingerprint/baseline, independently of
  funding and token capacity. Policy changes never recreate programmes, launches,
  budget operations, known charges or uncertain holds. Rollback is another epoch
  and cannot remove a revocation.
- Retirement stops fresh acquisition under that positive grant. Historical checks
  resolve its exact archived original version, scope, bits and deadlines. Explicit
  restrictions, expiry, privacy/erasure, rights and publication checks still apply.
  Witness unavailability remains temporary unavailability, not permanent revocation.
- Fresh content commitment holds the existing transaction's shared policy advisory
  lock and verifies the current external/SQL authority plus original admission
  stamp. A retired in-flight grant cannot grandfather newly committed source data.
  Known failure/financial settlement and exact existing receipt replay retain their
  original identities. No lock is held across provider/source network work.
- New admissions pin `research-source-access:v0.1`. Model context reflects the actual
  public fetch/inspect/store flags and independent discovery availability. All ON
  omits routine positive locators (`NOT_ENUMERATED`); mixed/OFF offers at most 50
  operation-specific locator hints. These are conditional access metadata, not
  an exhaustive allowlist, recommendations, evidence or passage-display permission.
  The observation enters investigation/review attribution and focused bindings.
  Legacy context bytes/prompt identities remain compatible. The original action-start
  event retains the observation, at most 50 opaque grant keys and a scope digest;
  replay reconstructs exact old metadata without another event or duplicate URLs.
  New actions observe current flags/policy. Current rights/admission guards remain
  authoritative. No extra model stage.

No NOAA-specific branch or source identifier exists in implementation. An empty
active policy is supported; the original baseline remains historical authority.

## Scenario-to-test evidence

The [checkpoint matrix](issue-165-design-checkpoint.md) remains the original plan.
This table identifies actual control-path coverage; it is not a semantic-quality claim.

| Planned scenarios | Deterministic evidence | Scope/limit |
| --- | --- | --- |
| SP01-03, SP10 | `test_source_policy_lifecycle.py`, `test_source_policy_postgres.py`, `test_source_policy_api.py` | Exact import, immutable collisions, staged versus active, CAS, changed-key rejection, concurrent writers, tenant/Admin checks and serving privileges. |
| SP04-07, SP21 | `test_source_policy_lifecycle.py`, `test_source_policy_brief_rights.py`, existing public-source/source-tool tests | Retirement versus exact historical revoke, original expiry/display restrictions, future-only reduced bits and temporary-outage recovery through actual brief service. |
| SP08-09, SP17 | `test_source_access_context.py`, lifecycle flag matrix, existing public-source acquisition/PostgreSQL tests | Eight flag combinations, independent discovery ON/OFF, serialized ModelRequest, one fixture model call, partial grants and legacy compatibility. |
| SP11-14, SP22 | PostgreSQL fresh-content admission test, actual durable-model known/ambiguous replay test, financial preservation test, existing Runtime/content-storage regressions | Policy epoch changes preserve exact original model record, request fingerprint and call count; known spend/uncertain hold and original launch/capacity remain unchanged. Dapr recovery and source-transport crash combinations require the runtime results below; no blanket pass is inferred. |
| SP15-16a-c | PostgreSQL restore tests into a second newly created DB, preserving the real external journal | Pre-enrollment, pre-retirement and pre-revocation restored SQL states all fail closed and reconcile exact history forward. No disabled immutable trigger is used. |
| SP16d-h | `test_source_policy_witness.py`, lifecycle failure injection, startup-negative test | Durable pending survives before/after SQL and after external-head failures; missing/wrong/corrupt/unsafe/symlink/replaceable ancestry rejected; no auto-reset. |
| SP16i, SP20 | Separate actual filesystem/DB restore tests, concurrent writers and source commit fence | Application DB restore isolation is exercised. Full host/control-store loss, actual cloud mount/backup topology and physical power-loss durability remain release prerequisites, not proven by path naming or mocks. |
| SP18-19 | Legacy byte test, context digest/bindings and existing focused/correction/gap, privacy, rights, URL/DNS/redirect/robots/publication suites | Fixtures establish schema/control paths. No paid semantic evaluation, real IAM session or actual source network inspection. |

## Verification record

Python 3.11 only: Windows 3.11.9; isolated WSL Ubuntu 3.11.18. The test PostgreSQL
16.15 cluster was created solely for this task, with synthetic data and separate
UUID fixture databases. It shares no DEV database, credentials, volume or ledger.
Docker Desktop's daemon was unavailable; it was not started to avoid accidentally
starting the user's existing application containers. Dapr 1.18.4 test binaries were
obtained through the repository's pinned official asset/checksum verification.

Completed commands at the first implementation checkpoint:

| Command | Result |
| --- | --- |
| `.venv-ci/Scripts/python.exe -m ruff check .` | PASS |
| `.venv-ci/Scripts/python.exe -m ruff format --check .` | PASS, 1,666 files |
| `.venv-ci/Scripts/python.exe -m mypy --platform linux src` | PASS, 315 source files; POSIX deployment target is explicit on Windows |
| `.venv-ci/Scripts/python.exe -m pytest -q tests/unit tests/evaluation tests/cloud` | 3,896 passed, 160 platform/prerequisite skips, 22 warnings, 27 subtests passed, 144.36 s |
| Focused final permission/context/startup/pool/source adapter regressions | 118 passed; additional lifecycle/context/API run 43 passed |
| Isolated POSIX PostgreSQL + witness/cloud/lifecycle/context checks | 72 passed in 43.06 s, including two actual durable-model known/ambiguous replay cases |
| `npm test` in `web` | 194 passed, 16 files |
| `npm run build`, `npm run build:admin` in `web` | PASS TypeScript/Vite |
| `npm test`, `npm run build` in `consumer` | 30 passed, build PASS |

Subsequent verification is recorded below, including adverse results. The earlier
rows are checkpoints, not replacements for latest-head evidence. The Windows
broad pass preceded the final startup/ancestry additions; the focused reruns cover
startup, and the final POSIX partition covers actual ancestry permissions.

Earlier attempts are retained, not reclassified as successes. Initial Windows
regressions exposed optional-configuration compatibility and an architecture import
boundary; both were corrected before the broad pass. An initial Linux run had
28 environment failures (non-traversable user-owned Python for UID tests, missing
ACL/python tools and Git safe-directory). An extended PG attempt was interrupted
after 342 passes, 7 failures, 14 skips and 45 errors: the isolated `pii_app` role
had been created NOLOGIN; Docker-only handoff/upgrade prerequisites were absent;
UID child tests selected an uninstalled system Python; one deadline-dependent
retention assertion failed there and passed its isolated rerun. Those outcomes are not a full-suite pass.
No production safeguard or test skip was changed to conceal environment failures.

## Complexity, performance, cost and reliability

Complexity is medium/high relative to the motivating prompt symptom. The accepted
lifecycle needs five additive tables and one protected external journal/coordinator,
with no new service, runtime engine, production dependency or LLM classifier.
Explicit operator activation and independent storage add operational responsibility.
There is no new source-management UI or unattended enrollment/migration of live data.

Synthetic local measurements, taken with the task-only PostgreSQL and root-owned
Linux control store, under concurrent test load:

| Operation | Samples | Median | Maximum |
| --- | ---: | ---: | ---: |
| Protected witness guard/current-state read | 50 | 0.330 ms | 0.626 ms |
| Verified SQL + witness + original-programme read | 50 | 7.456 ms | 10.227 ms |
| Durable policy activation, including prepare/SQL/commit | 5 | 63.756 ms | 70.150 ms |

These are local warm-path observations with one original grant and empty subsequent
manifests, not throughput, worst-case 100-rule, cold-cache, power-loss or
cloud latency guarantees. There is no process-wide authority cache. Active manifests
are bounded at 100 rules/128 KiB and model locators at 50. Reads add SQL connections,
metadata parsing and file/guard work. Action admission adds an indexed, lifecycle-
fenced event lookup and bounded hashes in an existing event (maximum 50 keys inside
the existing 16 KiB event bound); replay avoids another insertion and reuses exact
metadata. No timeline/event or financial limit was raised. Per-action snapshot
lookup latency is additional to the isolated policy-read measurement above;
old-version lookup is keyed, recovery scans
journal history only when explicitly invoked. Retained cumulative revocations/history
must remain operationally manageable; malformed/oversized authority fails closed.

Captured synthetic **whole ModelRequest JSON bytes** (same canonical fixture and
one existing model call; no provider dispatch):

| Locator count | Legacy | All public ON | All public OFF |
| --- | ---: | ---: | ---: |
| 1 | 23,668 | 24,585 | 24,940 |
| 50 | 36,185 | 24,585 | 42,308 |
| 100 configured (50-hint cap) | 36,185 | 24,585 | 42,308 |

Thus the one-locator all-ON case adds 917 bytes; the 50-locator all-ON case removes
11,600 bytes. Mixed/OFF descriptive metadata can increase size. These are bytes,
not token counts or a promise of lower billed cost. Capability determination adds
**zero model/provider calls**. Existing price/reservation/context admission still
applies; additional storage work is a real cost. No paid semantic benefit is claimed.

Reliability improves attribution, monotonic revoke/restore fencing and distinction
between retirement and true withdrawal. The witness deliberately trades availability
for safety: unreadable/missing/pending state blocks startup/work/release until exact
recovery. Every live entrypoint requires an independently witnessed disposition, even
when restored protected configuration lacks the optional new field. An explicit
read-only cloud overlay is prepared, with no implicit directory creation. Actual
UID 10001 read/no-write behavior is tested; files retain their directory's selected
group through journal replacement. Active policy also preserves the existing
live-mode ban on fixture/provider-derived source authority.

A local protected journal cannot defend against an operator deliberately
rolling back every independent authority; current-store continuity is an operational
precondition. A matching old DB and old journal is not evidence of current authority.

## Remaining release gates and rollback

Independent implementation/security/financial/retention review is outstanding.
Actual deployment mount/backup isolation and host-loss recovery must be demonstrated
before enrollment; inability to prove them stops live activation. The prepared read-only
cloud overlay does not prove backup exclusion or latest-store continuity. Do not deploy or edit the
live configuration merely because synthetic tests pass. Source grant retirement
(including NOAA) is a later explicitly authorized operator action.

No live IAM/credential/provider checks or paid Development comparison ran. Validation
and sealed Holdout were not used. Browser behavior was unchanged; browser/Docker
integration evidence depends on the corresponding final/hosted verification results.
Latest-head Foundation checks remain required, and source review cannot authorize a
merge or rollout. Do not downgrade an enrolled installation to a binary unaware of
the witness; retain schema 0061, the journal and all original evidence/accounting.
Rollback is an explicit new source-policy epoch with tombstones preserved. Recovery
requires independent accepted financial/restore state and never releases unknown
charges or invents a fresh funded programme.


## Subsequent verification and unresolved broader-suite results

Implementation checkpoints `78cdb81` and `8442b6d` were pushed on the feature branch.
Further restore/configuration/replay hardening is recorded in subsequent PR commits.
A clean native Linux clone used the exact committed source, pinned Python 3.11/test
requirements, native ACL tools and a separately accessible task-only interpreter
for real UID tests. No DEV source, state, session or volume was adopted.

- Native Linux unit/evaluation/cloud at `8442b6d`: **4,059 passed, 3 Windows-only
  skips, 22 warnings, 31 subtests passed**, 128.86 s. A preceding clean-clone run
  at `78cdb81` passed 4,055 with the same three platform skips.
- Final clean native clone at implementation commit `89b810a6c97e4e34ef81af5066c88edb0eefd385`:
  Ruff check/format pass (1,667 Python files), mypy passes (315 source files).
  `python -m pytest -q tests/unit tests/evaluation tests/cloud` completed with
  **4,066 passed, 1 failed, 3 Windows-only skips, 22 warnings, 31 subtests passed**,
  84.19 s. The failure was
  `test_evidence_gap_recovery::test_single_pass_persists_across_serialized_resumption_and_never_restarts[v0.2-finish-0]`,
  returning `RESEARCH_OUTPUT_INVALID`. An immediate isolated rerun of its whole
  module passed all 26 tests; 40 diagnostic repetitions of the failing case also
  passed without reproducing it or establishing its cause. This remains an unresolved intermittent outcome;
  the broad run is not green and its failure is retained, not superseded by retries.
- Later Windows unit/evaluation/cloud checkpoint: **3,907 passed, 163 platform/
  prerequisite skips, 22 warnings, 27 subtests passed**, 94.92 s. This includes the
  durable-action snapshot addition; final committed Linux checks are recorded below.
- Actual source-policy PostgreSQL restore/content/funding/model/tool replay and
  contention partition: **14 passed**, including literal `pg_dump`/`pg_restore`
  into separate new databases, restored configurations with no new policy field,
  unchanged original funding, unknown holds, actual serving-role grants after
  repeated bootstrap, and exact retained action metadata/ModelRequest reconstruction.
- POSIX source-policy/witness/cloud plus unchanged cloud funding checks: **41 passed**
  in 46.08 s on the implementation committed as `89b810a`. Root/UID and application-role checks are
  also included explicitly in the existing hosted PostgreSQL job so normal runner
  privilege skips cannot substitute for this evidence.
- Focused model context/review/correction/gap recovery and privacy partition:
  **219 passed**, 4.19 s, with
  actual context-builder requests and equal call counts. Interrupted admission
  retains byte-identical requests across flag/policy changes; fresh actions read
  current state. Snapshot fingerprints fit the unchanged event bound with 50 large
  source identities. Malformed hash fields, literal payments and credentials remain
  screened; Agent #1's privacy behavior was not changed.

The extended native PostgreSQL run (excluding the two Docker-only handoff/upgrade
modules) completed with **578 passed, 5 failed, 16 prerequisite skips**, 674.87 s.
It is not a green integration result. Failures were:

1. `test_execution_trace_postgres::test_source_deadline_before_run_expiry_denies_and_physically_purges_trace_copy`: expiry assertion retained COMPLETE.
2. `test_product_knowledge_journey::test_background_failure_and_revocation_during_learning_cannot_resurrect[learning-consent]`: existing source-age admission rejected the fixture.
3. `test_provider_administration_privileges::test_actual_bootstrap_repairs_table_column_and_public_grants_on_rerun`: its MAINTAIN privilege probe requires PostgreSQL 17; the local task server is 16.15.
4. `test_standard_consent::test_persisted_consent_controls_admission_without_turn_flag[True-True]`: existing source-age admission rejected the fixture.
5. `test_world_knowledge::test_source_withdrawal_hides_and_purges_all_derived_knowledge_and_research[expire]`: expiry assertion retained a World revision.

No source-policy-specific test failed in that run. Existing expiry/consent guards
were preserved, not relaxed to make fixtures pass. Latest isolated reruns and hosted
PostgreSQL 17 verification must be considered separately; these failures are not
silently attributed to the new feature or declared harmless.

Real Dapr 1.18.4/PostgreSQL with synthetic providers completed **174 passed, 3 failed,
2 prerequisite skips**, 991.26 s. One failing Attention/World journey passed on a
fixed-revision rerun; the other two cases also failed on unchanged baseline
`14698431a3d81fec86c6d4aba76a15c85039f92f` in a separate native worktree/database:

- `test_final_brief_workflow::test_durable_final_composition_history_and_withholding[correction-attention-world]`: baseline structured-output failure; candidate rerun had no evaluation event.
- `test_integrated_research_workflow::test_api_research_qualified_and_material_review_veto[partial-gap-v2]`: baseline and candidate rerun both returned unavailable at launch.

These are unresolved broader-suite outcomes, not a full Dapr pass or proof that all
failure manifestations have the same cause. The excluded failure-injection cases
require an owned Docker container/sidecar setup. Docker-only populated handoff,
full host/control-store restoration, fresh browser regression and paid semantic
comparison remain unproven locally. They must not be inferred from fixture passes.
No original request, charge, failed run or unresolved financial record was deleted
to obtain a retry; all runtime experiments used synthetic disposable TEST state.
