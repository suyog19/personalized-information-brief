# Google ecosystem — provider-first capability map and research charter

**Started:** 2026-10-12. **Status:** Initial public DOC reconnaissance only. No Google Cloud project, Gemini API calls, indexing resource, Workspace tenant permission, API key or paid transaction created or used.

## Research method

Follow [Atlas charter](../../00-research-charter-and-decisions.md) and [Evidence Protocol v0.2](../../evidence-preservation-protocol-v0.2.md). Build comprehensive dated DOC/SRC family coverage, operation-level contracts, REST/SDK/MCP/skills mapping, product-specific rights and charge structure, then a cost-bounded synthetic execution plan. Distinguish DISCOVERED, EXECUTED, INCONCLUSIVE and UNVERIFIED. The Microsoft first-pass closure supplies a useful template for distinguishing selected experimental success from ecosystem-wide coverage. No production PII architecture selection, vendor ranking or cross-provider comparative benchmarking now.

## Key family distinctions

| Product/surface | Corpus and interface | Important uncertainties |
| --- | --- | --- |
| **Programmable Search Engine / Custom Search JSON API** | Legacy programmatic web/image result JSON under configured search engine | Official service page says **not available to new customers**; existing customers have until **2027-01-01** to transition. Do not start a new build assuming an active generic Search JSON API. |
| **Gemini API Grounding with Google Search** | Model-directed live public-web lookup as part of a generative request; grounding metadata/citations and query fan-out | Separate search-query vs prompt billing by model generation; citations/grounding evidence vs raw ranked results; output rights and non-Enterprise data use |
| **Vertex AI Grounding with Google Search** | Cloud Vertex Gemini grounding in GCP project | Model/tool region, billing, managed grounding, enterprise terms, source traces and query limits |
| **Vertex AI Grounding with your Search API** | Gemini delegates lookup to caller-supplied search endpoint | User-owned endpoint permissions, tool invocation scope, provenance and billing are caller/provider split |
| **Gemini URL Context** | Model extracts context from supplied URLs, optionally combined with Google Search | URL support/limits, fetch/robots/paywalls, content preservation and cost |
| **Gemini File Search and RAG Engine** | Upload/index user supplied files into managed retrieval corpora and ground synthesis | Persistence, storage, embedding fees, source offsets, deletion, reuse and free-tier retention |
| **Agent Search (previously Vertex AI Search/Discovery Engine)** | Search over structured, unstructured, website, media/other data stores with semantic/extractive/generative answers, tuning and federated/blended searches | Website basic Search uses Google index for included domains, advanced indexing requires domain verification; Enterprise edition/add-on and index storage charges |
| **Gemini Enterprise / Vertex AI Search agent/data store tooling** | Enterprise work apps, knowledge/agents, connected data | Product naming, version migration, connectors, ACL, licensing, state retention and tenancy |
| **Google Cloud Search API / Workspace Drive search** | Organization/user-authorized document discovery and indexing | Different tenant/user permission model; not a public-web Search API |
| **Google Programmable Search website controls** | Search widgets and search configuration for owned sites | API availability and licensing must be separated from browser widget |
| **Google Maps/Places grounding and Search APIs** | Location-specific grounding and place information | Distinct billing and source/redistribution restrictions |
| **Knowledge Graph / other Google data APIs** | Entity-oriented/corpus-specific services, public datasets, scholarly interfaces | Current availability/deprecation and source provenance |
| **ADK, Genkit, Vertex Agent Engine, MCP/SDK/tool integrations** | Frameworks, connectors and managed agent execution | Open-source helpers vs Google-operated hosted tools, hidden model calls, retries, async state, cost control |
| **BigQuery search/vector, Document AI, Cloud Storage indexing** | Index/query over customer data; extraction and enrichment components | Query-byte/storage/page/token meters; not a generic web search |

The table is a research starting point, not an exhaustive inventory. Traverse current Google official docs, generated REST specs, SDK source and release notes for missing families, retirement status, preview differences, model compatibility and region.

## Two immediate corrections

1. [Official Custom Search JSON overview](https://developers.google.com/custom-search/v1/overview) says the API is **unavailable for new customers**, with existing customers transitioning by **2027-01-01**. Do not treat its historical 100 free daily calls as a new-account offer.
2. [Gemini Grounding with Google Search](https://ai.google.dev/gemini-api/docs/google-search) can generate **multiple internal searches per prompt**. The published current per-query model billing includes 5,000 free monthly searches shared across eligible Gemini 3 family models and $14/1,000 beyond; older model families can have different per-prompt billing. The model/token charges and account applicability are separate. Do not assume a single prompt is one search cost.
3. [Agent Search data stores](https://docs.cloud.google.com/generative-ai-app-builder/docs/create-datastore-ingest) differentiate website basic Google-index-backed search and advanced domain-verified indexing. Website search requires Enterprise edition, and advanced indexing and generative features introduce additional charges. Never assume pricing-free public web coverage from a managed data store.
4. [Google Agent Search pricing](https://cloud.google.com/generative-ai-app-builder/pricing) distinguishes General pay-per-query/index storage from Configurable monthly subscriptions. **Do not enable Configurable pricing** during a POC: its subscription billing begins on activation.

## Initial official evidence register (DOC; accessed 2026-10-12)

- GO-DOC-001 https://developers.google.com/custom-search/v1/overview
- GO-DOC-002 https://ai.google.dev/gemini-api/docs/google-search
- GO-DOC-003 https://ai.google.dev/gemini-api/docs/pricing
- GO-DOC-004 https://docs.cloud.google.com/generative-ai-app-builder/docs/create-datastore-ingest
- GO-DOC-005 https://cloud.google.com/generative-ai-app-builder/pricing
- GO-DOC-006 https://docs.cloud.google.com/generative-ai-app-builder/docs/enable-configurable-pricing
- GO-DOC-007 https://docs.cloud.google.com/generative-ai-app-builder/docs/about-advanced-features
- GO-DOC-008 https://docs.cloud.google.com/vertex-ai/generative-ai/docs/grounding/grounding-with-your-search-api
- GO-DOC-009 https://docs.cloud.google.com/generative-ai-app-builder/docs/samples/genappbuilder-search

## Required full investigation and future proof

1. Search all currently indexed official documentation/product navigation to distinguish legacy, current, preview and deprecated services.
2. Capture REST operation field/types, client SDK parity, MCP server/tool catalogs, ADK/Genkit tool semantics and official source revisions; compare actual output source IDs, grounding references, request IDs and usage.
3. Pin model/endpoint-specific Gemini web-grounding settings, internal search counts, token pricing, Google Maps grounding, URL Context, File Search and RAG Engine features.
4. Explore Agent Search structured/unstructured/website ingestion, Search/Suggest/Answer/converse/streaming, ACL, metadata, citations, tuning, ranking, query expansion, indexing, enrichment, crawl/sitemap refresh, deletion and app/storage lifecycle.
5. Separate Workspace Cloud Search/Drive/Microsoft connector analogs and sandbox tenant authorization. No user Gmail/Drive data or existing GCP project resources without explicit approval.
6. Investigate privacy/rights including Google Search grounding snippet preservation/display, source data reuse, Gemini API Free vs Paid training rights, GCP regional/DPA/ZDR terms, indexing ownership and deletion/retention.
7. Find independent retrieval evaluations and methodology limits without provider ranking.
8. Build isolated `research-poc/search-provider-atlas/google/` with durable USD plus token/search/index meters, no automatic paid retries, bounded model/search fan-out, owned synthetic fixture, exact cleanup and rights-aware evidence.
9. Prepare a **separately scoped, user-authorized budget** and Google Cloud/Google AI Studio sandbox requirements before any API or billable provider execution. If an operation lacks a conservative maximum exposure, document the blocker instead of inventing a cap.

**Current authorization:** Public documentation/source investigation only, USD $0 actual/authorized Google workload, no account/credential identity assumed, no production changes, no Google cloud provisioning or personal connected account read.
