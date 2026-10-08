# User Understanding Phase 3A — Foundation Status

**Status:** First offline implementation slice, not production-ready  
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
