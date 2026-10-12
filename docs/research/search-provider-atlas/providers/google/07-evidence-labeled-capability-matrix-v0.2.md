# Draft capability matrix

2026-10-12. DOC means public official documentation; SRC means preserved published
types/source. DISCOVERED requires actual authorized hosted catalog discovery;
EXECUTED requires real workload evidence. INCONCLUSIVE records failed capture or
ambiguous observation. UNVERIFIED includes actual behavior/eligibility/quality.
No Google catalog/workload operation was executed or discovered in this assignment.

| Capability | DOC/SRC basis | Execution state / material limitation |
| --- | --- | --- |
| Developer Search grounding | grounding docs + Developer v1beta/SDK Tool/GoogleSearch/GroundingMetadata | UNVERIFIED raw ranking parity, fan-out, usage reconciliation, rights-compliant output capture |
| Cloud Search / enterprise web | vertex-search/pricing/governance + aiplatform/proto Tool | UNVERIFIED region/account/fee/attribution behavior; separate contractual surface |
| Caller search endpoint grounding | vertex-custom + ExternalApi published schema | UNVERIFIED endpoint auth/fan-out; wrapper example is caller infrastructure |
| URL Context | url-context + UrlContext/metadata types | UNVERIFIED fetch/status/content limits; public URL only, no Workspace document access |
| File Search | file-search + store/document/import/generated retrieval schemas | UNVERIFIED import/retrieval/delete; embeddings persist beyond raw file 48-hour expiry |
| RAG Engine | rag + RAG proto/aiplatform contexts | UNVERIFIED backend provisioning/cost/deletion; managed Spanner exposure |
| Structured/unstructured Search | datastores + v1 SearchRequest/Response/Document/Schema | UNVERIFIED result quality/filters/pagination/import semantics |
| Basic website Search | datastores/advanced-features + site/store/search schema | UNVERIFIED actual Google-index coverage/freshness; Enterprise required |
| Advanced websites | detail-turn-on-advanced-indexing + site lifecycle methods | UNVERIFIED domain/index/page billing; owned verification prerequisite |
| Snippets/extractive answers/segments | contentSearchSpec types + edition docs | UNVERIFIED supported content/attribution/extraction fidelity |
| Summaries / answer / conversational session | answer + search/conversational proto | UNVERIFIED citations and skipped behavior; source support is not fact validation |
| Streaming answers | detail-stream-answer + streamAnswer route | UNVERIFIED delivery/usage/disconnect; fixed one-step rephrasing |
| Agentic retrieval | detail-agentic-retrieval-stream-answer | UNVERIFIED allowlist/extra fields/agent/session costs; not standard stream parity |
| Ranking, tuning, facets, boosts | detail-ranking/custom-ranking/tune-search/filter + generated schemas | UNVERIFIED quality improvement, training cost/time and backend enforcement |
| Store/engine/schema/site/document lifecycle | full Discovery Engine v1/v1alpha inventories | UNVERIFIED LRO/reconciliation/error/deletion persistence; 404 only logical absence |
| Enterprise connectors / identity ACL | enterprise-identity/custom + connector catalog, ACL/Identity types | UNVERIFIED source sync/revocation/licensing/actions; IAM role alone insufficient |
| Workspace Cloud Search | cloud-search + cloudsearch v1 | UNVERIFIED tenant/edition/indexing/query user authorization |
| Drive/related Workspace APIs | drive + Drive v3 | UNVERIFIED synthetic A/B access/changes; existing personal data prohibited |
| Legacy Custom Search JSON | custom-search + customsearch v1 | New-customer unavailable by DOC; runtime legacy entitlement UNVERIFIED; retires 2027-01-01 |
| Maps grounding / Places | maps-grounding/policies/prices + maps SDK/Places schema | UNVERIFIED location results, field-mask fees, retention; widget field deprecated in SDK |
| BigQuery search/vector | bigquery/vector/pricing + BigQuery v2 | UNVERIFIED index effectiveness/ANN and remote embeddings cost |
| Document AI extraction | document-ai + documentai v1 | UNVERIFIED parser fidelity/page/processor/GCS lifecycle; extraction is not search |
| ADK / Genkit / SDK / CLI / skills | pinned repos/releases and selected source | SRC only; framework integration not Google-hosted API; no provider call or local catalog run |
| Hosted MCP / Developer Knowledge | mcp/developer docs + public MCP references | DOC only, not DISCOVERED; general web Search not established from docs corpus |
| Deep Research / Interactions | deep-research/interactions/overview | DOC only; background stored execution and intermediate tool/token loops; finite cap unestablished |
| Partner Exa/Parallel tool types | Python Gen AI SDK Tool and retrieval declarations | SRC only; third-party corpus ownership, tariff and rollout UNVERIFIED |
| Specialist Knowledge Graph / YouTube / Indexing | official specialized docs | DOC only; Indexing API restricted to supported job/live-video markup, not general forced recrawl |

Capture failures are listed in source registers, including guessed search/connector
URLs, absent Genkit search file path and missing answer_service.proto (correct
conversational_search_service.proto captured). Public Developer discovery was
available although its guessed discovery-artifact-manager path returned 404.
None of these failures proves product absence.

All rows are **draft**, pending authorized execution, account/billing and rights
reconciliation. No vendor ranking, PII capability selection or formal Atlas
closure. Offline engineering success cannot upgrade these evidence labels.
