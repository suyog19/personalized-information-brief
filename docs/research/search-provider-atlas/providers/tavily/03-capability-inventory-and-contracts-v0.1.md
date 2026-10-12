# Tavily full public capability inventory and contracts

Checked 2026-10-10. DOC/SRC unless explicitly DISCOVERED. No provider execution.
This completes the dated public-surface inventory, not live closure or account entitlement verification.

The [source register](sources/public-register.json) covers the official root index,
indexed API/SDK/operational/enterprise/integration/tutorial pages, complete-text index,
changelog, public organization repositories and release registries. One public trust
portal capture returned 403; no authenticated access was attempted. Tutorial counts
are not product counts. Forty public organization repositories were classified;
six relevant repositories were source-pinned. Private/beta products outside these
surfaces remain unknown. See [review](08-evidence-review-and-execution-gates-v0.1.md).

The primary OpenAPI is 3.0.3, info version 1.0.0, with ten material operations.
Three Enterprise key operations use separate page-embedded specifications and origin
`https://api-key-generator.tavily.com/`. Main operations use `https://api.tavily.com/`.
Neither the historical Search/Extract title nor a schema version proves deployment
version. [Exact structural schemas](sources/rest-contracts.json),
[Enterprise schemas](sources/enterprise-contracts.json),
[operation inventory](sources/operations.json) and
[field appendix](10-functional-field-appendix-v0.1.md) preserve nested fields,
required sets, unions, defaults, enums, numeric bounds, security, response/error schemas
and refs. Descriptive prose/examples are omitted, without repairing source declarations.
Readable explanations here supplement, rather than replace, those snapshots.

| Product | Contract and capability depth | Output / lifecycle / material limits |
| --- | --- | --- |
| Search | POST `/search`; required query. basic/advanced/fast/ultra-fast; general/news/finance; chunks_per_source 1–3/default 3; max_results 0–20/default 10. Domain include/exclude, restrict/prefer, language boost/strict filter, country boost, exact quoted phrase matching, safe search, date windows, optional published-date filter, automatic parameters, answer/raw content/images/descriptions/favicon/usage | Ranked title/url/content/score/raw_content/id/images/published_date facts; request_id, response_time, optional answer/auto_parameters/usage. Synchronous. Content chunks joined with `[...]`; generated answer is not source text. No separate image retrieval product established |
| Extract | POST `/extract`; required urls (string or array of 1–20); basic/advanced; query reranking, 1–5 chunks/default 3; markdown/text/default markdown; images/favicon; provider timeout 1–60 seconds; usage | results and failed_results must both be inspected. HTTP 200 can mean all valid URLs failed extraction. Invalid/all-invalid URL batches can return 400 with per-URL validation failures. Synchronous; no durable batch identifier |
| Map | POST `/map`; required url; graph traversal, natural-language selection, regex selected/excluded paths/domains; max_depth 1–5/default 1, breadth 1–500/default 20, limit >=1/default 50, external links default true, timeout 10–150/default 150, usage | base_url and URL strings, response_time/request_id/usage. Synchronous. No continuation token, job/get/delete/cancel route established. Complete sitemap/robots/dynamic-render guarantees remain unexecuted |
| Crawl | POST `/crawl`; Map controls plus basic/advanced extraction, markdown/text, images/favicon, instructions-based chunk reranking 1–5/default 3 | base_url/results[url,raw_content,favicon], request_id/time/usage. Synchronous graph discovery + extraction. No standardized per-URL failed_results in captured response schema; do not invent Extract's array here. `limit` bounds processed links; billing scope/partial failures require observation |
| Managed Research | POST `/research`; required input; mini/pro/auto default auto; stream false; citation format numbered/mla/apa/chicago; output schema; preferred/blocked domains up to 20; short/standard/long output target; owned base64 txt/md/json files up to five, 80,000 words total | Async create returns 201/request_id; GET `/research/{request_id}` returns 202 pending/in_progress or 200 completed/failed. Streaming has separate documented SSE event contract. See [deep dive](04-research-lifecycle-and-maximum-exposure-v0.1.md) |
| Feedback beta | POST `/feedback`; request/session target, human/agent/custom/per-URL scores, comments, delivered response, used URLs/IDs/citations. Prose requires a target and a feedback signal; structural schema does not fully express these conditions | success/feedback_id/response_time; free but writes improvement signals. ZDR text/URL treatment is account conditional. Separate side-effect approval required |
| Usage | GET `/usage`; optional project_id query | key usage/limit and endpoint counters; account plan/PAYGO limits/counters. Monthly counters are not a job-level invoice; must reconcile pre/post and asynchronous lag |
| Account logs | POST `/logs`; limit 1–10,000/default 10, dates/endpoints/project/filter_by_api_key default false | newest-first logs[count,timestamp,endpoint,depth,response_time,credits,masked api_key,request_id]; original inputs/outputs excluded. Paid-plan feature. Narrow to calling key to avoid unrelated records |
| Organization usage | POST `/org-usage`; required organization_name; dates/project/depth filtering | aggregated credit/USD/request counts and masked-key records. Requires organization owner's **personal** key, not organization key. Not an ordinary Usage entitlement |
| Enterprise keys | POST `/generate-keys`; required admin/user permission; scope api:generate_keys; development/production; default key_limit 200, ttl_hours 10, count 1; respective bounds 1–100000, 1–8760, 1–200. POST `/deactivate-keys` by generation request_id or calling key; GET `/key-info` for bearer key | Generation returns secrets, expiry/time/message/request_id; deactivate is a security mutation. Key info returns name/time/expiry/type/status, no secret field. No calls authorized; account entitlement unknown |

Material cross-field rules from endpoint prose/changelog: Search include_domains
supports at most 300 and exclude_domains 150 (not enforced by captured array schema).
Domain `prefer` requires nonempty include_domains; filter_by_language requires language.
Country only boosts general-topic retrieval. safe_search is unsupported for fast/ultra-fast.
Published date is an estimate of publication or update, can be null; strict date filtering
drops undated sources and enables published-date output. News automatically includes dates.
Search preference is different from Research's always-soft include_domains.

Most resource operations publish 400/401/429/432/433/500; Crawl/Map also 403;
Search 422 validation errors. 432 is key/plan limit, 433 PAYGO limit. GET Research
adds 404 and state-dependent 200/202. Capture actual HTTP/error bodies; no error message
matching or automatic paid retry. Empty/partial results do not prove zero billing.
Usage objects often lack typed credit properties in OpenAPI; preserve observed shapes
instead of upgrading examples to enforced schemas. Response integer time declarations
conflict with fractional examples; snapshots preserve that discrepancy.

Additional offerings: hosted API MCP, local MCP, documentation MCP, free keyless
Search/Extract, Python/JS clients, CLI, eight agent skills, Agent Toolkit and external
framework/cloud/plugins/data integrations, x402 Advanced Search payment rail.
[Interface audit](05-mcp-sdk-cli-skills-and-integrations-v0.1.md) separates native
products from externally orchestrated agents. No independent hosted Monitor, recurring
schedule, general database, vector service, webhook, durable Crawl/Map job or standalone
image API was established in this dated inventory; this is not proof of global absence.

Primary references: [index](https://docs.tavily.com/llms.txt),
[OpenAPI](https://docs.tavily.com/documentation/api-reference/openapi.json),
[changelog](https://docs.tavily.com/changelog),
[Search](https://docs.tavily.com/documentation/api-reference/endpoint/search),
[Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract),
[Map](https://docs.tavily.com/documentation/api-reference/endpoint/map),
[Crawl](https://docs.tavily.com/documentation/api-reference/endpoint/crawl),
[Feedback](https://docs.tavily.com/documentation/api-reference/endpoint/feedback),
[organization usage](https://docs.tavily.com/documentation/enterprise/org-usage).
