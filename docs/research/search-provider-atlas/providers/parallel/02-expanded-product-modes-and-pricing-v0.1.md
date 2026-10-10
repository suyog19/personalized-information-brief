# Parallel — Expanded platform and API surface (October 2026)

**Date checked:** 2026-10-10
**Evidence grade:** DOC — official public docs; NOT live API or MCP execution.
**Scope:** Unbiased discovery; not a PII selection, integration design or paid-test approval.

## Correction to initial reconnaissance

The first provider note used an older three-product view (Search / Task / Chat). The [current official documentation index](https://docs.parallel.ai/llms.txt) explicitly describes **Search, Extract, Task/Deep Research, Responses, FindAll, Monitor**, and separately lists **Image Search** and **Entity Search**, plus SDK/CLI/MCP/skills/integrations. Treat old references to "Chat API" as a product history or compatibility question, not a complete current portfolio.

Critical version note: new Search and Extract integrations should use **/v1/search** and **/v1/extract**, not **/v1beta/search** and **/v1beta/extract**. Extract v1 places full_content, fetch_policy and excerpt_settings inside advanced_settings; moving beta request fields without transformation returns HTTP 422. This is a versioned request-contract difference.

## Discovery inventory — documented capabilities

| Family | Published behavior | Evidence ID |
| --- | --- | --- |
| Search | Objective plus complementary search_queries, ranked URLs and excerpts; four modes; source and freshness constraints | PAR-DOC-101 |
| Image Search | Image discovery with fast/advanced modes | PAR-DOC-102 |
| Extract | URL-based content extraction; indexed-versus-live-fetch policy, excerpt/full-content settings | PAR-DOC-103 |
| Task | Durable asynchronous research and enrichment with selected processors; typed output, basis, interactions, SSE/webhooks, task groups, MCP tool calls and connectors | PAR-DOC-104 |
| Responses | Web-grounded OpenAI-compatible answer API, structured outputs, streaming, citations, previous-response state, remote MCP tools and data connectors | PAR-DOC-105 |
| FindAll | Entity discovery and enrichment with generator tiers, previews, candidate match state, refresh/extend/cancel, SSE/webhooks | PAR-DOC-106 |
| Entity Search | Synchronous people/company discovery described separately from FindAll | PAR-DOC-107 |
| Monitor | Scheduled research/change monitoring with execution events, webhooks, snapshot and follow-up Task integrations | PAR-DOC-108 |
| Memory | Search/reuse past Task, Monitor and FindAll research outputs | PAR-DOC-109 |
| Integration ecosystem | Search MCP and Task MCP, CLI, agent skills, Python/TypeScript SDKs, account OAuth and third-party integrations | PAR-DOC-110 |

Presence in the documentation index proves a *documented surface*, not account entitlement or performance.

## Search specifics

Official [Search Modes](https://docs.parallel.ai/search/modes) says `advanced` is default if `mode` is omitted, yet recommends `fast` for many agent workloads.

| Mode | Vendor-stated typical latency | Published charge for <=10 results |
| --- | --- | ---: |
| turbo | approx 200ms | $0.001 |
| fast | approx 700ms | $0.001 |
| basic | approx 1 second | $0.005 |
| advanced | approx 3 seconds | $0.005 |

These latency estimates are vendor claims, not independent measurements. `turbo` is stated to support English and Japanese queries; broader multilingual coverage may require basic/advanced.

Search options include `advanced_settings.source_policy` (include/exclude domain/path and after_date), `fetch_policy` (indexed or live page), `excerpt_settings.max_chars_per_result`, location (supports India code `in`) and `max_results`. Public modes cap results at **20**, with warnings for larger requested values. `turbo` does not support path prefixes. Restrictive source filters can reduce discovery diversity. See [Advanced Search Settings](https://docs.parallel.ai/search/advanced-search-settings).

Response fields, warnings, per-result identity, cost metadata, and exact source excerpt semantics need a full schema capture. The ability to send one `objective` with several `search_queries` is a *published request contract*, not evidence of improved retrieval on PII intents.

## Published economics (base only)

[Current Parallel pricing](https://docs.parallel.ai/getting-started/pricing) states:
- Search: $0.001 for turbo/fast or $0.005 for basic/advanced, <=10 results; extra result/excerpt unit $0.001.
- Image Search: $0.001 fast, $0.005 advanced.
- Extract: $0.001 per URL.
- Task processors range from $0.005 lite to $2.40 ultra8x *per successful run*, with many intermediate tiers. No cost claim for connector overages without inspecting their policy.
- Responses: $0.01 low, $0.05 medium, $0.25 high per successful response.
- Monitor checks: $0.003–$0.010 depending on processor.
- FindAll: base tier includes run fee and per-match fees, plus enrichment.
- Entity Search: $0.005 per request (up to 100 results at base).

Provider describes Task and Responses charging only for successful runs/responses. This does NOT establish that arbitrary timeout/retry behavior is unbilled or that a caller can prove a hard aggregate budget without ledger reconciliation.

## Provider strengths and limitations (evidence qualified)

Documented breadth is significant: discovery, content extraction, research, entity search, persistent monitoring, cross-run memory, MCP and integration surfaces. The separate GA Search/Extract migration guidance is a maintenance/reproducibility factor.

The most notable publicly documented constraints include mode-specific language/parameter support, 20-result public Search cap, varying defaults and price tiers, async lifecycle semantics on Task and FindAll, and potentially paid persistent Monitor/FindAll execution. These are feature constraints, not proof of inferior retrieval.

No REST requests, MCP handshake, live schema, provider dashboard usage or actual response artifact was obtained for Parallel. Existing Exa test budgets **do not transfer**.

## Evidence register

- PAR-DOC-100 https://docs.parallel.ai/llms.txt — official index, accessed 2026-10-10.
- PAR-DOC-101 https://docs.parallel.ai/search/modes — modes/latency, accessed 2026-10-10.
- PAR-DOC-102 https://docs.parallel.ai/image-search/image-search-quickstart — documented image search, accessed 2026-10-10.
- PAR-DOC-103 https://docs.parallel.ai/extract/extract-quickstart — extraction, accessed 2026-10-10.
- PAR-DOC-104 https://docs.parallel.ai/task-api/task-quickstart — Task overview, accessed 2026-10-10.
- PAR-DOC-105 https://docs.parallel.ai/responses-api/responses-quickstart — Responses, accessed 2026-10-10.
- PAR-DOC-106 https://docs.parallel.ai/findall-api/findall-quickstart — FindAll, accessed 2026-10-10.
- PAR-DOC-107 https://docs.parallel.ai/findall-api/entity-search — entity search, accessed 2026-10-10.
- PAR-DOC-108 https://docs.parallel.ai/monitor-api/monitor-quickstart — Monitor, accessed 2026-10-10.
- PAR-DOC-109 https://docs.parallel.ai/resources/memory — Memory, accessed 2026-10-10.
- PAR-DOC-110 https://docs.parallel.ai/integrations/developer-quickstart — integrations, accessed 2026-10-10.
- PAR-DOC-111 https://docs.parallel.ai/search/advanced-search-settings — settings, accessed 2026-10-10.
- PAR-DOC-112 https://docs.parallel.ai/getting-started/pricing — tariffs, accessed 2026-10-10.

## Next evidence gates

1. Inspect current machine-readable OpenAPI and schema fields in detail, preserving response shapes and lifecycle enumerations.
2. Audit Search MCP vs Task MCP tools and auth-dependent capabilities using published source, then live discovery when zero/known billing is established.
3. Inspect skill packages, SDK parity, CLI and provider-side Memory usage/retention policies.
4. Establish commercial terms, account-specific access, source content storage rights and actual provider charging semantics.
5. Build a bounded proof matrix and seek **new Parallel-specific** cost authorization before calling any paid endpoint.

Research-only; no architecture recommendation.
