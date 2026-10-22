# Provider Administration: Docker DEV privilege correction

21 October 2026. Follow-up to the independent owner review of published
`24aed570f50ce64ac8f34a6f655b30059a742c00`. This correction supersedes that
candidate's database-privilege assurance; other recorded test evidence remains
historical evidence rather than a claim that those suites were rerun here.

## Reproduction and correction

The owner finding is confirmed. Docker DEV first applies migrations, then
`pib.bootstrap.local_dev migrate` broadly grants application DML. That later
grant restores privileges that migration 0042 revoked. Testing migrations alone
missed the actual effective application privileges.

Reproduction used a new isolated local PostgreSQL container with the exact DEV
`infra/postgres/init.sh` initializer, pinned PostgreSQL 17.6 image and published
review image's real `migrate` command. Shared DEV and its database were not
migrated, stopped or redeployed. No provider credentials or paid calls were used.

Append-only migration 0043 contains the complete, idempotent privilege policy.
Historical migrations 0001–0042 are unchanged. The Docker CLI now delegates to
`migrate_database()`, which retains the previous bootstrap sequence and reapplies
the frozen 0043 policy after its broad grants, inside the same transaction.
This also repairs bootstrap reruns when schema 0043 is already recorded. A
failure rolls back the broad grants; no temporary broad grant is committed.

The policy clears table and independent column ACLs for both `pii_app` and
`PUBLIC` on the four provider tables before restoring the permitted rights.
It creates no new identity, model option, financial mechanism or configuration.

## Exact effective privileges

The before and after columns describe the real `pii_app` login after the complete
old and corrected Docker migration commands, respectively. `UPDATE(columns)`
does not grant table-wide UPDATE or allow changing provider identity.

| Object in `pii` | Before | After |
| --- | --- | --- |
| `provider_administration` | SELECT, INSERT, UPDATE, DELETE | SELECT; UPDATE(enabled, budget_usd, model_id, version, updated_by, updated_at) |
| `operator_provider_controls` | SELECT, INSERT, UPDATE, DELETE | SELECT |
| `operator_provider_usage` | SELECT, INSERT, UPDATE, DELETE | SELECT |
| `operator_provider_control_audit` | SELECT, INSERT, UPDATE, DELETE | SELECT, INSERT |
| `operator_provider_control_audit_audit_id_seq` | USAGE, SELECT | USAGE |

TRUNCATE, REFERENCES, TRIGGER and PostgreSQL 17 MAINTAIN were false before and
remain false after on all four tables. The audit sequence's UPDATE privilege
remains false. Provider identity has no column UPDATE privilege after correction.
The other six configuration columns have UPDATE but no INSERT/REFERENCES grant.
No independent INSERT/UPDATE/REFERENCES column grants remain on obsolete tables.
Existing immutable triggers remain defense in depth; rejected direct DML now
fails with PostgreSQL permission error `42501`, before relying on those triggers.

The real application role is neither table owner nor a member of `pii_migrator`.
Tests also check it has no superuser, role/database creation, replication or
RLS-bypass attributes. Injected table/column grants through `PUBLIC` are removed
on the next bootstrap. No other role membership or IAM permission is changed.

## Preserved behavior and evidence

Actual `pii_app` connections test the following, without `SET ROLE` simulation:

- ADMIN-authorized repository updates, SELECT FOR UPDATE, RETURNING, audit
  insertion/sequence use and stale concurrent-update rejection.
- Configuration rollback when audit insertion fails; regular-user denial remains.
- Fifteen forbidden direct INSERT/UPDATE/DELETE/TRUNCATE operations, including
  identity changes, audit alteration and historical usage mutation, each requiring
  SQLSTATE `42501`. Each attempt rolls back even if a regression permits it.
- Bootstrap repetition at schema 0043 and repair of injected table, column and
  PUBLIC grants, including effective per-column checks.
- Runtime start, exact replay, checkpoint/resume, model-operation accounting,
  ambiguity protection and successful operation replay without a second attempt.
- Unchanged obsolete usage receipts across updates, denied mutations and reruns.
  A synthetic unresolved receipt seeded before the upgrade remains unchanged.
  Comparing the before/after effective table privilege matrices also confirmed all
  92 unrelated table privilege sets are identical across all eight checked rights.

Budget remains stored and **not enforced**. Existing financial implementations,
campaign ceilings, unresolved-charge protections and programme permissions are
unchanged. The existing restricted `research_programs.lock_revision` permission
is still usable while table-wide programme UPDATE remains denied.

## Verification and review

| Check | Actual result |
| --- | --- |
| Old packaged Docker migrate, after actual DEV initializer | Reproduced the four broad table privilege sets above |
| Corrected Docker image build and real migrate command | Passed on the isolated initialized database |
| Focused PostgreSQL: privilege tests + existing provider administration + PostgreSQL Runtime tests | 44 passed, 72.65 seconds |
| Final expanded actual-role privilege tests | 18 passed, 31.19 seconds; no skips |
| Focused CLI/provider/security unit tests | 37 passed |
| Ruff lint / formatting | Passed; 1,361 Python files formatted |
| Strict mypy | Passed; 255 source files |
| Onboarding/documentation checks | Passed; 4,684 paths and 1,700 relative Markdown links |

The first Runtime fixture attempt reused an idempotency key for a different
request (17 passed, one failed). A subsequent attempt omitted required resume
arguments (43 passed, one failed). Both were fixture defects and were corrected
to use the existing Runtime contract, without changing production safeguards.
The later 44-test run passed; the final expanded actual-role result is separate.
The failed run log and final command output are retained outside Git with the
existing local verification artifacts under `.codex/work-preservation`.

Independent agent security/cross-boundary review found no Critical/Major issue
in the correction, including table/column/PUBLIC revocation, atomic bootstrap
reassertion and financial preservation. Final expanded actual-role verification passed; the reviewer
confirmed the correction is within scope and independently reran the 37 focused
unit tests successfully (3.12 seconds). This is not owner acceptance or a substitute
for the existing five human review lanes and merge gates.

Frontend/browser and full PostgreSQL/Dapr suites were not rerun for this bounded
database-grant correction. Their earlier results and exact skips remain in the
[original engineering report](provider-administration-v0.1.md). No UI, Dapr,
financial implementation, historical migration or model selection code changed.

The [Windows/Docker guide](../development/provider-administration-local-dev.md)
now includes migration 0043. Runtime execution continues to use the `pii_app`
login; migrations use the existing migrator. No PR, hosted workflow, deployment,
merge, paid operation or historical data deletion is part of this correction.

The subsequent [PR #112 CI correction](pr112-ci-correction-2026-10-22.md) supplies
the disposable authenticated application-role fixture and corrects the TEST
restart witness. It preserves this privilege policy and its original assertions.
