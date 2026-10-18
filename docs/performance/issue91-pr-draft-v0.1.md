# Prepared PR: Isolate local TEST resources and retain diagnostic evidence

Target: `sj-integrated`. Source: `feat/issue91-isolated-test-diagnostics`.
Not pushed or opened; hosted spending requires separate owner approval.

## Problem and resulting behavior

The older local test helper shares DEV PostgreSQL and Dapr control-plane resources,
so a test worker or teardown can interfere with persistent development workloads.
This adds an opt-in manifest-owned TEST stack with independent PostgreSQL/storage,
Dapr sidecar/scheduler/placement and worker identities. All fault/disposal targets
are checked against recorded ownership before mutation. A loopback-only ingress
gateway exposes the synthetic UI/HTTP fixture while the worker and database remain
on an internal network. Normal DEV code and launchers are unchanged.

Record consumed source/patch hashes, immutable local image IDs, installed dependency
inventory and schema versions. Test-only observers separate pytest phases, migration
checks and worker SDK lifecycle timings, with bounded payload-free output.

Closes #91 after accepted review; does not resume or modify PR #90.

## Validation

- Repository Ruff/format and mypy pass; 30 focused control tests pass.
- 131 Vitest tests and TypeScript/Vite build pass.
- Two concurrent real TEST stacks pass host negative/isolation checks.
- Actual PostgreSQL/Dapr HTTP journeys and real Chrome UI journeys pass; one UI
  journey follows an owned worker crash/start.
- Disposing one stack preserves the other's container identities and persisted
  count. DEV closing comparison and final committed-source evidence are in
  [findings](issue91-findings-v0.1.md).

No broad regression, stress run, hosted CI or paid operation was executed. Fixtures
do not establish real IAM/model quality. Independent platform/security review and
normal latest-head hosted gates remain required before merge.

## Risk and rollback

TEST-only code/infra/dependency lock; no production source or migration changes.
Docker administrator privileges remain a trust boundary. OS temporary evidence
needs private export for long retention; image caches remain after disposal.
Rollback uses only the manifest's guarded cleanup and removal of this tooling's
changes; persistent DEV state requires no rollback.

## Proposed hosted authorization

One ready-PR verification cycle only: expected 15-25 runner-minutes, allowance 43
rounded/setup Linux minutes, proposed USD0.30 total ceiling including storage
margin. No FULL, rerun, merge or model/search spending. No push/PR creation until
explicit approval. See the pricing assumptions in the findings.
