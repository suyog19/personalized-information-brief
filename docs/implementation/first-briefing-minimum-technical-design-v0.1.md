# First evidence-backed briefing — minimum technical design v0.1

**Status:** Proposed for architectural review; not implementation authorization  
**Date:** 2026-10-09  
**Goal:** User triggers one real public-web investigation from a saved CanonicalIntent and reads an evidence-backed briefing in the normal local browser.

## 1. Decisions and non-decisions

Propose a **single bounded LLM-driven Research Agent** as the smallest experimental implementation, not a final system-wide agent-topology commitment. It owns researching toward an exact Intent, adaptive source/tool selection, identifying remaining questions, evaluating evidence and proposing a briefing. A separate application service owns start/result publication and lifecycle; the existing generic Runtime owns durable execution, budgets and authorized operations.

No separate Planning Agent, mandatory #2→#3→#4→#5 pipeline, knowledge graph, vector database, MCP server, recurring scheduler, private connectors, specialization engine or shared World Knowledge service in this slice. Preserve opportunities for them later without empty abstractions.

The existing product 'saved' state continues to mean **Intent accepted**, not research done or monitoring active. A one-shot research result does not satisfy a recurring obligation.

## 2. Proposed user-facing journey

1. Sign in using existing DEV IAM, view a saved item and initiate **Research now**.
2. UI shows research progress and can survive refresh/relogin; no duplicate paid run for repeated action with the same in-flight key.
3. Researcher works against the exact canonical Intent version and explicit, server-enforced limits. Agent searches public sources, inspects source evidence and may follow up selectively.
4. The result is either an evidence-backed briefing, an explicitly partial/inconclusive briefing, or a technical failure; all cases are truthful and inspectable.
5. UI shows sourced findings with links, uncertainty/limitations and the research observation timestamp. Historic results cannot be mistaken for a newer edited Intent.

No autonomous recurrence is launched.

## 3. Logical component boundaries

```text
Browser (existing React / IAM)
    -> Product API (authenticated owner-scoped DTO)
    -> Research Application Service (admission, lineage, publication fencing)
    -> Application Orchestrator (selects research execution)
    -> AgentRuntimePort (start/status/cancel; technical reliability)
    -> Research ExecutionPort (PII-owned semantic loop)
         -> bounded ModelPort reasoning
         -> authorized public search/fetch tool adapter(s)
         -> evidence validation / persistence ports
    -> persisted ResearchRun, Evidence, Briefing
    -> Product API read/projection -> Browser
```

The above is a **logical flow**, not new microservices. Do not have the web UI invoke Runtime/Dapr directly. Existing Intent Formation and User Understanding remain independent.

## 4. Minimal domain and contracts (illustrative fields, not frozen schemas)

**ResearchRun:** opaque run ID; authenticated owner scope; tracking ID; exact canonical Intent ref and version; user-visible phase; runtime ref; recorded start request/idempotency key; timestamps; limits; terminal outcome ref; cancellation/supersession state.

**SourceObservation:** stable observation ref; public source URL/locator; source title if obtainable; observed/retrieved time; content fingerprint; tool-operation ref; evidence boundary; bounded extracted material or durable evidence pointer; retrieval/extraction limitations. Never conflate a URL or model statement with verified evidence.

**SupportedFinding:** finding ID; bounded claim; supporting observation/evidence refs; whether sources are independent; confidence/uncertainty and qualifiers; contradictions or unresolved questions. Use externally inspectable evidence for each material factual assertion.

**ResearchOutcome:** completed/partial/inconclusive/failed **semantic outcome** distinct from Runtime technical state; coverage against exact Intent constraints; source/finding refs; investigation limitations; stopping reason (sufficient, bounded budget, insufficient reliable evidence, unavailable sources).

**Briefing:** immutable result for exact run+Intent version; title, concise overview, ordered factual findings with citations, material limitations/uncertainties, observation time, attribution to ResearchOutcome. Rendering may be LLM-assisted but final presentation must be checked for fabricated, unsourced or strengthened claims. Keep source links safe and explicit.

Model output proposals are validated and committed by application/domain code; models cannot authorize data sharing or change canonical Intent.

## 5. Proposed product API (subject to security review)

- `POST /api/v1/tracking/{id}/research`: start one on-demand run; server chooses version, agent and limits. Accept a bounded idempotency key/header or server-managed equivalent; return opaque run ID and initial user state.
- `GET /api/v1/tracking/{id}/research/{run_id}`: return owner-scoped progress, result or safe failure.
- Optional later: list historical research for an item. No route should expose model internals, Runtime IDs as product authority, raw tool payloads, other owners' evidence, or credentials.

Potential user states: queued, researching, completed, partial, inconclusive, failed, cancelled, superseded. The exact mapping to internal Runtime statuses is a separate explicit design decision. The browser must not say “monitoring active” after a one-shot run.

## 6. Durable execution and cost semantics

- Leverage `DaprAgentRuntimeAdapter.register_execution_service` and an agent-specific `ExecutionPort`. Do not implement another retry engine in the application service.
- Each chargeable/non-idempotent external search and model step needs a stable operation identity, bounded budget reservation, persisted outcome and a retry policy based on whether the provider supports replay/idempotency. **An ambiguous lost response must not be silently charged again as though it were exactly-once.** Bound paid retry exposure and surface uncertainty on exhaustion.
- Persist immutable step results and source observations before downstream claims/briefing are committed. Runtime operation ledger must be tested with crash injection between request, response, ledger settlement and publication.
- A completed Runtime run is not proof of adequate research or factual truth. Semantic sufficiency is evaluated separately.
- Exact budget and permitted real-model/search-call allowance remain **unapproved**. Use mocked tools for infrastructure regression, but real model and retrieval for semantic acceptance.

## 7. Identity, privacy and lifecycle

- Authenticate with existing Platform IAM and authorize a separate research action under actual IAM policy; fail closed when missing. **Policy action name, grant and negative tests remain an external dependency**, not solved by this document.
- Associate every run/result with authenticated owner, tracking resource and exact CanonicalIntent version. Prevent cross-owner access indistinguishably from absence.
- On edit, preserve historical lineage but prevent stale run or briefing from being displayed as current; determine cancellation policy explicitly.
- On delete, tombstone access first; fence late writes/publications and cancel or reconcile in-flight operations. A technical completion must not revive a deleted tracking item.
- Define retention for source snippets, observations, model inputs/outputs, briefing, run logs, and tool traces. Integrate research-owned artifacts into controlled expiry and purge/revocation practices. **Retention migration and purge coverage are design blockers until verified against existing evidence lifecycle.**
- Public research doesn't imply publicly shared user queries/results. Shared World Knowledge reuse is deferred. No learning/personalization settings may be changed as a side effect of research.

## 8. Evidence and quality gates

Design a small Development set with at least: a straightforward factual research intent, multi-source research, competing evidence, insufficient/publicly unavailable evidence, and a user Intent with required source or temporal constraints. Separate Evaluation/Validation cases from tuning examples. Record source/citation fidelity, coverage of hard requirements, false claims, useful conclusions, correct abstention, cost, number of searches and elapsed time.

Before accepting a result, independently verify that citations resolve to retrieved observations and that no material claim claims more than the evidence supports. Automated grading must not be the only semantic evidence; perform human source spot checks. Missing evidence produces an inconclusive/partial output, not confident fabrication.

## 9. Local browser manual acceptance (milestone completion gate)

The user personally tests the normal local setup after automated verification, with no test-only fake result:

1. Sign in, capture/save or open existing Intent.
2. Click Research now, see truthful progress and a real sourced briefing.
3. Open citations and inspect limitations/uncertainty.
4. Reload and reauthenticate; confirm the same result is retained without duplicate execution.
5. Exercise duplicate submission and observe idempotence.
6. Edit the Intent mid-run; stale briefing cannot masquerade as current.
7. Remove item mid-run; item/results are no longer reachable and not resurrected.
8. Test insufficient/contradictory evidence and one controlled failure/recovery drill.
9. Recheck existing Intent and User Knowledge journeys.

**Only explicit user approval after these browser tests marks the goal User Accepted.** Full CI and real-model evaluations are prerequisites, never substitutes.

## 10. Impact and design closure gates

| Gate | Proposed solution | Evidence still required |
| --- | --- | --- |
| Runtime tool replay | Operation ledger + bounded replay-aware adapters | Detailed operation and crash-window tests for actual search/provider |
| IAM authorization | Distinct research permission via existing Platform IAM | Actual IAM policy grant, deny and deployed DEV evidence |
| Research retention | Owner-scoped artifacts + controlled purge/tombstones | Exact storage inventory, SQL migration design and deletion verification |
| Evidence fidelity | Finding→observations graph + independent briefing checks | Minimal schema and representative negative semantic cases |
| Product contract | Owner-scoped start/status/result, version fencing | DTO schema review and browser/client tests |
| Model/search budget | Explicit per-run and total-development ceilings | Provider pricing/configuration and user-approved allowance |

Until these are settled, **do not treat this as approval to implement production research functionality**. Next engineering step is a focused design review resolving the remaining gates, followed by a small, bounded implementation handoff. Avoid speculative new infrastructure.
