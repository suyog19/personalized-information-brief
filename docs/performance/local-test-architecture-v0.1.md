# Independently owned local TEST architecture v0.1

18 October 2026. Scope: Issue #91, based on integration
`cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66`. Production hosting is undecided.

The [working application](../architecture/current-working-system.md),
[core invariants](../architecture/core-invariants.md) and
[Runtime contract](../architecture/pii-agent-runtime-capability-contract-v0.1.md)
remain authoritative. No production module, migration, prompt, semantic contract,
IAM policy or publication gate changes. C4 quarantine and paused PR #90 remain.

Supported scope for this milestone is the demonstrated **Windows host with Docker
Desktop Linux containers**. Linux container filesystem controls were verified;
Linux-host ACL provisioning was not live-verified and is not a supported deployment
configuration. Its implementation/prerequisites below are not Linux-host acceptance
or authorization to deploy it. See the [owner decision and integration preflight](issue91-integration-preflight-2026-10-18.md).

## Topology and trust

`compose.test.yaml` is JSON-compatible Compose YAML, rendered from a frozen,
allowlisted source context by `scripts/local_test_stack.py`. It does not extend
DEV Compose, consume `.env`, read DEV credentials or reuse DEV infrastructure.

```mermaid
flowchart LR
    Browser[Local synthetic browser] --> Gateway[Loopback TEST gateway]
    Gateway --> Runner[TEST HTTP and durable worker]
    Runner --> Sidecar[Owned Dapr sidecar]
    Runner --> PG[Owned PostgreSQL]
    Sidecar --> PG
    Sidecar --> Placement[Owned placement]
    Sidecar --> Scheduler[Owned scheduler and storage]
```

PostgreSQL, placement, scheduler, sidecar and runner attach only to the run's
internal network. Gateway alone also joins a dedicated ingress network and
publishes `127.0.0.1:<validated-port>:8000`. Its standard-library HTTP implementation
always forwards to `runner:8000`; it is not a CONNECT/general-purpose proxy.
Request/response sizes are bounded. There are no bearer or access logs.

The gateway is necessary on this Docker Desktop host: publishing a port directly
on an internal-only network produced no active port mapping. The earlier failed
browser witness is preserved. No external proxy image/dependency was introduced.

Each contributor/run has a unique project, Dapr app/worker identity, placement and
scheduler identity, network names, container names, database name, PostgreSQL and
scheduler volumes, component scopes and evidence directory. Fixed service aliases
and internal ports exist only inside that run's network. State table prefixes may
match between runs because the PostgreSQL containers/databases are independent.

PostgreSQL initializes distinct migrator, application and Dapr roles with public
synthetic fixture passwords. The bounded schema/HTTP witness uses the migrator,
as existing fixture composition does; it is not application-role least-privilege
acceptance. Dapr uses its own role. No DEV database is opened by the launcher.

The runner uses existing synthetic model/authorization fixtures through normal
PII-owned composition. It rejects live/legacy provider and PIB configuration,
validates its manifest and checks the actual Dapr metadata app ID before worker
startup. Ordinary DEV still requires real platform DEV IAM. Synthetic owners in
this isolated fixture are not an IAM bypass in the normal application.

## Ownership and lifecycle

Manifests live under the operator's OS temporary directory at
`pii-test-v1/<project>/manifest.json`. Contributor names are lowercase, at most
14 characters, and run identities are random UUIDs. Manifest identity fields,
DSNs and app IDs must match their deterministic TEST derivation. Image references
are immutable local SHA-256 identities. The Docker endpoint must be local and
its engine ID is checked on subsequent operations.

Before any build or Compose operation, reject occupied ports, container/volume
names, both private and ingress network names, and changed source contexts.
An exclusive operator lock serializes operations on a manifest. Interrupted locks
are not automatically stolen; establish that the owner process exited before
manually removing only that run's lock.

Before fault injection or disposal, inspect every receipt target. Require matching
TEST/run/project labels, names, service identities, image IDs, network memberships,
host port bindings and allowed volume/bind sources. Reject foreign endpoints on
the network. Docker Desktop's translated Windows mount syntax is normalized only
to an exact expected path. Never accept a broad directory prefix or Docker socket.

Fault targets are restricted to the manifest's PostgreSQL, sidecar or worker
container IDs. Actions are bounded `stop`, `start` or fixed-signal `kill`; there
are no arbitrary Docker/shell arguments. A successful start command is not proof
of recovered application behavior; obtain readiness/journey evidence separately.

`retain` recovers receipts after interrupted setup without restarting services or
promoting a failure to PASS. `cleanup --discard-state` validates all targets before
its first mutation, writes a disposal receipt, stops/removes only those targets
and checkpoints completed removals. It never runs `compose down` or Docker prune.
Evidence, build contexts, images and build caches remain. Failed runs are never
automatically retried, restarted or cleaned up.

Receipts require complete container/network IDs and exact inspected-ID agreement.
Volume receipts bind name, creation timestamp, driver, options, scope, mountpoint
and optional status/backing data. Only local-driver, local-scope, option-free
volumes at the expected Docker data path are supported. Changed or unsupported
backing fails closed. Docker volumes have no universally immutable UUID: identical
attributes after replacement, especially within timestamp precision, can evade
replacement detection. This is conservative attribute checking, not perfect
replacement detection or a boundary against a Docker administrator.

Run directories are private (POSIX 0700; Windows operator/SYSTEM DACL). Linux
requires `setfacl`, `getfacl` and libacl; the evidence directory grants only the
operator and UID 10001, with no group/other access. Its default ACL grants these
same users access to new evidence. The manifest grants UID 10001 read access only.
Other mounted source/configuration files are readable synthetic inputs. Windows
Docker Desktop presents synthetic POSIX permissions in the guest; host DACLs govern
the host files. The fixture UID, operator, trusted image/source inputs and Docker
administrator remain trust assumptions.

POSIX evidence I/O pins every ancestor using directory descriptors and NOFOLLOW,
then uses relative file operations. Windows pins ancestors with handles denying
rename/delete and rejects reparse points. Leaf links, hard links and nonregular
files are rejected. Atomic sibling replacement and fsync preserve the previous
manifest until replacement commits; POSIX also fsyncs its directory. Windows
power-loss durability is filesystem-dependent. Atomic replacement does not update
an already-mounted file inode on Linux: the runner intentionally reads its
immutable startup manifest, not subsequent host lifecycle checkpoints.

If removal succeeds but checkpointing is interrupted, subsequent cleanup stops
on the missing receipt target. There is no automatic reconciliation or ownership
guess. Preserve the last valid manifest, disposal receipt, daemon identity and
removal-command evidence for manual review; any manual repair requires a separate
operator decision. Never substitute a same-name replacement. Orphan `.pending-*`
files after abrupt termination are retained; they are not promoted to manifests.

This protects against accidental cross-environment operations. It is not a
security boundary against a hostile Docker administrator or someone who can
rewrite the operator's files while operations execute. Resource identity checks
cannot make Docker's separate inspect/mutate calls atomic against such an actor.

## Source and evidence

The build context contains selected source, migrations, fixture support, TEST
scripts, pinned locks, Compose/components and built UI assets. It excludes `.git`,
local private data, environment files, AWS caches, ledgers and evaluation results.
It is not a repository clone. No whole-checkout or Docker socket mount enters the
runner. Source is baked into a separate image; the DEV image tag is never replaced.

Record Git commit, dirty state, tracked patch hash, exact consumed-file hashes and
context hash. New/untracked consumed files are included in the file map even though
Git diff does not include them. At boot, compare all 198 installed production Python
files with the context, and retain installed-source, package, image, schema and
resource identities. A local image ID is not a registry provenance attestation.

The existing runtime lock remains unchanged. `requirements-test.lock` pins and
hashes pytest and its additional dependencies. Versions do not claim bit-for-bit
reproducibility of every build layer or host/browser installation.

## Resource allowance and contributor model

Configured aggregate caps: **3.75 logical CPUs and 3,200 MiB container RAM** across
six services. Temporary filesystems are bounded; no hard volume disk quota is set.
Plan 5 GiB writable storage per run and additional shared image/build-cache space.
Stop/retain on unexpected disk growth; do not prune unrelated workloads.

Warm readiness target: 30-90 seconds. Compose readiness deadline: 120 seconds,
outer command: 150 seconds; first dependency/image preparation is separately
bounded to 600 seconds. Cleanup uses 15-second container stop bounds. These are
configured budgets, not performance guarantees.

Start with one active stack per contributor. Two coexisting stacks have local
evidence; five concurrent stacks on this workstation are not established. Five
contributors should use their own machines, accounts and manifests. The source
storage Windows/ext4/hybrid comparison remains a separately approved experiment;
no WSL settings or repository location changes are made here.
