# First briefing — three pre-implementation design resolutions

**Recorded:** 2026-10-09  
**Status:** Proposed concrete designs for review. Design-level choices specified below; implementation proofs and external IAM policy remain open.  
**Governing references:** [Minimum technical design](first-briefing-minimum-technical-design-v0.1.md), [impact analysis](first-briefing-impact-analysis-v0.1.md), [implementation gates](first-briefing-implementation-gates-v0.1.md), [core invariants](../architecture/core-invariants.md).

## A. Research-tool recovery — proposed resolution

### Existing facts

- `RuntimeService._advance` checkpoints a step identity before running `ExecutionPort.step` and guards a cancelled or changed run before committing a step result.
- `PostgresRuntimeRepository.begin_operation` provides stable-operation fingerprint checks, call-budget reservation, completed-result replay and a fail-closed `AMBIGUOUS_OPERATION` outcome for an interrupted STARTED operation that is not CANONICALIZE.
- `RuntimeOperationRecord` supports MODEL / CONTEXT / TOOL / CANONICALIZE kinds, request snapshot, result, usage and error. This is already sufficient to represent web search **as a TOOL** without adding a new Runtime operation kind.
- The ledger does not make an external provider call exactly-once. A provider may complete a request while the process fails before local settlement.

### Decision proposal

1. Generate one deterministic logical operation ref per research step and tool request, scoped to the durable agent run, with canonical fingerprint of tool identity, normalized request and source boundary. Do not derive identities from retry attempt numbers.
2. Reserve the maximum permitted external call cost **before** the request; reject unsupported or unbounded pricing/limits. Read SUCCEEDED results from the ledger rather than calling the provider again.
3. Persist a bounded response and attributable source observation using idempotent identifiers; finish the operation with usage and result refs. Reconcile a completed response with source storage without duplicating an observation.
4. Treat a restarted STARTED operation as **ambiguous** unless the provider offers a verified request-ID/status reconciliation or provider-enforced idempotency mechanism. Never blindly repeat it. A fresh investigative strategy may use an explicitly new authorized operation within the remaining budget, but only if the previous reserved exposure has been accounted for and the user-visible limitations remain truthful.
5. Use a **bounded number of adaptive steps**, enforce wall time, token and search-call caps, and prefer a useful partial/inconclusive outcome over a hidden retry loop.
6. Make cancellation/edit/delete publication fences authoritative at both operation admission and final result publication. Cancellation may not stop an already transmitted provider request: the reserve and ledger must reflect that possibility.

### Failure matrix and required tests

| Failure point | Expected treatment |
| --- | --- |
| Before reserve | No external call; safe retry of same logical step |
| After reserve, before provider invocation | STARTED may be indistinguishable from dispatched; fail closed or reconcile, never assume cost-free retry |
| Provider timeout / uncertain acknowledgement | Ambiguous charge/remote outcome; preserve budget exposure and bounded failure |
| After external success, before ledger finish | No blind duplicate provider call; reconcile if durable receipt is available |
| After ledger finish, before step checkpoint | Replay SUCCEEDED result without external call |
| After source observation commit, before briefing publish | Idempotent evidence reuse and version/tombstone fence |
| Cancellation/edit during call | Do not publish as current; avoid unsafe resumption |

**Hard proof required before real execution:** integration crash injection at each window, usage accounting and failed recovery, including identical operation retry and changed fingerprint conflict. Confirm search provider API semantics and pricing; do not assert exactly-once absent evidence.

## B. Security, lifecycle and retention — proposed resolution

### Existing facts

- `PlatformIAM.authenticate` validates DEV bearer identity, and `authorize` uses a separately signed policy endpoint; no local allow-all default.
- Tracking repository enforces `owner_scope`, tombstones removed resources and checks edit/version races.
- `PostgresEvidenceLifecycle` plus migration 0011 implement specific controlled expiry, run revocations and narrowly authorized purge over existing evidence tables. **New research rows are not covered automatically.**

### Decision proposal

1. Introduce **a distinct research authorization action** for start, and enforce owner-scoped read/cancel through authorized business operations and existing authentication. Treat the exact action string and DEV grant as an external Platform IAM contract to confirm, not a name invented in code.
2. Authorize both application-level admission and generic Runtime execution; authorization decisions must never be inferred from a UI flag or a prior saved resource.
3. Store run lineage/briefing and public-source observations under an authenticated owner scope and exact accepted Intent version. Public web content does **not** make a user query, research trajectory, briefing or personal context globally shareable.
4. Use a dedicated research artifact storage family or equally explicit typed repository, separate from `pii.tracking` and canonical Intent. Keep source URLs, retrieved timestamps, bounded extracts, citation IDs, outcome state and artifact lineage; prohibit raw secrets and unbounded tool/model payload persistence.
5. On delete: first tombstone access and revoke publication, then cancel/fence active research and reconcile. On edit: exact-version results are either displayed as clearly historical (if policy allows) or hidden from current views; never relabel old evidence as current. Check the fence again inside the publication transaction.
6. Define a **research data retention inventory** for source observations, extracts, findings, briefing, operation-ledger request/results, step state, telemetry, audit records, and backup copies. Extend existing controlled purge/revocation with database privileges and policy semantics rather than a new privileged delete shortcut.
7. A retention/consent failure should be observable and fail safe. No claim of physical erasure unless the storage/backup evidence supports it.

### Verification

- IAM deployed DEV allow/deny, unauthenticated, another user, stale permission, denied recover and no-policy outage.
- Research results cannot escape through API, DB queries, tool operation snapshots or logs.
- Delete/edit concurrent with start, tool completion, result publication and recover.
- Owner-scoped purge/revocation with late-write resurrection attempts; retention audit and backup-status truthfulness.
- No research-source or personal data silently enters shared knowledge or user learning.

**External blocker:** The real IAM policy and available permissions must be inspected/updated in its own authority. This GitHub repository cannot establish that grant alone.

## C. Evidence quality and briefing fidelity — proposed resolution

### Semantic contract

Keep four distinct objects:

1. **SourceObservation:** actual retrieval and source identity/time, source URL, fetch status, content fingerprint, bounded extracts and provenance. A retrieved source is not automatically trustworthy.
2. **EvidenceAssessment:** source relevance and reliability, claim-supporting passage, scope/temporal conditions, limitations, independence/correlation with other sources, and contradictions. Uncertain or unavailable evidence remains explicitly uncertain.
3. **ResearchOutcome:** exactly bound to Intent version; which required objectives/constraints were attempted/met/unmet/unknown, material findings and gaps, sufficiency judgment and stop reason.
4. **Briefing:** readable presentation of cited findings, uncertainty and coverage, with references only to verified source observations/evidence assessments. It may not strengthen the underlying assessment.

### Reasoning versus authority

- Research Agent may propose queries, explore sources, compare studies, identify claim candidates, request more evidence and propose sufficiency.
- Deterministic code enforces source-reference existence, access boundary, schema/version, complete required fields, citation-target mapping, and no fabricated URL/ref IDs.
- **Semantic support cannot be established by schemas alone.** Use independent fidelity review against original excerpts/assessments, adversarial negative cases, and human spot checks.
- One primary source may suffice for a narrow attributable report (e.g. “the agency announced X”), but independent corroboration is important for contested or high-impact claims. Do not hard-code universal citation counts as proof of truth.
- Distinguish **insufficient public evidence**, **inconclusive research**, **partial but useful result**, **technical failure**, and **confirmed coverage**. Technical completion of a run never means fulfilment of a recurring user need.
- Preserve explicit source and date requirements from CanonicalIntent. A seemingly useful answer that fails a required source/geography/time constraint must disclose the unmet requirement rather than silently substitute.

### Evaluation and acceptance

- Create separate Development and Validation scenarios: ordinary attributable fact, broad multi-source synthesis, conflicting claims, unverifiable claim, dated/stale sources, duplicate reporting of one origin, hard source constraint, and missing/insufficient evidence.
- Compare citations to actually persisted source observations and manually inspect a sample of underlying passages. Report unsupported-claim rate, citation fidelity, hard-constraint preservation, correct abstention, omission and usefulness—do not compress hard violations into an average score.
- Define bounded model usage with user-approved total cost before any paid run. Use synthetic/deterministic tools for failure tests; live tools and real model calls for semantic acceptance.
- Explicitly separate the existing **IntentPresentationService** from a new briefing representation/fidelity layer.

## Design-level closure and next gate

The three concerns now have **proposed technical resolutions and testable failure matrices**. They are not yet resolved in an implementation-verified sense.

**Before feature implementation proceeds:** confirm exact public search provider and call/retry semantics, actual DEV IAM research authorization, research retention inventory/SQL plan, minimal contract schemas and evaluation criteria, and a capped real-call budget. Perform a focused review of these items and record approval.

**Final milestone gate:** The user personally exercises research, progress, briefing, evidence links, edit/delete races, refresh/relogin and realistic failure states in the normal local browser and explicitly accepts the capability. Automated tests and PR merge alone are never completion.
