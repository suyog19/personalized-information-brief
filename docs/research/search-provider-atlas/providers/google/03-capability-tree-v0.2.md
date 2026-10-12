# Google capability tree and product boundaries

Public DOC/SRC inspection, 2026-10-12. No authenticated catalog discovery or workload
execution. Source IDs below resolve to [sources.json](evidence-20261012/sources.json)
and [immutable source register](evidence-20261012/source-files.json).

## 1. Public discovery and grounded generation

- **Gemini Developer API**: `generateContent` / `streamGenerateContent` with
  `googleSearch`; model decides search queries and returns synthesis plus grounding
  chunks, support spans, suggestions and query metadata. Time range and search
  type options exist in the captured schema. They are not a raw ranked SERP API.
- **Cloud Gemini grounding**: publisher model inference through `aiplatform`, with
  Google Search, enterprise web grounding, Vertex Search, RAG or caller search
  endpoint. Enterprise web grounding is a distinct tariff/governance choice.
- **URL Context**: public URL ingestion for model context, not recursive crawling
  or authenticated Workspace retrieval. Up to 20 URLs, 34 MB per URL; private
  networks, tunnels, paywalls, Workspace files and audiovisual URLs are excluded.
  Response URL metadata describes fetch status, not source factual reliability.
- **Maps grounding**: geographically informed model tool, separate from Places
  ranked text/nearby search and details. Location, Maps links and widget context
  are specialized provenance, not permission to build a places database.
- **Custom Search JSON**: legacy configured-engine web/image JSON, unavailable to
  new customers; existing customers must transition by 2027-01-01. Search widget
  availability does not reinstate JSON API entitlement.

Evidence: grounding, vertex-search, vertex-custom, url-context, maps-grounding,
custom-search; generated language and aiplatform schemas.

## 2. Owned-data retrieval

- **Gemini File Search**: persistent stores/documents, upload/import operations,
  configurable chunking, metadata filters and `topK`, model retrieval with document
  citations. Raw Files API expiry at 48 hours does not delete the indexed store.
  Indexed content persists until explicit deletion. File Search is incompatible
  with Google Search/URL Context in the same request and unsupported in Live API.
- **RAG Engine**: corpora/files, import/upload, retrieval queries, vector backends,
  embeddings, ranking and model grounding. RAG-managed database can incur Spanner
  compute/storage charges. External vector backends are separate contracts/costs;
  no new infrastructure is proposed for production PII.
- **Agent Search** (formerly Vertex AI Search; service remains Discovery Engine):
  structured metadata, unstructured documents, website stores, blended engines,
  search/extractive answers/segments, generated summaries, conversational answers,
  streaming, ranking, controls, tuning and autocomplete.
  - Basic website search uses the existing Google index and included/excluded URL
    patterns. It does not guarantee fresh indexing or unrestricted whole-web access.
  - Advanced website indexing requires domain verification, creates a managed
    website index and offers additional crawl/refresh/search capabilities.
  - Both website modes require Enterprise edition. Advanced indexing storage is
    metered using a 500 KiB-per-page accounting rule, not actual HTML bytes.
  - **Agentic retrieval** with `streamAnswer` is GA with allowlist; custom query
    classification and multi-pass/blended retrieval are additional scope. Public
    reference is explicitly incomplete for its allowlisted fields. Durable
    multi-turn context can use a reasoning engine session and service-agent IAM.
  - Media recommendations, user events, healthcare/FHIR search, grounded generation
    and specialized identity/assistant surfaces appear in the preserved service
    inventory; they are specialized customer-data capabilities, not web Search.

Evidence: file-search, rag, spanner-pricing, datastores, advanced-features,
detail-agentic-retrieval-stream-answer; Discovery Engine v1/v1alpha and RAG proto.

## 3. Organizational knowledge and permissions

- **Gemini Enterprise**: licensed work application, connectors, enterprise agents,
  ingestion/federation and custom connectors. Connector availability, sync method,
  supported actions and ACL behavior vary by source. Source credentials and
  identity mappings are prerequisites; an app IAM role alone is not document ACL
  proof. Google Identity is required for Workspace sources.
- **Workspace Cloud Search**: tenant search, query interpretation, facets and
  result permissions; indexing API for customer-defined data sources/items,
  identities, ACLs and operation monitoring. Workspace edition/admin authorization
  is distinct from Cloud project billing and Gemini Enterprise licensing.
- **Drive v3**: user-authorized file metadata search (`q`, corpora, shared drives,
  MIME/time/parent filters), pagination and changes. Download/export is a separate
  permission/operation. It is neither generalized semantic enterprise search nor
  public URL Context. Docs, Sheets, Slides and Gmail APIs retrieve their specific
  authorized resources; they are not automatically a Google-hosted research tool.

Evidence: enterprise, enterprise-connectors, enterprise-custom, enterprise-identity,
cloud-search, drive; cloudsearch/drive discovery contracts. All real ACL behavior
remains UNVERIFIED. No connected user content or tenant permissions were accessed.

## 4. Agents, protocols and development interfaces

- **Interactions API / Deep Research**: managed asynchronous research, planning,
  iterative search/read and cited reports. Background execution requires storage;
  create/get/delete/cancel and streaming are different operations. Preview agent
  IDs are versioned independently of `generateContent` models.
- **ADK**: open-source orchestration; inspected GoogleSearchTool appends a built-in
  tool declaration to an LLM request. It does not locally implement Google Search.
  Custom tools, MCP clients, subagents and deployment helpers add possible fan-out.
- **Genkit**: open-source flows, model/plugins, retrievers, telemetry and MCP
  integration. A plugin example is not a managed search API or guaranteed parity.
- **Agent Engine / Agent Runtime**: managed deployment, sessions/events, memory and
  resource lifecycle. Hosting, models, logs, storage and tools can all be billed.
- **Google-hosted MCP**: documented Maps/BigQuery and other Cloud service endpoints
  plus Developer Knowledge. Service IAM/API enablement and underlying operations
  remain relevant. No hosted `tools/list` was performed.
- **Developer Knowledge API/MCP**: Google developer documentation search/retrieval/answers,
  a restricted official-document corpus; not general Google web search.
- **Gemini CLI**, Cloud SDK/gcloud/bq, ADK CLI and Agents CLI skills: development
  interfaces with local processes, extensions, tools and account-specific authority.
  Newly documented Cloud CLI remote MCP is preview and can mutate infrastructure.
- **Partner search declarations**: current Gen AI Python types include Exa and
  Parallel retrieval tool configurations. This is SRC evidence for integration,
  not Google ownership of those indexes, confirmed entitlement or bundled tariff.

Evidence: deep-research, interactions, adk, adk-skills, genkit, agent-engine, mcp,
developer-knowledge, mcp-cli; pinned SDK/ADK/CLI source.

## 5. Specialized building blocks

- **BigQuery**: `SEARCH`, search indexes, vector indexes/`VECTOR_SEARCH`, hybrid
  customer-data SQL and embedding generation. Query bytes/slots, index/storage,
  embedding models and remote connections are separate meters.
- **Document AI**: OCR, layout/parser and specialized extraction processors;
  synchronous or batch processing, GCS output, processor/version lifecycle and
  page-based tariffs. Extraction does not establish a managed search index.
- **Places/Maps**: field-mask-dependent text/nearby search, details, pagination,
  attributions and restricted retention. Routes/geocoding are specialist APIs.
- **Knowledge Graph Search**: entity IDs/types, language/limit/indent controls and
  ranked entity matches; not arbitrary article search. YouTube Data search is a
  separate video-corpus quota API. Scholar browser access was not established as an
  official supported general Search API in this inventory.

Evidence: bigquery, bigquery-vector, document-ai, places, maps-pricing,
maps-policies, knowledge-graph. Adjacent media generation/live audio and general
Cloud administration are classified outside the retrieval workload, while their
relevant integration/authority boundaries remain recorded.
