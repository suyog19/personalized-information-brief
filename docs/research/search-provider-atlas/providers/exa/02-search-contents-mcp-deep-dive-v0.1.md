# Exa Search, Contents, and MCP — documented capability deep dive

Date: 2026-10-10. Evidence tier: official documentation only. No execution, MCP handshake, or paid calls.

## Search API

Primary reference: https://exa.ai/docs/reference/search (EXA-DOC-002, checked 2026-10-10).

- Endpoint: POST /search. Required query; optional objective (up to 4096 characters) describes desired ranking, exclusions and facts to retrieve. Also supports systemPrompt guidance.
- Search modes: instant, fast, auto, deep-lite, deep, deep-reasoning. Mode may change retrieval/reasoning/cost tradeoffs.
- Search scope: includeDomains/excludeDomains accept hosts, subdomain wildcards, and paths (up to 1200 entries); startPublishedDate/endPublishedDate; category, userLocation and moderation.
- Result count: numResults defaults to 10; public maximum 100, depending on mode.
- Enrichment: contents options for extracted text, highlights, summary, extras and freshness. outputSchema can request synthesized structured output (documented extra ~2 seconds and schema limits).
- Responses can include title, URL, author, publication date, content text, highlights/scores, summaries, subpages, structured entities, links/code extras, requestId, searchTime, resolvedSearchType, and itemized costDollars estimates. Requested fields vary.
- Deprecated or ignored: startCrawlDate, endCrawlDate, includeText, excludeText, context.
- Finding: objective is a native Exa Search feature, not unique to Parallel. The benefit is NOT execution-verified.

## Contents API

Primary reference: https://exa.ai/docs/reference/get-contents (EXA-DOC-005, checked 2026-10-10).

- POST /contents accepts EITHER ids OR urls, not both; 1–100 identifiers.
- Content options include text extraction, highlights, summaries and extras.
- maxAgeHours: 0 requests fresh fetch, -1 cached only; positive values impose maximum cache age, up to 720 hours. livecrawlTimeout is configurable through 90,000 ms.
- snapshotAsOf retrieves a stored historical version no later than requested timestamp, without live fetching. Historical version availability is not guaranteed.
- subpages requests up to 100 linked pages (actual count may be limited); subpageTarget selects topical pages.
- Response provides per-input statuses, results, estimated costDollars and timing. No actual output inspected here.
- userIdentifier is opaque and must not contain personal identifiers; documentation says it persists under zero-data-retention mode.

## Hosted MCP

Reference: https://exa.ai/docs/get-started/exa-mcp (EXA-DOC-003, checked 2026-10-10; documentation modified 2026-09-22).

- Hosted URL: https://mcp.exa.ai/mcp.
- web_search_exa and web_fetch_exa are default tools.
- web_search_advanced_exa is opt-in through the tools URL parameter; documents advanced domain/date/geo/query/highlight/freshness/subpage controls.
- agent_run requires OAuth or API key, and can execute multi-step research; when still running, a run ID allows continuation. previousRunId requests a follow-up to completed research.
- An explicit tools URL list REPLACES default visibility, rather than augmenting it.
- Documented MCP tool list does not establish actual per-account tools/list output; tool schemas and REST parity remain unverified.

## Initial cross-interface capability map

| Capability | REST | Hosted MCP documentation | Live verified in atlas |
| --- | --- | --- | --- |
| Web discovery | Search | web_search_exa | No |
| Advanced discovery | Search parameters | web_search_advanced_exa | No |
| Known URL extraction | Contents | web_fetch_exa | No |
| Autonomous research | Agent | agent_run (authenticated) | No |
| Historical page snapshots | Contents snapshotAsOf | Not established | No |
| Monitors / Batch / Websets | Dedicated APIs | Not established with listed tools | No |

Not established is NOT equivalent to unsupported. We must preserve that distinction.

## Open questions and next activities

1. Investigate Agent, Answer, Monitors, Batch, Websets, specialized indexes, skills and pricing in equal depth.
2. Compare actual machine-readable REST and MCP schemas, not just product prose.
3. Verify current storage/retention licensing and account entitlement.
4. Examine independent comparisons for measured platform strengths and limitations.
5. Propose bounded real request-response capture experiments, with separately approved spending; do not execute now.

This is provider-first discovery, not a PII architecture or provider recommendation.