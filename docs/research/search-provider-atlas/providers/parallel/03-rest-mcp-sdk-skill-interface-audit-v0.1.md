# Parallel — REST, Hosted MCP, SDK and Skills interface comparison (documentation-level)

**Date verified:** 2026-10-10. **Evidence level:** DOC and public official repository evidence; **no live Parallel MCP session or paid API call**. This is an exploratory comparison, not a PII architecture decision.

## Search REST — exact documented request and response surface

**Source PAR-DOC-201:** https://docs.parallel.ai/search/search-quickstart (2026-10-10).

- New integrations use `POST https://api.parallel.ai/v1/search`, authenticated by `x-api-key`. Older `/v1beta/search` is not the default for new POCs.
- Request can combine an `objective` with multiple complementary `search_queries`, a `mode` (turbo, fast, basic, advanced), and advanced settings governing source selection, freshness and excerpt size.
- Current quickstart uses `advanced` by default and recommends `fast` for common agent workloads. These are published recommendations, not measured PII performance.
- Published response includes `search_id`, `results[]` with URL, title, `publish_date` and `excerpts[]`, plus `warnings`, `usage[]` and `session_id`. Importantly, `usage` names metered units such as `sku_search`; it is not a bill/invoice.
- Response examples illustrate that some results lack dates and may surface commercial or secondary content; one returned excerpt does not establish source suitability or factual correctness.

**Source PAR-DOC-202:** https://docs.parallel.ai/search/advanced-search-settings (2026-10-10).

Advanced settings are grouped semantically around `source_policy` (include/exclude domains or paths, after_date), `fetch_policy` (indexed/live retrieval), `excerpt_settings` (character budgets), `max_results`, and `location`. Verify full OpenAPI enums/field placement before executing rather than guessing JSON shapes.

**Source PAR-DOC-203:** https://docs.parallel.ai/search/modes (2026-10-10).

Four published Search modes: turbo, fast, basic, advanced. The modes differ in pricing and latency, with documented language and filtering constraints. Do not equate agent quality claims with direct retrieval benchmark evidence.

## Search MCP — hosted service

**Source PAR-SRC-201:** https://github.com/parallel-web/search-mcp (official repository, 2026-10-10).
**Source PAR-DOC-204:** https://docs.parallel.ai/integrations/mcp/search-mcp.

- Hosted URL: `https://search.parallel.ai/mcp` with Streamable HTTP.
- Two documented tool names: `web_search`, `web_fetch`.
- Anonymous keyless connection is documented as free/rate-limited, appropriate for exploratory protocol/tool discovery. Keyless and authenticated connections expose the same two tools.
- Authenticated usage adds higher limits and control of search mode, result count and domain restrictions. Documentation states the anonymous service **ignores those additional controls**.
- The public `search-mcp` GitHub repository is principally setup and integration guidance, **not the hosted server's complete backend source**. Its tool descriptions cannot establish exact live input schemas or hidden retry behavior.

**Important verification boundary:** no Parallel hosted MCP `initialize`, `tools/list` or `tools/call` was executed in this work. The first genuine step later is to capture a live keyless catalog and distinguish account-dependent schemas.

## Task MCP — separate billable async research surface

**Source PAR-SRC-202:** https://github.com/parallel-web/task-mcp.
**Source PAR-DOC-205:** https://docs.parallel.ai/integrations/mcp/task-mcp.

- Hosted URL: `https://task-mcp.parallel.ai/mcp`. Requires account authentication (OAuth or `Authorization: Bearer` with `PARALLEL_API_KEY`).
- Four tools documented: `createDeepResearch`, `createTaskGroup`, `getStatus`, `getResultMarkdown`.
- First two **start potentially billable work**; later two poll/read already-existing results. Do not make duplicate create calls merely because a client timed out.
- API design is asynchronous, unlike synchronous Search. Tool discovery is not equivalent to authorization for a Task run.
- The official instructions support Codex `--bearer-token-env-var PARALLEL_API_KEY`, avoiding key literal in config.

## Developer ecosystem and skills

**Source PAR-SRC-203:** https://github.com/parallel-web/parallel-web-tools.
**Source PAR-SRC-204:** https://github.com/parallel-web/parallel-agent-skills/blob/main/skills/parallel-web-search/SKILL.md.
- Parallel's CLI exposes web search, extraction, research/enrichment and scoped reuse of prior research. SDK packages include Python `parallel-web` and TypeScript `parallel-web`.
- The public Parallel web-search skill is **guidance around CLI-backed operations**. It explicitly favors the MCP web_search tool for ordinary lookup when available. It is not itself an executable provider API or an MCP tool.
- Skills/CLI may provide capabilities or workflows beyond each MCP tool's argument schema. Their existence does not demonstrate actual account access to every API surface.

## Contrast: what different integration choices expose

| Research feature | REST Search | Search MCP | Task MCP | SDK/CLI/skills |
| --- | --- | --- | --- | --- |
| Search with objective and complementary queries | Documented first-class | Exact live schema unknown | Not its focus | Documented wrappers |
| Provider search modes | Four modes | Authenticated settings support modes (exact enum unknown here) | Not comparable | SDK uses API |
| Source/URL excerpts | Structured `results[].excerpts` | Text-oriented tools; exact payload unverified | Report-oriented | SDK maintains typed responses |
| Fetch a known URL | REST Extract product, distinct endpoint | `web_fetch` tool | Not main role | CLI extract |
| Deep multi-step research | Separate Task API | No advertised research tool | `createDeepResearch` | SDK/CLI tools |
| Batch/entity enrichment | Task groups/FindAll | Not exposed in two-tool catalog | `createTaskGroup` | SDK/CLI |
| Tool discovery | Not MCP | `tools/list` available by protocol | `tools/list` with auth | Not applicable |
| Accounting | `usage[]` and invoices need reconciliation | Cannot assume cost fields visible | Task lifecycle charges | SDK surfaces may vary |

**Caution:** “Not exposed in the documented MCP catalog” does not mean Parallel does not support that feature through REST or another product.

## Evidence status and next work

DOC/SRC evidence establishes published feature/interface names, sample request and response fields, MCP endpoints, and authentication choices. It does NOT establish live tool schemas, exact response projection, runtime retries, quotas, index provenance, real billing, or research quality.

Next evidence gates:
1. Capture a current versioned OpenAPI specification and calculate endpoint/field matrix, recording schema SHA and documentation revision where possible.
2. Inspect pricing, terms, retention and user-data rights before any authenticated search or persistent Task work.
3. Investigate live keyless MCP tool discovery, ideally as a zero-charge protocol probe with tool execution explicitly disabled.
4. Propose isolated parallel POC code using the configured Windows user-level `PARALLEL_API_KEY` (never copied into Git).
5. Obtain a **separate Parallel-specific maximum spending authorization** before any billable work. Exa's $2 approval does not transfer.

No PII application/Runtime code modified or Parallel API executed.
