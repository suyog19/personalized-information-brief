# Issue 91 implementation findings v0.1

18 October 2026. Target: `sj-integrated`, verified locally and with read-only
`git ls-remote` at `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66` before work.
Branch: `feat/issue91-isolated-test-diagnostics`. Implementation commit:
`c778819aee1863e8c2a2adc3d03c14199b101ddb`. Follow-up operator hardening:
`461d17de576fdbe48ddaf21eb63d4b0d431c775a` (port selection and receipt recovery).
No source push, PR creation, hosted CI,
merge, paid provider operation or production deployment is performed.

## Scope and gates

The [architecture](local-test-architecture-v0.1.md) and
[method](local-test-methodology-v0.1.md) define the fixture trust boundary and
acceptance witnesses. Product/platform tooling changes are separate from shared
domain contracts. Independent platform/security and cross-boundary review remain
pending before merge; no independent approval is fabricated.

There are no changes under production `src/`, historic migrations, frozen eval
partitions, prompts, provider/evaluator policy, spend ledgers or PR #90. The existing
atlas `integrity.json` modification remains unstaged; its working-byte SHA-256 is
`156b2a299e2de523e47e724e285b8e2a133c950b6bfa620e99de9ca01f4f5e20`.

## Measured focused verification

| Check | Result |
| --- | --- |
| Ruff repository lint / format | PASS; 1,028 Python files at closing check |
| mypy | PASS; 198 production source files |
| `pytest tests/unit/test_local_test_stack.py -q` | Final 30 PASS / 0.43s; no skips |
| Vitest | 131 PASS in 9 files / 28.13s |
| TypeScript and Vite | PASS; final build 2.24s |
| Concurrent TEST B/C host isolation witnesses | 2 PASS / 9.24s |
| TEST B HTTP/PG/Dapr journey | 1 PASS / suite 4.399s |
| TEST B Chrome UI journey | 1 PASS / 7.584s runner elapsed |
| TEST C HTTP/PG/Dapr journey | 1 PASS / suite 3.082s |
| TEST C Chrome after owned worker kill/start | 1 PASS / 6.069s runner elapsed |
| Final committed-source HTTP/PG/Dapr journey | 1 PASS / suite 1.460s |
| Final committed-source Chrome after worker kill/start | 1 PASS / 5.586s runner elapsed |
| Final stack/peer host isolation witnesses | 2 PASS / 7.26s |
| Closing onboarding integrity | PASS; 4,269 tracked paths / 1,100 relative Markdown links |

These timings are individual witnesses, not a benchmark distribution. Both B/C
stacks had 31 applied migrations in independent databases. All 198 installed
production Python files matched their consumed source contexts; shared installed
source-map digest: `3b078931f4d3a3984d9a094c4a7a6eb520bd2379e397cac8bd3f6b5d527a40cd`.

Live negative witnesses rejected a foreign DSN, Dapr app ID, worker fault target,
volume cleanup target and occupied loopback port. A direct connection from C's
worker to B's PostgreSQL IP was blocked. After disposing C, B's six container IDs,
start times and persisted run count (two) were identical to its pre-disposal
receipt. This demonstrates the exercised boundary, not resistance to a Docker
administrator or every possible fault sequence.

Selected raw evidence remains outside Git under the operator temporary directory:

- `pii-issue91-verification/`: focused unit/host JUnit and DEV before/after receipts.
- `pii-test-v1/pii-test-issue91b-ddb3e3405d5c49c4a9a10e345758621b/`: B evidence.
- `pii-test-v1/pii-test-issue91c-27f1b98e841847f5ad99075d90e8910c/`: C evidence.

Context B digest: `3c135cc5e1ec082ea86dfbc967f5c5a4cd3f395ac98be5e340b1f75471514fc9`.
Context C digest: `136e04708deeb371c6227ecee140cce6d3ba989bfca6390d62eab1d62b7cc481`.
Final confirmation used implementation commit `c778819aee1863e8c2a2adc3d03c14199b101ddb`:
context `940688e2b7723519b30c2fcc7a71210d513bb25893e95a96a60c3870d43fd3d8`,
image `sha256:4935aa8d644265694e3f9597d4f1887f2e550b8ab283b41146adf77a5004d12f`.
Its source context includes built UI assets and labels the preexisting atlas
modification/unfinished documentation as dirty; consumed implementation files are
at the stated commit. Raw evidence is under
`pii-test-v1/pii-test-issue91final-ef0a3b23b5eb4a47938c89e6966f9404/`.

All final timing records use observer format version 1. There are 62 individual
migration/check events: 31 on fresh startup and 31 checks after worker restart.
Measured pytest phases: setup 0.000513s, call 1.319614s, teardown 0.000180s.
These are separate from JUnit suite elapsed time; the difference is not assigned
to application execution. Earlier contexts retain their exact pre-commit
attribution and are not relabelled as final-commit tests.

The subsequent host-only hardening commit does not change the runtime, fixtures or
timing observer. Its new receipt-replacement negative witness and corrected port
fixture are covered by the 30-test closing result; default manifest creation
also succeeded. The Docker journey images remain explicitly attributed to
`c778819`, rather than being relabelled as `461d17d` images.

Closing read-only DEV comparison passed: all five PII DEV container IDs, image IDs,
start times, restart counts and volume bindings are unchanged. Migration registry
remains 21/max21; database and PII-role catalogs match before/after. Ordinary DEV
background writes were not frozen or checksum-compared. There were no diagnostic
DEV application writes, migrations or lifecycle operations. No containers,
networks or volumes with this task's TEST label remain after guarded disposal.
Private evidence and image/build caches remain intentionally retained.

## Preserved development failures

The first guard-test run found that Windows cannot unlink an open operator lock;
the implementation now closes the exclusive creation handle before unlinking.
A first filtered-environment build failed; no passing result is assigned to it.
The OS-variable allowlist was completed and subsequent builds passed. That failure's
exact cause was not independently established.

A healthy first stack then failed receipt collection because Docker Desktop used
`/run/desktop/mnt/host/c/...` for one legitimate bind mount. Exact Windows-path
normalization and a regression witness corrected the collector; its evidence was
retained before guarded disposal.

The next durable journey passed, but the browser received connection refusal:
the internal network had accepted host port configuration without publishing it.
The dedicated gateway corrected the topology; subsequent B/C browser witnesses
passed. Earlier manifests, JUnit and failed browser result remain preserved.
No fixture ID changes, retries, weakened expectations or production repair were
used to relabel these failures. Pre-commit timing records remain identifiable by
their own context digests; committed observer format v1 separates format version
from migration version.

## Limits and unrun work

Closing guard verification also exposed a default-port-selection defect: OS
ephemeral ports stayed above the TEST range during 32 probes. A test first skipped
and a subsequent attempt failed; both receipts remain private. Allocation now
samples the allowed range and checks exclusive binding instead of depending on
the OS ephemeral range. Receipt recovery also now refuses to adopt a replacement
for an already recorded resource ID. Neither correction relaxes an assertion or
changes production semantics. Earlier receipts retain their original outcomes.

No broad Python integration/runtime suite, A1-A14 sweep, load/stress test, hosted
CI, paid semantic evaluation, normal DEV IAM/browser journey or WSL A/B/C experiment
ran. No five-machine/fresh-clone acceptance is claimed. PostgreSQL/sidecar fault
targets exist but only the worker crash/start path was exercised here.

The fixture API uses a synthetic migrator role; least-privilege application-role
acceptance is separate. Existing cached Dapr image IDs are recorded; this task does
not assert a new placement/scheduler binary provenance attestation. CLI failures
are deliberately terse; raw runtime logs are not automatically exported.

Evidence is in OS temporary storage until privately exported. Image/build caches
remain, volume storage has no hard quota, and abrupt operator termination can
require inspected lock/receipt recovery. Cleanup never guesses about ownership.
SDK readiness timings exclude interpreter/container startup. Test call time still
combines application execution and waiting; no pooling, telemetry or reconciliation
optimization has been attempted.

## Hosted approval boundary

The existing routing selects both FAST jobs and complete INTEGRATION for this
change, plus onboarding integrity. Workflow timeout totals are 37 Linux job-minutes
(scope 2, Python 5, web 5, integration 20, gate 2, onboarding 3). No workflow or
timeout is changed. The historical 1,767-second local Cluster 5 run is not a forecast
for this branch's hosted duration; the existing 20-minute integration timeout is
still a risk.

Planning estimate: 15-25 runner-minutes for one ready-PR cycle, **43 rounded/setup
minutes as a conservative authorization allowance**. At the published Linux 2-core
rate of USD0.006/minute, 43 minutes is USD0.258. Proposed total ceiling **USD0.30**
includes USD0.042 storage/measurement margin. This is an estimate, not a platform
hard cap or invoice; included allowances are unknown. See GitHub's
[runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing),
checked 18 October 2026.

Request separate authorization before pushing/opening the one ready PR. No FULL,
automatic rerun, workflow change, merge or model/search spending is included.
Prepared [PR text](issue91-pr-draft-v0.1.md) is local only.
