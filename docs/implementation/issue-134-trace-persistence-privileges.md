# #134 serving-role trace persistence correction

4 November 2026. Targeted correction after the fresh Local DEV acceptance of
merged PR #136, baseline `8b197f92d97918b4567743ded9d005565a2c6f05`.
No existing-DEV rollout, paid journey, business-rule change or merge occurred.

## Confirmed defect and causality

The actual `pii_app` login could read `pii.knowledge_restore_gate`, but could not
execute `SELECT 1 FROM pii.knowledge_restore_gate FOR SHARE`. PostgreSQL returned
SQLSTATE `42501` / `InsufficientPrivilege`: permission denied for that table.
Row locking requires UPDATE on at least one column, in addition to SELECT.

`PostgresExecutionTrace.record` commits invocation metadata in its first
transaction. The next transaction takes the retention advisory lock, then this
restore-gate row lock, before checking lifecycle state and inserting events and
bytes. That transaction failed. The centralized service contained the exception,
so normal PIB execution and accounting continued, but no payload was persisted.
The acceptance recorded 36 invocation stubs and zero events/payloads for 57 actual
model attempts. `artifact` uses the same row lock: reading/downloading an existing
original would also fail. Settings and index reads have the required grants;
retention cleanup runs through its existing lifecycle definer authority.

Migration 0012 protects the restore gate. Local bootstrap deliberately revokes
application INSERT/UPDATE/DELETE after its broad compatibility grants, preventing
the app from certifying its own restore. Migrations 0052-0058 protect the trace
tables and erasure counters but did not supply a safe restore-lock capability.
The protection is correct; the adapter incorrectly assumed SELECT implied row-lock
authority. Other locked lifecycle tables retain their existing application UPDATE
rights, and the settings table's column UPDATE grant permits its row locks.

Hosted `checks.yml` supplies a `postgres` DSN. The old trace fixture constructs
`Database(DSN)` and runs `migrate_all`; creating `pii_app` in the cluster did not
cause those trace tests to authenticate as it. Superuser execution masked both
the persistence and download failures, and did not reproduce final DEV bootstrap
grant ordering.

## Correction and permission matrix

Append-only migration **0059** creates `pii.lock_llm_trace_restore()`, a fixed,
no-argument, lock-only SECURITY DEFINER function. Its owner is the existing
`pii_evidence_lifecycle` NOLOGIN role, not the migrator/superuser. That owner gains
only `UPDATE(singleton)` on the gate, whose singleton column is checked true.
It already has SELECT and cannot update the externally managed epoch. The helper
returns no data, performs no writes and pins `search_path=pg_catalog,pii`.
PUBLIC execution is revoked; `pii_app` receives EXECUTE only.

Both adapter call sites invoke the helper in the original transaction and lock
order. The caller retains the row lock until its transaction completes; lifecycle
and restore checks still run after locking. Existing timeouts and best-effort
error containment remain unchanged. Provider hooks, payload processing, model
arguments, agent prompts, Runtime identities, retries, publication and finance
code are untouched.

| Effective permission | Before | After |
| --- | --- | --- |
| App SELECT restore gate | Yes | Yes |
| App gate INSERT / UPDATE / DELETE | No | No |
| App direct gate FOR SHARE | Denied | Denied |
| App execute lock-only helper | Absent | Yes |
| App lifecycle-role membership / helper replacement | No | No |
| App trace SELECT / INSERT | Yes | Yes |
| App trace UPDATE / DELETE / TRUNCATE | No | No |
| App settings UPDATE | enabled, version | enabled, version |
| Lifecycle owner gate UPDATE | None | singleton only; no epoch |
| PUBLIC helper execution | Absent | Denied |

No bootstrap widening is needed: its repeated grants concern app tables and
sequences, not function execution or lifecycle-owner column privileges. Existing
0053/0056 reapplication continues to remove broad trace writes. Regression tests
repeat the actual bootstrap and check the final effective permissions.

## Reproduction and regression evidence

Private original acceptance evidence remains outside Git at
`C:/Users/ADMIN/pib-acceptance-20261104`. Its report, PostgreSQL permission logs and
actual-role error witness were read; raw prompts, source passages and model
responses were not added to this branch or PR.

New synthetic evidence is at `C:/Users/ADMIN/pib-trace-fix-20261104`.
Before the production correction, the new serving-role test failed with two
capture failures and no events (`before.log`, `before.xml`). After the correction
the same capture/download witness passed (`after-initial.log`).

`test_execution_trace_app_role.py` creates explicitly guarded, retained disposable
databases, mirrors Local DEV schema default ACLs and calls `migrate_database`.
Its privileged TEST migration owner is separate from the serving login; every
trace sink uses a fresh authenticated connection proving both `current_user` and
`session_user` equal `pii_app`, with no owner/superuser/role-switch shortcut.
It is automatically collected by the existing hosted PostgreSQL job.

Coverage includes fresh and populated v58 upgrade, repeated bootstrap, exact
request/malformed non-UTF-8 response bytes, digest and byte count, owner/ADMIN
denial, persisted ON/OFF, gate and original mutation denials, helper ownership and
PUBLIC isolation, row-lock lifetime, ordinary-generation preservation, expiry,
erasure, tracking removal, restore rotation, consent withdrawal and clear-all.
Cleanup is deliberately denied in the consent/clear cases; authoritative mutation
still commits, and buffered content is denied before any subsequent sweep.
Revoking helper EXECUTE in a disposable database proves results, provider counts,
attempts, replay and financial reservation/settlement remain unchanged.

### Separate full-stack acceptance

The supplemental pre-PR gate uses `infra/test/compose.trace-acceptance.yaml`,
`tests/trace_acceptance_server.py` and `web/browser-tests/trace-acceptance.spec.ts`.
Its explicitly named Docker Desktop project has separate PostgreSQL/Dapr volumes,
an internal application network and loopback-only ingress at port 18159. The
serving process authenticates directly as `pii_app`; only the one-shot migrator
and controlled fault injector use operator authority. Fixture counters are
created before final bootstrap; serving tests receive no schema CREATE privilege.

Synthetic IAM, sources and semantic responses are explicit test boundaries.
The real OpenAI adapter and SDK use an in-process MockTransport with no possible
external dispatch. No real credentials are loaded. Independent transport witnesses
retain the actual SDK outbound body and original inbound bytes, including Unicode
and deliberate whitespace. The test does not reconstruct these witnesses from
trace storage or rewrite provider receipts.

Real application UI/API, Dapr durable activities, Intent Formation and Fidelity,
adaptive Research planning, source inspection, synthesis, independent review,
Brief composition/Fidelity and normal publication gates run for three synthetic
journeys: normal, trace-helper EXECUTE denied, and recovered. This exercises
adaptive investigation planning, not a separate recurring fulfilment-plan call.
Publication, all normalized brief content, schema/prompt-purpose multisets,
provider counts, successful attempt counts and settled research accounting must
agree across these modes. The failed trace path must honestly report gaps.

For successful capture, every request and response must match its independent
transport witness by digest, byte count and complete bytes through the API and
actual Admin download button. Pairing, chronology, tracking, Runtime/application
scope, provider/model and usage are checked. Presentation uses the existing
APPLICATION scope, service operation identity and attempt-zero convention.
The application sends exact original text to the clipboard API; Windows/Chromium
clipboard readback normalizes LF to CRLF. Downloads remain the byte-exact export.
Owner/ADMIN denials, no-dispatch completed-result reads, and persisted settings
and artifact retrieval after restart plus fresh sign-in are also checked.

Reproduce only in an unused dedicated TEST project, after verifying the local
Docker Desktop context. From the repository root in PowerShell:

```powershell
$env:PIB_TRACE_ACCEPTANCE_SOURCE=(Get-Location).Path
$env:PIB_TRACE_ACCEPTANCE_EVIDENCE_HOST='C:/Users/ADMIN/pib-trace-fix-20261104/e2e'
docker --context desktop-linux compose -f infra/test/compose.trace-acceptance.yaml build
docker --context desktop-linux compose -f infra/test/compose.trace-acceptance.yaml up -d --wait
$env:PIB_TRACE_ACCEPTANCE_URL='http://127.0.0.1:18159'
npm --prefix web run test:browser -- trace-acceptance.spec.ts
```

The fixture requires built `web/dist`, the repository's existing local Dapr
images and a disposable fresh database. Re-running a completed project does not
reinitialize its database. Do not overlay the ordinary DEV compose project.
Artifacts are local only: transport bodies, original downloads, brief/Admin
screenshots and `journeys.json`. External dispatches and actual cost are zero;
deterministic fixture tariff settlements are test ledger values, not invoices.

These deterministic tests do not claim real-model semantic quality, platform-IAM
acceptance or a successful new live DEV trace. No existing Docker resources, DEV
schema, grants, data or financial ledgers were altered by this exercise.

### Verification record

- Original serving-role reproduction: failed before the correction; passed after.
- PostgreSQL regression: **39 passed**, including the new 12 authenticated-role
  cases and existing trace persistence, dependency, legacy-upgrade and retention
  suites (`postgres-gate.log`, JUnit `postgres-gate.xml`).
- Python unit/evaluation: **3467 passed, 83 skipped**; focused final trace,
  deadline/fault, accounting and dispatch regression: **74 passed**
  (`unit-evaluation.log`, `unit-gate.log`). Skips are retained in JUnit evidence.
- Ruff check and format passed; **1568 files** format checked. Mypy's Linux
  platform check passed for **302 source files**. Native Windows mypy encounters
  pre-existing Unix-only host API annotations; no suppression was added.
- Frontend: **172 passed** with two workers; TypeScript/Vite build passed.
  An initial default-parallel run had resource-sensitive timeouts; bounded-worker
  results and both logs are retained. No frontend production code changed.
- Existing dedicated trace browser regression: **1 passed**, explicitly using
  supported Python 3.11. The workspace's default Python 3.14 virtualenv is
  unsupported and was not changed (`trace-browser-python311.log`).
- Isolated full-stack browser acceptance: normal/fault/recovered journeys
  published; **11 fixture SDK attempts each**, identical full normalized briefs,
  purpose multisets, Runtime accounting/reservations and settled research accounting
  (**USD 0.00784 synthetic
  tariff ledger per journey, zero external cost**). Normal/recovered each had
  110 input + 110 output tokens and 22 exact originals with no gaps; deliberate
  persistence denial produced zero captured originals and nine durable-operation
  gaps, with publication/attempts/accounting unchanged. The transport independently
  witnessed both non-durable presentation calls as well as nine durable calls.
  Final gate: **1 passed in 2.0 minutes** (`e2e-gate.log`).
  No unresolved financial operations remained. No receipt replay dispatched a
  new provider call. Browser evidence is `e2e/`, including `journeys.json`.
- Synthetic non-admin and foreign ADMIN artifact access denied; settings and
  artifacts survived application restart and normal fresh sign-in. Retention,
  erasure, consent, restore and mutation denial are additionally proved by the
  authenticated-role PostgreSQL cases.

The independent cross-boundary review approved the production correction and
isolation design. Its required test corrections (fresh sign-in after restart and
the existing APPLICATION presentation identity) were implemented, along with its
chronology, role-consistency and full-content comparison recommendations. Final
HEAD disposition is recorded in the corrective PR and local acceptance report.
The full hosted Foundation suite must still pass at the PR's latest HEAD; this
targeted local exercise does not claim every repository integration suite ran.
No trace CPU/storage overhead benchmark or live provider acceptance was performed.

## Rollout and rollback

After owner review and merge, obtain separate authorization for the coordinated
DEV migration/application update and one small funded real acceptance journey.
Apply all packaged migrations through the supported migrator/bootstrap, not an
ad-hoc gate grant. Verify schema 59 and the actual serving login's capture/read
path before that journey. Keep the original failed acceptance and ledgers intact;
missing historical bytes cannot be reconstructed.

If code must roll back, retain additive migration 0059 and all evidence. Old code
will again hit the denied direct lock and show capture gaps; it does not acquire
restore authority. Do not drop the helper, rewrite historic migrations, reset
ledgers, grant app UPDATE or rerun ambiguous calls as a rollback procedure.
The helper's trusted owner and schema must remain operator-controlled. It does
not authorize restore reconciliation, production rollout or new provider use.
