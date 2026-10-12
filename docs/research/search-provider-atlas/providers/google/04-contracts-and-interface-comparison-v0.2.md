# Contracts and interface comparison

2026-10-12; DOC/SRC only. Full typed fields and enum descriptions are preserved in
the [source bundle](evidence-20261012/source-files.json). The generated
[operation inventory](evidence-20261012/operations.md) is a schema inventory,
not a list of entitled or executed APIs.

## REST request and response depth

| Family | Request controls | Response / attribution | Lifecycle and operational boundary |
| --- | --- | --- | --- |
| Gemini generation | contents/parts, systemInstruction, tools, toolConfig, safetySettings, generationConfig including candidateCount/maxOutputTokens/thinkingConfig, optional cachedContent/store | candidates/content/finishReason/safetyRatings, modelVersion/responseId, usageMetadata; groundingMetadata chunks/supports/webSearchQueries/searchEntryPoint | Streaming is SSE via streamGenerateContent; no generic ranked-result pagination. Model safety refusal is not necessarily an HTTP error. Explicit cache has separate expiry/storage. |
| GoogleSearch tool | timeRangeFilter/searchTypes in public Developer schema; Cloud SDK includes additional backend-specific options | web chunks URI/title, support indices linking generated spans, optional query/suggestion metadata | No captured aggregate search-query maximum. Metadata list length is not established invoice count; newer search pricing counts internal queries. |
| URL Context | urlContext tool + explicit public URLs in prompt | urlContextMetadata/urlMetadata/retrievedUrl/urlRetrievalStatus; retrieved context contributes usage | A status is not proof of recursive retrieval or full content fidelity. No durable fetch object to delete. |
| File Search | fileSearchStoreNames, metadataFilter, topK; create/import/uploadToFileSearchStore with metadata/chunking config | long-running operation done/error/response, document/store IDs, retrieved-context citation fields and model usage | Store/document CRUD/list page tokens; delete nonempty store requires force option. Polling must be finite. Files and store documents have separate deletion semantics. |
| RAG | ragCorpora/ragFiles CRUD/import/upload; retrieveContexts query text, top-k/vector distance and ranking configuration; vertexRagStore tool references | contexts/source URI/text/score; import counters and operation errors | Embedding/ranking/model calls and vector backend are additive; resource and backing database deletion require separate verification. |
| Agent Search search | query, filter/canonicalFilter, boostSpec, orderBy, facets, queryExpansionSpec, spellCorrectionSpec, rankingExpression/backend, relevance thresholds, contentSearchSpec, dataStoreSpecs, userInfo, session | ordered results/document/derivedStructData, summary/citations/skipped reasons, correctedQuery, facets, nextPageToken, totalSize, attributionToken | Page maximum: basic website 25, advanced 50, other data 100. Keep parameters identical across pageToken calls; every page is another request. Invalid filter/order syntax is INVALID_ARGUMENT. |
| Agent Search extractive | contentSearchSpec snippetSpec/extractiveContentSpec with answer/segment counts and neighboring segments | snippets, extractive_answers/segments and source document locators, generally in derivedStructData | Edition/content support matters; dynamic fields are not universal across data types. Extractive output differs from generated summaries. |
| Answer / streamAnswer | query{text}, searchSpec, answerGenerationSpec, queryUnderstandingSpec, groundingSpec, safetySpec, relatedQuestionsSpec, session/userPseudoId | answer name/state/text, citations/references/supports/groundingScore/steps, skipped reasons, session | asynchronousMode is deprecated in captured contract; use streamAnswer where indicated. Sessions/answers are persistent objects. Ordinary stream rephrasing is fixed to one step and supports Gemini models only. Agentic allowlist uses additional fields not all published in reference. |
| Agent Search administration | dataStoreId/displayName/industryVertical/contentConfig/aclEnabled; engine dataStoreIds/searchEngineConfig; Document structData/jsonData/content/aclInfo; imports reconciliation mode/error destination; controls/schema/tuning/site patterns | resource names, operation metadata/errors, document-level import outcomes, training metadata | Create/delete/import/tune/index enablement can be long-running. A successful operation submission is not completion. Site verification and eventual index freshness require independent observations. |
| Ranking | rankingConfig, query, records(id/title/content), topN, ignoreRecordDetails | ordered records(id/score) | Separate ranking request tariff; groups above 100 records multiply billing units. Source extraction is not implied. |
| Enterprise / Cloud Search | end-user identity, dataSourceRestrictions, query interpretation, facets/sort, start/pageSize; index items with ACL/readers/identity mapping | results/title/url/snippet/metadata, count estimates/exact counts/hasMoreResults, source-specific errors | OAuth/service-account indexing and impersonated query authority differ. ACL propagation/revocation and connector sync remain unexecuted. |
| Drive | files.list q/spaces/corpora/driveId/includeItemsFromAllDrives/supportsAllDrives/pageSize/pageToken/fields | file metadata, nextPageToken, incompleteSearch | OAuth scopes and shared-drive completeness matter. changes.list/watch and export/get are different operations with distinct lifetime/rights. |
| Custom Search | cx/q/start/num, searchType/image filters, siteSearch/excludeTerms/exactTerms/dateRestrict/lr/cr/safe/sort | items/link/title/snippet/pagemap, queries nextPage, searchInformation | Historical maximum 10 per page/100 results; preserved contract does not override retirement/new-customer restriction. |
| Places | textQuery, location bias/restriction, language/region, rankPreference, includedType, pageSize/pageToken and response field mask | places IDs/displayName/location/attributions, nextPageToken | Mask determines billing SKU; wildcard can request expensive fields. Do not retry with broader mask. Retention rules are not generic search-output permissions. |
| BigQuery / Document AI | SQL jobs with maximumBytesBilled/location/jobId; processor version + rawDocument or GCS batch sources | job ID/status/statistics/bytes/errors and paginated rows; Document text/entities/pages/anchors + LRO/GCS output | Query/job creation identity is not global exactly-once. Processor, GCS artifacts and SQL tables/indexes have independent persistence. |
| Developer Knowledge | searchDocumentChunks query/filter/pageSize/pageToken, documents get/batchGet, answerQuery query/filter | document/chunk resource identifiers; answers with citations/references | Restricted official-doc corpus. Published default search 100/min/project, get+batchGet combined 100/min, answers 50/day. BatchGet maximum 20 document names. No account quota or hosted MCP discovery measured. |

## Interface and implementation evidence

| Surface | Availability / evidence | What it adds or omits |
| --- | --- | --- |
| REST discovery + protobuf | Preserved Developer v1beta, Discovery Engine v1/v1alpha, aiplatform v1, Cloud Search v1, Drive v3, Places v1, BigQuery v2, Document AI v1, Custom Search v1; pinned googleapis protos | Authoritative published type/route descriptions, not server enforcement or account entitlement. REST discovery uses reference schemas, not directly interchangeable JSON Schema. |
| Gen AI Python / JS | Captured Python types/client and JS types at immutable commits; release tags separately registered | One SDK supports Developer/Cloud backends with nonidentical fields. Snake-case SDK names map to camel-case wire fields. Do not assume an SDK field is accepted by both backends. |
| Discovery Engine GAPIC | Pinned Python search types + package changelog | Auto pagers, retry policies and operation futures can issue additional requests. Offline workbench imports none of these clients. |
| ADK GoogleSearchTool | Captured implementation appends types.Tool(google_search=...) | Local framework tool is not a raw Google-hosted search endpoint. Multi-agent/model overrides expand cost/authority. No framework run was executed. |
| Genkit / CLI / skills | Pinned Genkit googleai/vertexai gemini/index implementations and CLI artifacts; guessed standalone search file returned 404, corrected integration files captured | Genkit schemas declare googleSearch/legacy googleSearchRetrieval and Cloud retrieval settings, not a separately hosted Search service. CLI wrapper returns model-grounded synthesis; extensions/filesystem broaden authority. Skills describe workflows. |
| Google-managed MCP | Public supported-products reference, Developer Knowledge API docs | Actual remote catalog/output shapes remain UNVERIFIED; no initialize/tools/list/tool call. Underlying BigQuery/Maps/CLI operations can incur charges or mutations. |
| Local MCP Toolbox | Pinned official public repo README | Deployable bridge to databases; not equivalent to Google-managed remote MCP service, and no local provider-backed execution occurred. |
| Interactions / managed research | REST reference and current docs; separate from generateContent discovery | Background tasks, cancellation, event IDs, continuation and stored state require their own evidence. No proven aggregate cost or exactly-once recovery. |

## Errors, quotas, authentication and recovery

Developer API uses project API key (header preferred) or supported OAuth; Cloud
APIs use IAM/OAuth with project/location scopes. Workspace uses authorized tenant
and end-user identity. Never obtain identity from prompt text or `userPseudoId`.
Google API errors generally use code/message/status/details; 400/403/404/429 and
5xx distinguish invalid input, authorization, absence, quota and backend failure.
Document-level ingestion and LRO error can coexist with a successful HTTP submit.

Developer limits are per project/model/tier (RPM/TPM/RPD and tool quotas), not a
universal per-key entitlement. Cloud service region/quota, connector rate limits,
Workspace licenses and allowlists are independent. Rate-limit headers or public
quota defaults were not measured. Failed Developer 400/500 requests are documented
not to charge inference tokens while still consuming quota; that does not prove
all tools/resources/refused/timeout calls are free.

Gen AI source has configurable retry attempts/backoff/status codes; GAPIC pagers,
polling and framework model/tool loops are separate request multiplication. The
offline POC cannot dispatch any provider request. Future transport must disable
redirect/retry/auth-refresh replay, record ambiguity after timeout and retain the
hold. Client cancellation or stream disconnect does not prove server cancellation.
No generic idempotency claim is made for generateContent or managed research.
