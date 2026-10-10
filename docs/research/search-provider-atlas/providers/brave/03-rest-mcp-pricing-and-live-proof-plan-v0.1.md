# Brave — REST, official MCP, skills and bounded live-evidence proposal

**Date:** 2026-10-10  
**Status:** Documentation/source evidence only. No Brave requests executed. **BRAVE_SEARCH_API_KEY** is available in Windows **user-level** environment variables; never read or commit the secret in Atlas documentation.

## Current integration surfaces

### Brave REST

- Web Search, news, image, video, place, autosuggest, spellcheck, LLM Context and grounded Answers all have independently documented API surfaces in the official [developer documentation](https://api-dashboard.search.brave.com/documentation).
- Web API authentication uses `X-Subscription-Token`. The key is configured locally as `BRAVE_SEARCH_API_KEY` (not the Brave MCP package's expected `BRAVE_API_KEY`). A future isolated POC must translate the environment variable **in process** without writing or displaying the value.
- **LLM Context:** GET/POST `/res/v1/llm/context` accepts a query, filters, token/URL/chunk limits, relevance threshold, Goggles, freshness, and optional source metadata. Its `grounding` and `sources` output supplies machine-oriented snippets and source identity; it is not a full original-page observation. Docs warn snippet-count limits can be exceeded when token budgets allow more, so do not assume character/byte hard caps.
- **Answers:** `/res/v1/chat/completions` offers OpenAI-compatible grounded answers, citations, streaming and optional `enable_research` (multi-search), with token-based price components. This is provider-side synthesis rather than bare discovery. Its vendor performance claims are not established PII benchmarks.
- **Goggles:** programmable boost/downrank/discard rules may filter/rerank web/news/LLM context sources; rules are provider-specific and need exact versioned inputs for reproducibility.
- **Optional agent payments:** Brave also documents a separate stablecoin micropayment interface, with machine-readable paid OpenAPI and HTTP 402 offers. This is a capability inventory entry only, not a recommended path and not authorized for execution.

Official sources:
- BRV-DOC-21 https://api-dashboard.search.brave.com/documentation/services/llm-context
- BRV-DOC-22 https://api-dashboard.search.brave.com/documentation/services/grounding
- BRV-DOC-23 https://api-dashboard.search.brave.com/documentation/resources/goggles
- BRV-DOC-24 https://api-dashboard.search.brave.com/documentation/guides/agent-payments
- BRV-DOC-25 https://api-dashboard.search.brave.com/documentation/guides/authentication

### Official MCP (not provider-hosted, as far as established)

Brave maintains [brave/brave-search-mcp-server](https://github.com/brave/brave-search-mcp-server), and its [server registry manifest](https://github.com/brave/brave-search-mcp-server/blob/main/server.json) advertises npm `@brave/brave-search-mcp-server` version 2.1.4, STDIO transport.

Official README documents eight tools: `brave_web_search`, `brave_local_search`, `brave_news_search`, `brave_image_search`, `brave_video_search`, `brave_place_search`, `brave_llm_context`, `brave_summarizer`.

- The server supports STDIO by default and optional self-hosted HTTP, with tool allow/deny settings and environment-based authentication.
- Package expects `BRAVE_API_KEY`; local POC may pass the `BRAVE_SEARCH_API_KEY` value via a subprocess environment mapping **without printing it or changing user-level variables**.
- Migrating MCP major version 1.x to 2.x changes default transport and image output, notably removing inline base64 image bytes.
- We have **not** established an official Brave-operated hosted public MCP endpoint. Do not equate an official self-hostable MCP package with an Exa-like hosted service.
- **No actual MCP `initialize`, `tools/list`, tool calls or retries have been captured for Brave.**
- Public GitHub issue [#277](https://github.com/brave/brave-search-mcp-server/issues/277) reports a potential JSON-RPC batch amplification and summarizer-retry risk. Treat this as **an issue report requiring source/version verification**, not proof all released deployments are vulnerable. Do not expose an unauthenticated POC HTTP endpoint; run only local STDIO if a future POC is approved.

Sources: BRV-SRC-21 https://github.com/brave/brave-search-mcp-server ; BRV-SRC-22 https://github.com/brave/brave-search-mcp-server/blob/main/server.json ; BRV-SRC-23 https://github.com/brave/brave-search-mcp-server/issues/277.

### Skills and client surface

Brave publishes skills from documentation, including direct search and Answers usage. Treat these as guidance/documentation, not executable capability or account entitlement. Exact skill manifests, versions and method-parity mapping need a later source capture. REST remains the canonical independent execution option in the POC.

## Price, entitlement and retention gates

Official [pricing](https://api-dashboard.search.brave.com/documentation/pricing), checked 2026-10-10:

| Published product | Rate |
| --- | --- |
| Search plan (Web, LLM Context, news/video/image, etc.) | $5 / 1,000 requests ($0.005 each) |
| Answers | $4 / 1,000 ($0.004 each) **plus** $5 / million input and $5 / million output tokens |
| Autosuggest / Spellcheck | $5 / 10,000 ($0.0005 each) |
| Enterprise | Custom terms; includes full-funnel ZDR |

The Search and Answers plans each advertise $5 free monthly credits and require activation; credits are account-dependent, not spending authorization. Brave's privacy policy says customer search queries may be retained up to 90 days; output reuse/third-party content retention requires separate terms review. Region and subscription entitlements for this specific key remain unverified.

## Proposed representative live verification basket — **NOT AUTHORIZED**

| Operation | Count | Estimated published base |
| --- | ---: | ---: |
| Web Search (filters, freshness, Goggles) | 4 | $0.020 |
| LLM Context (token/source controls) | 3 | $0.015 |
| News/Image/Video/Place (one each) | 4 | $0.020 |
| Autosuggest and Spellcheck | 2 | $0.001 |
| **Indicative subtotal** | **13** | **$0.056** |

Candidate approval request later: **USD $0.30 aggregate**, with **USD $0.15 first tranche** of conservative reserved exposure, after confirming the key's subscribed products and accurate per-endpoint billability. No Answers/research-mode runs in initial tranche, because token and multi-search costs need separate control. No subscriptions or stablecoin payment rails authorized.

## POC evidence protocol

Use isolated `research-poc/search-provider-atlas/brave/` (no `src/pib/` changes). Preserve readable, legally permitted result URLs, titles, dates and concise interpretation alongside hashes/manifests, according to [Atlas evidence protocol v0.2](../../evidence-preservation-protocol-v0.2.md). Keep raw third-party text private only where retention rights permit.

No Brave credentials were accessed, no paid operations performed, and no architecture/provider selection made.

## Next gates

1. Inspect specific REST request/response schemas and actual released MCP package tool schemas, with immutable SHA references.
2. Confirm API key plan entitlements and exact endpoint billing using safe account metadata, without test searches.
3. Prepare offline POC harness and conservative budget ledger.
4. Request explicit Brave-specific spend approval before any authenticated operations.
5. Investigate the MCP source issue and retry behavior before considering tool execution. Current research does not need Codex.
