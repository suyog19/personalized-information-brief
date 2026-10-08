# User Understanding Phase 3A — Foundation Status

**Historical status:** This records the initial PR #36 foundation. Current implementation,
verification and unresolved deployment dependencies are documented in
[Phase 3 status](user-understanding-phase3-status-v0.1.md).

**Status at initial handoff:** First offline implementation slice, not production-ready
**Scope:** No model/API calls, no new agent logic, no legacy evidence changes

## Delivered

- `pib.memory.user_knowledge`: process-local, owner/tenant scoped narrative storage, independent learning and personalization controls (off by default), version checking, idempotency, and knowledge-generation fences for queued writes.
- `migrations/0007_user_knowledge.sql`: isolated owner-scoped durable schema groundwork for controls, current narratives, generations, and content-free operation receipts.
- Offline tests: isolation, consent, stale version/conflicting replay, deletion/clear fencing, and learning-toggle fencing.

## Important limitations

- The in-memory implementation is a **test adapter**, not a PostgreSQL adapter; state does not survive restart.
- A transactional PostgreSQL adapter is now authored for current narratives, controls, version fencing, idempotency and logical deletion. **PostgreSQL integration tests and production wiring have not been executed/implemented.** Production privacy redaction, retention jobs, evidence admissibility, deletion across backups and cache revocation are not implemented.
- In-memory `commit` deliberately assumes a trusted service has already approved the semantic proposal and privacy screening. It is **not** safe as a direct public API or LLM tool.
- Learning `commit` must be invoked with the current `expected_generation` for asynchronous jobs; callers must not omit it when enforcing deletion/revocation fencing.
- `tenant_id=None` in the domain must be mapped to an explicit non-null tenant scope by the future database adapter. No tenant inference from untrusted model data.
- Existing `pii.evidence` data has immutable UPDATE/DELETE triggers. This work does not weaken or silently bypass those controls. Reconcile retention before promising 30-day evidence purge.
- This PR does not show passing CI/runtime tests until verification is actually executed.

## Next engineering increment

Build the PostgreSQL transactional adapter with atomic compare-and-swap, replay checks and deletion generations, then wire trusted service-level privacy/consent enforcement and validate on local PostgreSQL. Keep semantic decisions out of these deterministic infrastructure mechanisms.

## Subsequent correctness refinement

Deleted narratives now invalidate process-local replay receipts, and learning consent is checked before replay. A matching PostgreSQL transactional repository has been added, using the existing Database transaction abstraction and owner-scope fingerprint. These are implementation changes awaiting verification, not proof of production-ready privacy enforcement.

## Additional Phase 3 slices in this PR

- **3A:** PostgreSQL transaction adapter, process-local in-memory test adapter, consent/version/generation fencing, operation fingerprints and no-content receipts; service wiring for production still pending.
- **3B (partial):** Technical privacy guard for recognizable payment-card/credential patterns; UserUnderstandingService requires an injected semantic privacy reviewer and fails closed if unavailable. Does **not** claim comprehensive detection or operational retention deletion compliance.
- **3C (mocked seam):** LearningCoordinator consumes evidence references and an injected SemanticLearningPort, performs one semantic evaluation invocation, rejects unreviewed proposals and refuses partial multi-item writes pending atomic batch semantics. No provider calls or scheduled worker deployment.
- **3D (service seam):** Context retrieval returns bounded original narratives; disabled/empty/unavailable states and generation revalidation prevent accepted stale snapshots. No context adapter yet wired into Agent #1.

### Remaining blockers before Phase 3 completion

1. Verify CI, run PostgreSQL integration tests and confirm migration 0007 works with installed migration tooling.
2. Decide/implement transactional **multi-narrative** updates for MERGE/SPLIT; current learning seam safely returns DEFERRED_BATCH_COMMIT instead of partial publication.
3. Wire consent and privacy-review capabilities to authenticated service endpoints and real Runtime workflow; never expose raw repository write methods.
4. Reconcile immutable legacy conversation evidence with 30-day approved pilot retention; cannot promise global deletion/retention without resolving the old trigger, backups and provider configuration.
5. Implement evidence eligibility and bounded retention housekeeping, deletion propagation across all relevant stores, and inspect all trace/checkpoint persistence.
6. Add integration/negative tests of user isolation, privacy, crash/replay, and context invalidation under database transactions.
7. Integrate a context adapter with #1, without granting inherited user knowledge authority over current user intent.

No known paid model API calls were made by these repository changes.

## Retention architecture decision required before completion

The approved pilot policy is 30-day conversation history and sanitized learning evidence, up to 30-day retired histories and maximum 30-day rolling backups.

Current `pii.evidence` rows are immutable to UPDATE/DELETE and hold raw body JSON without a visible per-record expiration column in migration 0001. The new UUP schema is separate and does not touch this legacy store. This allows isolated development, but **does not satisfy** the existing-data or whole-product retention guarantee.

Safe architectural options to review:
1. **Recommended:** Add an explicit retention-aware lifecycle to existing evidence/conversation persistence, with an audited privileged expiry/delete pathway that cannot mutate live canonical evidence accidentally. Update Agent #1 recovery assumptions, source-reference validity and backup-restore policy. This is a cross-cutting change requiring a dedicated design/test gate.
2. Confine UUP learning to independently sanitized, bounded-lifetime evidence only and defer old conversation evidence migration. Faster, but the product cannot advertise a uniform 30-day conversation retention guarantee until legacy is addressed.

Do not silently disable immutable triggers or claim deletion completeness. Provider and backup retention also require real environment inspection. This issue is a consequential #1 security/architecture boundary, not ordinary implementation detail.

## Approved evidence lifecycle direction — 8 October 2026

**Decision:** Adopt Approach A. Existing Agent #1 conversation evidence will gain a narrowly authorized, auditable expiration/deletion lifecycle while remaining immutable for ordinary reads/writes and Agent operation. Do **not** disable immutable triggers indiscriminately or permit general evidence mutation.

Implementation requirements:
1. Inventory evidence consumers, CanonicalIntent provenance, active and paused workflows, checkpoints, and backup restore paths before changing the trigger/purge boundary.
2. Distinguish raw conversation/evidence retention (approved 30-day pilot default) from long-lived CanonicalIntent/task-state retention, which must be explicitly governed by the task lifecycle. Do not assume 30-day expiry of active task artifacts.
3. Define a privileged purge operation enforcing ownership/scope, expiration eligibility, idempotency, minimal non-content audit, and safeguards against restoring deleted data.
4. Resolve live references before purging. Where replay genuinely requires expired raw evidence, use an explicitly approved bounded safe fallback, not indefinite silent retention.
5. Validate in PostgreSQL with synthetic active/completed/waiting/resumed scenarios, concurrent deletion, retries, old-version references and backup restoration.
6. No extra model calls. Treat evidence expiry and privacy as application/persistence responsibilities, not Learning Agent semantic judgment.

**Approval is architectural, not proof that the retention mechanism currently exists.** Phase 3 completion depends on verified enforcement across applicable storage surfaces.

## Controlled evidence lifecycle groundwork

- Migration 0008 adds nullable `created_at` to existing `pii.evidence`. Historical rows remain NULL (age unknown), and new rows receive database timestamps. The existing immutable trigger remains enabled.
- Existing Agent #1 evidence INSERT now lists explicit columns, preventing migration 0008 from breaking positional inserts.
- A read-only owner-scoped inspector reports aged candidates and counts candidates connected to active/waiting runs; it **does not authorize or execute a purge**.
- Rows with unknown age and rows needed by active/waiting runs are not considered safe to purge.
- Even candidates reported as eligible for further review are **not approved for deletion**: CanonicalIntent provenance, other runtime references, backup restore and evidence lifecycle dependencies still need comprehensive analysis and integration tests.
- This is a safe incremental step toward the approved Approach A, not enforcement of the 30-day retention policy. No private production data was scanned.
