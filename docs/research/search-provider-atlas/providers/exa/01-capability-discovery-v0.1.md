# Exa — Capability Discovery Dossier

**Version:** 0.1 (initial reconnaissance)  
**Checked:** 2026-10-10  
**Evidence status:** Official documentation reviewed; no new Exa API calls or authenticated MCP `tools/list` performed in this exercise.  
**Scope note:** Inventory is **not exhaustive yet**; it establishes the API/MCP surface, key search parameters, and further work.

## Initial discovered portfolio (DOC level)
Source: [Exa official documentation index](https://exa.ai/docs/llms.txt) (`EXA-DOC-001`). It lists:

1. **Search API** — web and specialty search; search types `instant`, `fast`, `auto`, `deep-lite`, `deep`, `deep-reasoning`; query objective, query variations for deep variants, category, date/domain restrictions, localization, content extraction and structured synthesis options.
2. **Contents API** — known-URL page text/highlights/summaries and metadata.
3. **Agent API** — asynchronous multi-step research, structured outputs, run lifecycle, follow-ups and effort controls; Exa Connect partners enrich with external premium datasets.
4. **Answer API** — retrieved, cited LLM answers.
5. **Monitors API** — recurring search jobs, changes, webhook/event delivery.
6. **Batch API** — asynchronous bulk requests.
7. **Websets** — search, import, enrichment, monitoring and verified datasets; broad product suite beyond one Search endpoint.
8. **Team management** — API keys, usage, quota and administration capabilities.
9. **Integrations** — Python and JavaScript SDKs, hosted and local MCP, Exa agent skills, OpenAI SDK compatibility and tool calling; other listed ecosystem connectors.
10. **Data-specific domains** — scholarly publications, code/docs, legal/public records, finance, news, people/companies, security, sports/weather/places, etc. Distinguish category filters from broader data-index coverage.

This is a product map, not proof of performance, live account access, or entitlement.

## Search API parameters (DOC level)
Source: [Search API reference](https://exa.ai/docs/reference/search) (`EXA-DOC-002`). Documented fields include:

| Dimension | Representative fields/options | Caveat |
|---|---|---|
| Goal | `query`, `objective`, `systemPrompt` | `objective` is broader goal beyond query; provider may use guidance in synthesis |
| Retrieval mode | `type`: instant, fast, auto, deep-lite, deep, deep-reasoning | Deep variants include more provider-side reasoning/synthesis |
| Breadth | `numResults` (1–100 public maximum, varies with mode); `additionalQueries` (deep only) | More results/modes may affect fees |
| Filtering | `includeDomains`, `excludeDomains`, `startPublishedDate`, `endPublishedDate`, `category`, `userLocation` | Company/people categories disallow some filters |
| Content | `contents` object supporting text/highlights/summary/extras/freshness options | May add content charges |
| Synthesis | `outputSchema` | Adds synthesis latency; schema limits documented |
| Output/identity | result URLs/title/date/author/ID/text/highlights/summary/entities/extras, `requestId`, `costDollars`, `searchTime`, `resolvedSearchType` | Not all returned in every mode/request; provider schema is richer than existing PII adapter |
| Deprecated | `startCrawlDate`, `endCrawlDate`, `includeText`, `excludeText`, `context` | Do not build new assumptions on deprecated fields |

**Important discovery:** The `objective` field is part of Exa Search itself (not only Parallel). Verify behavior and availability using controlled tests later, rather than assuming it always changes retrieval quality.

## MCP surface (DOC level)
Source: [Official Exa MCP guide](https://exa.ai/docs/get-started/exa-mcp) (`EXA-DOC-003`). Hosted endpoint `https://mcp.exa.ai/mcp`. Documented tools:

- `web_search_exa`: default search and content.
- `web_fetch_exa`: default fetch of known URLs.
- `web_search_advanced_exa`: opt-in advanced search.
- `agent_run`: with OAuth/API key, deeper research; absent for keyless connection.

The `tools=` URL option changes exposed tools. Authentication varies between keyless rate-limited usage, OAuth and API key. **Not verified through an actual `tools/list` session in this study.** Tool schema is not yet independently captured. MCP tools do not cover every API feature necessarily.

## Indicative economics (DOC level, NOT invoiced)
Source: [Exa pricing](https://exa.ai/docs/admin/pricing) (`EXA-DOC-004`) checked 2026-10-10:

- Search `instant` listed at $4 / 1,000 calls (up to 10 results); `fast`/`auto` at $7 / 1,000 calls.
- Deep Search pricing listed separately; do not treat all deep modes as ordinary auto calls.
- Contents base fee listed at $1 / 1,000 pages **per content type**, plus potentially summaries.
- Answer $5 / 1,000; Monitors $15 / 1,000; Agent pricing by effort or metered.
- Fees may depend on returned count, summaries, effort and partner data usage. Confirm up-to-date line-item prices before executing tests.

## Observed strengths and limitations (only qualified statements)
- **Feature breadth (documented):** broad surface across discovery, content, agents, monitoring, batch and datasets (`EXA-DOC-001`). This is an *API breadth* observation, not a relevance-quality judgment.
- **Search configurability (documented):** detailed search mode, filters, objective and content options (`EXA-DOC-002`). Some combinations prohibited.
- **Multiple integrations (documented):** hosted MCP and skills plus direct REST/SDK (`EXA-DOC-003`, `EXA-DOC-001`). Difference between tool catalog and REST parameter coverage remains to establish.
- **Important limitation:** optional or auth-dependent MCP tools; account exposure cannot be inferred from docs (`EXA-DOC-003`).
- **Unverified:** relevance against other providers, novelty, source diversity, actual latency, indexed coverage, retention rights for response artifacts, live MCP schema, and operational retries.

## Next Exa investigation tasks (no calls authorized)
1. Enumerate full Search `contents` schema and result-specific metadata, including snapshot/freshness semantics.
2. Map Contents API nuances: content formats, extraction policies, batch URL behavior, caching and snapshots.
3. Explore Deep Search, Agent, Answer, Monitors, Batch, Websets and Exa Connect API contracts, outputs, limits and price semantics.
4. Compare published REST/OpenAPI fields against MCP tools and published agent skills; note omissions and extras.
5. Verify current policy on storing search responses/content, ZDR, training, region and data reuse.
6. Review official guidance and independent evidence around platform quality; separate claims from measured outcomes.
7. Draft a minimal controlled validation matrix, subject to new spend approval; do not run now.

## Evidence register
- **EXA-DOC-001** — https://exa.ai/docs/llms.txt — docs index, accessed 2026-10-10.
- **EXA-DOC-002** — https://exa.ai/docs/reference/search — Search reference/schema, accessed 2026-10-10.
- **EXA-DOC-003** — https://exa.ai/docs/get-started/exa-mcp — MCP installation, authentication and tool descriptions, accessed 2026-10-10.
- **EXA-DOC-004** — https://exa.ai/docs/admin/pricing — pricing, accessed 2026-10-10.
- **EXA-DOC-005** — https://exa.ai/docs/reference/get-contents — Contents API reference, accessed 2026-10-10; not yet analyzed at depth.

**No EXA-EXEC artifacts created.** No invented requests or responses are saved as executed evidence.
