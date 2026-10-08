# User Understanding — Consolidated Phase 2 Review & Phase 3 Handoff

**Status:** Review candidate, not an approved production policy or implementation authorization for paid inference  
**Date:** 8 October 2026  
**PR:** #35

## 1. What has been prepared

- Minimal Learn, Manage, Retrieve and Learning Events conceptual contracts.
- Privacy/retention policy with separate conversation vs learned-knowledge boundaries.
- 48 synthetic scenario catalogue cases (32 DEV, 8 VAL, 8 HOLDOUT), machine-readable catalogue and no-provider validator.
- Offline human grading rubric and cost-first evaluation policy.
- 16 richer synthetic example fixtures demonstrating initial state, evidence, consent and expected semantic outcomes. **These drafts are not human-adjudicated and not executed.** Some use reserved VAL/HOLDOUT scenario IDs; treat those examples as public specification previews, never as sealed blind holdout inputs. Before genuinely blind release testing, author and seal *new unseen variants*.

## 2. Recommended privacy choices for one explicit approval

| Question | Recommendation | Approval consequence |
| --- | --- | --- |
| Natural learning consent | Explicit opt-in before collecting for user understanding; separate learning/use toggles | No silent enrollment |
| Learned narrative lifecycle | Active until user correction, deletion, justified retirement, or policy expiry; no universal arbitrary TTL for every factual paragraph | Correction/deletion pathways mandatory |
| Raw conversation history | Time-bounded and user-controllable, not indefinite; propose a **30-day default** for development/pilot only, subject to legal and product review | Needs explicit decision before production guarantee |
| Sanitized learning evidence | Minimal, owner-scoped and purpose-limited; propose **30-day default** pilot retention, unless earlier deletion or need to retain only non-sensitive source reference | Provisional |
| Retired narrative versions | No routine reuse in personalization; propose **30-day bounded recovery/history window** for pilot where lawful, otherwise purge when no longer needed | Provisional |
| Context caches | Short-lived and revision-aware; suggest in-process/task scoped by default, with immediate revocation barrier | No durable cache mandated |
| Backups | Propose a **maximum 30-day rolling retention** for pilot if existing deployment supports it; restore must honor deletion barriers before serving requests | Validate actual infrastructure before promising |
| Card/secret/sensitive user data | Exclude from learned knowledge; avoid persistent logging; appropriate task-only handling must be minimized | Hard design invariant |
| Provider processing | Audit the actual selected API terms, retention controls and deployment before making deletion promises | Production blocker |
| Deletion response | Distinguish immediate non-use/revocation from final physical purge and backups | No misleading “completely erased” message |

**Important:** The numerical durations above are *proposals*, not adopted policy. Retention and deletion behavior must match real runtime topology, hosted DB, job checkpoints, observability pipeline and provider terms, not only our desired behavior. If there are incompatible existing requirements, flag rather than silently change them. Legal/regulatory adequacy is not certified by this document.

## 3. Phase 2 evaluation exit

**No paid model evaluations have run.** The existing 48 cases are scenario specifications, not 48 adjudicated runnable tests. Sixteen enriched drafts establish a useful template, but their expected outputs still need independent review.

Before first paid test:
1. Make DEV fixtures complete and human-adjudicated; freeze unambiguous grading rubric.
2. Keep VAL for selection only and create new sealed unseen holdout variants for a true blind final check.
3. Verify zero-spend mock/contract/security test suite and offline fixture validator.
4. Measure/estimate maximum call, token and USD envelope, including bounded retries and optional critic work; request user approval for a total monetary ceiling.
5. Use 5–8 DEV scenarios for the first real-model calibration and stop on fundamental privacy or fidelity failure.

No arbitrary high-grade numerical accuracy target is approved until baseline evidence exists. Hard security/privacy invariants remain non-negotiable.

## 4. Phase 3 implementation increments (no paid inference)

**3A — Owner-scoped foundation**
- Minimal storage interface for narrative versions, explicit provenance pointers, consent controls and correction/deletion fencing.
- Migrate persistence according to current service conventions; use no separate microservice or graph store.
- CRUD, history and concurrent write conflict tests. Strict user isolation.

**3B — Privacy enforcement**
- Inventory actual raw messages, model requests, working state, trace/log, evidence and backup surfaces.
- Redaction/minimization at durable boundaries; privacy tests for secrets/card values/indirect sensitivity.
- Deletion/invalidation barrier and recovery behavior. Document exactly what can/cannot be physically purged.

**3C — Learning orchestration seam**
- Add stubbed Learn and Event flows through the existing Runtime. Idempotent dispatch, replay, retry, and checkpoint/fencing under injected model adapter, but **no paid calls**.
- Consolidate semantic decisions into one future agent invocation; postpone separate critic calls pending evaluation.

**3D — Retrieval seam**
- Small-knowledge, owner-scoped bounded narrative selection/context assembly with no new mandatory LLM request.
- Empty/disabled/unavailable fallback; snapshot invalidation on correction/deletion/consent changes; Agent #1 integration seam but avoid prematurely changing canonical semantics.

## 5. Definition of ready for Phase 4 paid learning calibration

- Approved data handling/retention/deletion policy matched to actual infrastructure.
- Durable safe foundation and seeded synthetic fixtures.
- All security, versioning, consent, replay, deletion and cross-user tests pass.
- Instrumented token/cost envelope and default single-call semantic learner.
- Specific user-approved monetary cap. Without this approval, no paid model execution.

## 6. Requested architectural approval

A single approval should cover **the pilot retention policy (notably proposed 30-day bounded history/evidence/history/backups, subject to platform capability and legal review), the distinction between logical revocation and eventual physical purge, and the opt-in consent posture**. Alternatively, request adjustments. Do not silently assume those choices.

Remaining task execution may continue autonomously on offline fixtures and no-provider implementation after that policy gate.


## 7. Pilot retention decision — APPROVED (8 October 2026)

The user approved the proposed **initial pilot** policy in Section 2:

- Conversation history: **30-day default**.
- Sanitized learning evidence: **30-day default**.
- Retired narrative history: **up to 30 days**.
- Backups: **maximum 30-day rolling window**, conditional on verified infrastructure capability.
- Active user knowledge: retained until corrected, deleted, retired, or otherwise subject to an applicable expiry.
- Natural learning requires explicit opt-in, with independent controls for learning and using personalization.
- Deletion distinguishes immediate logical revocation from eventual physical purge, including backups. Do not announce full erasure until all applicable stages complete.

**Approval is of policy intent, not proof of technical enforcement or legal compliance.** Before production, audit every relevant storage/provider surface and test these commitments; if a platform cannot meet them, raise an explicit architecture decision rather than weakening guarantees silently.

Paid model evaluation remains **not approved**; approval here does not establish a monetary budget. Phase 3 no-provider engineering may proceed subject to the agreed design boundaries.
