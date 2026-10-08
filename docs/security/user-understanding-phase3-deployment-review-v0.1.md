# Phase 3 Security and Deployment Acceptance Review — v0.1

**Status:** Focused review, **NOT production sign-off**.  
**Review date:** 8 October 2026  
**PR:** #36, reviewed HEAD `1c4a838bd5646a0ea40bfc77a18891673aca70e6`

## Verified from repository and CI

- CI run 37743675465: all seven reported jobs succeeded (fast Python/web, full Python 3.11/3.14, browser, and real PostgreSQL+Dapr matrices).
- Phase 3 application code and mocked orchestration exist; there were no paid model calls in the delivery report.
- Migration 0011 defines a SECURITY DEFINER purge function, a dedicated NOLOGIN owner, and revoked-evidence identity barriers; ordinary immutable evidence triggers remain, with a narrow controlled-delete exception.
- Migration 0012 provides an empty-by-default restore gate; `PostgresRestoreFence` requires a caller-supplied external epoch and a matching stored epoch.
- `AuthorizedKnowledgeCapability` checks authentication/authorization, task ownership, restoration and personalization control before retrieval.
- The runtime service includes retention reconciliation; its deployment authority and operational alerting configuration are not yet proven.

These findings are based on code and CI inspection, **not** a line-by-line proof of safety for every path or a real production environment audit.

## Required deployment acceptance checks

| Priority | Control | Required evidence | Current verdict |
| --- | --- | --- | --- |
| P0 | Restore-deletion authority independent of DB backup | External epoch storage, independent deletion ledger, documented restore runbook, actual restore rehearsal proving old knowledge inaccessible | BLOCKED |
| P0 | Least-privilege purge credentials | Runtime service login lacks schema/table ownership, superuser, lifecycle role membership and purge EXECUTE; separate authorized retention login only | UNVERIFIED |
| P0 | 30-day provider and backups retention | Provider policy, backup/replica/export inventory and observed purge window including snapshots | UNVERIFIED |
| P0 | Legacy unknown-age evidence | Owner-scoped inventory, verified ages or quarantine/explicit retirement decision; no invented timestamps | BLOCKED |
| P0 | Restore gate fail-closed across all learning/manage/retrieve entry points | API/worker deployment configuration test with missing/mismatched external epoch | TESTED IN APPLICATION; DEPLOYMENT UNVERIFIED |
| P1 | Retention scheduling and failed-sweep alerts | Housekeeper executes under authorized identity, bounded scan completes, PENDING outcomes page operators, expiry lag monitored | UNVERIFIED |
| P1 | Logs, traces, Dapr storage, model provider copies | Actual runtime/logging/tracing/backup inventory and redaction inspection | UNVERIFIED |
| P1 | Task lifecycle and source expiry | Recovery/cancellation semantics reviewed for every persistent reference; no silent indefinite old transcript retention | APPLICATION TESTED; RELEASE REVIEW PENDING |
| P1 | Branch protection / merge policy | Latest complete CI, reviewer acknowledgment of unresolved deployment gates, no claim of production rollout | CI PASSED |

## Focused code review considerations

1. **Privileged SQL lifecycle:** verify deployment migration and grant scripts are executed by properly separated principals. The SQL function's `SECURITY DEFINER` owner must have only the minimum capability needed. Validate no application runtime connection can invoke the function by default. Inspect trigger behavior in a non-superuser integration run, not only a migration-owner test.
2. **Restore epoch:** a database-stored value is **not** independently authoritative if an old backup also contains that value. Rotate the external epoch and reconcile deletion records before unlocking after restore. Missing configuration must prevent all relevant knowledge access, not quietly fall back to normal operation.
3. **Partial deletion:** `DeletionResult` appropriately reports logical revocation with application purge pending and backup status unverified. Product UI must never translate that to “all copies permanently deleted.”
4. **Unknown-age evidence:** migration 0008 preserves NULL timestamps. Do not backfill the migration date or include legacy unknown-age records in automatic expiry; they need explicit age evidence or a compliant quarantine plan.
5. **Safely handled inference limits:** mock-based learning and reviewer injection do not establish semantic accuracy or comprehensive detection of sensitive inferences. Production learning remains disabled pending Phase 4 quality evaluations.
6. **Release policy:** application code may merge behind disabled/inaccessible production features after reviewer approval, but that is **not** acceptance of production privacy guarantees.

## Next concrete actions

- Create a deployment-role conformance script/test that fails on excess privileges and verifies restricted purge EXECUTE under a non-owner login.
- Provide an external restore epoch + deletion ledger procedure and execute one synthetic backup restore drill.
- Inventory storage replicas, backup retention, logger/tracer payloads and Dapr state retention.
- Inventory unknown-age legacy evidence under authorized scope and choose a permitted age/quarantine strategy.
- Wire explicit operational alerting for retention `PENDING`, restore mismatch and overdue expiry.
- Reassess production enablement after these P0 checks; keep Phase 3 privacy acceptance OPEN until then.

**No paid model testing is authorized by this review.**
