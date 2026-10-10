# Tavily — Provider-first research launch and completeness standard

**Initiated:** 2026-10-10. **Evidence tier:** DOC/SRC, initial discovery only; no account calls or credit usage. **Status:** In progress, not yet a final capability matrix.

## Mission

Continue the [PII Search Provider Capability Atlas charter](../../00-research-charter-and-decisions.md) and [Evidence Preservation Protocol v0.2](../../evidence-preservation-protocol-v0.2.md). Apply the same *full-public-surface discovery, versioned schemas/source review, targeted safe execution, formal closure* process established for Exa, Brave, Parallel, Perplexity and ongoing Firecrawl.

This research is provider-first, not a preselected PII Search API fit check. No cross-provider ranking, PII application modifications, provider-selection or automatic spend.

## Confirmed initial capability families (documentation, not execution)

| Family | Published functionality | Material verification questions |
| --- | --- | --- |
| Search | Web search with ranking, snippet/content output, depth/topic/filter controls; news examples | Exact modes, dates/domain limits, response metadata, citations and cost/quality behavior |
| Extract | Known-URL webpage content extraction, extraction depth | Per-URL result/error status, cache/live origin, limits, content rights and billable units |
| Map | Website link structure discovery | Scope/max URLs/path filters, content/URL completeness and pagination |
| Crawl | Multi-page crawl with depth/path/breadth controls and returned extracted content | Sync/async lifecycle, max page cap, robots/dynamic site, cancellation and costs |
| Research | Asynchronous, multi-step delegated research with polling, progress streaming, structured output, query refinement | State, model/tool fan-out, cost hard limits, citations, continuation, error/recovery, privacy |
| Remote MCP | Official hosted MCP URL `https://mcp.tavily.com/mcp`, OAuth or API key | Actual hosted tools/list, per-call retries/billing/connection state |
| Local MCP | Official `tavily-ai/tavily-mcp` repository; search/extract/map/crawl tools | Source/release pin, input/output schemas, retries, hidden calls, REST parity |
| SDKs/integrations | Official client libraries, LangChain/CrewAI examples and notebooks | Versions, retry/backoff, convenience fan-out, data transmission |
| Cookbook/skills | Web agents, hybrid research, structured research, site tracking | Guidelines/sample agents vs actual provider-native endpoints |
| Administration/legal | API keys, credits, usage limits, privacy, content rights | Actual tariffs, quotas, data retention/training, customer/source rights, no-cost metadata discovery |

**Scope expansion required:** Traverse [official docs index](https://docs.tavily.com/llms.txt), current API reference and Tavily-owned source repositories to find **all additional material product families**. Do not assume this introductory list is exhaustive. A docs example that orchestrates external LLMs is not itself a Tavily-hosted agent API.

## Important hosted MCP distinction

The [Tavily-maintained MCP server](https://github.com/tavily-ai/tavily-mcp) documents remote `https://mcp.tavily.com/mcp`, with API-key bearer authentication and OAuth. The same project supports local/npm `tavily-mcp` and search/extract/map/crawl tools. Prefer authorization headers instead of placing API keys in URLs/logs. Tool names/controls are DOC until a protocol catalog is actually discovered.

Source: https://github.com/tavily-ai/tavily-mcp (official; inspected 2026-10-10).

## First-pass evidence plan, not provider dispatch

1. Capture the **current** API operation inventory with exact schemas, result types, request limits, auth, query controls, lifecycle and failures.
2. Inspect REST versus hosted/local MCP schemas and output metadata; locally capture network-denied `tools/list` only using pinned code.
3. Inspect the official Python/JS SDKs, versioned packages, CLI/skills and any hidden retry/fan-out.
4. Audit standalone Research service, async polling/stream events, structured output and billing limits separately from recipe-based external-LLM agents.
5. Read current pricing, terms, privacy, training, retention and third-party result reuse rights. Record account-specific caveats and nonbillable metadata assumptions.
6. Design an isolated `research-poc/search-provider-atlas/tavily/` workbench. Include append-only credit/USD reservations, no automatic paid retries, idempotency/replay protection, async cleanup, credential scanning, permitted readable evidence and offline CI.
7. Request a **Tavily-specific key source plus explicitly approved finite credits/USD budget** before authenticated or billable calls. Do not consume Firecrawl, Exa, Parallel, Brave or Perplexity allocations.
8. Execute selected representative operations only after approval; close with evidence-labeled final matrix, operational dossier, important unverified cases, and formal source/CI audit.

## Firecrawl independence

Firecrawl PRs #61/#62 and fixture TLS monitoring are separate. Do not alter the fixture, DNS, Pages, Firecrawl account, ledger, or paused dispatch while investigating Tavily.

## Current authorization

Documentation and public-source inspection only. No Tavily API key has been established, **zero Tavily credits/USD authorized**, no Tavily provider request executed. Public specification/source downloads are permitted when license/access allows; no authenticated tool call without its own approval.


## Offline phase update - 2026-10-10

Documents 03-10 complete the dated public inventory and offline preparation. The user has confirmed the Windows user-level key; it remains unread/unvalidated. Actual network-denied local MCP catalogs include Research. Current authority remains zero credits/USD0; the proposed basket and unresolved gates are in document07. No final live closure is claimed.
