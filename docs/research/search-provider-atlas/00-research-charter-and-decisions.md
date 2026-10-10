# PII Search Provider Capability Atlas — Research Charter and Decision Record

**Version:** 0.1  
**Date:** 2026-10-10  
**Status:** Working agreement; provider discovery underway  
**Scope:** Independent technical research. Documentation preservation is authorized; no PII product implementation or paid provider experimentation is authorized.

## Goal
Discover, establish, and preserve the current capabilities, integration surfaces, configuration depth, actual behavior, strengths, limitations, and operating terms of modern search/research platforms. Make the atlas a factual, evidence-backed foundation for later PII architecture choices—not an exercise in proving preselected PII requirements or ranking vendors prematurely.

## Architectural background (context, not filter)
PII aims for intelligent, adaptive discovery driven by exact CanonicalIntent, authorized user context, accumulated World Knowledge, current research state, search guidance/skills, available capabilities, and follow-up feedback. A run may use complementary parallel queries and several providers. The future Search interface should offer provider independence without masking special capabilities. Provider skills, tools, MCP and direct API adapters have different roles; none is mandated yet. The PII Agent Runtime retains security, cost, durable execution and traceability controls. No final tool/provider choice is made.

## Decisions reached in discussion
1. Investigate providers **before** finalizing the PII Search abstraction or independent evaluator/evidence architecture.
2. Explore each provider openly, including unexpected product capabilities, rather than only collecting features PII already expects.
3. Document **capability depth**, not merely endpoint names: request options, mode behavior, output types, constraints, service relationships and provider-specific nuances.
4. Examine REST APIs, OpenAPI, SDKs, MCP tools/catalog discovery, vendor skills, research agents, monitoring, crawling, retrieval and other offerings; preserve differences between interfaces.
5. Evidence accompanies every material claim. Distinguish official documentation, independent corroboration, live tool/schema discovery and actual execution.
6. Preserve **executed request and obtained response** whenever authorized tests occur, along with reproducibility data and truthful scope limits. Do not label hypothetical examples as actual test records.
7. Retain raw artifacts securely only when allowed by provider terms and privacy policy. Publish sanitized copies with a redaction log and hashes; never store credentials or personal data in the atlas repository.
8. No paid API calls, expanded PII budgets, or PII implementation modifications without separate explicit authorization. Documentation-only repository preservation was explicitly authorized on 2026-10-10.
9. Investigate one provider at a time; use the first detailed dossier (Exa) to refine methodology. Cross-provider ranking and PII suitability come later.
10. Initial portfolio is open-ended: Exa, Parallel, Brave, Perplexity, Firecrawl, Tavily, Microsoft and Google; discover relevant specialist/other vendors (e.g., Semantic Scholar, OpenAlex) without assuming they are equivalent.

## Evidence taxonomy
- **DOC:** official documentation/specification/release note, captured URL, retrieval date, relevant section and version where supplied.
- **INDEPENDENT:** independently published benchmark, experiment or critical technical assessment, with methodology and conflicts disclosed.
- **DISCOVERED:** actual live specification or MCP `tools/list` from a specified connected identity, with timestamp and authorized tools. Reading documentation describing tools is not live discovery.
- **EXECUTED:** sanitized request and complete permitted response from a real invocation; record HTTP/status, timestamp, duration, limits, credits/cost estimate and result. A successful call proves a limited behavior, not general retrieval quality.
- **UNVERIFIED:** provider assertion, inference, ambiguous feature or untested operational claim, explicitly labeled.

### Evidence bundle convention
For each evidence ID use:
- `manifest.json` — stable ID, provider/product/capability, claim, evidence level, source URL, access time, API/MCP/SDK version and auth mode if known, terms/reuse notes, limitations, SHA-256 of any accompanying captured artifacts, redaction notes.
- `request.json` / `response.json` — **only for actual executed requests**, never fictional placeholders. Preserve an encrypted or restricted raw copy separately if legally permissible; only sanitized public derivatives go into version control.
- `observations.md` — observations separated from inference, what the artifact proves and does not prove, unresolved questions.
- `source-reference.md` — for docs-only entries, citations/URLs and pinpointed fields; avoid reproducing copyrighted documentation wholesale.

Redaction and integrity: remove credentials, identifiers, sensitive user or account data, and restricted content; record transformations, digest sanitized artifacts and preserve link to authorized raw record if one is kept. Maintain exact request/response pair and time-based provenance. Respect deletion/retention and licensing constraints. Absence of executable evidence must remain visible.

## Provider dossier definition
- Product portfolio/offerings and relationships
- Capability tree and deeply parameterized operation inventory
- Integration surface matrix (REST, SDK, MCP, skills, etc.)
- Specific request/response structures (documentation examples labeled as such; executed payloads separately)
- Auth, availability, pricing, billing, rate limits, concurrency, region, privacy, retention, supported content and safety constraints
- Evidence-backed strengths, limitations, ambiguities and competing claims
- Evidence register, open questions, optional controlled verification plan

## Execution plan and gates
**Phase 0 — Charter and protocol:** record this decision log and evidence conventions (completed).

**Phase 1 — Exa documentation-led discovery:** systematically map official developer index, APIs, MCP catalogs and skills, pricing and terms. Preserve source references. Flag nuances and gaps. No provider invocation (started).

**Phase 2 — Exa deeper verification:** choose a representative subset of claims needing actual observation; draft test requests/cost envelopes and obtain explicit user approval **before** real calls. Authenticated MCP discovery is also a distinct verification action.

**Phase 3 — Remaining providers:** conduct the same open-ended deep study, refining shared structure without forcing identical feature taxonomy.

**Phase 4 — Capability Atlas synthesis:** factual comparison, overlapping versus unique features, independently supported advantages and disadvantages, provenance and freshness. Do not smuggle in unmeasured superiority claims.

**Phase 5 — PII application:** only after facts are established, assess Search Intelligence, skills, MCP-vs-direct boundaries, multi-provider composition, and controlled experiments. No automatic implementation.

## Completion standard
A provider dossier is **documentation complete** when every identified product and material operation has discoverable evidence references, depth/constraints and open questions. It is **execution verified** only for specifically exercised operations with preserved valid artifacts. Neither means empirically best for PII.

## Change control
Append decisions with dates and rationale; retain prior versions. Record provider-doc verification dates and revisit if pricing/schema changes. An Atlas document is not a production specification or approval to spend money.