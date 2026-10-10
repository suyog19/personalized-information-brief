# Perplexity — initial provider-first capability reconnaissance

> Dated investigation record. Consult the [final capability matrix](09-final-capability-matrix-v0.1.md) and [closure](12-first-pass-closure-v0.1.md) for reconciled current evidence and the sealed-tranche status.

**Checked:** 2026-10-10. **Evidence tier:** DOC / SRC only; no authenticated Perplexity calls, hosted MCP handshake, or API usage. **Status:** Initial inventory, intentionally incomplete. No production PII architecture decision.

## Product/API families discovered

| Surface | Documented function | Evidence |
| --- | --- | --- |
| Search API | Raw ranked web search results, metadata and recency/domain filtering; distinct from generated answers | PPL-DOC-001 |
| Agent API | Model-backed web search/reasoning/research using configurable tools and managed presets | PPL-DOC-001, PPL-DOC-002 |
| Sonar | Search-grounded generated answers and reasoning models (check current lifecycle/access) | PPL-DOC-001 |
| Embeddings API | Vector embeddings for semantic retrieval and RAG (not a web search endpoint) | PPL-DOC-001 |
| Official hosted MCP | Streamable HTTP at `https://api.perplexity.ai/mcp`, API-key authenticated | PPL-SRC-001 |
| Official installable MCP | npm `@perplexity-ai/mcp-server`; local STDIO or HTTP; may be used as an Agent Plugin | PPL-SRC-001 |
| SDK/client | Official Perplexity Python client and Agent API response tools described in docs; detailed version/shape comparison pending | PPL-DOC-002 |

**Do not equate direct Search API, Agent API, Sonar and MCP answer tools:** only Search's raw-ranked outputs directly describe a candidate discovery corpus. Agent/Sonar can produce interpretations and grounded answers.

## Hosted MCP tool inventory (published, not live-discovered)

Official organization repository `perplexityai/modelcontextprotocol` documents four current tools:

- `perplexity_search` — direct Search API ranked sources; date/domain filtering, optional fast search type.
- `perplexity_ask` — Agent API fast preset for normal questions with web search.
- `perplexity_reason` — Agent API medium preset for harder reasoning.
- `perplexity_research` — Agent API high preset for multi-step research; may stream and take minutes.

The README warns that older tool implementations used legacy Sonar model names and accepted `strip_thinking` or `reasoning_effort`; these fields should not be assumed valid in current hosted tool schemas. Presets are managed by Perplexity, so deployed configuration can evolve.

**Important:** This is a documented catalog. An actual authenticated `initialize` / `tools/list` capture is needed to prove exactly what a particular account sees. A tool name does not imply an authorized budget or zero-charge execution.

## Agent search filters — published contract features

Official Agent API filter documentation describes:
- `search_domain_filter` up to 20 permitted/excluded domains or URLs; allowlist and denylist syntax not mixed.
- Publication-date before/after filters and last-modified before/after filters.
- Relative `search_recency_filter` with day/week/month/year.
- Optional location context (country, region, city, coordinates) to bias geographic results.
- Provider-side `web_search` tools with filters inside Agent API request.

These are Agent API filter examples and **do not automatically establish field parity with the standalone Search API or MCP**.

## Preliminary strengths/limitations — properly qualified

**Documented breadth:** distinctly offered raw search, grounded answers, configurable agent/tool research and embeddings; official remote MCP removes the need for a locally operated server. Multiple integration surfaces provide distinct workflow shapes.

**Documented constraints:** hosted MCP requires API authentication; managed presets can change; deep research may be long-running and paid; raw Search and synthesized Agent responses have different output and execution semantics.

**Not established:** live Search result schema and citation/source richness, Search vs MCP field parity, usage/billing metadata, exact current tariffs, legal retention of Search Results and third-party content, zero data retention availability, rate limits, idempotency/retries, performance/index composition, account access in India and comparative search quality.

## Evidence register

- **PPL-DOC-001** https://docs.perplexity.ai — current Perplexity API platform overview, accessed 2026-10-10.
- **PPL-DOC-002** https://docs.perplexity.ai/docs/agent-api/filters/domain-filters — domain, date, recency and geolocation settings, accessed 2026-10-10.
- **PPL-SRC-001** https://github.com/perplexityai/modelcontextprotocol — official organization repository and hosted MCP instructions, accessed 2026-10-10.
- **PPL-DOC-003** https://docs.perplexity.ai/guides/mcp-server — official MCP guide reference from repository, accessed 2026-10-10.

## Next investigations, before spending

1. Capture detailed raw Search API request/response schema, available modes, result metadata, ranking/freshness controls, and response limits; distinguish the Agent API's tool schema.
2. Inspect hosted MCP published source with immutable SHA; compare four tool input/output schemas with REST and current SDK.
3. Verify pricing, token/use fees, rate limits, terms, retention and any source persistence restrictions from current official policies.
4. Examine independent comparisons separately from vendor marketing performance assertions.
5. Draft a bounded real-test basket with expected maximum reservation, preserving readable legally retainable metadata under Atlas protocol v0.2; obtain a **new Perplexity-specific budget authorization** before paid calls.
6. Keep any experiment in `research-poc/search-provider-atlas/perplexity/`; avoid modifying PII application, Runtime, or Exa/Parallel/Brave historical evidence.

**No Perplexity API/MCP calls or costs incurred while writing this dossier.**
