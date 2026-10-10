# Brave — LLM Context, official MCP and governance deep dive

**Verified on:** 2026-10-10
**Evidence level:** DOC (official product docs) + SRC (official Brave-owned GitHub source). No authenticated API execution, no live MCP protocol tool discovery.

## Major integration finding

Brave owns and maintains [brave/brave-search-mcp-server](https://github.com/brave/brave-search-mcp-server) (official organization repository; MIT-licensed). This is an **official MCP implementation**—not merely a community connector.

Its README documents distribution as `@brave/brave-search-mcp-server` through npx/Docker and supports STDIO (default in major v2) or HTTP transport. **It does not establish a Brave-operated public hosted MCP URL.** Running the Brave-maintained server locally or in infrastructure is distinct from using a provider-operated Exa-style hosted MCP endpoint.

Published tools (names from official README, not live tools/list):
- `brave_web_search`
- `brave_local_search` (some capabilities require Pro plan)
- `brave_video_search`
- `brave_image_search`
- `brave_news_search`
- `brave_summarizer`
- `brave_place_search`
- `brave_llm_context`

MCP v2 image-search results no longer inline base64 images; it returns response metadata, preserving context. Tool-level whitelists and blacklists available. HTTP mode defaults to loopback and exposes an unauthenticated MCP endpoint; if deployed beyond loopback, authentication and network policy must be designed—do not expose it casually.

Sources: **BRV-SRC-01** https://github.com/brave/brave-search-mcp-server (official README, accessed 2026-10-10).

## LLM Context — detailed API controls

**BRV-DOC-01** https://api-dashboard.search.brave.com/documentation/services/llm-context (accessed 2026-10-10).

GET and POST https://api.search.brave.com/res/v1/llm/context, authenticated by X-Subscription-Token. The POST body mirrors query parameters. Published controls:

| Field | Meaning/limits |
| --- | --- |
| q | Required search query; 1–600 characters, up to 75 words |
| count | Candidate results considered, 1–50; default 20 |
| maximum_number_of_urls | Up to 50 sources, default 20 |
| maximum_number_of_tokens | Approximate context cap, 1024–32768, default 8192 |
| maximum_number_of_tokens_per_url | 512–8192, default 4096 |
| maximum_number_of_snippets | 1–256, default 50 |
| maximum_number_of_snippets_per_url | 1–100, default 50 |
| context_threshold_mode | strict, balanced, lenient, disabled |
| country / search_lang | Search geography/language preferences |
| freshness | Provider freshness filter |
| goggles | Inline or hosted ranking/filtering rules |
| enable_local | Local/POI recall |
| enable_source_metadata | Adds site_name, favicon, thumbnail, description, fetched_content_timestamp to sources |
| safesearch | off/moderate/strict |

**Response design:** `grounding` groups chunks by content type, while `sources` is keyed by source URL, with metadata. Snippets and sources are not interchangeable with complete original page observations.

**Important versioning detail:** Official July 31, 2026 changelog introduced a new extraction pipeline; pin `Api-Version: 2026-02-06` for the older pipeline. Snippet-count caps may not bind when token-budget permits more snippets, per docs; verify actual responses before treating those limits as hard byte caps.

## Goggles — specialized ranking controls

**BRV-DOC-02** https://api-dashboard.search.brave.com/documentation/resources/goggles (accessed 2026-10-10).

Goggles are programmatic instructions to boost, downrank or discard indexed URLs by domain/path/pattern, available with Web, News and LLM Context. Up to three Goggles per request; each may be inline or provider-registered hosted rule file. Limits include 2MB file, 100,000 instructions, 500 characters per instruction, two wildcards and two carets. **This is documented expressivity, not established retrieval-quality benefit.** A provider-maintained rule language may change ranking materially, creating a versioning requirement for reproducibility.

## Privacy, plan and output-rights gates

**BRV-PRIV-01** https://api-dashboard.search.brave.com/privacy-policy (updated 2026-08-25, accessed 2026-10-10):
- Customer search queries are retained for **up to 90 days** for billing/troubleshooting, subject to legal obligations.
- All plans require account payment information; Brave says payments are processed by Stripe.
- Distinguish account/query retention from any licensing rights to retain/redistribute third-party source content.

**BRV-PRICE-01** https://brave.com/search/api/ (accessed 2026-10-10):
- Search plan advertises **$5/1,000 requests** with $5 monthly credits and rate capacity of 50 QPS.
- Answers plan advertises $4/1,000 plus model input/output token charges.
- **Full-funnel Zero Data Retention is described under Enterprise**, not a default developer-tier feature.
- Account-level plan entitlements and per-endpoint charges must be confirmed before any API execution.

## Evidence and limitations

Documented: extensive specialty search APIs, LLM Context chunking and quotas, official multi-tool MCP server, rich Goggles ranking controls, query retention and Enterprise ZDR.
Source-backed: exact official GitHub MCP tool names and STDIO/HTTP deployment choices.
NOT VERIFIED: actual live Brave account availability, API/MCP request/response execution, unlisted hosted MCP service, query retention contract beyond public policy, model quality, independent index coverage, general latency, invoice charges.

## Next work

1. Inspect official REST request/response schemas for Web, News, Video, Image, Place, Suggest, Spellcheck and Answers.
2. SHA-pin current Brave MCP source release and map each tool's input/output to REST, including retry and cost metadata.
3. Inspect published Brave Agent Skills (guidance vs executable tools).
4. Review terms, retention and response-content licensing with separate source references.
5. Produce bounded POC plan that retains legally permitted **readable source titles, URLs and examples alongside hashes**.
6. Obtain a Brave API key and a **Brave-specific** paid budget before any executions.

No Brave calls, MCP handshakes, or PII app modifications have been made.
