# Source-policy activation and lifecycle contract v0.1

**15 November 2026, #187 local demo amendment:** the owner directed automatic
preparation of the exact project-authored synthetic replay pilot in genuinely new
Academic Demo installations. The existing operator initializer enrolls the empty
original baseline, stages the approved replay revision and activates it through
the same service/witness protocol. No manual user policy step, new rights store,
third-party licensing authority, retained-installation repair or witness bypass
is introduced. Concrete HTTPS-shaped `.invalid` locators identify local replay
only; their exact CONTROLLED_FIXTURE grants authorize bounded file materialization,
not public network acquisition. Existing restrictions, revocation, deadlines,
permit lineage, privacy and independent publication authority apply. Ordinary
DEV/cloud do not admit this exception. [Candidate evidence and pending gates](../implementation/epic-187-snapshot-pilot-v0.1.md).

**Status: design checkpoint approved for isolated implementation and deterministic tests.**
Recorded 10 November 2026 for [issue #165](https://github.com/suyog19/personalized-information-brief/issues/165).
The [owner's follow-up review](https://github.com/suyog19/personalized-information-brief/pull/166#pullrequestreview-5843554067)
approved contract revision `1c291d6` on 10 November 2026, followed by explicit GO in
the implementation session. This is the normative implementation contract; release,
live activation and semantic acceptance remain separate and unauthorized here.
The [checkpoint and scenario matrix](../implementation/issue-165-design-checkpoint.md)
records review status, implementation boundaries and verification requirements.

## 1. Decision in plain language

Source configuration can change without replacing a funded research programme.
An operator can add or update grants, retire them from future acquisition, and
explicitly revoke rights. Evidence records keep the exact authority they used.
Retirement alone does not revoke previously acquired rights; expiry, actual rights
withdrawal, applicable explicit restrictions and ordinary privacy/retention controls
still govern historical use. An empty active grant list is valid.

The researcher receives current, conditional capability information. It does not
receive an unrelated positive source list merely because that list is configured.
The application remains the only authority to admit a URL/operation or publication.

## 2. Scope, authority and deliberate changes

This contract extends application-owned source authority within the existing
integrated DEV application. It adds no agent, service, workflow engine, provider,
external dependency, model call or financial ledger. CanonicalIntent, Intent
Formation Agent semantics and independent publication authority do not change.

Governing boundaries are [core invariants](../architecture/core-invariants.md),
[application orchestration](../architecture/application-orchestration-product-boundary-v0.1.md),
[Runtime capability ownership](../architecture/pii-agent-runtime-capability-contract-v0.1.md),
[Task Privacy](task-privacy-v0.2.md), and existing immutable programme/operation and
evidence-retention contracts. [Research discovery](research-discovery-reuse-v0.1.md)
remains separate from source acquisition. Vendor SDK objects remain adapter-local.
Policy activation does not broaden the accepted intent's subject, source constraints,
owner/task scope, consent or private-data disclosure authority.

Review is required for these specific amendments to current behavior:

1. A retired positive grant remains resolvable for an existing permit; it need not
   remain in the active acquisition configuration.
2. An approved source-policy binding can supersede the original source selection
   for future operations without mutating programme, capacity or funding identity.
3. Cloud validation permits an enrolled, empty active policy; it does not require
   an unrelated positive grant to keep funded configuration valid.

This document does not activate any of those amendments. Implementation and contract
review are distinct from permission for production use, deployment, live activation,
rights revocation, financial changes or a paid evaluation.

## 3. Versioned records and bounds

Use PII-owned contracts backed by the existing application PostgreSQL adapter:

| Record | Identity and immutable content |
| --- | --- |
| Grant version | Stable `grant_id`, positive integer `grant_version`, unique `rights_ref`, canonical content digest, host/path/exact-path matching, original permission bits, provenance/licence/attribution and original expiry/retention deadlines. A version cannot change content or reuse another version's rights reference. |
| Policy revision | Stable `policy_id`, revision and digest; complete bounded rule membership referencing exact grant versions. Membership distinguishes positive-acquisition membership from restrictive bits. The manifest is data, never executable policy or model instructions. |
| Programme binding | Original programme reference and full fingerprint, original source-policy fingerprint, policy stream identity, current revision/digest and monotonically increasing activation epoch. All fields except current revision/epoch are fixed at enrollment. |
| Activation receipt | Exact binding, previous and new epochs/revisions/digests, authenticated actor and authority scope, reason/approval reference, idempotency identity, database activation time and any explicitly authorized restriction change. Append-only. |
| Revocation tombstone | Exact grant-version target and binding scope, affected operations/retained uses, authenticated actor, reason/authority, idempotency identity and immediate database effective time. Append-only, no source passage or user narrative. |

These are five logical record families, not five services. Policy snapshots can
carry restriction membership without a separate restriction engine or service.
Stage a full manifest; do not add separate grant-management UI or a topic classifier.
Initial implementation uses additive, backward-compatible migrations. No historic
SQL, grant, launch, permit, review, trace or financial receipt is rewritten.

Keep at most 100 effective source-rule entries in an active revision, the existing
128 KiB candidate-bundle bound, and the existing 50-entry locator projection bound.
One rule may retain restrictive bits after its positive membership is retired.
History grows durably; decision contexts never load the entire history. Read only
the bounded current manifest and exact historical versions referenced by permits.
Oversize, conflicting or incomplete input fails before activation; no silent truncation.

Grant versions describe supplied authority, not a discovery that a website grants
rights. An approval-reference string alone does not establish lawful or authorized
access. Existing licence/provenance validation and operator responsibility still apply.

## 4. Lifecycle semantics and explicit restrictions

| Operation | New acquisition after activation | Previously committed evidence |
| --- | --- | --- |
| Add | Exact new version may supply permission. | No retrospective authority or deadline change. |
| Update | Superseding version supplies future permission; old version stops supplying it. | Resolve original version; preserve original rights/deadlines unless explicitly revoked. |
| Retire positive membership | Retired version supplies no new positive permission. | Resolve original version; retirement alone is not a revocation. |
| Expire | An expired active authority cannot be upgraded by global flags. Existing documented replacement precedence remains. | Original permit/grant deadlines apply; no grace period or deadline extension. |
| Revoke | Targeted authority is denied immediately; it cannot be revived by selecting an old policy. | Targeted retained use denied; invoke existing dependent lifecycle controls where definitive withdrawal applies. |
| Change an explicit restriction | Requires an explicit reviewed restriction-change decision in activation. | Applicable current restrictive bits still win; changing a positive grant must not silently remove a historical-use prohibition. |

Existing matching/path semantics and denial precedence are preserved: a matching
explicit false bit wins over broader positives and public flags. Legacy fetch
permission covers inspect; store maps to retain; display remains independent.
Restrictions are checked before positive grant/replacement selection, including
when a restrictive entry is expired under current semantics.

Retirement/update MUST NOT drop restrictive bits as a side effect. For example, a
fetch/retain grant with display denied can lose its positive membership while its
display restriction stays in the active manifest. A candidate removing or relaxing
any effective restrictive bit must declare that change and its approval explicitly;
ordinary `RETIRE` is rejected if it would silently do so. A source-wide withdrawal
must explicitly cover both new and retained uses; it is not encoded as retirement.

Revoking one grant version does not by itself ban every future visit to its host.
If independent public acquisition is permitted and no source-wide prohibition
applies, a separately admitted fresh operation may use that authority. It cannot
relabel an existing observation, reuse a revoked receipt, manufacture display
permission or automatically retry an already dispatched operation.

Revocation is irreversible for that version in v0.1. Any later positive authority
requires a new attributable version; it does not restore old revoked evidence or
remove existing brief/run revocation barriers. No un-revoke, scheduled activation,
backdating or automatic reactivation is included.

## 5. Enrollment and funding preservation

Before an existing programme can use dynamic policy, an explicit enrollment must:

1. Verify its exact approved programme fingerprint and original source-policy
   digest against the unchanged durable programme and protected configuration.
2. Import the original grant bodies with their exact existing rights references,
   digests and deadlines. Reject ambiguous reference reuse or mismatched content.
3. Register the policy stream/binding and initial manifest with an attributed
   approval; import is explicit, idempotent and not a startup side effect.
4. Reconcile the exact referenced legacy versions in retained permits, tool
   receipts and final-brief snapshots without modifying those artifacts. Missing
   provenance is unavailable, never guessed from a URL or current replacement.

Enrollment authority must come through the approved installation/programme scope,
not from a model, ordinary USER, a different tenant's Admin, or copied credentials.
Legacy bootstrap never invents a principal. No new cloud IAM permission or provider
credential is required or granted by this contract.

`ResearchProgram.source_policy_ref` remains the original approved baseline, not a
mutable pointer. A separate binding receipt authorizes the selected policy stream
against the full original programme fingerprint. `ResearchTokenCapacity` continues
binding that same programme unchanged. Source-policy revision is neither a new
programme nor an economic approval.

All operations continue using existing programme/run/operation identities, limits,
prices, reservations, settlements, UAT-release state and ledgers. Activation MUST
NOT modify or reset any of them, borrow another partition, release unresolved
exposure, increase funding, change owner/consent/retention scope, extend operating
approval expiry or resurrect a terminal run. Programme expiry still prevents new
execution; it does not make a previously valid retained permit perpetual or change
its original historical-access rules.

## 6. Stage and activate through the application

Use one authenticated administrative application command surface, exposed through
the existing Admin API infrastructure. An operator client may call the same service;
it must not bypass it with direct configuration/DB edits. No new administrative UI
is required in this increment. Read current Platform DEV IAM authority for real
execution, enforce the installation/programme's enrolled tenant/authority scope,
reuse current Admin role checks, and audit the actual actor. A role, client flag,
approval string or source URL alone cannot authorize activation.

The owner-approved [Academic Demo Mode](../architecture/academic-demo-mode-v0.1.md)
is a narrowly scoped localhost exception: its one-time operator initializer may
authenticate the explicitly simulated bootstrap actor through the existing local
identity adapter and call these same services for a new/empty demo installation.
It preserves the enrolled tenant, immutable programme, source restrictions,
independent witness and audit actor. Public-operation defaults manufacture no
website licences or passage-display grants. Platform/cloud behavior is unchanged.

Enrollment, activation and revocation also require the existing installation
lifecycle/operator coordinator to persist the independent witness specified in
section 9. The serving application has read-only access to that protected control
store; an Admin API request alone cannot directly advance the database head or
claim activation succeeded. The coordinator calls the same authorized application
command service, records the real authenticated actor, and is not a new service,
financial ledger, IAM principal or route around the application checks.

Commands are `ENROLL`, `STAGE`, `ACTIVATE` and `REVOKE`:

- `STAGE` validates and archives immutable versions plus a complete manifest and
  returns its digest. Staging has no operative permission effect.
- `ACTIVATE` supplies programme fingerprint, policy identity/revision/digest,
  expected activation epoch, reason/approval scope and stable idempotency key.
  The target must already be staged and fully valid at commit time.
- In one short transaction, lock the binding, check authority/lifecycle/expected
  epoch, validate target membership and restriction deltas, append the activation
  receipt and advance the current epoch. All succeed or none do. Authority/audit
  failure leaves the previous database head intact. Before this transaction, make
  the external PREPARED witness durable; after committing, finalize its COMMITTED
  witness. Section 9 defines that non-atomic boundary and its unavailable states.
  Readers never serve a partially activated manifest.
- `REVOKE` immediately records a version-targeted tombstone and advances the same
  binding epoch in one transaction, using the same external prepare/commit protocol.
  Durable PREPARED state already fences affected use; it must not wait for a charged
  run to finish. All later checks include tombstones, independently of membership.
- An exact retry returns the original receipt. Reusing the idempotency key with
  changed content, a stale epoch or mismatched programme fails without mutation.
  Concurrent writers serialize through the binding; only one wins the expected epoch.

Activation applies immediately at commit, using database time. Source additions
or rights expansions require explicit source authority; funding approval cannot
be repurposed as source approval. The application audit records the exact delta.
Existing five review lanes and owner/security approval requirements remain binding.
Successful activation acknowledgement and serving readiness additionally require
the external COMMITTED witness; a database commit alone is not success to the caller.

## 7. Operation boundaries, active runs and concurrency

A launch pins its original programme and initial policy/activation receipt. Every
new decision and source operation additionally records the current effective
policy epoch and immutable revision digest. This is a live permission observation,
not a rewrite of the launch or a new semantic model version.

Policy-head and Admin-settings observations must be read coherently in existing
application transactions; no process-wide mutable cache may become authority.
Admission uses a short shared binding fence compatible with current capability
and owner/run locks. Activation takes the conflicting binding lock. Implementation
must use one documented lock order and stress-test activation, erasure and dispatch
together; do not hold a database transaction/lock across network or model I/O.

| Activation timing | Required behavior |
| --- | --- |
| Before decision | Context observes current flags, policy and readiness. |
| After decision, before dispatch | Recheck authority under current head; no dispatch under a retired/revoked version. Do not automatically pay for another decision. |
| During DNS/robots/fetch/redirect handling | Preserve current safety/permission rechecks; every newly admitted request/redirect uses current authority. |
| After dispatch, before evidence commitment | Recheck the originally admitted version's active positive membership, expiry, current restrictions/revocations, Admin availability where used, owner/lifecycle and retention. If authority was lost, withhold content/evidence while preserving actual charges and uncertainty. Do not swap in a replacement version or ADMIN_PUBLIC basis for that operation. |
| After committed receipt/permit | Retirement does not undo that completed acquisition. Historical rights checks apply; explicit withdrawal, expiry or applicable restrictions can still deny use. |
| Between iterations or after restart | New operations read the latest head; originals retain exact attribution. Unrelated policy changes do not invalidate a still-authorized version merely because the epoch advanced. |

The application transaction admitting content/permit commitment is the acquisition
completion point. If an existing Runtime receipt precedes permit persistence, its
source-bearing content is a dependency: retirement must not let uncommitted content
skip the commit-time check, and the implementation must bind that receipt's authority
before it can enter another prompt or publication. No duplicated control ledger or
new workflow is introduced; extend existing PII-owned operation attribution/storage
fences with exact policy references.

Successful replay never redispatches or recalculates the original operation
fingerprint under a newer policy. It revalidates retained authority. A revoked
result is inaccessible, while its financial/idempotency receipt stays recorded.
Dispatched unknown outcomes remain unresolved under the existing recovery policy;
activation, rollback and restarting cannot release them or trigger a fresh identity.

Model calls containing previously committed evidence are not invalidated solely by
positive-grant retirement. Existing pre/post model-call privacy/rights checks still
withhold output if the evidence is revoked, expired or otherwise ineligible.

## 8. Historical use, failures and dependent lifecycle

For historical use, resolve the exact archived grant version named by each original
permit/receipt and every redirect lineage member. Verify provenance, original
permission/display bits and the earliest original permit/grant/retention deadline.
Then apply current explicit restrictions, version revocations, owner/IAM/consent,
restore/erasure generations and existing dependent lifecycle checks.

No later grant can extend a deadline or manufacture a missing original display
right. Existing ADMIN_PUBLIC permits retain their original settings attribution
and bounded retention; current OFF alone does not revoke them, and public flags
still confer no passage-display permission. Historical source retirement neither
upgrades nor downgrades their original basis.

Differentiate these outcomes:

- `POLICY_UNAVAILABLE` / missing archive / corruption / incomplete enrollment:
  deny access and new affected work, report unavailable; do not fabricate a
  definitive rights withdrawal or persist a brief revocation based on an outage.
- Definitive expiry, explicit applicable restriction or authenticated revocation:
  deny affected use and invoke existing relevant lifecycle behavior. Explicit
  rights withdrawal retains existing brief/run barriers and controlled cleanup.
- Positive retirement: no new permission from that grant, but no historical
  revocation or purge as a side effect.

Revocation checks are authoritative before every release/commit; dependency cleanup
can be asynchronous. Traverse existing source-permit/tool-receipt/final-brief/World
dependencies without creating wider user access or purging unrelated records. Do
not claim physical deletion while it is pending. Preserve only permitted immutable
evidence/control history under the existing privacy/retention rules; an append-only
metadata registry is not authority to retain source passages or private exports.

## 9. Legacy and rollback behavior

With an authoritative external `LEGACY_UNENROLLED` entry and no conflicting database
binding, legacy execution keeps its exact configuration and fingerprint rules.
Database absence alone is never proof of no enrollment. Merely deploying readers
cannot remove grants or alter history.
After explicit enrollment, authority resolution may use the imported version archive
for legacy permits, but must not rewrite original bytes, prompt pins or operation
identities. Old contexts cannot silently acquire new prompt behavior; use an optional
new-admission capability pin for that change. Effective permission is revalidated at
new-operation boundaries even if the run has an older semantic pin.

Policy rollback is a new audited activation epoch selecting an eligible older
manifest; it does not decrement epochs, delete activations or undo revocations.
Old expiry/restrictions still apply. Schema/source rollback is allowed only to a
reader that understands the enrolled policy, tombstones and witness protocol.
Otherwise fence dispatch and remain unavailable; never fall back to legacy grants.

### 9.1 Independent monotonic authority

The authority outside PostgreSQL is an **installation-owned, durably retained
source-policy control journal and head**, on protected operator storage outside
PostgreSQL/Dapr and the application data/volume backup-and-restore set. Reuse the
existing installation lifecycle/operator protection, durable file-write and handoff
facilities, adding this specific non-restored control artifact. Do not infer that
an existing database table, one-off handoff receipt, process environment value or
the volatile `/run/lock/pib-dev.lock` already provides this authority. This is
non-content control metadata, not another financial ledger or a new service.

The protected installation descriptor pins the witness-store identity and
installation identity. An operator-controlled, persistent directory such as
`/var/lib/pib-control/source-policy/<installation-id>/` is suitable only if it is
actually excluded from database and application-volume restores. A path name alone
is not that guarantee. The installation operator owns writes and durability;
serving processes receive read-only access. Stage/activate/restore tools must not
truncate, replace with an older copy, reset, or silently recreate the store.

The independently retained head/catalogue records, for each installed programme:

- Exact programme fingerprint, original baseline digest and policy stream identity.
- Explicit `LEGACY_UNENROLLED`, `PREPARED` or `COMMITTED` disposition, monotonic epoch,
  predecessor digest and latest transition identity/digest.
- Exact policy revision/manifest digest and cumulative revocation-set digest.
- Sufficient immutable control records to reconstruct missing enrollment,
  activations and tombstones, including the referenced grant/policy metadata,
  actor/authority attribution and idempotency identities. No source passages, user
  narratives, provider bodies, credentials or financial-ledger replacements.

There is an explicit, reviewed initial catalogue for an installation, including
legacy programmes. Normal startup must not create genesis entries from whatever
database it finds. Once a PREPARED enrollment exists, loss of the database binding
cannot return the programme to legacy mode. Missing/unknown catalogue entries,
wrong store/installation identity, damaged chain, conflicting digests, or lost
storage mean `POLICY_UNAVAILABLE`, not first use or no previous revocation.

Startup and each source dispatch/content commit, retained-evidence/model-context
release, final-brief/World release and successful replay must match the database
binding and revocation-set digest to the current external COMMITTED head. A
coherent read uses a short shared control-store guard followed by the existing
database binding/capability/lifecycle fence, in that lock order. PREPARED state or
either side ahead/behind denies affected work and release. There is no stale-reader
cache or startup-only exemption; guards are not held across provider/model I/O.
Pre/post-call checks continue to cover changes during such I/O. A source-authority
check is required even when a restored database contains no policy row to check.

### 9.2 Durable prepare, database commit, witness commit

Database and filesystem updates are not assumed atomic. The single authorized
coordinator uses a stable transition ID and expected external/database epoch:

1. Acquire the exclusive control-store guard, then validate current actor authority,
   installation/programme identity, predecessor, target and current database head.
   Persist an immutable PREPARED record with the complete intended control delta;
   flush the record and directory durably before any operative database mutation.
   Publication of that durable pending transition makes the stream unavailable.
2. Commit the section 6 database transaction, binding its receipt to the exact
   prepared transition digest. No head/enrollment/tombstone change is allowed
   without its already-durable prepare record. Keep existing ledger identities
   untouched. A timeout/unknown commit outcome remains PREPARED, not an abort.
3. Verify the exact database receipt, head and cumulative tombstones. Durably append
   and publish the external COMMITTED head for that same transition using the
   existing flush/atomic-replace/directory-flush discipline. Only then acknowledge
   success and release the guard for serving. Atomic rename without durability is
   insufficient. A crash releases the process lock, not the persistent pending fence.

| Crash or failure boundary | Serving and recovery invariant |
| --- | --- |
| Before durable prepare | No database transition occurred; only the previously verified state may serve. |
| After prepare, before database commit | Pending external authority fences use, including pre-enrollment legacy fallback; reconcile forward from the exact prepared record. |
| Database commit response lost, or committed before witness finalization | Remain unavailable. Read exact receipts/transition IDs to determine commit; finish the same transition, never invent a new activation or assume rollback. |
| After witness commit/acknowledgement, then older DB restored | External epoch, enrollment or revocation digest differs; deny startup/work/release until authorized reconciliation. |
| Witness missing, corrupt, older than DB or temporarily inaccessible | Remain unavailable; never reconstruct permission from the database alone or record permanent rights revocation merely because the witness cannot be read. |

A durable prepared transition cannot be discarded to reopen the prior policy.
Authorized reconciliation restores/verifies its exact approved control state and
completes the same transition idempotently. If it cannot do so safely, the stream
stays unavailable; changing direction requires a subsequent explicit transition,
not deletion of the pending record. Original expiry, current authentication and
all other execution gates still apply before reopening. No request is redispatched
by this reconciliation merely to settle an ambiguous outcome.

### 9.3 Restore and recovery acceptance

Restore procedures must leave the independent witness in place, fence source work
and all historical releases, and reconcile restored database control state against
it before reopening. In particular, restore from before ENROLL must recreate the
already-authorized enrollment, not select legacy mode; restore from before retirement
must recover the retired membership; restore from before REVOKE must recover the
targeted tombstone and cumulative revocation digest. Reconciliation uses the same
application authority checks, records restore attribution and never lowers the
external epoch, erases a tombstone or rewrites original evidence/financial receipts.

Restoring control metadata does not reconstruct missing charged-operation or
financial history from zero. Existing financial/restore/erasure/handoff witnesses
must independently reconcile those records; any missing/ambiguous obligation keeps
affected execution fenced. The source-policy journal cannot authorize ledger release,
new programme funding or a new model/source request identity.

Host loss or a restore that would also roll back the control store requires recovery
from its latest independently retained authoritative copy under the operator's
disaster-recovery process. If that copy's continuity/currentness cannot be established,
serving remains unavailable. Restoring both sides to a matching old snapshot is not
an accepted restore. Durability/permissions, independent retention and crash recovery
must be demonstrated in isolated tests before this enrollment mode is usable.

A temporary witness outage is distinct from an authenticated revocation. Deny access
while unavailable without persisting a new brief/run revocation barrier solely for
that outage. When the same current committed authority is reachable and all other
checks pass, normal access can resume without recreating grants or source evidence.

Cloud protected funding/configuration bytes remain pinned. Dynamic policy lives in
the application registry under its enrolled stream; changing its head does not edit
the funded configuration file. Enabling the registry initially needs a separately
reviewed protected-configuration/authority update. Future stage/activation does not
rerun funding admission or alter the protected financial file hash. The cloud validator
must verify the binding/manifest and supported version and allow zero positive grants;
missing authority fails closed. A valid empty policy with flags OFF is not corrupt:
its source operations are simply unavailable, with discovery evaluated independently.

## 10. Research capability observation and prompt

Use optional new-admission pin `research-source-access: v0.1` and a matching
versioned context object. Include current settings version, observation time, policy
identity/revision/epoch, readiness and separate conditional public fetch/inspect/store
states; keep discovery_available/discovery_capabilities independently authoritative.
Unknown is not enabled. State that durable inspection needs all three permissions,
which may come from grants as well as public flags, and that runtime checks prevail.

When all three public flags are ON, omit the routine positive locator catalogue,
marking it `NOT_ENUMERATED`, not `EMPTY`. When OFF/mixed, existing bounded useful
grant locators can explain additional opportunity; label any cap/non-exhaustiveness
and never treat them as relevance recommendations or the complete policy. Do not
copy all archived grants or negative rules into every model request. Apply actual
candidate restrictions in the existing deterministic tool boundary; denial feedback
is retained and cannot be bypassed with new identifiers or automatic paid retries.

The capability observation is trusted metadata, never evidence or an executable
permit. Include it and the catalogue-presentation state in investigation digests,
review attribution, focused trusted bindings and correction/gap-recovery contexts.
Replace only misleading capability wording. No extra model/source-provider call,
compulsory source-selection phase, source-specific special case or Agent #1 retuning.

Implementation binding: the existing action-admission event retains the original
observation, bounded opaque grant keys and scope-projection digest for that action.
Replays reconstruct the same metadata from immutable versions/the original baseline;
they do not silently refresh an already charged request. Each new action observes
current capabilities. Live dispatch/content/release guards remain current in either
case. This adds no timeline event, model call or permission. Real live entrypoints
consult the independently protected descriptor even when an older restored
configuration has no new policy field; unknown disposition is unavailable.

## 11. Review and verification gates

The linked scenario matrix is part of this checkpoint. It covers controls and
prohibited outcomes across activation, funding, concurrency, legacy migration,
historical access, failures, rollback and model-context consistency. The design-only
Gate A was approved against `1c291d6` in the linked follow-up review. Independent
implementation/security/financial/retention review and release verification remain
required before release approval. Author self-challenge is not independent review.

After review: implement the smallest application/adapter changes, then run focused
and full required deterministic checks, isolated PostgreSQL/Dapr and migration tests,
Linux cloud checks and relevant browser behavior if changed. Attribute exact commits,
test commands/results/skips and performance/cost/reliability limits. No fixture is
real-model quality evidence. No merge, deployment, live configuration activation,
real revocation, provider reconnaissance or paid evaluation is authorized here.
