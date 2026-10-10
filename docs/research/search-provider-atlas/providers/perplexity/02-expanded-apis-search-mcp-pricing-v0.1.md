# Perplexity — Expanded API, MCP and economics audit

> Dated investigation record. Consult the [final capability matrix](09-final-capability-matrix-v0.1.md) and [closure](12-first-pass-closure-v0.1.md) for reconciled current evidence and the sealed-tranche status.

**Verification date:** 2026-10-10. **Evidence grade:** DOC (official live documentation), SRC (official public MCP source), **not live API execution**.  
**Status:** Continued provider-first discovery on PR #58. No Perplexity key was used or paid requests executed.

## Corrected product map

The initial inventory was incomplete. The current official [Search quickstart](https://docs.perplexity.ai/docs/search/quickstart) navigation and [pricing](https://docs.perplexity.ai/docs/getting-started/pricing) describe:

| Surface | Function | Evidence |
| --- | --- | --- |
| Search API | Structured ranked web results without provider-authored synthesis, multi-query, regional/domain/language controls | PPL-DOC-101 |
| Agent API | Web-grounded generated answers and reasoning using models/presets and separately metered tools | PPL-DOC-102 |
| Orchestrator API | Model routing with published token-based billing; a distinct product family | PPL-DOC-102 |
| Embeddings API | Standard and contextualized vector embeddings | PPL-DOC-102 |
| Decisions API | Probabilistic yes/no, multiple-choice and scored decisions over text/images, charged by input tokens | PPL-DOC-102 |
| Search SDK / CLI | Direct Search-oriented developer integration and agent skills | PPL-DOC-101 |
| Official MCP | Perplexity-hosted endpoint plus independently installable official MCP server | PPL-SRC-101 |

Sonar references must be read with current lifecycle/migration documentation; don't assume older endpoint names or model families reflect every current offering. This table is **documented product breadth**, not a statement that every API is suitable for PII's raw candidate corpus.

## Search API — current published contract

Primary [Search quickstart](https://docs.perplexity.ai/docs/search/quickstart), PPL-DOC-101:
- POST `https://api.perplexity.ai/search`; Bearer API key. `query` can be a string or **array of up to five queries**. `max_results` 1–20, default 10.
- Returns `results[]` with title, URL, snippet, date and last_updated when available. Multi-query and regional web search, domain and language filtering are documented.
- Distinguish Search API from Agent API web_search tool: the standalone endpoint returns source results for caller processing, while the Agent tool participates in model-driven research.
- Published Search usage charges **per successful request, not per query**, so a bundle of up to five queries remains one request. This is documented pricing, not a finding that bundling improves coverage.
- Fast Search via `search_type: "fast"` offers lower latency and price; verify actual response semantics in a future POC.
- Developer quickstart examples may contain historical data and should not be interpreted as a live execution result.

## Cost and operational envelope

PPL-DOC-102: https://docs.perplexity.ai/docs/getting-started/pricing (accessed 2026-10-10).

| Published operation | Base price | Limitations |
| --- | ---: | --- |
| Standalone Search `web` | $0.005 / successful request | 1–5 queries/request; no token charge |
| Standalone Search `fast` | $0.001 / successful request | Same billing unit |
| Agent web_search standard | $0.0025 / tool invocation | Plus model token charges |
| Agent web_search fast | $0.001 / tool invocation | Plus model token charges |
| Agent fetch_url | $0.0005 / tool invocation | Plus model tokens |
| Agent image_search | $0.0025 / successful invocation | Plus model tokens |
| Agent people_search / finance_search | $0.005 / invocation each | Account access and content semantics untested |
| Agent sandbox | $0.03 / session | Model/tool charges additional |
| Decisions | $0.02 / 1M input tokens | No output-token charge for listed models |

Search successful responses with zero results are still billed; docs say invalid, rate-limited and upstream-failed requests are not billed. An ambiguous response/timeout still requires conservative reservation until account billing is reconciled.

Agent presets have model-dependent and variable tool costs; **do not assume** a fixed price for `perplexity_ask`, `perplexity_reason` or `perplexity_research` without a controlled per-run ceiling.

## MCP — published server and state of verification

PPL-SRC-101: https://github.com/perplexityai/modelcontextprotocol ; hosted endpoint `https://api.perplexity.ai/mcp` with Bearer authorization, plus npm local server.
Published tool names: `perplexity_search`, `perplexity_ask`, `perplexity_reason`, `perplexity_research`.

Published `perplexity_search` supports domain/recency filters and `search_type: "fast"`. Other tools use managed Agent API presets (fast / medium / high), whose configurations may evolve. The MCP README provides local/hosted setup and describes multi-tenant API key providers.

**No real MCP tools/list collected.** Do not infer actual authenticated tool schema, retry behavior, cost metadata, run IDs or streamed progress from the README alone. Official GitHub issues and PRs include discussions of streaming/progress behavior; these are reports, not proof the current hosted deployment has a particular defect.

## Evidence-qualified strengths and limitations

**Documented strengths:** multi-query raw search with request-level billing, clear distinction between Search and model-backed Agent, official hosted MCP, price-transparent base Search modes, separate retrieval-related tools and embeddings.

**Documented complexities:** third-party model/token pricing for Agent, preset evolution, streaming/lifecycle questions for research, distinct product families; Search result snippets may be lengthy and content retention rights remain unchecked.

**Not established:** actual account/API capability access, returned corpus quality, source provenance beyond fields, raw response retention/redistribution rights, uptime, billed totals, account-level throughput, real MCP tool schemas or execution, rankings versus other providers.

## Verification plan (no authorization for paid operations)

1. Enumerate exact Search request/response fields from current API reference and official SDK signatures; capture versioned hashes.
2. Inspect official MCP source under immutable commit and compare REST input/outputs with MCP tool definitions.
3. Investigate privacy/ZDR, query retention, third-party content retention and licensing.
4. Review published rate limits, failure/streaming semantics and model/preset cost amplification.
5. Propose isolated `research-poc/search-provider-atlas/perplexity/` workbench with readable rights-permitted source metadata and machine hashes; **do not spend without a separate Perplexity budget approval**.

Sources: PPL-DOC-101 https://docs.perplexity.ai/docs/search/quickstart ; PPL-DOC-102 https://docs.perplexity.ai/docs/getting-started/pricing ; PPL-DOC-103 https://docs.perplexity.ai/docs/search/fast-search ; PPL-SRC-101 https://github.com/perplexityai/modelcontextprotocol ; PPL-DOC-104 https://docs.perplexity.ai/docs/agent-api/filters/domain-filters .

No PII production code or prior Exa/Parallel/Brave evidence modified.
