# Parallel — initial provider-first capability reconnaissance

**Version:** 0.1 | **Date:** 2026-10-10 | **Evidence class:** official documentation and official public GitHub source; **no Parallel API/MCP tool execution**.
**Purpose:** discover actual published platform breadth before making PII architecture or provider-selection recommendations.

## Product families observed

| Surface | Published purpose | Evidence |
| --- | --- | --- |
| Search API | Synchronous web discovery with ranked source URLs and relevant excerpts; objective plus complementary search queries | PAR-DOC-001, PAR-SRC-001 |
| Task API | Asynchronous web-grounded research and entity enrichment, with processor choices, lifecycle and structured outputs | PAR-DOC-001, PAR-DOC-003 |
| Chat API | Web-researched conversational completions | PAR-DOC-001 |
| Search MCP | Hosted Streamable HTTP MCP exposing web_search and web_fetch, with anonymous and authenticated modes | PAR-SRC-002 |
| Task MCP | Hosted authenticated MCP for deep research and dataset enrichment; four tool names documented | PAR-DOC-002 |
| Additional APIs | The documentation tree includes FindAll beta API and events; must inspect details before classification | PAR-DOC-004 |
| SDK and cookbook | Python and TypeScript clients, runnable examples and integrations | PAR-SRC-001, PAR-SRC-003 |

Do not assume this is a complete inventory. Continue through current documentation index, specifications, and open-source connectors.

## First concrete integration discoveries

### Search
- The official cookbook gives a Search API call with `mode: "advanced"`, `search_queries` as multiple complementary queries, and `objective` as a natural-language research target.
- This establishes the published *input surface*, not experimentally proven improvement in recall or ranking.
- Documentation overview historically describes Search API as synchronous and designed for ranked URLs with relevant page content. Recheck current per-mode pricing, quotas and response fields before experiments.

### Search MCP
- Official server URL: `https://search.parallel.ai/mcp`.
- Official open-source setup repository advertises two tools: `web_search` and `web_fetch`.
- Anonymous service is documented as free/no API key; authenticated sessions support higher limits and configurable search controls (modes, result count, domain filters). Anonymous requests may ignore these settings.
- Merely seeing a tool listed in GitHub documentation is **DOC/SRC**, not live `tools/list` evidence.

### Task MCP
- Official URL: `https://task-mcp.parallel.ai/mcp`.
- Requires OAuth or a Parallel API key; research/enrichment creation can be billable.
- Documented tool set: `createDeepResearch`, `createTaskGroup`, `getStatus`, `getResultMarkdown`.
- Tasks run asynchronously; caller must fetch status/output later. Tool presence or nominal request count is **not** a cost guarantee.

### Search vs deeper delegated research
- Search provides discovery; Task/Task MCP and Chat perform provider-side research or synthesis.
- These are separate execution shapes, not interchangeable implementations of 'search'.

## Strengths and weaknesses — evidence-limited

**Documented positive features:** complementary query input plus an objective; independent synchronous discovery and asynchronous research families; separate hosted Search and Task MCP; publicly accessible SDK/cookbook. These establish capability *breadth*, not measured relevance superiority.

**Documented limits/risks:** anonymous MCP tools may ignore configuration options; Task MCP requires auth and can create billable asynchronous work; MCP client output/context limits; API lifecycle and account-specific quotas/terms unverified. No conclusion yet on rate caps, source diversity, India access, retention or output reuse.

**Unverified:** actual current MCP catalogs/schemas, REST response field richness, source IDs/citations, webhook/event delivery guarantees, pricing for all modes, SDK parity, search relevance, independent index composition, billing, retries and persistence.

## Evidence register

- **PAR-DOC-001**: https://docs.parallel.ai/introduction — official overview, viewed 2026-10-10.
- **PAR-DOC-002**: https://docs.parallel.ai/integrations/mcp/task-mcp — official Task MCP documentation, viewed 2026-10-10.
- **PAR-DOC-003**: https://docs.parallel.ai/llms.txt — official document index; full traversal pending.
- **PAR-DOC-004**: https://docs.parallel.ai/api-reference/findall-api-beta/stream-findall-events — FindAll beta API example, viewed 2026-10-10.
- **PAR-SRC-001**: https://github.com/parallel-web/parallel-cookbook — official cookbook request samples, viewed 2026-10-10.
- **PAR-SRC-002**: https://github.com/parallel-web/search-mcp — official Search MCP repository, viewed 2026-10-10.
- **PAR-SRC-003**: https://github.com/parallel-web/task-mcp — official Task MCP repository, viewed 2026-10-10.

## Next discovery tasks — do not execute paid calls

1. Enumerate all published APIs from docs index and machine-readable schema where offered, including Search, Task, Chat, FindAll, fetch/extract and batch/group operations.
2. Capture exact Search request parameters, filters, modes, ranking controls, source excerpts, response metadata, and cost accounting fields.
3. Compare tool descriptions and input schemas in both hosted MCP surfaces to REST and SDK features; date and SHA-pin any public source.
4. Analyze pricing, billing, user privacy, storage rights, retention and tier gating using official policies.
5. Review genuinely independent measured strengths/weaknesses, without substituting vendor benchmarks.
6. Draft a separate proposed live evidence plan and **cost authorization for Parallel**. Existing $2 Exa approval is not transferable.
7. Keep a clear status matrix: DOCUMENTED, SOURCE-INSPECTED, LIVE-DISCOVERED, EXECUTION-VERIFIED, INCONCLUSIVE, NOT TESTED.

No Parallel API/MCP live operations or PII application changes made for this dossier.
