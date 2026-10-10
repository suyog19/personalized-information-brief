# Exa final capability matrix

Checked 2026-10-10 against main `b6a4988d31821b912ac6c7cd05baaf9696bb2d20`.
This closes the public-documentation investigation, not operational certification.
DOC, SRC, DISCOVERED and EXECUTED are independent evidence labels; INCONCLUSIVE
records an experiment that did not establish its intended claim. UNVERIFIED means
the listed behavior or entitlement has not been established. No new provider call
was made. Historical documents 01–10 and all POC artifacts remain unchanged.

Read the [operation contracts](../../closure-20261010/exa-operations.md),
[current functional specification](../../closure-20261010/exa-openapi.json),
[operational dossier](13-operational-contracts-and-source-discoveries-v0.1.md),
[rights dossier](../../privacy-rights-and-independent-evidence-v0.1.md), and
[source/index register](../../closure-20261010/README.md) together. Nested schemas,
defaults, enums, bounds, security schemes and error responses live in the linked
specification rather than being repeated in every row.

## Platform inventory

Prices below are published USD tariffs, not invoices. Privacy constraints apply
across the matrix: ordinary query data may support model improvement/training;
Enterprise team-enabled ZDR is a separate agreement. Third-party output retention
and redistribution are not automatically licensed by API access.

| Family / material operations | Interfaces | Configuration and input → output | Execution / persistence | Cost, limits, rights and uncertainty | Evidence / exact source |
| --- | --- | --- | --- | --- | --- |
| Search, including specialty categories | REST `POST /search`; Python/JS; general/advanced MCP; search skill | Required query; objective, systemPrompt, category, domain/path restrictions, publication dates, location, moderation, count, contents and outputSchema → ranked results, optional grounding/output, requestId/costDollars | Synchronous request; provider controls retrieval/ranking | instant $0.004; fast/auto $0.007 through 10 results; $0.001 per additional result. Schema count and Enterprise plan limits differ; do not promise 100 self-serve results | DOC; selected EXECUTED cases. [Search](https://exa.ai/docs/reference/search), [pricing](https://exa.ai/docs/admin/pricing), [REST report](../../../../../research-poc/search-provider-atlas/exa/REPORT.md) |
| Deep Search: deep-lite/deep/deep-reasoning | Same REST/SDK; absent from captured advanced MCP enum | Iterative retrieval/reasoning; additionalQueries, structured synthesis and source grounding; same broad Search options with mode constraints | Synchronous managed reasoning, distinct from durable Agent | $0.012/$0.012/$0.015 through 10 results, extras/summaries additive. Mode accepted, generalized quality unverified | DOC, EXECUTED for three selected requests. [Deep guide](https://exa.ai/docs/search/deep-search), [evidence](../../../../../research-poc/search-provider-atlas/exa/evidence/EXA-EXEC-deep/response.json) |
| Contents and targeted highlights | REST `POST /contents`; Python/JS; `web_fetch_exa`; contents skill | ids OR urls; text/highlights/summary/extras, cache age, crawl timeout, subpages → per-input statuses and extracted content | Synchronous; cache/live-fetch policies; extraction may fail independently per URL | $0.001/page/content type plus AI-summary fees. 1–100 inputs; requesting subpages/types amplifies units. Highlight count controls include deprecated options | DOC, SRC; one text request EXECUTED. [Contents](https://exa.ai/docs/reference/get-contents), [highlights](https://exa.ai/docs/search/highlights) |
| Snapshot / historical cache | REST Contents top-level snapshotAsOf; Search contents.snapshotAsOf; SDKs; no captured MCP field | Datetime cutoff → newest eligible stored page, snapshotAt; missing pages omitted/status error | Stored content only; current retrieval signals still rank candidates | PAYG trial 100 requests, 10 QPS, five-month window; <=10 Search results or one Contents URL. Free excluded; Enterprise contract required. Not historical ranking replay | DOC only. [Snapshot](https://exa.ai/docs/search/snapshot) |
| Answer / grounded synthesis | REST `POST /answer`; SDKs; documented `/chat/completions` compatibility; no dedicated captured MCP tool | query, optional streaming/text/model options → generated answer/citations/cost; inspect actual schema | Synchronous or SSE; provider retrieves and writes answer | $0.005/request; cited source does not validate generated claim; unexecuted | DOC. [Answer](https://exa.ai/docs/reference/answer), [compatibility](https://exa.ai/docs/integrations/openai-sdk) |
| Agent research, list building, bulk enrichment | REST `/agent/runs` create/list/get/events/cancel/stop/delete; Python/JS; authenticated `agent_run`; agent guidance | query, effort, input.data/exclusion, systemPrompt, outputSchema, previousRunId, metadata, dataSources, budget → durable ID/status/output/grounding/usage | Async provider-managed plan and tools; stored runs and event replay. Follow-up creates new work; polling resumes an existing ID | Fixed minimal/low/medium/high/xhigh $0.012/$0.025/$0.10/$0.50/$1; auto/ultra metered. MCP budget/effort gaps matter | DOC, SRC, DISCOVERED tool; no Agent EXECUTED. [Create](https://exa.ai/docs/reference/agent-api/create-a-run), [Agent guide](https://exa.ai/docs/agent/quickstart) |
| Agent Ultra / graceful partial completion | Same REST; Responses compatibility; SDK; captured MCP lacks ultra and budget | maxCostDollars $1–$100, maxDurationSeconds 300–10800; stopReason and gathered output | Async; stop preserves findings; cancel differs. Duration cap and graceful stop are Ultra-only | auto default $5 cap; ultra default $20. $0.10/ACU, $0.005/search, contact and Connect extras. Aggregate add-on inclusion/enforcement unverified | DOC only. [Ultra](https://exa.ai/docs/agent/agent-ultra), [stop](https://exa.ai/docs/reference/agent-api/stop-a-run) |
| Agent Responses compatibility | POST /responses, GET /responses/{id}, POST /responses/{id}/cancel; OpenAI SDK, not captured MCP or main OpenAPI | model exa-agent, input, reasoning.effort, stream/background, previous_response_id → response ID/output/events | Sync for shorter efforts; SSE/background for high/xhigh/ultra; continuation creates work | No budget field; Ultra uses default cap. Do not infer native Agent control parity | DOC only. [Compatibility contract](https://exa.ai/docs/integrations/openai-sdk) |
| Connect / premium data | Agent REST dataSources; authenticated MCP Agent; SDK | Up to five selected providers; managed partner queries → mixed grounded output | Agent chooses calls and retries; no separate customer-hosted connector needed | Fiber $0.02/credit; Similarweb $0.30/credit; Baselayer operation fees; other per-call/free sources. Number of calls/credits and partner reuse rights require admission | DOC only. [Connect and full tariff table](https://exa.ai/docs/agent/connect/overview), [combining](https://exa.ai/docs/agent/connect/combining-providers) |
| Search Monitors | REST create/list/get/patch/delete/batch/trigger/list runs/get run; SDK; no captured MCP | search, outputSchema, metadata, webhook, optional interval → new pages, synthesized content/grounding, run status | Persistent scheduled or manual search; semantic dedup and time filtering; HTTPS signed webhooks | $0.015/run plus results/summaries. >=1h; jitter up to 30m; next run cancels overlapping predecessor. No overall finite cost until duration/run count bounded | DOC only. [Guide](https://exa.ai/docs/monitors/quickstart), [create](https://exa.ai/docs/reference/monitors/create-a-monitor) |
| **Beta Agent Monitors and backtests** | **SRC** Python/JS `/agent/monitors`; entities/changes/backtest clients; absent public OpenAPI and captured MCP | Entity domains plus typed fields/cadence; current cells, citations, change cursors, ACUs; backtest start/end → async partial table | Persistent entity × field monitoring; historical job expires. Source describes idempotent create and best-effort cell normalization | Source min cadence 6h; beta `agent-monitors-2026-08-04`. Access, tariff, storage, cancellation and dollar cap **UNVERIFIED**; not Search Monitors | SRC only. [Pinned types](https://github.com/exa-labs/exa-js/blob/6adbb40af48dd7ddf894b31e1b237901afa0af62/src/agent/monitors/types.ts), [client](https://github.com/exa-labs/exa-js/blob/6adbb40af48dd7ddf894b31e1b237901afa0af62/src/agent/monitors/client.ts) |
| Batch | REST create/list/get/cancel/delete; SDK batches; no captured MCP | Batch-unique customId and POST Search/Agent payloads → counts/status/presigned JSONL response-or-error rows | Async Enterprise-enabled beta; draining cancellation and expiry | Underlying operations bill; no established discount. `Exa-Beta: batches-2026-06-06`; no universal item max/dedup/billing guarantee inferred | DOC, SRC only. [Batch](https://exa.ai/docs/batch/quickstart), [create](https://exa.ai/docs/reference/batches/create-a-batch) |
| Websets datasets/search/criteria/items | REST `/websets/v0` host prefix, `/v0/...` spec paths; SDK websets; dashboard | query/count/criteria, externalId, optional search/import/enrich → verified items and progress | Persistent managed dataset; create may start work; add search/cancel/get/list/update/delete | Separate paid Websets API plan/credits; target count not guaranteed. Maintained legacy integration; new workflows directed to Agent. No ZDR | DOC, SRC; unexecuted. [Websets](https://exa.ai/docs/websets/quickstart), [create](https://exa.ai/docs/websets/api/websets/create-a-webset) |
| Websets imports/enrichments/monitors/events/webhooks | REST dedicated CRUD/cancel/runs/attempts/events; SDK/dashboard | CSV/URLs/import IDs, typed enrichment descriptions and schedules → items/cell values/verifications/events | Async jobs and recurring resources, durable callbacks; inspect cursor pagination | Credits for results, enrichments, contacts, imports, previews; public dollar/unit schedule not established from gated billing page. Third-party and contact-data rights unresolved | DOC only. [Imports](https://exa.ai/docs/websets/imports-and-search), [API inventory](../../closure-20261010/exa-operations.md) |
| Team, key, usage and administration | Separate Team REST specification/dashboard; not captured MCP | key creation/update/deletion, usage and team settings → operational account records | Persistent credentials/budgets; privileged control-plane authority | API key assigned budgets return 402 when exhausted; team QPS and concurrency. Account metadata not queried | DOC. [Team schema](../../closure-20261010/exa-team-openapi.json), [billing](https://exa.ai/docs/admin/billing) |
| Security modes / enterprise authentication | Search/Contents compliance; team ZDR; MCP EMA/IdP | HIPAA cache-only retrieval and Enterprise managed authentication | Enterprise enablement/BAA; regional WAF restrictions precede API JSON | HIPAA only instant/fast and text/highlights, not summary/live fetch. ZDR Search/Contents/Agent/Answer available; Websets excluded | DOC only. [HIPAA](https://exa.ai/docs/admin/security/hipaa), [ZDR](https://exa.ai/docs/admin/security/zero-data-retention), [EMA](https://exa.ai/docs/admin/mcp-enterprise-managed-auth) |
| Payments / ecosystem integrations | x402, MPP, World AgentKit, Nevermined, marketplaces, Slack, Sheets, framework tool wrappers | Alternative paid access or client tool orchestration; not new search indexes | Client/marketplace-specific auth/action/persistence | Payment and wrapper fees/authority differ; no payment setup, Slack message or spreadsheet action performed. No official general Exa CLI established; Stripe Projects CLI is another product | DOC, SRC skills only. [Official index](https://exa.ai/docs/llms.txt), [payments](https://exa.ai/docs/integrations/payments/x402/quickstart), [SDKs](https://exa.ai/docs/sdks/quickstart) |

Connect's nine self-serve documented partners cover Fiber B2B/profiles, Similarweb
traffic, Baselayer KYB, Polymarket prediction markets, Macrobond time series,
Affiliate.com catalogs, Particle transcripts, Financial Datasets markets/filings,
and Jinko travel. Additional partners are request-only, not proved entitlements.
Domain guides for news, code, finance, research, legal, sports/weather/places and
security describe index coverage; they are not one dedicated endpoint each.

## MCP boundary

Hosted `https://mcp.exa.ai/mcp` is distinct from provider-maintained self-hostable
`exa-mcp-server` and community wrappers. Prior live server 3.4.2 negotiated
2025-03-26. Default keyless catalog: search/fetch; authenticated default adds
agent_run; explicit tools replaces defaults and can add advanced Search.
[Captured catalogs and output](../../../../../research-poc/search-provider-atlas/exa/hosted-mcp/REPORT.md)
establish three successful hosted tools, not Agent execution.

General Search's live schema requires objective although pinned public source
exposes query/count; advanced has auto/fast/instant, not REST deep modes or
objective/outputSchema. Fetch lacks snapshot/cache controls. General/fetch render
text; advanced returned JSON inside a text block. Exact schemas are preserved in
the historical POC. Source retry helper can issue three attempts on selected 5xx;
its timeout does not abort the request. Hosted deployment equivalence, resource
and prompt catalogs, retry billing, and outputSchema enforcement remain unverified.

Python/JS 2.25.0 expose more REST families than MCP, including Agent, batches,
Websets and monitors. Pinned SDK request helpers do not contain the MCP wrapper's
retry loop; polling/pagination helpers do issue further reads. Neither fact proves
end-to-end exactly-once execution. Current skills include build/search/contents,
company research and lead generation; they are guidance, not account authority.

No quality ranking follows. See [closure and bounded follow-ups](12-closure-and-remaining-gaps-v0.1.md).
