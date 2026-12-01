# Cross-provider capability matrix — evidence-qualified, first pass

**Baseline:** Repository `main`, 2026-10-12. **No measured superiority or production selection.** Read each row alongside its [provider dossier and actual report](README.md#repository-verification-and-authoritative-baseline) and the [classification rules](01-evaluation-framework.md#5-evidence-labels-and-claim-discipline). This matrix is a **navigation and comparison layer**, not a substitute for the precise request/response contracts in the provider files.

## A. Cross-provider family coverage

Cell symbols: **E** = selected provider behavior EXECUTED, **I** = executed/attempted but outcome INCONCLUSIVE, **G** = live interface/catalog DISCOVERED without functional execution, **S** = pinned source-inspected, **D** = provider DOC, **?** = not established for the comparable family in this Atlas. `E*` means narrow synthetic/owned fixture only. `E/I` records both positive execution and limited inconclusive behavior. Cells are not quality scores; `D` does not mean absent, and `?` does not prove unavailable. Expanded details below identify actual products.

| Capability / comparable question | Exa | Brave | Parallel | Perplexity | Microsoft | Google | Firecrawl | Tavily |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| General public-web ranked retrieval | E | E | E | E | D¹ | D² | E* | E |
| Controllable topical/domain/date filters | E* | E* | E* | E* | E*³ | E*³ | E/I | E* |
| Specialty news/recency source discovery | D/E* | E* | D/E* | D/E* | D¹ | D² | E* | E* |
| Images / video / local / other verticals | D | E* | E* | D | D | D | E* | E* |
| Explicit authority/primary-source bias | E* | E* | E* | E* | D | D | D/E* | E* |
| Known-URL text retrieval/extraction | E* | E*⁴ | E* | D | E*³ | E* | E* | E/I |
| Structured extraction / JSON fields | D | D | D | D | D | E*³ | E* | E/I |
| Dynamic JS / action-driven acquisition | D | ? | ? | D⁵ | D⁵ | D⁵ | D/S | ? |
| PDF / tables / rich document extraction | D | ? | D | D⁵ | D | D | D/S | D |
| Map / crawl / link traversal | D | ? | ? | D⁵ | D⁵ | D | E/I | I |
| Grounded answers / model synthesis | D | D | D | D | D | E*³ | D | E*⁶ |
| Multi-step deep **search mode** | E* | D | D | D | D | D | D | D |
| Durable managed **research agent/task** | G/D | D/S | G/D | G/D | D/S | D/S | D/S | G/D |
| Async lifecycle / get/poll/cancel | D/S | ? | D/S | D/S | D/S; E*³ | D/S; E*³ | E*⁷ | D/S |
| Recurring search/monitor/change capability | D/S | ? | D/S | ? | D/S³ | D/S³ | D/S | ? |
| Owned/corporate corpus with ACL controls | ? | ? | D | D⁵ | E*³/D | E*³/D | D | ? |
| Verbatim claim entailment **independently validated** | ? | ? | ? | ? | ? | ? | ? | ? |
| Proven provider-wide result storage/reuse rights | ? | ? | ? | ? | ? | ? | ? | ? |
| Comparative retrieval relevance / recall benchmark | ? | ? | ? | ? | ? | ? | ? | ? |
| Whole autonomous-run + recurrent spend **hard bound verified** | ? | ? | ? | ? | ? | ? | ? | ? |
| Hosted MCP/SDK behavior **equivalent** to REST | G/I | G/I | G/E* | G | S | S | G | G/E* |
| Real deletion/physical erasure guarantee | ? | ? | ? | ? | ? | ? | ? | ? |

**Footnotes and anti-equivalences:**

1. Microsoft's retired standalone Bing Search APIs do **not** mean Foundry Bing grounding is a general ranked web Search API. Its directly EXECUTED material was Azure AI Search over six **owned synthetic** records, not general web discovery. See [Microsoft matrix](../providers/microsoft/15-capability-execution-matrix-v0.1.md).
2. Google Search grounding is a model tool, not an equivalent raw ranked SERP; neither Gemini Search grounding nor Vertex web retrieval was EXECUTED here. Google separately documents customer-site/indexed search. See [Google matrix](../providers/google/14-google-final-capability-matrix-v1.md).
3. `E*³` denotes scoped owned-corpus/model/URL operations. Do not transfer those semantics to public-web search, generative evidence fidelity, customer-ACL correctness or durable agent execution. Microsoft's stable KB returned extractive text/references and activity; Google's model-only generation has no Search claim.
4. Brave LLM Context returned chunks and metadata; successful `brave_web_search` MCP execution remains unverified after a **pre-network** rejection. Actual local retrieval is not generalized browser scraping.
5. Generic Agents/browser/document/enterprise tool contracts may exist, but no specific directly comparable acquisition operation was executed; no assumed cross-product bundling.
6. Tavily returned answer/chunk/citation-capable Search fields in selected requests; **citation entailment** unverified and Research never executed. Provider-generated text is not source-inspected fact.
7. Firecrawl's specific Crawl and Batch asynchronous terminal/cancel cycles were executed, **not** Firecrawl Agent/Monitor lifecycle. A cancelled job may have already charged/completed records.

## B. Concrete product and demonstrated boundary

| Provider | Discovered products / relevant exact interfaces | Bounded demonstration, not an extrapolation | Salient functional/operational limitations | Assessment confidence |
| --- | --- | --- | --- | --- |
| **Exa** | `POST /search` instant/fast/auto/deep-lite/deep/deep-reasoning; `/contents`; Answer; Agent runs/Ultra; Search Monitors; beta Agent Monitors (SRC); Batch; Websets; Connect; hosted MCP | 11 REST successes (10 search + one known-URL Contents), 3 hosted MCP tool executions, catalogs; Deep modes accepted, ranked result metadata returned | Deep Search != durable Agent; objective/filter causal effects unmeasured, hosted MCP requires objective and omits Deep enum, character cap may not be strict for MCP, source-only beta not deployed proof, monitors/state/right caps unknown | **High bounded** API execution, **Low** agent/monitor efficacy |
| **Brave** | Web, LLM Context, News, Image, Video, Place/POI, Goggles, Answer/Research; official local MCP/CLI/skills | Ten successful REST requests; LLM Context returned seven chunks; two entitlement rejects; local MCP catalog actual, Web tool blocked before dispatch | Search & generated results have contractual storage/evaluation restrictions; snippet count soft, no proof of strict token cap; local/Answers research may fan out; no established durable research job | **High bounded** selected REST, **Low** managed-research behavior |
| **Parallel** | Search turbo/fast/basic/advanced, Extract, Image/Entity; Tasks/Task groups/Responses/FindAll/Monitors/Memory; licensed sources, Search & Task MCP | 10 REST successes (8 Search, Extract, Image); two keyless MCP Search/Fetch calls, authenticated Task catalog only | Search MCP controls differ from REST; Task SSE nonresumable; Task cancel route not established; Memory on by default for personal capture per docs; connector/recurring costs and reuse rights need agreement | **High bounded** Search, **Low** Task/Memory lifecycle/quality |
| **Perplexity** | `POST /search` web/fast and documented People; Agent `/v1/agent`/Responses, web/fetch/image tools, Embeddings/Decisions, local/hosted MCP, Computer MCP | 8 standalone Search REST successes, pooled multi-query output; four-tool local MCP catalog discovered; no Agent invocation | Search result body lacks cost/usage/paging; MCP source formatter loses fields; Agent steps do not bound all tool calls/costs; hosted MCP unknown; privacy/retention differ by product | **High bounded** REST Search, **Low** Agent |
| **Microsoft** | Azure AI Search lexical/vector/hybrid/semantic and stable extractive knowledge retrieval; preview agentic retrieval; Foundry Bing grounding/agents; M365 Graph/ACL search; Document Intelligence | Fresh Japan East Free: index/six uploads; lexical/vector/hybrid/semantic query; stable 1/2-intent retrieve with 3 references/extracts each and logged source activity; independent cleanup | Not general web ranked Search; generic synthetic result appeared in second extractive retrieval; answer array empty; preview model planning, Bing, tenant ACL, paid meters/rights untested | **High bounded** owned-index execution, **Low** web/deep agent |
| **Google** | Gemini Google Search grounding; URL Context; File Search; Vertex/Agent Search/site indexing/RAG/Agent Runtime; Interactions/Deep Research; Workspace; Document AI/BigQuery | Real selected model-only generation, owned URL Context, 3 File Search imports and one attributed owned-file retrieval, cleanup observed | Google Search grounding not exercised; generated citations/source rights distinct from transferable ranked results; model/tool fan-out cost may be uncapped; no private-corpus ACL proof | **High bounded** selected owned operations, **Low** public-web grounding/deep |
| **Firecrawl** | Search web/news/images, Scrape/JSON/cache, Map, Crawl, Batch, Parse, Extract, Agent, Monitor, developer/government/paper indexes, Browser, MCP/SDK | 16 cases/31 REST calls on isolated owned Pages fixture; positive owned scrape, JSON, cache, map; four bounded Crawl/Batch lifecycles completed/cancelled; 24 credits reconciled | Search+Scrape returned empty; crawl missed expected beta page; 404 batch item billed; cache hit billed; Agent/Monitor/browser/token-metered Extract unexecuted; third-party content not retained | **High bounded** owned extraction, **Mixed/inconclusive** crawling completeness |
| **Tavily** | Search basic/advanced/fast/ultra-fast, Extract, Map, Crawl, Research mini/pro, local/hosted MCP and clients | 17 provider POSTs across historical Search/Core; basic/batch/guarded MCP Extract positive; Map/Crawl HTTP200 but empty; guarded local MCP tools executed | Advanced Extract failure, positive graph/traversal unproved; Research has no live task, unverified account applicable cap, finite lifecycle, lost-create ID recovery; source rights unverified | **High bounded** Search/selected Extract, **Low** Research, **Inconclusive** traversal |

Sources: each row points to the [matrix and closure links in the index](README.md#repository-verification-and-authoritative-baseline). Particularly relevant inconclusive details: [Exa report](../../../../research-poc/search-provider-atlas/exa/REPORT.md), [Brave report](../../../../research-poc/search-provider-atlas/brave/REPORT.md), [Parallel report](../../../../research-poc/search-provider-atlas/parallel/REPORT.md), [Perplexity report](../../../../research-poc/search-provider-atlas/perplexity/REPORT.md), [Microsoft results](../providers/microsoft/19-completed-free-search-retrieval-results-v0.1.md), [Google closure](../providers/google/17-google-first-pass-closure-report-v1.md), [Firecrawl execution](../providers/firecrawl/14-isolated-pages-live-execution-20261012.md), [Tavily closure](../providers/tavily/24-first-pass-closure-decision-v0.1.md).

## C. Price, retention and operational risk — *not* comparable all-in tariffs

| Provider / exact unit | Dated documented or observed unit | Whole-outcome cost caveat | Important governance constraint |
| --- | --- | --- | --- |
| Exa Search / deep / Contents | Instant $0.004, fast $0.007, deep-lite/deep $0.012, deep-reasoning $0.015 (through documented base result count); Contents text $0.001/page; Agent fixed effort and extras priced separately | Historical REST tariff estimate $0.086; combined holds $0.382 including hosted; **neither is invoice**. Per-extra result, Agent tools/Connect/Monitor schedules amplify | Standard query improvement/training terms; enterprise ZDR product-specific; result and partner reuse rights unproven |
| Brave Search / Answers | Search $0.005/request published; Answers additional per-search and generated-token charges | Ten successful REST calls tariff $0.050, holds $0.112; local/Answers Search/research/POI fan-out may add calls | Standard transient processing; results **including generated** may not be retained/used for AI evaluation without agreement; query logs/DPA need review |
| Parallel Search / Task | Selected Search modes $0.001–$0.005/request in historical POC; base Task published $0.010/successful row; FindAll/monitor/partner units distinct | Selected REST estimate $0.022, holds $0.044; no invoice. Task/groups/Monitor/Memory/end-customer terms are not one price | Customer-specific reuse and evaluation-publication consent; personal Memory defaults and ZDR state restrictions |
| Perplexity standalone Search / Agent | Standard $0.005, Fast $0.001 per successful Search; Agent token and tool fees separately | Search estimate $0.032, hold $0.064; Agent lacks proved aggregate tool/token ceiling; post-run cost does not control admission | Search restrictions; Agent persistent background/continuation different privacy and retention; no verified universal state cleanup |
| Microsoft owned-index Free / paid enterprise | Japan East selected Free basket nominal $0; licensed Bing/Foundry/Graph/paid AI Search are distinct tariffs | No posted invoice proof; internal KB query activity and reasoning counters do not establish absence of future model cost | Authorized owned corpus and tenant ACLs; source and M365 permissions cannot be inferred from Free synthetic tests |
| Google owned URL/File Search / Gemini grounding | Selected Google tranche $1.7599 retained usage under $5 cap; Gemini 2.5 Search grounding has per-prompt meter, 3.5 internal query fan-out meter | Search grounding unexecuted; model tokens/tool queries/index/storage/context add costs; no 3.5 whole-call hard cap established | Developer vs Cloud vs Workspace terms, grounding-display/storage restrictions, model-improvement policies |
| Firecrawl core credits | Selected 16-case basket 24 credits observed and reconciled from 1,000 to 976; USD0 incremental cash | Credit use depends on operation/result/cache/failure; 404 batch doc and cache hit billed; Agent/Monitor/Extract priced differently | Third-party source passage/images rights; Free account cash behavior verified for *that* basket only |
| Tavily credits | Selected Search/Core 29 conservative reserved credits, UI showed 22 used, remaining 978; USD0 incremental cash; Research mini published up to 110 credits | Usage/response/UI divergence; per-task published max not yet verified as account-wide lifecycle guarantee; no Research executed | No blanket ZDR/task deletion permission; generated reports/third-party text restricted; PAYGO status can change |

**Caveat:** The historical prices are snapshots, not current quotes. Confidence in *example API billing math* is different from confidence in contractual caps, account meter, taxes and every hidden invocation. See individual [economic/legal registers](README.md#repository-verification-and-authoritative-baseline) and the [rights supplement](../privacy-rights-and-independent-evidence-v0.1.md).

## D. What cannot be scored from this Atlas

- **Recall, precision or diversity at scale:** tests used different synthetic prompts, counts, modes and knowledge surfaces; no shared qrels, independent origin clustering or confidence intervals.
- **Citation entailment:** full third-party passages were sometimes intentionally omitted for legal reasons. A source URL, exact hash or generated citation does not prove the cited claim.
- **Freshness:** provider-supplied date inside requested range does not independently verify original publication time, crawl timestamp or event time.
- **Deep autonomy and resilience:** durable Agent/Task runs were generally unexecuted; status docs are not outage/duplicate-create tests.
- **Privacy and training rights:** no executed enterprise DPA/order forms, retention deletion SLAs or cross-user corpus licenses were verified.
- **Provider substitutability:** search, extraction, indexed-corpus retrieval, managed agent and change monitoring may complement; common REST/MCP shape is not common semantics.

A falsifiable next phase is specified in [the gap backlog and benchmark design](05-gaps-and-validation.md), not silently inferred into this matrix.
