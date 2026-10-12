# Firecrawl evidence-labeled capability matrix

## Current execution overlay — 12 October 2026

See [actual results](14-isolated-pages-live-execution-20261012.md) and immutable
request/response bundles. Search web/news/images, basic/formats/JSON/cache Scrape,
Map, Crawl completion/cancel, Batch completion/cancel, Developer and Government
are EXECUTED for their exact requests. Domain-filtered Search and Search+Scrape
executed with empty results; positive Search+Scrape extraction remains UNVERIFIED.
Crawl lifecycle completed but failed two-HTML coverage by returning the sitemap.
Batch returned a billed404 document. Browser was excluded; every other unexecuted
family retains DOC/SRC/UNVERIFIED status. This overlay does not promote all options
within an exercised family. The table below is the unchanged historical snapshot.

## Historical offline matrix — 10 October 2026

Snapshot 2026-10-10. DOC = published contract; SRC = pinned implementation;
DISCOVERED = actual metadata exchange; EXECUTED = real provider operation.
OFFLINE_FIXTURE = deterministic engineering test, never semantic-quality evidence.
**Every provider operation below is UNVERIFIED. No EXECUTED evidence exists.**
Detailed field/default/response schemas are in document 09 and structural JSON;
this matrix records coverage and the next falsifiable test, not invented schemas.

| Public family / capability | Interface and evidence | Next actual verification / admission |
| --- | --- | --- |
| Web, news, image Search; filters; highlights/categories | POST /search; DOC/SRC | Four one-result source/filter probes; advanced highlight/category/ZDR cases separate |
| Search Feedback / general feedback | POST /search/{jobId}/feedback and /feedback; DOC/SRC | Bind a real job ID/recent operation; one synthetic rating, inspect credit effect; separate authorized follow-up, never replenish ledger |
| Search + scraping | /search scrapeOptions; DOC/SRC | One web result, example.com restriction, no PDF parser; 6-credit reservation |
| Scrape parsing/rendering/actions/headers/cookies/proxy | POST /scrape; DOC/SRC | Owned HTML marker, markdown/html/links; scripted actions and proxy/ZDR tiers separate fixed cases; no real cookies |
| 17 format declarations / structured JSON | /scrape formats; DOC/SRC | Basic and fixed JSON schema probes; menu/source-only deterministicJson and media need tariff/schema reconciliation |
| Cache and Lockdown | maxAge/storeInCache/lockdown; DOC/SRC | Warm repeat with maxAge; cost still reserved. Separate hit/miss Lockdown basket needs cache-retention consent |
| Change detection | changeTracking and snapshots; DOC/SRC | Two synthetic revisions; blocked on indefinite retention/deletion approval |
| Map / discovery / sitemap | POST /map; DOC/SRC | Owned two-URL sitemap, limit2; compare returned URLs, no result-count inference from default |
| Crawl lifecycle | POST/GET/DELETE /crawl; errors/active/params-preview; DOC/SRC | Two capped jobs, terminal/pagination/error inspection and cancel race; previews/webhooks separate |
| Batch Scrape / partial results | /batch/scrape create/status/errors/cancel; DOC/SRC | Two URLs, one deliberate 404; terminal failures/partial output and cancel race |
| Parse / local files / PDFs | multipart /parse; upload source paths; DOC/SRC | Owned tiny HTML + one-page PDF modes/maxPages; tariff and multipart adapter pending |
| Extract / sources | POST/GET /extract; DOC/SRC | One URL/fixed schema, no web search; no hard token/credit cap, separate controlled verification |
| Agent / Spark / deep research | /agent create/status/cancel; DOC/SRC | maxCredits20, URL restriction, no exchange; tool/iteration/time/overshoot guarantees missing |
| Agent threads / chat / action decisions | threads, messages, approval toolkits; DOC/SRC | Single thread and one continuation with repeated maxCredits; live/tool-side-effect controls unresolved |
| Scrape-bound Interact | /scrape/{jobId}/interact; DOC/SRC | Code-only single action/stop; source default TTL10m requires separate reservation/cleanup test |
| Standalone Browser Sandbox | /interact lifecycle and /browser aliases; DOC/SRC | ttl60/activityTtl10, single owned destination/code, explicit DELETE and destroyed/absent verification |
| Browser profiles / recordings / CDP | profile option, source-only delete/status/replay; DOC/SRC | Synthetic profile save/reopen/delete; contractual deletion missing from public OpenAPI; session URLs are secrets |
| Monitor page/site/web, checks/notifications | /monitor CRUD/run/checks; DOC/SRC | Finite two-check, judge=false, no actions/recipients; no create-paused/endAt/maxChecks -> blocked |
| Research-paper index | search/inspect/read/related; DOC/SRC | k1, single explicit paper ID, bounded excerpts/citations; pricing not fully published |
| Developer index | POST /search/developer; DOC/SRC | k1/passages1/doc; observe repository/snippet metadata without retaining copied passages |
| Government index | POST /search/gov; DOC/SRC | k1, current DOC price0; real response not yet authoritative legal evidence |
| Alexandria / provider tools | POST /scrape with alexandria invocation; DOC/SRC | Free find-tools capability pending authorization; exact tool schema/price/terms/side effects gate each execution |
| Routed LinkedIn/X and third-party catalogs | Scrape providers / Agent exchange; DOC/SRC | Excluded; separate terms, personal-data and additive-cost consent required |
| Support Ask / documentation search | /support/ask, /support/docs-search; DOC/SRC | Synthetic documentation query; account access/AI metering unknown |
| Hosted keyless MCP | Published three-tool profile; DOC/SRC | No hosted handshake; nonbillable guarantee not established |
| Hosted authenticated MCP | Hosted MCP URL/config; DOC/SRC | Catalog pending, do not infer local tools equal hosted availability |
| Hosted search-only MCP | Source nine-tool profile, hidden legacy route; DOC/SRC | Catalog pending; includes paid Scrape, not a cost-free interface |
| Installable local MCP 3.29.1 | Actual STDIO tools/list: 28 fixture-key, 26 keyless, 28 self-host URL; DISCOVERED/SRC | Registration proved offline only; paid calls blocked pending retries/fan-out guard |
| Nine official SDK languages | Python/JS/Go/Java/Ruby/Rust/.NET/PHP/Elixir; SRC/DOC | Published Node dependency4.42.0/Python metadata4.50.0; no API call; individual SDK response behavior not inferred |
| CLI1.26.3 / skills / workflow recipes | Pinned source/package; SRC/DOC | Auth, telemetry, installation recipes audited without invocation; source examples are not executed integrations |
| Framework / workflow integrations | LangChain/LlamaIndex/Dify/n8n/Make/Zapier etc; DOC/SRC | Underlying operation budget/rights apply; no third-party app activation |
| Self-hosted versus cloud | Core snapshot, AGPL, deployment docs; SRC/DOC | No stack started; enterprise/index/exchange cloud parity unproven |
| Team usage, queue, quota and webhooks | /team/*; raw HMAC fixtures; DOC/SRC/OFFLINE_FIXTURE | Read-only account usage preflight only after approval; actual HMAC delivery/retries require owned listener |
| Enterprise / per-key/IP/SSO/SCIM/SIEM/security | Account features; DOC/SRC | Entitlement and admin authorization absent; no security/billing settings changed |
| Platform account/key administration | Separate Platform API origin; DOC | Account creation and key validation/rotation require privileged sandbox authority |
| Historical v0/v1 and renamed Spark/browser routes | Versioned specs/docs and source; DOC/SRC | Legacy inventory retained, never assume historical endpoint is deployed |

General failure classes addressed by the workbench: hidden retry/fan-out spend,
credit-versus-cash confusion, crash/replay duplicate dispatch, unresolved async
resources, omitted cost limits, schema drift and rights-unsafe evidence storage.
None of the offline tests establish search relevance, scraping fidelity or live
cleanup success. Further tranches must inspect those results and reconcile DOC/SRC
discrepancies before Firecrawl exploration can be closed.

## Authorized first-tranche continuation — 2026-10-10

The17-operation64-credit/$0 tranche is now user-authorized, but execution stopped
at fixture-host preflight: the proposed github.io URL actually returns301 to
the excluded production domain. Credential availability was established safely;
account/balance/cash/entitlements/concurrency remain unverified. No Firecrawl
operation ran, and no capability evidence classification is upgraded. See the
[preflight stop](10-first-tranche-preflight-stop-20261010.md) for exact observations
and publication/origin decisions required before resumption.
