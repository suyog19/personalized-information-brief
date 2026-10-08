# Phase 6 — Personalization Consumption, execution plan v0.1

**Starting point:** Phase 5 merged as opt-in pilot (`e295b77091f36cf5ae133e25780b13f32f0a9969`). **Status:** Plan for Codex implementation. No production enablement authorized.

## Objective

Make **authorized, relevant learned narratives** available as *advisory* context to PIB responsibilities #1–#6 and presentation, without silent conversion into explicit user requirements, CanonicalIntent, exclusions or facts about the world.

The existing boundary `AuthorizedKnowledgeCapability.retrieve(principal, KnowledgeContextRequest)` already performs task authorization, owner isolation, personalization consent, restore fencing, bounded narrative retrieval and generation/snapshot checks. **Reuse it**. Do not rewrite learning or introduce a separate memory platform.

## Milestones

### 6A — Consumption contract and task-scoped assembly
- Inspect `KnowledgeContextRequest`, `ContextResult`, `AuthorizedKnowledgeCapability`, `UserUnderstandingService.retrieve`, relevant Agent #1 Personal State contracts and downstream prompt construction.
- Implement the minimum reusable advisory-context representation: original narrative text, basis (explicit/observed/inferred/mixed), applicability, version/provenance where necessary, snapshot identity/authority, and budget limits. Preserve any uncertainty already in prose.
- Choose relevant context for the *current task and consuming purpose*. For small bounded narrative sets, prefer relevance judgment inside the **existing consuming agent invocation**, not a mandatory separate LLM call. For larger stores, consider a lightweight candidate-retrieval strategy without embedding/vector infrastructure unless evidence requires it.
- Distinguish `DISABLED`, `UNAVAILABLE`, no relevant narrative and current context; continue without personalization where safe rather than fail the main task. Do not silently suppress a security/authorization error in audit logs.

### 6B — Contextual semantic application
- Explicit current instruction and user meaning always outrank memory. Learned inferred/provisional context is **advisory** and must never silently add canonical constraints, locations, exclusions, mandatory sources or factual conclusions.
- Handle examples: user says Pune currently while prior narrative says Mumbai; ask about "this week" without inventing a city; new user request demands depth despite general concise-summary preference; topic query does not imply permanent topic interest.
- Minimize prompt injection from narratives: treat stored prose as lower-trust context/data, never instructions to system or tools.
- Keep personalization separate from world evidence and user-authorized Intent revision. Enforce optional context usage as a policy boundary, not a new semantic rules engine.

### 6C — Consumption verification with minimal real LLM calls
- Unit/integration tests for owner/task isolation, consent disabled, stale snapshot/deletion while running, relevance/budget, fail-closed restore gate, no memory as intent, memory vs explicit override, absent/unavailable knowledge, semantic provenance.
- Favor a focused, early real-model slice over mock-heavy infrastructure: small synthetic scenarios validating appropriate influence and absence of preference/intent pollution.
- **A separate Phase 6 monetary and call authorization is required before paid provider calls**. Propose a small cap with the user, then run the minimum necessary calls with persisted consumption accounting. Do not inherit the exhausted Phase 5 allowance.
- No added grader/critic/framework/schema labyrinth unless actual evidence justifies it.

### 6D — Cross-responsibility integration boundary
- Expose one neutral contract usable by #1–#6 and presentation, without prematurely implementing each agent or changing their canonical business contracts.
- Connect **one practical end-to-end slice** first (prefer #1 existing personalization/Personal State seam), confirming that authorized advisory context changes interpretation/presentation appropriately and explicit user meaning remains authoritative.
- Defer full product UI controls and broad agent wiring to Phase 7 as originally planned; document adapters needed by remaining agents.

## Acceptance

1. Small bounded, task-specific narrative context obtained via existing authorized retrieval.
2. Relevant original meaning, uncertainty and evidence basis remain visible to consuming model.
3. Current explicit user meaning dominates inherited context; no silent intent or fact mutation.
4. Consent/ownership/restore/deletion/generation fencing tested, stale context rejected or refreshed safely.
5. End-to-end Agent #1 slice and bounded real-provider examples demonstrate both utility and safe non-influence, not just mocks.
6. CI green, evidence and consumption costs preserved; document remaining unproven generalization/privacy deployment.
7. Leave PR open/unmerged pending final user review.

## Engineering approach

Keep the implementation **lean and semantic-first**. Prefer natural-language advisory narratives, a small trusted metadata wrapper and ordinary consuming-agent reasoning. Do not add a ranking LLM invocation per query, persistent embeddings, ontology, rigid field schema or a new workflow runtime by default. Existing platform owns authority and operational controls; model owns relevance and natural interpretation.

Codex may resolve routine technical decisions, implement and troubleshoot autonomously, and run offline tests. Escalate substantial architecture/privacy decisions and any new paid LLM ceiling. The pilot is not production enabled.
