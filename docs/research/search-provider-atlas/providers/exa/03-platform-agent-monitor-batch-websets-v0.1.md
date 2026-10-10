# Exa broader platform discovery — Agent, Answer, Monitors, Batch, Websets, Connect and Skills

**Investigation:** 2026-10-10  
**Evidence grade:** DOC = official specification or documentation. No authenticated discovery or execution in this investigation.  
**Status:** Expanded capability survey; not yet an exhaustive schema-level verification for each operation.

## 1. Exa Agent API — delegated research

- Create: `POST /agent/runs`; retrieve, list, cancel, stop (preserve partial results), delete, and inspect stored run events (also SSE replay).
- `query` is required. Optional `systemPrompt` guidance, `input.data` rows for bulk processing, `input.exclusion`, `outputSchema` for validated structured output and `previousRunId` to continue from a completed run.
- `effort`: minimal, low, medium, high, xhigh, auto, ultra.
- `budget` with `maxCostDollars` and `maxDurationSeconds` is documented for metered auto and ultra effort; **do not assume** universally enforced across effort tiers.
- `dataSources` enables up to five named Connect providers per run. Agent run response includes status, stopReason, output text or structured answer with field-level grounding/citations/confidence, usage and `costDollars` breakdown.
- Provider-side reasoning, downstream queries and synthesis are bundled; not equivalent to a raw search corpus.
- **DOC-A01** https://exa.ai/docs/reference/agent-api/create-a-run
- **DOC-A02** https://exa.ai/docs/reference/agent-api/stop-a-run
- **DOC-A03** https://exa.ai/docs/reference/agent-api/list-run-events

## 2. Exa Connect — third-party data

Official index advertises Connect partners: Fiber.ai, Similarweb, Baselayer, Polymarket, Macrobond, Affiliate.com, Particle, Financial Datasets, Jinko and additional partner sources. The create-run API allows a subset of such providers in the same run. **Do not infer individual account access, price or data licensing from inclusion in documentation.**

- **DOC-C01** https://exa.ai/docs/agent/connect/overview
- **DOC-C02** https://exa.ai/docs/agent/connect/combining-providers
- **DOC-C03** https://exa.ai/docs/reference/agent-api/create-a-run

## 3. Exa Answer API — retrieved and synthesized answer

- `POST /answer` accepts a natural-language `query`, performs Exa retrieval, and returns generated `answer` plus `citations` and a cost breakdown.
- Supports streaming; OpenAI-compatible chat-completions alternative is documented.
- Citations may include title, URL, publication date, author and source content.
- This is **provider-generated synthesis**, distinct from inspectable candidate discovery. Source cited does not independently guarantee claim fidelity.
- **DOC-AN01** https://exa.ai/docs/reference/answer

## 4. Monitors — persistent scheduled discovery

- `POST /monitors` creates a named search with `search.query`, count, optional domain/content settings, interval trigger, output schema and webhook.
- Docs claim date-based filtering since prior run and semantic deduplication of previous outputs.
- Lifecycle: create, list, get, update, delete, trigger immediately, batch action, list runs and get run results.
- Creation returns `webhookSecret` **once**; retain securely for signature verification. This is not a webhook execution verification.
- Operational questions remain: delivery at-least-once semantics, missed runs, dedup definition, billing, recovery and retention.
- **DOC-M01** https://exa.ai/docs/reference/monitors/create-a-monitor
- **DOC-M02** https://exa.ai/docs/reference/monitors/runs/get-a-run

## 5. Batch API — asynchronous bulk

- `POST /batches` accepts `requests` with batch-unique `customId` plus optional `metadata`.
- Supported batched item operations are `POST /search` and `POST /agent/runs`, rather than arbitrary provider endpoints.
- Requires opt-in header `Exa-Beta: batches-2026-06-06` per current documentation.
- Returns batch id, status, completion/failed counts and downloadable `resultsUrl`; supports list/get/cancel/delete.
- Does not alone demonstrate lower charges, completeness guarantees or retry/idempotency.
- **DOC-B01** https://exa.ai/docs/reference/batches/create-a-batch

## 6. Websets — managed persistent structured datasets

- Create: `POST /websets/v0/websets`, optionally with search, import and enrichment. Created webset can automatically start processing.
- Operations exposed for websets, items, searches, enrichments, imports, monitors, webhooks, events and team use/limits.
- Preview endpoint analyzes a query into entity type, criteria and enrichments before webset creation.
- An `externalId` can associate resource with the caller's own identifier.
- Webset API is not simply a parameter variant of one-off Search; it owns durable provider-side resources. Creating one is potentially billable and was **not performed**.
- **DOC-W01** https://exa.ai/docs/websets/api/websets/create-a-webset
- **DOC-W02** https://exa.ai/docs/websets/api/websets/preview-a-webset
- **DOC-W03** https://exa.ai/docs/websets/api/websets/searches/create-a-search

## 7. Skills and ecosystem

Official docs list:
- Exa Search Skill; Exa Contents Skill; Build with Exa Skill.
- Hosted Exa MCP; official Python/JavaScript SDKs; OpenAI-compatible chat/responses interfaces and tool calling; integrations with OpenAI, Anthropic, Vercel, CrewAI, LangChain, LlamaIndex, Pydantic AI, n8n, Snowflake and others.
- Agent Skills are **guidance packages**; MCP tools are *executable discovery/call surfaces*. Neither implies all REST API endpoints are exposed through MCP.
- Extra API-keyless payment interfaces (x402, MPP) are documented but not verified for this environment.
- **DOC-S01** https://exa.ai/docs/get-started/agent-skills/overview
- **DOC-S02** https://exa.ai/docs/llms.txt
- **DOC-S03** https://exa.ai/docs/get-started/exa-mcp

## 8. Domain-specific indexes / data scopes

Official data guides describe news, code/docs, companies/people, financial markets, research publications, legal/public records, sports/weather/places and cybersecurity. These are advertised *searchable information domains*, not independent proof of exhaustive index coverage or a distinct Search API category parameter for each domain.

- **DOC-D01** https://exa.ai/docs/search/data/overview
- **DOC-D02** https://exa.ai/docs/llms.txt

## 9. Strengths and weaknesses — evidence limitations

**Documented strengths:** unusually broad published API surface across low-latency discovery, deeper agentic research, persistent monitoring, dataset enrichment, batch jobs and optional partner data. Search and agent responses can carry source metadata and usage-cost estimates.

**Documented limits / complexities:** tool availability varies by auth; batch requires beta header and supports only specified endpoints; Exa Agent has tier-dependent budget controls; advanced products can combine source discovery with provider-side synthesis; Websets/Monitors create persistent third-party state and webhook/security considerations.

**NOT established:** comparative retrieval superiority; quality of contradictions/coverage; MCP-to-REST parity; per-account entitlements; prices for a given plan; reliability of asynchronous run recovery; official data retention terms for storing raw source material; operational behavior in India; production latency/availability.

Vendor benchmark charts and marketing claims are not independent proof. No raw request/response artifacts exist for the above claims beyond *published* reference examples.

## 10. Next verifications before any PII architectural recommendation

1. Machine-readable OpenAPI spec enumeration vs documented MCP tool schemas and skills, with versioned source captures.
2. Full privacy/retention/licensing and pricing constraints, including Exa Connect and managed datasets.
3. Paid/nonpaid execution-probe plan: list required credentials, exact request count, expected maximum exposure and raw/sanitized proof preservation. **Obtain explicit authorization before any billable requests.**
4. Independent retrieval-quality comparisons, clearly separating benchmark methodology and vendor claims.
