# Brave Search — Provider-first capability reconnaissance

**Atlas version:** 0.1 | **Verified:** 2026-10-10 | **Evidence level:** DOC (official published docs), not live API/MCP execution.

## Scope and method

Explore the full currently published developer-facing platform, rather than filtering for current PII needs. These facts are **documented capabilities**, not entitlement, execution or proof of performance. The revised [Atlas human-readable evidence standard](../../evidence-preservation-protocol-v0.2.md) governs any future POC: preserve understandable source metadata and short permitted excerpts alongside integrity hashes.

## Officially documented service catalog

| Service | Function | Main documentation |
| --- | --- | --- |
| LLM Context | Agent-oriented web retrieval with pre-extracted smart chunks and configurable content/token budgets | BRV-DOC-01 |
| Web Search | Ranked web pages, snippets, dates, query refinement, freshness, language/location, rich/local results | BRV-DOC-02 |
| News Search | Dedicated news discovery with freshness and structured fields | BRV-DOC-03 |
| Images Search | Image discovery, filtering, thumbnails, safe search | BRV-DOC-03 |
| Videos Search | Video discovery and metadata | BRV-DOC-03 |
| Place Search | POIs, landmarks, cities, addresses and geographic entities | BRV-DOC-04 |
| Answers | Grounded LLM answers from search, with citations and chat-completion style API | BRV-DOC-05 |
| Autosuggest | Query completion, rich entity suggestions, country/language preferences | BRV-DOC-06 |
| Spellcheck | Correct misspelled search input | BRV-DOC-07 |
| Goggles | Provider-side custom re-ranking, boosting, downranking and filtering from a DSL | BRV-DOC-08 |
| Agent payments | Optional per-request stablecoin/x402-style paid access without ordinary API key on a subset of endpoints | BRV-DOC-09 |

Brave states its Search API accesses an independently maintained web index. This is a **vendor-origin infrastructure claim**; we have not independently measured index overlap, freshness or coverage.

## Initial API details

- **LLM Context:** `GET /res/v1/llm/context` (and published POST variant). Returns source metadata plus selected extracted text/chunks intended for model consumption. Distinguish indexing, extraction, snippet selection, source recency and factual support. Inspect exact `grounding` schema and limits next.
- **Web Search:** `GET /res/v1/web/search`, with `q`, `freshness` (pd/pw/pm/py or date range), `country`, `search_lang`, `ui_lang`, search operators (`site:`, `filetype:`), and Goggles. Supports richer results than the baseline title/URL/snippet representation; schema inventory pending.
- **Goggles:** Accept up to 3 rulesets per request using hosted URL and/or inline DSL; `$boost`, `$downrank`, `$discard` can act on patterns, domains and paths. Applicable to Web, News, and LLM Context. This is an unexpectedly distinctive documented search-control surface, not a claim that it improves PII discovery.
- **Place Search:** `GET /res/v1/local/place_search`; location name or coordinates, biased radius (not guaranteed hard radius cutoff), POI plus place entity groups; `count` 1–100. Data age/coverage unverified.
- **Autosuggest:** `GET /res/v1/suggest/search`, offers `rich=true` metadata and entity suggestions. Spellcheck has separate API. Potential query-assistance capabilities must not be assumed to improve real research quality without testing.
- **Answers:** `POST /res/v1/chat/completions` (Brave model) for a single grounded answer or streaming research mode; involves provider-side synthesis and must not be conflated with raw retrieval.

## Integration and operational surfaces

- Developer docs describe HTTP/JSON and SDK-compatible integrations, hosted/community MCP server integrations, agent skills and other clients. **Which MCP is Brave-operated, its exact endpoint, tools, schemas, version, auth and pricing must still be established from primary sources.** Do not call a third-party MCP implementation 'official' without evidence.
- API key standard header `X-Subscription-Token`; plan-specific access to Search, Answers and other endpoints needs confirmation.
- Agent-payments endpoint `https://search.agent.s.brave.app` publishes a machine-readable OpenAPI with per-path costs and HTTP 402 payments, but it is a separate optional payment interface, not a requirement for a POC.

## Published pricing and practical gates

As of 2026-10-10, Brave lists **Search: USD $5/1,000 requests** (USD $0.005 per request) including $5 free monthly credits, and 50 requests/second for the public plan. Answers listed **USD $4/1,000 queries** plus USD $5/million input tokens and USD $5/million output tokens. Confirm plan limits, any per-API differences (LLM Context, News, Place, images, videos, autocomplete) and actual account credits before dispatch.

**No new paid budget approved for Brave.** Exa and Parallel approvals cannot be transferred. No API key has been provided for Brave; no authenticated POC should be attempted without determining credential access.

## Evidence-qualified strengths and gaps

**Documented strengths:** broad specialty content APIs, source metadata and LLM-centric grounding; Goggles supports explicit source ranking control; query assistance and geospatial search; advertised independent index.

**Documented limitations/unknowns:** HTTP response fields vary by service; quoted marketing superiority is not independent proof; no live index-relevance or original-source recency measurement; third-party extract/source reproduction rights need review; some services require separate plans; some MCP integrations might be external projects rather than Brave-hosted tools.

**Not verified:** entitlement, accessible MCP catalog, actual requested vs returned results, service costs on user's account, retention/redistribution rights, latency, retry/idempotency, regional availability, LLM Context richness and answer citations.

## Primary source register (accessed 2026-10-10)

- **BRV-DOC-01** https://api-dashboard.search.brave.com/documentation/services/llm-context — LLM Context API.
- **BRV-DOC-02** https://api-dashboard.search.brave.com/app/documentation/web-search — Web Search filters/results.
- **BRV-DOC-03** https://api-dashboard.search.brave.com/documentation — service catalog.
- **BRV-DOC-04** https://api-dashboard.search.brave.com/documentation/services/place-search — Place Search.
- **BRV-DOC-05** https://api-dashboard.search.brave.com/documentation/services/grounding — Answers.
- **BRV-DOC-06** https://api-dashboard.search.brave.com/documentation/services/suggest — Autosuggest.
- **BRV-DOC-07** https://api-dashboard.search.brave.com/app/documentation/spellcheck — Spellcheck.
- **BRV-DOC-08** https://api-dashboard.search.brave.com/documentation/resources/goggles — Goggles DSL and API.
- **BRV-DOC-09** https://api-dashboard.search.brave.com/documentation/guides/agent-payments — paid request/OpenAPI rail.
- **BRV-DOC-10** https://api-dashboard.search.brave.com/documentation/pricing — published tariffs.
- **BRV-DOC-11** https://api-dashboard.search.brave.com/documentation/resources/skills — published Agent Skills.
- **BRV-DOC-12** https://brave.com/search/api/tools/ — integrations directory.

## Next discovery gates (without billable operations)

1. Inventory exact REST request and response schemas for each specialty endpoint, including LLM Context, structured fields and result limits.
2. Resolve official versus community MCP implementation, tool list, hosted/local auth and available metadata discovery.
3. Locate and inspect official skills, SDKs and OpenAPI, preserving source versions, hashes and meaningful capability gaps.
4. Verify usage terms, privacy, content retention, tiers, price exceptions and regional access.
5. Write a strictly scoped, separately priced live verification plan with **human-readable** evidence outputs.
6. If a Windows API key and a Brave-specific budget become available, use an isolated `research-poc/search-provider-atlas/brave/` workbench. Do not touch production PII.

This dossier is not a ranking or a recommendation to integrate Brave into PII.
