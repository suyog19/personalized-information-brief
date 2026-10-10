# Exa — Source-level MCP input/output parity audit

**Date:** 2026-10-10  
**Evidence grade:** **SRC**: exact public source inspected at commit `e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7`. Not an authenticated MCP `tools/list` capture; not a live Exa execution.  
**Scope:** Tool registration input schemas and response transformations vs officially documented REST. REST complete machine-readable OpenAPI comparison is still not established.

## Immutable source references

- [EXA-SRC-010: webSearch.ts](https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/webSearch.ts) (Git blob `72bee769f3f3bbcc827f9d885a6c0bfe10803dfa`)
- [EXA-SRC-011: webSearchAdvanced.ts](https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/webSearchAdvanced.ts) (blob `30c6e5fd6c0aed8bd90d7c48aed5a6ff1f396341`)
- [EXA-SRC-012: webFetch.ts](https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/webFetch.ts) (blob `28ce1040bc77f93946ba2efe0ff1aebea235d6d1`)
- [EXA-SRC-013: agentRun.ts](https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/agentRun.ts) (blob `e875493478ae43812951161a720fdc1e577f8e1d`)
- [EXA-SRC-014: toolRegistry.ts](https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/toolRegistry.ts)
- [EXA-DOC-002: Exa Search REST](https://exa.ai/docs/reference/search)
- [EXA-DOC-005: Exa Contents REST](https://exa.ai/docs/reference/get-contents)

## Four tool interfaces: actual source-level behavior

### General web_search_exa
- Exposed parameters: natural-language `query`, optional `numResults`. Additional `category:<type>` prefix may be embedded in query and extracted for people/company/publication/news/personal-site searches.
- The implementation chooses Search type `auto` unless host configuration supplies another supported type (`auto`, `fast`, `instant`).
- Always requests `contents.highlights=true`, even if the caller did not ask for content. This differs from REST-only metadata requests and can have cost implications.
- Returns a **formatted text representation** of title, URL, publication date, author, and highlights (or text fallback), rather than the full raw Exa response.
- `requestId`, `costDollars`, `resolvedSearchType`, and rich content metadata are not preserved in the tool-visible formatted text response in this source path; searchTime is attached as text metadata when available.

### Advanced web_search_advanced_exa
- Exposes `query`, `numResults`, `type` enum `auto|fast|instant`, category, include/excludeDomains, start/endPublishedDate, start/endCrawlDate, include/excludeText, userLocation, moderation, additionalQueries, content extraction character limits, highlights options, summary options, cache controls and subpages.
- Explicitly no `deep-lite`, `deep`, or `deep-reasoning` enum; no `objective`, `systemPrompt`, or `outputSchema` tool input.
- Builds `contents.text` by default, optionally adding summary and highlights. That may cause different costs than the REST-only search query.
- Returns JSON-stringified sanitized response; exact field preservation depends on sanitizer.
- `startCrawlDate`, `endCrawlDate`, `includeText`, `excludeText` and highlight count controls are present in wrapper source though current published REST docs describe some as deprecated. Wrapper presence is **not proof of live server support**.

### web_fetch_exa
- Exposes `urls` (supports one or many URL strings) and optional `maxCharacters` per page.
- Sends `POST /contents` with URL array and text limits, then renders page content and per-URL errors as plain text.
- Does not expose Contents `snapshotAsOf`, cache/freshness options, subpage discovery, highlights, or structured summary.
- Sanitized formatting loses certain provider metadata in user-visible returned text. Raw response would be required for full provider provenance/cost verification.

### agent_run
- Exposes query or runId (not both), optional systemPrompt/outputSchema, enrichment input.data/exclusion, dataSources provider enum, previousRunId and effort.
- Exposed effort enum is `minimal|low|medium|high|xhigh|auto`; REST documentation may offer `ultra` and budget fields not in this tool shape.
- Returns a run ID for continuation where appropriate, and supports provider-side streaming/polling. External agent work and tool-invocation lifecycle are not interchangeable with simple search.
- Compare specific output projection, cancellation and authorization semantics before treating it as an equivalent REST Agent client.

## Operational observation: MCP wrapper may implement retries

The general, advanced and fetch tools import and apply `retryWithBackoff`, wrapping underlying provider requests. This is **observed in upstream source**, not an assertion about current deployment behavior. Tool annotations include `idempotentHint: true`. Neither metadata hint establishes provider-side idempotency or billing safety, and wrapping these tools with another retrying Runtime would require explicit operational validation.

## Interface gap matrix

| Research-relevant feature | Official REST documentation | Official MCP source tool inputs | Gap status |
| --- | --- | --- | --- |
| Bare metadata-only search | Available without contents | General forces highlights; advanced forces text | Wrapper-level difference |
| Search objective | `objective` | Not exposed on search tools | Source-level gap |
| Deep search modes | `deep-lite`, `deep`, `deep-reasoning` | Advanced enum only auto/fast/instant | Source-level gap |
| Custom structured synthesis | `outputSchema` | Not on search tools; on agent_run | Surface-dependent |
| Historical page snapshot | `snapshotAsOf` on Contents | Not in web_fetch_exa | Source-level gap |
| Provider cost/request ID | Search/Contents responses | General/fetch return rendered text, not full metadata | Tool-output provenance gap |
| Date/domain filters | Search supports | Advanced exposes | Partial parity |
| Known-URL bulk fetch | Contents supports | web_fetch_exa supports multiple URLs | Overlap |
| Agent reasoning | Agent REST | agent_run supports some lifecycle controls | Partial parity |

These are *implementation differences in inspected source*. They do not mean the hosted service lacks an API feature or that no other Exa integration can expose it.

## Verification status and next gate
- Official MCP code inspected and SHA pinned: **SRC-verified**.
- Hosted server tool schemas in authenticated MCP session: **not verified**.
- Exact REST OpenAPI JSON schema compared programmatically: **not verified**.
- Any provider calls, billed cost, or actual response fields: **not verified**.
- Recommend first a documented no-cost MCP handshake/tools/list if account authorization and terms permit. Request costs should be reconfirmed before any execution; no paid calls authorized.

No PII architecture or provider-selection decision made.
