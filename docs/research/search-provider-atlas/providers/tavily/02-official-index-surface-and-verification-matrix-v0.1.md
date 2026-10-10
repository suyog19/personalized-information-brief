# Tavily — Official index audit, integration boundaries and execution plan

**Date:** 2026-10-10. **Evidence:** DOC/SRC official index and code; no Tavily provider operation executed.

## Primary source inventory and initial classification

The official documentation index at https://docs.tavily.com/llms.txt names these public **API endpoints**:

| Family | Published entry points | Product-level behavior to establish |
| --- | --- | --- |
| Search | POST /search | Search depth, topic, filtered sources, raw/content/chunks, images, answers, per-request credits |
| Extract | POST /extract | Batch URL accounting, basic/advanced depth, content formats and failures |
| Crawl | POST /crawl | Graph traversal, limits, path filters, content extraction, partial response/cost |
| Map | POST /map | Graph URL discovery, limits/path filters, sitemap completeness |
| Research | POST /research; GET research status; streaming | Managed multi-stage cited synthesis, asynchronous completion, event metadata, research model choices, structured output, bounded billing |
| Feedback | feedback endpoint (beta) | Request/session IDs, side effects, rate/credit rules |
| Usage and Logs | usage; per-key logs (plan dependent) | Cost reconciliation, latency/error/account exposure |
| Enterprise admin | generate keys, deactivate keys, key info, organization usage | Credentials, role/account authority, enterprise-only controls |

The index also lists **Python SDK** (`tavily-python`), **JS/TS SDK** (`@tavily/core`), official CLI (`tavily-cli`), official Agent Skills, tutorials, Agent Toolkit (implementation recipe, **not an independent hosted Tavily research API**), integrations including managed cloud providers, and a USDC **x402** Advanced Search payment mode (not authorized).

**Additional MCP distinction:** separate documentation MCP `https://docs.tavily.com/mcp` is for **documentation access**, while Tavily API remote MCP `https://mcp.tavily.com/mcp` is for actual provider tools. Provider-owned local MCP server https://github.com/tavily-ai/tavily-mcp exposes Search/Extract/Map/Crawl, while Research exposure varies by version: an open upstream PR to document `tavily_research` is **not proof released tool catalog includes it**. Capture actual local `tools/list` offline and remote metadata only after cost safety established.

**Source/README reliability issue:** the official Tavily MCP repository's public package metadata currently states `0.2.23`, whereas some source snippets identify server `0.2.22`. Pin immutable commit/package release and capture actual initialized `serverInfo`; do not infer live hosted deployment identity from either.

## Documentation/source capture checklist

1. Traverse official `llms.txt`, `llms-full.txt`, current machine OpenAPI https://docs.tavily.com/documentation/api-reference/openapi.json and changelog; record URL, access time, hash, coverage status and unavailable entries. Do not assume docs index completeness means private products are absent.
2. Capture raw published operations and functional schemas (with provenance, version, defaults/enums, error/usage fields); distinguish rendered examples from validated schemas.
3. Verify search filters/depth/topic/chunks/raw content/image configurations and exact credit rules by mode.
4. Verify Extract URL count and per-URL credits, Map and Crawl page/breadth/depth caps, request-level versus internal fan-out and failure/partial-result behavior.
5. Analyze managed Research create/status/streaming output, citations, model/tool control, cancellation/retention and **finite maximum exposure**, not advertised average cost.
6. Identify Feedback side effects, Usage/Logs (which are read-only/nonbillable only if confirmed) and enterprise key operations separately.
7. Source-pin local MCP implementation and npm release, compare actual local discovered schemas with REST and docs remote contract; discover potential retries/fallback/hidden calls.
8. Inspect Python/JS SDKs and CLI/Skills for default retries, asynchronous polling, batching, extra API calls and credential handling.
9. Review current pricing/rate limits, privacy, terms, training, retention, output reuse, source rights, and tier/region gates. No personal data in tests.
10. Collect independent evidence with methodology limits, not provider league tables.
11. Construct a complete, operation-by-operation proposed experimental basket and explicitly map all non-executable families to precise account/legal/cost blockers. Formal closure only after live evidence when authorized.

## Financial and security boundaries

The user confirmed `TAVILY_API_KEY` in the **Windows user-level environment**, not shared with the repo. Do not read or print key values in the public dossier.

**Authorized Tavily spend: ZERO credits / USD $0** as of this document. No authenticated API/tool call, keyless consumption, SDK-triggered operation or account mutation without separate approval. Earlier provider credit authorizations are not transferable. Build offline simulator/controls first.

Plan later separate dedicated credit and cash ceilings, durable ledger, pre-dispatch reservations, anti-replay/idempotency, cross-process lock, no paid retries, safe timeout and resource cleanup. Preserve legal readable human evidence alongside structural hashes, but never assert unrestricted third-party text ownership.

## Important references

- Docs index https://docs.tavily.com/llms.txt
- API OpenAPI https://docs.tavily.com/documentation/api-reference/openapi.json
- Tavily agents guide https://docs.tavily.com/agents.md
- Local MCP https://github.com/tavily-ai/tavily-mcp
- SDKs https://github.com/tavily-ai/tavily-python and https://github.com/tavily-ai/tavily-js
- Official skills https://github.com/tavily-ai/skills
- Credits https://docs.tavily.com/documentation/api-credits
- Rate limits https://docs.tavily.com/documentation/rate-limits
- Privacy/rights: inspect current operative official terms, not merely docs claims.
