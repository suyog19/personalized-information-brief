# Exa — MCP source registry and published skills: capability-gap audit

**Date:** 2026-10-10  
**Evidence status:** SRC (public upstream repository code) and DOC (published official skills). **Not live MCP tools/list, authenticated execution, or a complete OpenAPI machine comparison.**
**Scope:** Exa provider-first evidence reconnaissance, no integration decision.

## Source captures and exact links

- **EXA-SRC-001:** [Official MCP tool registry](https://github.com/exa-labs/exa-mcp-server/blob/main/src/toolRegistry.ts), GitHub public source inspected 2026-10-10. Repository HEAD is mutable; for immutable reproducibility pin the source commit in a future capture.
- **EXA-SRC-002:** [Official hosted MCP configuration schema](https://github.com/exa-labs/exa-mcp-server/blob/main/api/well-known-mcp-config.ts), inspected 2026-10-10.
- **EXA-SKILL-001:** [Official agent-skills repository](https://github.com/exa-labs/agent-skills), inspected 2026-10-10.
- **EXA-SKILL-002:** [Build with Exa SKILL.md](https://github.com/exa-labs/agent-skills/blob/main/skills/build-with-exa/SKILL.md), inspected 2026-10-10.
- **EXA-SKILL-003:** [Exa Search SKILL.md](https://github.com/exa-labs/agent-skills/blob/main/skills/exa-search/SKILL.md), inspected 2026-10-10.
- **EXA-SKILL-004:** [Exa Contents SKILL.md](https://github.com/exa-labs/agent-skills/blob/main/skills/exa-contents/SKILL.md), inspected 2026-10-10.

## MCP tool registry discovered in upstream source

The repository declares the following named tools. This is **source-code capability inventory**, not proof of what our account currently gets from a hosted MCP connection.

| Tool ID | Registry state | Group | Notes |
| --- | --- | --- | --- |
| web_search_exa | Enabled by default | search | General web search |
| web_fetch_exa | Enabled by default | search | Page content extraction |
| web_search_advanced_exa | Disabled by default; selectable | search | Filtered/advanced search |
| agent_run | Disabled by default; auth needed | agent | Agentic research |
| get_code_context_exa | Deprecated | search | Replaced by general web search |
| company_research_exa | Deprecated | search | Replaced by advanced search |
| people_search_exa | Deprecated | search | Replaced by advanced search |
| linkedin_search_exa | Deprecated | search | Replaced by advanced search |
| deep_search_exa | Deprecated | search | Replaced by advanced search |
| deep_researcher_start / deep_researcher_check | Deprecated | search | Legacy research entrypoints |
| crawling_exa | Deprecated | search | Replaced by web_fetch_exa |

The registry additionally normalizes legacy agent tool-selection names to the agent_tools alias; the hosted configuration schema documents the tools query parameter as a **replacement** of default selected tools. Authenticated server visibility is still unverified.

**Source-based implication only:** An integration that assumes old MCP tool names like deep_search_exa or people_search_exa remain active can silently diverge from the maintained surface.

## Published agent skills inventory

Official current agent-skills README lists at least five packages:

1. build-with-exa — endpoint choice, API/SDK integration patterns, errors and pitfalls.
2. exa-search — direct Search API invocation and query/filter/content configuration.
3. exa-contents — known-URL extraction and freshness/cache controls.
4. company-research — company/competitor/funding research workflow.
5. lead-generation — enriched prospect-list research workflow.

The separate exa-mcp-server repository also describes its search and exa-agent skills, which may be distributed differently. Therefore, do not equate a skill package name with a hosted MCP tool ID or a feature entitlement.

### Important newly uncovered lifecycle warning

The official Build with Exa skill explicitly calls **Websets a legacy surface**, recommending the Agent API for *new* collection-building workflows. This supersedes any earlier impression in the Atlas that Websets is a preferred greenfield building block. Websets is still an existing documented API, but its lifecycle position matters.

Its guidance also states that /findSimilar is deprecated; new related-page discovery uses /search with a query derived from a seed URL/page. Verify this against current API reference before calling it an endpoint-level removal.

### Important guidance on filters

Exa's current skill discourages over-specifying the first search. Domain allow/block lists require a genuinely hard source constraint; date filters should enforce explicit publication windows, not inferred recency. maxAgeHours is cache freshness, **not** publication recency. This is *provider-published usage advice*, not independent proof of superior retrieval.

## REST versus MCP versus Skills (documented/source-backed)

| Surface | What we can establish | What remains unknown |
| --- | --- | --- |
| REST API | Broad Search/Contents/Answer/Agent/Monitor/Batch/Websets endpoints documented; rich parameters described | Complete current machine-schema cross-check; exact plan entitlement |
| MCP | Source registry has 4 non-deprecated main tool IDs; 2 defaults, 2 opt-in/auth-conditioned | Actual session tools/list and exact per-tool input schemas on current hosted deployment |
| Skills | Versioned Markdown guidance, endpoint and workflow decision patterns; current greenfield preference for Agent over Websets | Whether guidance reflects every deployed endpoint and how it changes over time |

**Do not infer missing functionality from missing tools.** A REST endpoint absent from the current MCP registry may still be fully usable through direct HTTP. Conversely, hosted tool descriptions can evolve independently.

## Open verification actions

1. Capture immutable SHA-pinned copies or source hashes for registry and skill references (within copyright and license limits).
2. Obtain documented machine-readable OpenAPI and extract endpoint/parameter enums; compare with MCP tool argument schemas.
3. Conduct authorized hosted MCP initialize and tools/list under keyless and (if approved) authenticated modes, saving the actual response and timestamp. Do not use paid research calls for capability discovery.
4. Reconcile vendor skill lifecycle claims against official REST docs and pricing/terms.
5. Carry the same source-first audit method to Parallel, Brave, Perplexity, Firecrawl, Tavily, Microsoft and Google.
