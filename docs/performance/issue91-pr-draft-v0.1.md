# Prepared PR: Isolate local TEST resources and harden diagnostic evidence

Target: `sj-integrated`. Source: `feat/issue91-isolated-test-diagnostics`.
Implementation/live-evidence revision: `fe0407b06586950f99a6407aa33866ef08fc4c9f`.
Later preparation adds documentation and the narrow onboarding preservation guard;
TEST/application runtime implementation is unchanged. Not pushed or opened.
Preparation status: **READY for hosted-spend authorization**; see
[preflight and owner decision](issue91-integration-preflight-2026-10-18.md).
Refs #91; this does not resume Cluster 5 / PR #90.

## Problem and resulting behavior

The older local test helper can share persistent DEV PostgreSQL and Dapr resources.
This adds an opt-in, manifest-owned TEST stack with independent PostgreSQL container,
database/roles and volume; Dapr sidecar, placement, scheduler/storage and app/worker
IDs; internal network; dedicated ingress network; and loopback-only HTTP gateway.
Only the gateway joins both networks. Fixture authorization/models are synthetic;
DEV configuration/credentials are not forwarded. Existing DEV launchers, IAM,
production application semantics, migrations, shared fixtures, publication gates
and Cluster 4 safeguards remain unchanged.

The supported operating workflow is **Windows with Docker Desktop Linux containers**.
This is development/test infrastructure, not production readiness or real-model/IAM
quality acceptance. Linux container control tests do not establish Linux-host support.

## Original review and correction status

The [original review](Issue91_Independent_Review_2026-10-18.md) remains byte-identical,
including its CHANGES REQUIRED disposition. SHA-256:
`6a0508b7e75203e3ad998f069e38e68f33df648fd7faab98199ce0cd92efa092`.

| Finding | Implemented correction |
| --- | --- |
| Major: evidence access / symlinks | Private storage, narrowly scoped access, pinned no-follow I/O, regular-file/link checks and adversarial tests |
| Major: ingress collision | Both networks preflighted before build/Compose; negative regression proves no mutation |
| Major: Docker resource identity | Strict/full-ID receipts, inspected-ID equality and volume creation/backing comparison with replacement tests |
| Minor: Linux case | Case-fold only Windows paths; Linux regression |
| Minor: manifest interruption | Atomic replacement; preserve last valid receipt; conservative cleanup/reconciliation tests and documentation |
| Minor: diagnostics | Incremental output caps, sanitized browser/JUnit, locked strict timing bound and TIMEOUT/UNKNOWN outcomes |

The owner accepted these six corrections for PR preparation on 18 October 2026
and explicitly directed **no further independent review cycle**. This records an
owner decision, not a new independent approval. No unresolved material security
failure or unsupported configuration is waived. GitHub CI, separate hosted-spend
authorization and final owner merge approval remain required.

## Preserved verification

At implementation HEAD: **70 Linux controls passed**; **66 Windows controls passed,
four POSIX-only skipped**; **two host-isolation tests passed**. Two fresh simultaneous
stacks passed both HTTP/durable journeys. Owned worker kill/start, readiness and a
subsequent Chrome sign-in/create/Saved journey passed. Actual network/container/image,
mount/volume backing, Dapr app/control-plane/state ownership and PostgreSQL canonical
rows were verified. Foreign DSN/app/fault/cleanup identities, occupied ports and
cross-network PostgreSQL access were rejected; automatic ports, malformed/replaced
receipts, links, interrupted cleanup and partial retain have focused coverage.

Disposing one stack preserved its peer's identities, starts, storage mappings and
canonical/run counts. Both stacks were then disposed. Selected DEV identities,
start/restart/storage/network and database/role/schema/catalog receipts matched
before/after; background DEV writes were not frozen. Ruff/format, mypy (198 production
files), frontend build and explicit TEST-file TypeScript checks passed.

The private final index at
`%TEMP%/pii-issue91-delta-20261018-115901/final/index.json` binds 21 retained artifacts,
all rechecked intact during preflight. Its standalone `final-correction-report.md`
contains exact commands, image/host/dependency fingerprints and before/after receipts;
per-stack paths are in the index. Both 302-file contexts have digest
`5d75587a3e9b354ec59c7ede8b5684db736bcc78945b2eb1e707563f33ed51bf`;
both 49-package inventories have digest
`43d963a8748179e5131105e365078d4b518fa452061e4ad4897ef20f55e67f81`.
Dirty attribution includes the unrelated atlas edit, which remains uncommitted and
excluded. No later documentation tip or prospective merged tree is relabelled as
live-tested; no completed test suite was repeated in this preflight.

## Integration and onboarding correction

Fetched target: `b3eceb32e1ccaa43ee196fcbb2d36770d8b19756` (PR #93 / Issue #92).
Common base: `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`. There is no changed-file overlap
or simulated merge conflict; all 16 declared traceability reference digests match.
No accepted #92 file, report, mapping or workflow changes. No rebase/merge occurred.

The initial onboarding preflight rejected nine historical editor links and reported
92 CRLF/whitespace notices in the unchanged review; those findings remain documented.
The normalized-digest proposal failed byte-preservation validation and was not applied.
The owner authorized an exact-path **raw-byte SHA-256** registration instead. The
scanner checks it before text decoding, rejecting changed line endings/content;
legacy registrations and all other checks remain unchanged. Only the review gets
the historical whitespace attribute, and its bytes remain unchanged. All 16 focused
scanner tests pass, including unrelated/modified-file rejection and credential checks.
Onboarding verification passes over 4,275 tracked paths and 1,127 relative links,
and affected/full-PR diff formatting checks pass. No additional independent review occurred.

## Limitations and safeguards

- Docker volumes have **no universally immutable UUID**. Available creation/backing
  attributes detect many replacements but cannot prove nonreplacement. Local image
  IDs are not provenance attestations. Docker administrator/operator/fixture UID and
  trusted build inputs remain trust assumptions.
- **In-flight durable-operation recovery was not established**. The restart witness
  demonstrates readiness and successful new work afterward.
- **Linux-host ACL provisioning was not live-verified and is unsupported here**.
  Verified Linux container controls and host deployment acceptance are distinct.
- Validate all receipt targets before faults/disposal; reject ambiguous/missing or
  observably replaced resources, foreign mounts/networks/ports/endpoints and daemon
  changes. Atomic writes preserve valid manifests; interrupted removal/checkpoint
  recovery requires an explicit manual decision and never infers ownership.
- Gateway has egress; volume disk has no hard quota. Timings cover selected phases,
  not full-stack performance. No broad local regression rerun, load/stress, real-model/
  IAM acceptance, fresh-clone/multi-machine acceptance or WSL experiment is claimed.

## Rollback and cleanup

Retain evidence, then run the owned launcher with the exact manifest:
`python scripts/local_test_stack.py cleanup --manifest <manifest> --discard-state`.
Only prevalidated TEST receipt targets are stopped/removed, with checkpoints.
On ambiguous ownership, stop and preserve receipts for manual reconciliation.
Never use `compose down`, prune, broad deletion or DEV lifecycle operations.
Images, caches and private evidence remain. Revert this scoped tooling/docs if
needed; DEV application data requires no rollback.

## CI and approval boundary

With the onboarding blockers resolved, one ready PR selects five Foundation
jobs (scope, Python, web, integration/browser, gate) plus onboarding. Configured job
timeouts total 37 Linux minutes; expected rounded usage is 15-25 minutes; proposed
conservative allowance is **43 runner-minutes / USD0.40 total** (USD0.258 compute
plus USD0.142 storage contingency). The [preflight](issue91-integration-preflight-2026-10-18.md)
contains current pricing, storage/retention assumptions, the increase from the old
USD0.30 proposal and renewed-approval conditions. These are proposed allowances,
not GitHub-enforced runtime/storage caps. The existing 20-minute integration
limit remains a timeout risk. Hosted green does not replace the opt-in lifecycle
witnesses. No workflow was changed or triggered; no push/PR/merge was performed.

## Documentation

[Architecture](local-test-architecture-v0.1.md),
[operator and timing method](local-test-methodology-v0.1.md),
[implementation history](issue91-findings-v0.1.md),
[six-finding correction report](issue91-review-corrections-2026-10-18.md),
[owner decision, integration preflight and CI proposal](issue91-integration-preflight-2026-10-18.md).
