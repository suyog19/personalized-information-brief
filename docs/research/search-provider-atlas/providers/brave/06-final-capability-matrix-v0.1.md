# Brave final capability matrix

Checked 2026-10-10. Public inventory closure with explicit live gaps; not production
certification. DOC = published contract; SRC = inspected pinned implementation;
DISCOVERED = actual protocol/schema capture; EXECUTED = successful real operation;
INCONCLUSIVE = test failed to prove the intended behavior; UNVERIFIED = missing
proof. No new REST or MCP operation occurred.

The [technical dossier](08-operational-contracts-and-client-audit-v0.1.md),
[rights assessment](../../privacy-rights-and-independent-evidence-v0.1.md),
[current index/source register](../../closure-20261010/README.md) and historical
[16-operation table inventory](../../../../../research-poc/search-provider-atlas/brave/schemas/operation-inventory.json)
are part of this matrix. Current rendered-reference field/type/default/constraint
projections are in closure-20261010. These are **not** a provider-wide OpenAPI or
fully validating JSON Schema. Paths below include the actual `/res` base prefix.

## Product families

All output rows inherit standard Search Results restrictions, including generated
Answers; no storage/redistribution exception is established for this account.
Ordinary query logs may be retained 90 days. Enterprise ZDR and storage permissions
are separate protections and must be contracted explicitly.

| Family / operations | REST / MCP / clients | Configuration, input → output | Sync/async and state | Cost/limits, rights and outstanding uncertainty | Evidence and exact sources |
| --- | --- | --- | --- | --- | --- |
| Web Search | GET/POST `/res/v1/web/search`; brave_web_search; web skill, bx CLI | q; country/search_lang/ui_lang, count/offset, safety, spellcheck, freshness, result_filter, extra snippets, Goggles, summary/rich/fetch options → web and vertical arrays/query/location metadata | Synchronous; ranked index retrieval | Search $0.005/request published plan; count 1–20, offset 0–9, not a complete web cursor. Result count applies web, not every vertical | DOC, SRC, selected EXECUTED. [Web GET](https://api-dashboard.search.brave.com/api-reference/web/search/get), [POST](https://api-dashboard.search.brave.com/api-reference/web/search/post), [report](../../../../../research-poc/search-provider-atlas/brave/REPORT.md) |
| LLM Context | GET/POST `/res/v1/llm/context`; brave_llm_context; skill/CLI | q; candidate count, URL/token/chunk budgets, threshold strict/balanced/lenient/disabled, freshness/Goggles/local/safety/source metadata → grounding chunks and URL-keyed sources | Synchronous managed extraction; latest pipeline unless Api-Version pinned | 1–50 candidates/URLs; approximate token budgets 1024–32768 and 512–8192 per URL. Snippet counts can be exceeded; not hard serialization bounds. Source timestamps are fetched-content metadata | DOC, SRC, EXECUTED GET/POST; token compliance UNVERIFIED. [Context](https://api-dashboard.search.brave.com/documentation/services/llm-context), [schema](https://api-dashboard.search.brave.com/api-reference/ai/llm_context/get) |
| News | GET/POST `/res/v1/news/search`; brave_news_search; skill/CLI | q, freshness, country/languages, count/offset, safety, spellcheck, Goggles, extra snippets, fetch/operator controls → news results/date/source/thumbnail | Synchronous specialty retrieval | Plan tariff/entitlement; dates not independently checked; no unlimited pagination | DOC, SRC, selected GET EXECUTED. [News](https://api-dashboard.search.brave.com/api-reference/news/news_search/get) |
| Images | GET `/res/v1/images/search`; brave_image_search; skill/CLI | q/country/language/count/safety/spellcheck → image source/thumbnail/properties | Synchronous; does not download/generate images | count up to 200; image/source reproduction rights separate. MCP v2 emits metadata, not inline base64 | DOC, SRC, EXECUTED metadata only. [Images](https://api-dashboard.search.brave.com/api-reference/images/image_search) |
| Videos | GET/POST `/res/v1/videos/search`; brave_video_search; skill/CLI | q/count/offset/freshness/locale/safety → video/source/duration/thumbnail metadata | Synchronous | No content download permission implied; causality of filters unverified | DOC, SRC, selected GET EXECUTED. [Videos](https://api-dashboard.search.brave.com/api-reference/videos/video_search/get) |
| Place Search | GET `/res/v1/local/place_search`; brave_place_search; local-place-search skill/CLI | location string or coordinates, q/explore/radius/units/locale/geoloc/count → geographic entities/POIs/details | Synchronous; provider POI IDs ephemeral | count 1–100; radius is bias, not strict geofence; avoid indefinite ID caching | DOC, SRC, EXECUTED. [Places](https://api-dashboard.search.brave.com/documentation/services/place-search), [reference](https://api-dashboard.search.brave.com/api-reference/web/place_search) |
| Local POI/details and descriptions | GET `/res/v1/local/pois`, `/res/v1/local/descriptions`; brave_local_search orchestrates; separate skills | IDs from search → POI fields, ratings/hours/contact/location and generated descriptions | Synchronous multi-request enrichment; not identical to Place Search | Local MCP fans out Web + POIs + descriptions; Pro requirements in source, actual plan unknown. Additional requests bill independently unless agreement differs | DOC, SRC only. [POIs](https://api-dashboard.search.brave.com/api-reference/web/local_pois), [descriptions](https://api-dashboard.search.brave.com/api-reference/web/poi_descriptions) |
| Rich callbacks / structured verticals | GET `/res/v1/web/rich`; Web callback key; skills/REST | callback_key → specialized schema-rich result data | Follow-up read, not new autonomous research | Separate request/retention; callback lifetime and account coverage unexecuted. MCP Web omits some rich controls | DOC. [Rich reference](https://api-dashboard.search.brave.com/api-reference/web/rich_search) |
| Autosuggest | GET `/res/v1/suggest/search`; no corresponding discovered MCP; skill/CLI | q/lang/country/count/rich → suggestions/entity metadata | Synchronous | 1–20 suggestions; this key returned OPTION_NOT_IN_PLAN. Product exists; account access UNVERIFIED | DOC; prior request INCONCLUSIVE for capability success. [Suggest](https://api-dashboard.search.brave.com/api-reference/other/suggestions) |
| Spellcheck | GET `/res/v1/spellcheck/search`; no discovered MCP; skill/CLI | q/lang/country → corrected query | Synchronous | Same subscription rejection, not removal of service; no subscription activated | DOC; INCONCLUSIVE success. [Spellcheck](https://api-dashboard.search.brave.com/api-reference/other/spell_check) |
| Goggles / search operators | Web/News/Context controls, relevant MCP tools, skills/CLI | Inline or URL rules; boost/downrank/discard over domains/paths/patterns; query operators → changed ranking/filtering | Synchronous provider ranking; hosted rule files introduce mutable external input | <=3 Goggles; DSL file/instruction bounds. Preserve inline text or immutable file hash for reproduction. No independent quality gain established | DOC, SRC, inline Web accepted EXECUTED; causal quality INCONCLUSIVE. [Goggles](https://api-dashboard.search.brave.com/documentation/resources/goggles), [operators](https://api-dashboard.search.brave.com/documentation/resources/search-operators) |
| Answers single-search | POST `/res/v1/chat/completions`; no discovered MCP tool; Answers skill, bx, OpenAI-compatible clients | Exactly one user message, model brave; locale/entities/citations, max_completion_tokens, search context/location/seed → generated answer, tagged citations and usage | Blocking or SSE; provider controls retrieval/model | Answers subscription separate; $0.004/search plus $5/million input/output tokens. Citations require streaming; not independent support validation | DOC, SRC guidance; unexecuted. [Answers](https://api-dashboard.search.brave.com/documentation/services/answers), [reference](https://api-dashboard.search.brave.com/api-reference/ai/answers) |
| Answers Research | Same endpoint/client; enable_research true | Query/iteration/seconds/results-per-query/tokens-per-query limits; thinking option → queries/progress/blindspots/final answer/usage tags | Streaming managed multi-search, minutes; no durable job retrieve/resume/cancel API established | Must stream; incompatible enable_citations option. Default results/query changed 60→30. Query+token multiplication; no proven aggregate token/dollar/tool maximum | DOC, SRC only. [Answers guide](https://api-dashboard.search.brave.com/documentation/services/answers), [pinned skill](https://github.com/brave/brave-search-skills/blob/62793e0c49ed2fc7c8f0c99a8ab8898abdf32a1d/skills/answers/SKILL.md) |
| Legacy Summarizer | summary-key endpoints via brave_summarizer; legacy source | Web summary key, entity/inline-reference controls → polled summary/status | Provider synthesis, client polling up to 20 attempts | Legacy, not Answers. Plan/access and multiple read billing unverified; not executed | SRC, historical DOC. [Official pinned MCP](https://github.com/brave/brave-search-mcp-server/tree/8bcb302657b0f072612c2f3e53182ff17912013c) |
| Agent payments | Separate `search.agent.s.brave.app` paid OpenAPI / HTTP 402; guidance | Stablecoin access for documented subset, separate authentication/payment flow | Per-request payment; no wallet initialized | Not keyless free access. Subset costs and settlement differ from ordinary plan; no invoice/payment verification | DOC only. [Payments](https://api-dashboard.search.brave.com/documentation/guides/agent-payments) |
| Account/subscriptions/security | Dashboard plans/limits; no production data operation | Search versus Answers/other entitlements; monthly limits, API keys | Persistent account and query logs | Search 50 QPS; Answers 2 QPS; plan-specific limits. No ordinary dedicated monitor/batch/dataset/crawl API established from full index | DOC; two observed entitlement errors. [Plans](https://brave.com/search/api/), [rate limiting](https://api-dashboard.search.brave.com/documentation/guides/rate-limiting), [privacy](https://api-dashboard.search.brave.com/privacy-policy) |

## Agent payment interface

DOC: [agent payments](https://api-dashboard.search.brave.com/documentation/guides/agent-payments/index.html.md)
offers a distinct stablecoin credential/pay-then-retry interface without an API
account/key. Search/Context/News/Video/Image/Place/POIs/descriptions are documented;
Answers/Suggest/Spellcheck are not sold there yet. Each request carries its own
payment and an unsigned request would return a request-specific 402 quote. Only
public llms.txt/OpenAPI metadata was read here; no product quote request, wallet,
payment or retry. Payment prices/fees and result terms must be checked separately
from dashboard subscriptions. Installing a skill does not grant wallet authority.

## Interface inventory

Official self-hostable `@brave/brave-search-mcp-server` 2.1.4 is distinct from a
Brave-operated hosted service (none established) and third-party/community MCP.
Prior local STDIO initialization discovered eight tools and exact schemas;
HTTP mode is self-hosted, not an official free hosted endpoint. Resources/prompts
and newer deployed catalog are not established. REST Answers, Suggest and
Spellcheck are absent from the discovered catalog.

The [blocked tools/call](../../../../../research-poc/search-provider-atlas/brave/evidence/BRV-MCP-web/response-readable.md)
had zero external dispatch: Zod defaults exceeded the POC's original exact-URL
policy. This remains INCONCLUSIVE for paid MCP output, not Brave API failure.
No corrected paid attempt was made. Source Web uses one fetch without a retry
loop; Local and Summarizer have fan-out/polling. MCP formatting drops some REST
metadata. Current repository HEAD differs from release pin and does not invalidate
the historical deployed-package evidence.

Official Rust bx CLI 1.7.0 and 13 skill files were source inspected, never installed
or used. No general Brave-owned Python/TS REST SDK is established; OpenAI SDK
compatibility is not ownership or complete field parity. Framework integrations
and community SDKs are client choices with their own retry/security behavior.
See [client detail and cost bounds](08-operational-contracts-and-client-audit-v0.1.md)
and [closure](07-closure-and-remaining-gaps-v0.1.md).
