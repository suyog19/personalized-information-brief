# Parallel — first-tranche capability findings

Date: 2026-10-10. Independent capability POC, not a quality ranking or PII integration. Initial tranche sealed; no further provider execution planned.

## Evidence and execution

Ten authenticated REST requests, nine hosted MCP protocol/catalog requests, and two free keyless MCP tool requests were dispatched once each. All REST requests and MCP initialize/catalog/tool calls returned HTTP 200; initialized notifications returned 202. No ambiguous transport outcomes occurred. Source metadata fetching is distinct from provider operation execution. Each live bundle has its actual request, projected response, hashes, timing, interface/auth identity, status, reservation/outcome references and observations.

| REST evidence suffix (`PAR-EXEC-`) | Latency ms, single observation | Results | Reservation USD |
| --- | ---: | ---: | ---: |
| turbo | 681.81 | 3 | 0.002 |
| fast | 871.30 | 3 | 0.002 |
| basic | 1532.66 | 3 | 0.010 |
| advanced | 3608.93 | 3 | 0.010 |
| objective | 821.36 | 3 | 0.002 |
| complementary | 1086.58 | 3 | 0.002 |
| source-freshness | 5883.16 | 3 | 0.010 |
| exclude-location | 748.30 | 3 | 0.002 |
| extract | 574.52 | 1 | 0.002 |
| image-fast | 1521.49 | 2 | 0.002 |

Every Search response exposed `search_id`, `session_id`, `results`, `warnings`, `usage`, and an additional `metadata: null` field absent from the captured response schema. Each Search returned one `sku_search` unit and null warnings. Selected excerpts stayed <=500 characters per result and <=1500 total. Basic/advanced/objective/complementary returned different ordered URLs/excerpts; turbo and fast returned identical ordered URLs and excerpt hashes. Objective and complementary-query inputs are accepted and their outputs differ from baseline; stochastic variation prevents causal or relevance conclusions.

The include-domain/path request returned only `docs.python.org/3/` sources. All three had null `publish_date`, despite `after_date: 2024-01-01`; this prevents independent verification of the date constraint. Exclude-domain and India location settings were accepted without warnings; no excluded hosts appeared. The baseline already lacked those hosts, so exclusion efficacy and geographic targeting are inconclusive. One combined source/freshness request does not isolate each setting's effect.

Extract used the GA nested `advanced_settings` contract with one known Python URL, max_age_seconds 600, disable_cache_fallback true, excerpts and full content. It returned a 1,101-character excerpt, exactly 2,000 full-content characters, publish_date 2026-10-10, no errors/warnings, and one `sku_extract_excerpts` unit. This establishes returned string representation and bounds; markdown format is specified in the schema but discarded source prose cannot be inspected offline. The request does not prove an origin fetch occurred: there is no retained cache-age/fetched-at indicator. MCP Fetch earlier returned the same URL with publish_date 2026-10-06. Different policy/timing and provider date interpretation remain possible; neither date proves origin publication or freshness.

Fast Image Search returned two objects with title/image_url/source_page_url/width/height and one `sku_search` unit. Images were never downloaded. The generic SKU alone does not encode the pricing mode. Entity Search was schema-discovered but not invoked: Image Search sufficed for low-cost breadth, avoiding people-data output and unnecessary spending.

## Machine-readable interfaces

Current `docs-latest-openapi.json` and `public-openapi.json` normalized contents match, OpenAPI info version 0.1.2. Latest specification captures all eight requested REST families, input/output schemas, mode enumerations, descriptions, request requirements and lifecycle routes. Legacy and account specifications are separate dated snapshots, not execution contracts. `operation-inventory.json` preserves the machine-readable route/schema inventory.

- Search `/v1/search`: turbo/fast/basic/advanced; objective, mandatory search_queries, max_chars_total, advanced_settings (sources, fetch policy, excerpts, location, max_results), client_model/session_id.
- Extract `/v1/extract`: urls required; fetch policy/full_content/excerpt_settings nested under advanced_settings.
- Image Search `/v1/images/search`: fast/advanced, query/objective, result count and location.
- Entity Search `/v1beta/findall/entity-search`: people/companies, objective, match_limit 5–1000. Beta is still correct here.
- Task `/v1/tasks/...`: runs/groups create, status, input, blocking result, events, add/list/group run lifecycle.
- Responses `/v1/responses`: answer creation, response/request schemas and tool/structured/streaming fields. Never invoked.
- FindAll `/v1beta/findall/...`: ingest, create, retrieve, cancel, enrich, events, extend, result, schema. Never invoked.
- Monitor `/v1/monitors/...`: list/create/stats/retrieve/cancel/events/trigger/update. Never invoked.

## Hosted MCP and SDK differences

Search MCP negotiated 2025-03-26, server `Parallel Web Search MCP Server` 1.27.0. Keyless and authenticated catalogs are identical: web_search requires objective AND search_queries; web_fetch requires urls. Search REST requires queries but objective is optional. Neither catalog exposes mode/result/source/fetch controls as per-call tool properties: documented authenticated connection URL/header overrides provide those separately. Keyless overrides are documented as ignored; no override efficacy experiment was performed.

Free keyless web_search returned ten results (942.93 ms), compared with three in the bounded REST matrix. Free web_fetch returned one result (1107.64 ms) and null full_content. Both MCP responses wrapped JSON in a text content block, `isError: false`, and omitted numeric usage; the projector decoded that embedded JSON. Server-managed excerpts differ from REST caps, so these are interface observations rather than controlled quality comparisons. Catalog/protocol discovery is metadata only and creates no Task resource. No authenticated tools/call occurred: unknown hosted retry/amplification exposure is not accepted by this authorization.

Task MCP negotiated 2025-03-26, `Parallel Task MCP` 1.0.5. Actual tools: createDeepResearch, createTaskGroup, getResultMarkdown, getStatus, with complete input schemas preserved. First two are creation operations and were never called. Account-specific availability is established only for discovery, not processor/task entitlement.

Python and TypeScript `parallel-web` current releases both 1.3.5; checksum-verified source/type inventories retained without installing/executing either. Static SDK inspection confirms GA Search/Extract paths and four Search modes, matching REST. TypeScript client defaults maxRetries to 2; using its defaults would conflict with this POC's single-attempt policy. CLI current Python parallel-web-tools and npm parallel-web-cli releases are 0.9.3, not npm parallel-web-tools (that exploratory package lookup failed). Published skills inventory contains 14 SKILL.md paths at commit 92694a248ce444fb74d9bc120a9b93e69316b9f8. CLI and skills were inspected as published interfaces only; never installed or used to run provider operations.

## Reconciliation and limits

Published-tariff estimate for ten paid requests: **USD 0.022** (eight Search requests 0.020, Extract 0.001, Image Search fast 0.001). All original **USD 0.044** conservative reservations remain consumed; no receipt, estimate, free credit or success released exposure. Ceiling USD 0.15 first tranche / USD 0.50 overall. Sealed with USD 0.106 unused first-tranche accounting headroom; the later USD 0.35 remains untouched. Keyless tools are documented free and sent no account credential. Authenticated initialize/notifications/tools/list did not execute billable service tools. Actual account debits, discounts, credits and invoice reconciliation remain **unverified**; the retained amount is a tariff-based reservation, not a contractual provider spending cap.

No Task, Responses, FindAll, Monitor, Entity Search, third-party enrichment, persistent research resource, other paid provider, or LLM service executed. No production imports, dependencies, UI, migrations or runtime changes. Exa historical evidence untouched.

Outstanding: billing receipts/account-specific pricing; hosted authenticated call bound/retries; actual origin freshness and date-filter enforcement; warning/error/rate-limit behavior; broader query/language/location coverage; Image advanced and Entity execution; async lifecycle, callbacks/SSE, Responses behavior; SDK/CLI runtime parity; content retention permissions beyond factual projections. No relevance/quality superiority claim, independent index provenance, or general reliability claim follows from these samples.

## Verification

23 safety tests initially passed before paid dispatch; three evidence-integrity tests brought the final total to 26. Repository Ruff lint/format, mypy (150 source files), 625 unit tests, package build and offline DEVELOPMENT corpus inspection passed. Dedicated Windows/Linux offline CI verifies safety and the complete artifact/ledger chains without credentials. Final check status and commit are reported in the PR/chat. Mock tests prove plumbing only.
