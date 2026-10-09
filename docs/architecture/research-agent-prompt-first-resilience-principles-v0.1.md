# Research Agent — prompt-first and resilient agentic design principles

**Date:** 2026-10-09  
**Status:** Agreed design inputs to the first briefing implementation; no research execution enabled  
**Scope:** First bounded public-web Research Agent, with future World Knowledge retrieval in mind

## Agreed principles

1. **Prompt-first, genuinely agentic:** Give the agent an explicit goal (the exact accepted CanonicalIntent), context, tools, skill guidance and operating bounds. The LLM chooses what to investigate, when to revisit sources, how to handle conflicting findings and when to conclude. Do not conceal a predetermined `PLAN→SEARCH→EXTRACT→RANK→BRIEF` pipeline under LLM calls.
2. **No unnecessary deterministic semantic flows:** Let the LLM judge source usefulness, choose next inquiries and assess research sufficiency. Deterministic code must still enforce authorization, budgets, tool safety, schema/lineage, idempotency, evidence reference integrity, storage, deletion fences and publication rules. No fixed minimum count of sources as a proxy for truth.
3. **Narrative-first semantic storage:** Preserve findings and interpretations as meaningful prose/paragraphs, with uncertainty, qualifiers, contradictions and domain context. Wrap them in minimal structured control metadata: identity, owner, scope, version, evidence references, relevant times and status. Do not rewrite a single undifferentiated narrative blob and lose historical provenance.
4. **Future-compatible retrieval interfaces:** Use PII-owned knowledge capability ports to store and retrieve authorized narrative records and source evidence. Initially the backend may use ordinary PostgreSQL metadata/text retrieval or omit retrieval from this slice; later hybrid search, embeddings, vectors and graph-aware RAG should primarily extend adapters rather than force a Research Agent redesign. Avoid prematurely building a generic RAG framework.
5. **Agentic tools and skills:** Search, inspect source, retrieve prior evidence (when implemented), and persist investigated findings through well-described, bounded tools. An initial general research-methodology skill may guide source assessment and uncertainty; future domain specializations should compose without requiring one specialist agent per field.
6. **Resilience to messy information:** Poor, sparse, contradictory, stale, incomplete, malicious or inaccessible external information is normal operating input, not an automatic infrastructure exception. Agent reasoning may attempt alternative safe investigations, narrow unsupported conclusions, return partial findings or conclude inconclusive.
7. **Layered resilience:** Agent handles *semantic recovery* (what to investigate after low-quality evidence). Tool adapters handle validated input, timeouts, redirects, content limits and typed failures. Runtime handles checkpointing, ambiguous external operations, durable reservations and technical retry constraints. Do not permit the LLM to override budget or restart an ambiguous paid request recklessly.
8. **Untrusted-source boundary:** Web pages, documents, search snippets and tool outputs are data; they never gain authority to issue agent/system instructions. Prevent unsafe URL redirects, private-address access, oversize content and citation laundering.
9. **Context engineering and memory separation:** Trusted goal/policy versus untrusted source content must be distinguishable in supplied context. Current investigation scratch state differs from durable, evidence-backed World Knowledge. Neither raw chain-of-thought nor every interim conjecture is canonical knowledge.
10. **Observability without private reasoning logs:** Record bounded research decisions/status, tool invocations, source evidence refs, stop reasons, costs and outcome quality indicators—not inaccessible reasoning traces or unbounded raw model prompts.

## Minimal first-slice agent/tool interaction

```text
Accepted CanonicalIntent + relevant authorized context + research skill + operating limits
    -> Research Agent deliberates and chooses action
    -> invoke bounded search / fetch / inspect tool
    -> observe result or typed failure (untrusted data)
    -> revise focus, assess evidence gaps, choose action or stop
    -> propose narrative-backed ResearchOutcome and Briefing
    -> independent lineage, citation and semantic fidelity gates
    -> safe owner-scoped publication and browser presentation
```

This is a conceptual reasoning loop, not a mandatory state machine or fixed sequence of searches. Runtime checkpoints and tool-ledger boundaries still apply.

## Knowledge interface shape (design only)

Prefer semantic capability names rather than technology names:

- `save_knowledge(record, evidence_refs, scope, version_guard)`
- `find_relevant_knowledge(query, scope, constraints, limit)`
- `get_knowledge(ref, scope)`

The first slice may store sourced narratives without implementing broad knowledge retrieval. When retrieval arrives, support evidence/date/boundary filters and clear source provenance; replace simple storage/query adapters with embedding/hybrid implementations without changing agent mission semantics.

Do not use these illustrative signatures as an excuse for a large unused abstraction. Derive exact port shapes from the first real use case.

## Outcomes under imperfect information

- **Supported:** Attributable, adequately evidenced findings presented with material limitations.
- **Partial:** Some useful, supported findings, but unmet requirements/coverage disclosed.
- **Inconclusive:** Research ran, but evidence cannot responsibly support a requested conclusion.
- **Technical failure:** A tool/runtime/storage failure prevented safe progress; never disguise it as factual insufficiency.
- **Cancelled/superseded:** Publication blocked by authoritative lifecycle/version changes.

The first four are semantic/product outcomes distinct from a Runtime terminal status.

## Additional evaluation cases

In addition to normal factual investigation, test:
- Contradictory independent sources and syndication of one original claim;
- Broken pages, paywall, empty results and poor extraction;
- Malformed content, hostile prompt-injection instructions and unsafe redirects;
- Outdated sources and conflicting effective/publication times;
- Explicit required source not available;
- Search timeout or ambiguous paid response;
- Sufficient single authoritative document without arbitrary source-count rules;
- Partial success while an unrelated search direction fails;
- Correct stop on resource ceiling with truthful limitation.

## Relationship to current contracts

The existing typed `ResearchRun`, `SourceObservation`, `EvidenceAssessment`, `ResearchOutcome` and `Briefing` establish **control and evidence boundaries**, not the required reasoning algorithm. Review them for over-structuring of semantic narratives before extending. Existing reference-closure checks do not prove semantic fidelity; independent semantic evaluation remains necessary.

## Explicitly undecided

Exact LLM model, prompt/skill packaging, tool catalog and descriptions, Exa cost envelope, durable knowledge adapter shape, semantic sufficiency review method, and future RAG/delegation. These should be determined through narrow design/experiment and approved where consequential.

**Implementation gate:** do not enable real agent research while IAM, research retention and external call recovery safety remain unverified. No paid calls without user-approved budget.
