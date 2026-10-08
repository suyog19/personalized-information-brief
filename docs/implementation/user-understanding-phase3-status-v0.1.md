# User Understanding Phase 3 implementation status

Updated 8 October 2026. Continues PR #36, reconciled with main and PR #37 CI.

**Status:** Application increments 3A–3D implemented with injected, mocked
semantics. Overall acceptance remains **blocked on deployment privacy dependencies**
below. Leave the PR open for architectural review. This supersedes the historical
[Phase 3A foundation status](user-understanding-phase3a-status-v0.1.md).

Paid model calls, live semantic evaluations and paid graders: **zero**.
Learning prompts/provider implementation remain Phase 4 work. Mock tests establish
deterministic infrastructure behavior, not semantic learning quality.

## 3A: atomic knowledge foundation

PostgreSQL and in-memory adapters implement owner/tenant isolation, narrative
versions, generation fences, optimistic concurrency, content-free idempotency
receipts, and atomic CREATE, REFINE, MERGE, SPLIT, RETIRE and NO CHANGE batches.
Invalid/stale multi-item changes publish nothing. Retired versions have a 30-day
history window; retired/deleted identities cannot reset version history.

Learning and personalization are independent and off by default. Authenticated
explicit management can correct knowledge while natural learning is off.
Correction/deletion invalidate queued generations, source admissions, receipt
references and context snapshots. New evidence IDs cannot bypass an old source's
deletion cutoff. Replay resolves current versions instead of storing deleted prose.

Repositories validate structure and concurrency, without deciding semantic
operations, relevance or personal interpretation. Legacy single-item methods
remain trusted internal compatibility methods. Async learning uses the mandatory
generation batch interface.

## 3B: Controlled Evidence Lifecycle, approved Approach A

Migration 0008 preserves unknown age for legacy raw evidence. Migrations 0009–0012
add batches/history, immutable sanitized evidence, revocations, narrow purge and
restore gate. Normal evidence UPDATE/DELETE remain forbidden. The SECURITY DEFINER
purge function has a dedicated NOLOGIN owner; PUBLIC cannot execute it. Ordinary
writers must not be granted membership in that role.

The consumer inventory includes raw/context evidence, sanitized learning evidence,
CanonicalIntent provenance, Runtime commands/operations/interactions/working state,
and product tracking admission/response/change copies. Canonical task artifacts
retain their separate task lifecycle. Purged provenance remains an opaque reference
and does not reconstruct raw text or force indefinite source retention.

- Raw/context and sanitized learning evidence expire at 30 days; retired histories
  are purged after 30 days. Active knowledge lasts until correction, deletion,
  retirement or a subsequently approved expiry policy.
- CREATED/RUNNING/WAITING_FOR_USER evidence is protected from physical purge.
  The authorized application lifecycle revokes expired sources, cancels affected
  execution through AgentRuntimePort, then purges terminal recovery data.
  Cancellation conflicts leave purge pending for the next housekeeping pass.
- Terminal working state, operation results and interactions are scrubbed with
  eligible evidence. Immutable command receipts have a narrowly guarded exception
  allowing only the lifecycle role to replace outcomes with the exact terminal
  snapshot. Canonical state is unchanged.
- Eligible product raw-input/response/change copies are scrubbed while task
  identity/canonical linkage remain. Expired admissions without Runtime runs are
  tombstoned; their run IDs block late dispatch, including stale held commands.
- Revoked evidence IDs reject reinsertion. Sanitized ingestion rejects revoked,
  expired, future-dated and unknown-age existing raw sources. It is a trusted,
  privacy-reviewed internal interface, never a public raw-chat API.
- Unknown-age legacy rows are preserved and counted. No invented timestamp or
  claim of global 30-day compliance is assigned to them.
- Owner-scoped idempotent audits contain counts/references. Housekeeping scans
  bounded owner pages inside the existing application process.

Deletion reports immediate logical revocation with
`EVIDENCE_AND_RUNTIME_PURGE_PENDING`; backup purge remains `UNVERIFIED`. Knowledge
deletion does not silently delete canonical task artifacts or task presentations.

Technical secret/card detection is separate from semantic privacy review.
The injected reviewer must permit proposed prose/applicability before durable
semantic-result or narrative storage. Missing review fails closed. Known technical
secret patterns are also rejected before product admission/response persistence.
This is not proof of comprehensive secret detection or semantic privacy quality.

## 3C: mocked learning through the existing Runtime

`compose_learning_runtime` provides KnowledgeLearningExecution to the existing
Dapr adapter and RuntimeService, reusing PostgreSQL checkpoints, operation ledger,
budgets, bounded retries, cancellation and recovery. No new workflow framework,
database, service or provider is introduced. Versions explicitly identify Phase 3
mock/no-prompt execution. Authorization, privacy, semantics and restore fence are
required injections.

Immediate/reflective events carry authorized references, event identity and
generation. Reflection requires a cursor and supports prior-checkpoint CAS.
Evidence/current narratives are assembled transiently for one semantic invocation
containing proposal/fidelity decisions. A future integrated learner can also supply
privacy judgments in that invocation; the interfaces do not require another
retrieval/model call.

PASS publishes the complete batch; REJECT publishes nothing. REVISE returns
`FIDELITY_REVISION_REQUIRED` without automatic additional calls: a reviewed
replacement requires a new event. NO CHANGE has a durable outcome. Accepted batch
and reflection cursor commit atomically; stale checkpoints publish nothing;
duplicate terminal completion cannot rewind the cursor.

Explicit correction reserves a new generation at admission before semantic work,
so an older learner cannot win while that correction is being reviewed. Failed
review leaves knowledge unchanged but retains the safe source/generation fence;
retrying the same management event reuses its reservation. Correction/deletion/
consent fences take precedence over queued work. Batch commit
locks the Runtime run against cancellation. Replay after durable semantic storage
or knowledge commit does not repeat the mock invocation or publish twice. A future
external provider still needs its own ambiguous-execution replay policy; there is
no universal exactly-once provider-call claim.

This is a tested application/worker composition seam, not deployment of a second
production learning worker on Agent #1's Dapr app ID. Production routing and
semantic implementation remain subsequent rollout work.

## 3D: authorized task-scoped retrieval

AuthorizedKnowledgeCapability provides stable Manage/Retrieve interfaces with
authenticated Principal, action authorization, restore fence and task ownership
through TrackingRepository. Task ownership is independently enforced because the
current IAM adapter does not send resource_ref to the policy provider.
Agent #1 can consume this capability without direct table reads.

The consuming agent can select candidate IDs in existing semantic work. Without
IDs, retrieval admits only a small bounded original set for that consumer's
relevance judgment; oversized sets fail safely instead of guessing. Retrieval
returns bounded original prose/applicability with EXPLICIT/INFERRED basis and
versions intact. It does not guess assumptions, summarize narratives, add a vector
store or invoke a separate model. Standalone relevance quality is not proven here.

Personalization can be disabled independently of learning. Oversized context,
service/database failure, denied task scope and missing restore reconciliation
fail safely. Snapshots bind owner/task/generation and must be revalidated before
reuse. Context remains advisory to current explicit user intent. Agent #1
prompts/contracts remain unchanged; full product integration and Phase 7 UI are
outside this increment.

## Verification evidence

Tests use synthetic data and mocked semantics. Coverage includes shared repository
operation invariants, six concurrent writers, consent/authorization, source
re-admission, SQL immutability/purge permissions, active/waiting/completed expiry,
canonical preservation, orphan admission expiry, reflection rollback/replay,
restore mismatch, PostgreSQL management/retrieval, and real Dapr crash/replay and
failure injection. Local verification passed 664 Python tests with PostgreSQL and
Dapr enabled (no skipped infrastructure tests), 20 web unit tests and five browser
tests. Ruff, format check, mypy and Python/web builds passed. Final GitHub CI is
recorded in PR #36; infrastructure tests were run on synthetic PostgreSQL 17 and
Dapr 1.18.4, with Python 3.12 in WSL. Windows unit/static checks used Python 3.14.

Development corpus inspection is read-only; no HOLDOUT inspection, semantic
evaluation or paid grader was performed.

## Dependencies blocking the full privacy guarantee

1. **Deployment permissions/monitoring:** configure `pii.evidence.expire` and
   `pii.knowledge.manage/learn/retrieve` IAM policies. Grant purge EXECUTE only to
   the authenticated retention worker DB login, with no lifecycle-role membership
   or general trigger bypass. Migrations need privileged role/function ownership
   installation; application logins must not be table owners/superusers, and only
   the restore operator may write the restore gate. These are separate authorities.
   Actual grants and production housekeeping are unverified;
   denied/unavailable housekeeping emits PENDING and requires operational alerting.
2. **Backups:** verify the actual storage provider enforces the maximum 30-day
   rolling window, including replicas/exports. Application tests cannot inspect
   unavailable backup infrastructure.
3. **Restore authority:** retain deletion authority independently of DB backups,
   rotate the external epoch after each restore, reconcile its deletion ledger,
   then populate `knowledge_restore_gate`. Manage/Retrieve/Learn reject absent or
   mismatched epochs. The mismatch barrier is tested; independent ledger operation
   and a real backup restore have not been provisioned/proven. Restoring an old
   database with an unchanged external epoch is unsafe.
4. **Unknown-age legacy records:** establish authorized age or quarantine decisions
   for existing NULL-age evidence. Conservative preservation is verified, but
   cannot establish a global 30-day deadline until this inventory is resolved.
5. **Provider/log/Dapr copies:** inspect real provider retention and production
   logs/traces and Dapr state/backups. New learning telemetry has safe outcomes and
   hashed references. No private production data/provider configuration was
   inspected; tests cannot prove externally managed copies were purged.

These are unresolved deployment dependencies, not new approved infrastructure or
costs. Do not enable production learning or advertise complete deletion/retention
until they are resolved. **Phase 3 acceptance is not fully satisfied solely by
passing application tests and CI.**
