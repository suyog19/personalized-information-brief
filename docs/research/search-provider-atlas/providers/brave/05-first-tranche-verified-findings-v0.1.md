# Brave — First-tranche live verification reconciliation

**Date:** 2026-10-10  
**Evidence source:** [PR #57](https://github.com/suyog19/personalized-information-brief/pull/57), executed commit `a4e4b60ffa20b94ec40d9761d5d9e3cf79e0c3d0`, merged into main as `c9719501d43de9f7fdc8c1c14f15db7b8682308e`. [Execution report](https://github.com/suyog19/personalized-information-brief/blob/c9719501d43de9f7fdc8c1c14f15db7b8682308e/research-poc/search-provider-atlas/brave/REPORT.md).
**Evidence level:** Actual REST requests and local STDIO MCP discovery; no successful paid MCP search call.

## Actual behavior established

- 10 successful REST requests: Web variants, Goggles, LLM Context GET/POST, News, Image, Video, Place. Autosuggest and Spellcheck each returned `OPTION_NOT_IN_PLAN` under this key; no retry.
- LLM Context returned **7 chunks from 2 sources**, despite configured counts of 4 total snippets and 2 per source. Both GET and POST returned matching retained shape and content fingerprints; token-budget compliance was not independently measured.
- Inline Goggle was accepted; results changed. Attribution to ranking improvement cannot be established by this single example.
- MCP locally ran **official server 2.1.4**, initialized and discovered eight tools: brave_web_search, brave_local_search, brave_video_search, brave_image_search, brave_news_search, brave_summarizer, brave_llm_context, brave_place_search.
- MCP web tool call failed **before external provider dispatch**, due to an overly restrictive POC URL/network policy that excluded Zod-inserted defaults. An offline policy fix was tested, but no successful live MCP tool call occurred. This is NOT evidence Brave rejected the operation.
- Account limits are account-specific: Suggest/Spellcheck errors prove rejection for this subscription, not removal of their documented product capabilities.

## Budget

| Measure | USD |
| --- | ---: |
| Approved Brave overall ceiling | 0.300 |
| Approved first tranche (sealed) | 0.150 |
| Estimated cost of 10 successful REST operations | 0.050 |
| Retained full conservative exposure | 0.112 |
| Unused first-tranche headroom, sealed | 0.038 |
| Separate later authorization allocation | 0.150 |

Actual provider debits/rejected-call billing remain unreconciled. No claim that $0.112 is a true invoice or contractual spending limit.

## Critical rights and evidence limitation

Brave's [standard Terms of Service](https://api-dashboard.search.brave.com/terms-of-service) (§3(b)(i), reportedly updated 2026-09-01) restrict durable storage of Search Results. With no account-specific exception established, the POC intentionally did **not** save actual returned titles, URLs, excerpts or raw results. It preserved safe structural facts, hashes, counts and human-readable factual observations. This is compliant-conservative but **not equivalent to a retained candidate corpus**. A future PII architecture must separately resolve rights to store/retain/reuse search results if Brave becomes a candidate.

The Atlas v0.2 human-readable protocol applies *subject to legal/provider terms*. It does not override specific vendor restrictions. Never rerun paid operations merely to recreate discarded text.

## Verification and limitations

- 33 POC tests, 625 local repository unit tests, integrity and secret checks, formatting, typing and build passed, with **all 9 GitHub CI checks green** at PR #57 head.
- Actual REST latency data is single-sample only; no statistical ranking or robust freshness inference.
- Not established: successful MCP execution, plan entitlement for query-assist APIs, actual billing, freshness/source correctness, result retention licensing exception, general retrieval quality, retries under failure, or suitability for PII production.
- Source documentation: [Brave official MCP](https://github.com/brave/brave-search-mcp-server), [LLM Context](https://api-dashboard.search.brave.com/documentation/services/llm-context), [Terms](https://api-dashboard.search.brave.com/terms-of-service).

**No additional Brave calls, paid execution, PII code changes or production provider-selection decisions** were made in preparing this reconciliation.
