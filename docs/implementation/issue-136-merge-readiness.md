# PR #136 hosted and migration readiness

Final revision, hosted job links/results and independent-review disposition are
recorded on PR #136. No merge, deployment, existing DEV data mutation or paid call
is authorized by this assessment. Normal Ready-for-Review CI must pass at the
exact final HEAD; draft skips and earlier revisions are not acceptance.

## Upgrade correction found during readiness review

The schema-51 DEV baseline has no trace bytes. A populated schema54, however,
could retain bytes after failed physical cleanup while its generation/control
or other historical retention predicate denied reads. Migration55 replaces that
predicate with new zero-initialized erasure counters. Without a correction, an
old denial could disappear and previously erased content become readable.

Append-only migration0057 audits only pre-v0.2 invocations with the exact schema54
predicate. It permanently marks denied originals as legacy retention unverified;
that marker cannot be reset. It preserves original bytes/events for existing
lifecycle purge and keeps valid originals intact. It does not retrospectively
guess whether the old denial came from business change or explicit erasure.
Existing v0.2 captures retain the new policy and ordinary generation changes do
not quarantine them. No historic migration is rewritten.

Deterministic upgrade tests use actual denied DELETE privilege to make old cleanup
fail, commit the owner generation change, and verify bytes remain present but
denied. After upgrade/repeated bootstrap, denied legacy copies stay inaccessible,
valid copies remain exact, the marker resists reset, and lifecycle purge deletes
only denied copies. The separate schema56 witness verifies v0.2 business changes
remain readable. These run only in explicitly owned disposable PostgreSQL.

Local correction verification: 27 affected PostgreSQL tests passed in97.72s;
43 capture/deadline/failure-isolation unit tests passed in7.28s. Independent new
upgrade rerun: two passed in16.10s. Ruff/format and mypy passed. The independent
review also compared the temporary predicate exactly with0054 and the final
predicate with0055 plus the permanent denial fence. Final committed-HEAD review
and hosted evidence are recorded on the PR.

## Required sequence for a separately approved deployment

1. Inventory the installed revision/schema and every API, Runtime, recurring,
   retention and operator writer. Pin the complete rollout to the reviewed
   artifact. Obtain separate deployment authorization.
2. Stop admissions/dispatch and quiesce authorized work at durable boundaries.
   Preserve unknown calls, receipts, reservations and ledgers. Do not redispatch
   ambiguous work, release money or perform paid calls to drain the system.
3. Take verified private database and related durable/ledger backups through
   established operator procedures. Preserve independent deletion/restore
   authority outside Git. Plan downtime, capacity and DDL lock acquisition.
4. Stop **all** old API/worker/retention/operator writers and prevent diagnostic
   reads during migration. Preserve PostgreSQL/Dapr named volumes/configuration;
   do not reset or initialize an existing database.
5. Run the packaged migration/bootstrap service with authorized migrator identity.
   From51 apply52,53,54,55,56,57; from54 apply55,56,57; from56 apply57. The ordered
   runner skips recorded versions and holds its advisory migration lock. Each
   migration commits transactionally. Failure rolls back that step, not already
   committed predecessors: keep services stopped, investigate and resume the
   same runner. Never manually mark missing migrations applied.
6. Complete bootstrap grants, including reapplication of0053/0056 after broad
   grants. Verify registry through57, authoritative erasure columns, monotonic
   guards, owner/Admin scope, trace INSERT/SELECT, narrow settings UPDATE, denied
   raw UPDATE/DELETE and erasure-cache UPDATE, and restore reconciliation.
7. Start only matching API/workers and frontend, verify process/image revisions,
   then expose ingress. `restart-app` uses `--no-deps` and is not a migration
   procedure. Old/new writer overlap is unsafe even with capture OFF. Old
   delete/clear writers omit new counters; new mutation SQL requires0055 columns.
   Readers must remain stopped through0057 so no intermediate legacy exposure
   occurs between55 and57.
8. Run unpaid readiness/synthetic checks: persisted switch, exact raw download,
   owner/Admin denial, explicit gaps, erasure/expiry/restore and unchanged
   receipt/reservation/source digests. Confirm retention worker and independent
   backup/download lifecycle controls. Default-ON capture grants no paid authority.
9. Reopen ordinary authorized work only after operator acceptance; never replay
   unknown charged calls automatically. Live-provider acceptance is separate.

## Rollback and remaining risk

Prefer stopping writes and fixing forward on schema57. OFF contains new collection
but cannot make old writers safe. Do not reverse historic SQL, delete migration
records/counters or restart an old API/worker against the new schema. Any fallback
must preserve authoritative deletion/consent writes and receive separate review.
Whole-state restore requires separate approval, quarantine, external deletion
history reconciliation, restore-epoch rotation through existing authority and
financial/Dapr reconciliation before reopening. Database-only rollback can
resurrect deleted content or lose newer accounting.

The migrations add diagnostic state/guards; they do not rewrite source evidence,
Runtime receipts or financial ledgers. Missing diagnostic storage remains a
non-blocking capture failure. Partial schema missing0055 core columns is an
unsupported application deployment, not a diagnostic error safe to ignore.

Raw bytes may contain sensitive/rejected content; existing private storage,
access, audit and retention remain essential. Explicit capture gaps remain
possible; executor threads do not sandbox GIL, host exhaustion or process death.
No installed DEV rehearsal, large populated-DEV lock-time benchmark, populated
disaster restore, fresh-clone or real-IAM/provider acceptance is claimed.
The legacy audit runs in the existing bounded migration transaction; a large
legacy population can exceed its statement timeout and roll back that step.
Keep services stopped and plan an authorized migration window rather than
weakening retention or marking the step applied.
