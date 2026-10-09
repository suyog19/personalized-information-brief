# First briefing — provider, authorization, minimal contracts and retention design

**Date:** 2026-10-09  
**Status:** Implementation-ready proposal **conditional** on verified IAM grant and research-specific tests; no paid calls authorized.  
**Related:** [three design resolutions](first-briefing-three-design-resolutions-v0.1.md)

## 1. Public research provider — choice for first slice

**Select Exa Direct Search as the primary first-slice candidate**, behind PII-owned `PublicSearchPort`. This is a deliberate *scoped* choice, not a permanent provider decision:

- Prior PII repository already has `src/core/discovery_adapters/exa.py` and `src/core/discovery_adapters/tavily.py`, providing implementation experience and reusable test cases. Do **not** mechanically transplant its responsibility pipeline.
- Exa direct-search search results have request-scoped metadata and a `costDollars` field in the predecessor adapter. Its published pricing page advertises endpoint-specific per-request pricing and separate contents fees: https://exa.ai/pricing. Prices change and must be confirmed against the precise configured endpoint/type before paid use.
- Tavily Basic is an equally valid fallback candidate, with existing predecessor adapter and published API-credit pricing: https://help.tavily.com/articles/8816424538-pricing. Only substitute it after a small comparable Development search-quality evaluation and rechecking budget semantics.

**Scope and cost safeguards:** explicit supported search type, results cap, timeout, maximum response bytes, safe URL scheme, allowlisted provider endpoint, bounded fetch/extract and content truncation. A *configured conservative per-call cost ceiling* is required before API usage. Include additional extraction/contents calls in budget envelopes; published starting prices are not a safe worst-case reservation. No automatic provider fallback during ambiguous failed attempts.

**Recovery contract:** A TOOL operation is reserved/recorded before Exa call; SUCCEEDED receipt is replayed. Existing STARTED with uncertain response fails closed unless the provider supports a verified reconciliation/idempotency facility. This avoids inventing exactly-once semantics. Simulated crash-window tests precede any live model calls.

## 2. IAM authorization — exact boundary and remaining external prerequisite

**Do not invent a permission grant in the PII repository.** The current `PlatformIAM` makes signed requests with an `action` string against the separate `/internal/authorization/pii-v0.1` authority. Runtime actions `pii.runtime.start/status/recover/cancel` exist. Research initiation needs a product-specific authorization check distinct from simply being allowed to start a Runtime run.

Candidate capability action name for policy coordination: `pii.research.execute` (***proposed, not verified***). Read would require at least exact owner-scope data access and, if policy granularity demands it, a separate `pii.research.read` capability.

Before implementation activation:
1. Inspect the actual Platform IAM repo policy schema and action allowlist.
2. Establish the approved research action(s) and resource scoping (owner + tracking) in that authority.
3. Add policy/grant through its own reviewed PR if needed, deploy to DEV.
4. Verify authorized user allow, unauthorized user deny, cross-owner masking, missing policy fail-closed, recover authorization and expired credentials.
5. Keep browser action disabled/unavailable until proof is recorded.

**Research must never reuse knowledge-learning consent as authorization to search or publish**, and no research operation should change consent settings.

## 3. Minimal closed contracts — proposed semantic data shape

All models must be provider-neutral, versioned, bounded and strict about unknown fields. These are **field sketches**, not a demand for a large upfront ontology.

```text
ResearchRun
  run_ref, schema_version, tracking_ref
  authenticated_owner_scope (server-only)
  canonical_intent_ref + canonical_intent_version
  runtime_run_ref (server-only), launch_idempotency_key
  state [QUEUED | RUNNING | COMPLETED | FAILED | CANCELLED | SUPERSEDED]
  started_at, completed_at?, outcome_ref?, budget_limit, usage_summary?

SourceObservation
  observation_ref, source_locator, retrieved_at
  content_fingerprint, source_title?
  bounded_source_excerpt?, retrieval_status
  tool_operation_ref, information_boundary=PUBLIC
  source_origin_ref? (for syndication/independence)

Finding
  finding_ref, claim_text, support_refs[]
  qualifiers[], uncertainty?, competing_evidence_refs[]
  support_status [SUPPORTED | DISPUTED | INSUFFICIENT]

ResearchOutcome
  outcome_ref, run_ref, exact_canonical_intent_ref/version
  assessment [SUFFICIENT | PARTIAL | INCONCLUSIVE]
  findings[], unmet_requirements[], uncertainty_notes[]
  stop_reason [EVIDENCE_SUFFICIENT | LIMIT_REACHED | SOURCES_UNAVAILABLE | EVIDENCE_INSUFFICIENT]
  source_observation_refs[], evaluated_at

Briefing
  briefing_ref, outcome_ref, run_ref, exact_intent_version
  title, summary, ordered_display_findings[]
  citations by exact verified observation/evidence refs
  limitations[], observed_through_time
```

**Important:** `COMPLETED` Runtime state and `SUFFICIENT` semantic assessment are different. Technical ERROR does not masquerade as inconclusive research, and partial/inconclusive results should be visible without invented certainty. Prefer references rather than duplicating entire provider payloads across records.

**Fidelity design:** deterministic schema/lineage/citation-target validation, followed by independently grounded semantic review using source excerpts or verified evidence and negative cases. A model's confidence number alone is not support. Unknown or contradictory evidence must be visible in the briefing. Never show a URL merely because an LLM wrote it.

## 4. Retention design and publication fencing

**Separate owner-scoped research records** for run lineage, limited observations/evidence, research outcome and briefing. Avoid changing CanonicalIntent semantics or writing to User Knowledge by default.

Retention inventory and intended policy:

| Artifact | Intended treatment |
| --- | --- |
| Research run state, request and Intent version | Owner-scoped durable lifecycle, tombstone, recover/cancel fence |
| Search query, result metadata and source URL | Minimal necessary retention; protect query privacy |
| Provider excerpts or extracted source material | Strict size bound, timestamp, source provenance and explicit expiry |
| Findings and evidence assessments | Attributable to observations; invalidated/revoked when underlying evidence no longer available |
| User-visible briefing | Owner-scoped; exact-version and source lineage; no publication after removal |
| Tool operation request/response ledger | Checkpoint for recovery, bounded contents and retention/purge treatment |
| Model context and traces | Avoid raw payload logging; retention must cover any durable copies |
| Revocation/audit/backup | Controlled authoritative lifecycle, truthful pending/unverified physical erasure statuses |

**On delete:** first tombstone tracking visibility, fence new research and final result publication, revoke/cancel active work, reconcile late work and eligible evidence deletion. A successful remote tool call after deletion cannot make the result visible. **On edit:** never label earlier-version briefing as the current version's result.

The existing controlled evidence purge in migration 0011 covers specific tables. Implementation must extend it (or an equivalent narrowly authorized mechanism) and prove revocation protection against late writes. Avoid an unrestricted SQL DELETE endpoint. The policy's precise duration must be decided according to existing data retention rules; do not invent a new indefinite retention policy.

## 5. Required tests before live use

- TOOL ledger reserve/complete/replay, ambiguous response, timeout, crash before/after persistence, duplicate start and actual-cost accounting.
- IAM allow/deny/recover/unavailable and cross-owner privacy, with deployed DEV policy evidence.
- DB concurrency for edit/delete while researching and while publishing, retention purge and no resurrection.
- Direct source→claim citation mapping and false-citation rejection; real-source semantic Development evaluation.
- Normal local browser start/progress/briefing/reload/reauth/delete/error cases, then **explicit user manual acceptance**.

## 6. Architectural conclusion

A single bounded adaptive research execution is the **first experimental implementation**, selected to minimize component overhead. It may revise query strategy internally, but must not rewrite user intent. Agent topology remains revisable after measured results.

**Gate status:**
- Provider candidate chosen conditionally: **Exa Direct Search**.
- Minimal contract and retention treatment specified at design level.
- Actual IAM permission and DEV grant: **unverified external dependency**.
- Search operation crash-window proof and semantic fidelity: **implementation tests pending**.
- Real-model/search call budget: **requires explicit approval; zero calls authorized so far**.

No production implementation or milestone completion is claimed by this document.
