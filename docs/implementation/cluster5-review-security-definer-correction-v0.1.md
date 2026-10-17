# Cluster 5 independent privileged-lifecycle correction review

17 October 2026. Independent reviewer `/root/system_reviewer`; no production or
database mutations. Reviewed all new functions, triggers and grants in migrations
0032–0034, including both new SECURITY DEFINER wrappers and their renamed internal
predecessors. Independently inspected catalog ACLs in the preserved failed-test
database and the fresh corrected disposable database.

## C5-B2-13 — Critical original finding: replacement purge retained PUBLIC execution

The first migration 0033 definition of `pii.purge_expired_evidence(text,text)`
created a SECURITY DEFINER function owned by `pii_evidence_lifecycle` without
revoking default PUBLIC EXECUTE. The function accepts an owner parameter and can
revoke/purge that owner's eligible evidence, private derivatives and source-dependent
knowledge. It is intentionally powerful and cannot be callable by arbitrary SQL
principals merely because they can access the schema. This violates the established
owner/retention authority boundary; it is not a harmless test discrepancy.

The implementing agent discovered the failure via the existing
`test_orphan_admission_expiry_blocks_late_dispatch_and_unprivileged_purge` denied-call
assertion under `pg_read_all_data`. The independent catalog query on retained
`pii_c5_full_tests` confirmed:

```text
proname=purge_expired_evidence; prosecdef=true; proacl=NULL;
has_function_privilege(pg_read_all_data, EXECUTE)=true
```

NULL ACL here inherits PostgreSQL's default function execution permission. No
privileged deletion was invoked by the reviewer; these were read-only catalog
checks. Preserve the original failing run/database evidence and do not relabel it
as a prior pass.

## Targeted resolution and independent verification

**Resolved in corrected source and fresh migration ACLs.** Migration 0033 now
explicitly revokes ALL on the replacement wrapper from PUBLIC after assigning
the existing lifecycle owner. It also revokes PUBLIC from the renamed internal
function. Migration 0034 already revokes PUBLIC from its replacement research
purge and renamed predecessor, and explicitly removes application-role execution
on the latter. No new callable purge principal or role membership is granted.

Read-only inspection of fresh `pii_c5_privilege_fix` confirmed all four relevant
functions:

| Function | Owner | SECURITY DEFINER | Search path | Explicit EXECUTE ACL |
| --- | --- | --- | --- | --- |
| purge_expired_evidence | pii_evidence_lifecycle | true | pg_catalog, pii | lifecycle owner only |
| purge_expired_evidence_v32 | pii_evidence_lifecycle | true | pg_catalog, pii | lifecycle owner only |
| purge_research_artifacts | pii_evidence_lifecycle | true | pg_catalog, pii | lifecycle owner only |
| purge_research_artifacts_v33 | pii_evidence_lifecycle | true | pg_catalog, pii | lifecycle owner only |

Independent `has_function_privilege(...,'EXECUTE')` checks returned **false** for
both `pii_app` and `pg_read_all_data` against every function in that table.
`pg_has_role('pii_app','pii_evidence_lifecycle','MEMBER')` returned **false**.

The definer wrappers use the established NOLOGIN lifecycle role, fixed search
paths and schema-qualified table/helper references. Their grants narrowly extend
that role's existing source-dependent purge work. New migration 0032 helper and
trigger functions are invoker functions, not additional elevated owner-selection
APIs. Application grants add SELECT/INSERT for new operational tables without
granting privileged delete or lifecycle-role membership. No remaining definer
execution bypass was identified in this targeted review.

**Disposition: original Critical finding resolved; continue relevant fresh isolated
regression before any paid study.** Existing denied-call and controlled lifecycle
execution tests must pass together; ACL inspection alone does not validate complete
purge ordering, idempotence, concurrency or privacy propagation. The implementing
agent's fresh test run was still in progress at this review. Final engineering and
semantic acceptance remain separate checkpoint 3/Gates C–D obligations.
