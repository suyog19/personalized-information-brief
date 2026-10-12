# Exact live verification matrix and first financial proposal

2026-10-12. PROPOSED, unexecuted and unauthorized. Offline bodies/contract checks
are in the separate Google POC PR under `research-poc/search-provider-atlas/google/`.
All cases remain BLOCKED; placeholders are deliberate and must be frozen into
exact synthetic resources/requests before future approval. Nothing here authorizes
model execution, Cloud provisioning, free quota consumption or account access.

## Proposed finite first tranche

Use one separately authorized Developer API sandbox and **Gemini 2.5 Flash**,
standard text, one candidate, thinkingBudget=0, maxOutputTokens=1024. Two public
grounded prompts (official leap-year definition; official UTC/time standard), one
owned publicly hosted 4-KiB synthetic page and one owned 2-KiB file/store/retrieval.
No Vertex, managed agent, Maps, personal Drive, Workspace tenant or Agent Search
store in this tranche. The POC freezes both distinct grounding bodies; actual
account/resource bindings must be frozen separately before approval.

**Proposed ceiling: $5 gross USD**, authorized **$0**, credits/free quota assumption
**$0**. Four generation holds of $0.50, indexing $0.01 and reserved cleanup/
contingency $2.99. Conservative generation envelope uses maximum model input
context 1,048,576 tokens rather than estimating tiny prompt text alone:
`0.30*1.048576 + 2.50*0.001024 + 0.035 = $0.3521328` per grounded prompt.
Refresh model limits and operative tariff before admission; this is a planning
upper envelope for the selected model/rates, not a server cash cap.

The older model's per-grounded-prompt fee permits a narrower financial envelope
than per-query Gemini 3 billing. It does **not** establish an internal search-query
maximum. Prompt instructions to search once are not a control. Since a query
maximum is not established, full technical admission remains BLOCKED. No paid
fallback, automatic retry, stream reconnect resubmission or alternate model.

Lifetime: one store/file, 30 minutes, ten indexing polls and ten cleanup/absence
requests reserved. Before any creation: exact owned names/account/project, absence
checks, tested independent cleanup identity/process and storage/deletion rights.
Delete owned documents/store (force only that exact owned store), raw file, then
verify exact absence and complete owned inventory. Ambiguous creation is cleanup
scope, not authority to create another store. No new billing activation is included.
If resource cleanup cannot be independently guaranteed, do not start indexing.

## Full-family proposed proof

| Case / exact operation | Fixture / configuration | Required observed evidence | Admission blocker / cleanup |
| --- | --- | --- | --- |
| Gemini generateContent GoogleSearch | Two distinct tiny public prompts, frozen bodies, 2.5 Flash settings above | status/modelVersion/responseId, spans/chunks/support mappings, suggestions, query metadata and usage | Explicit authority, tariff/account/model support, query bound, display/publication rights; no persistent object assumed |
| URL Context | One exact owned public HTTPS page with VIOLET-17; 4 KiB maximum | URL status, marker fidelity, input/tool/output tokens | Bind real owned HTTPS URL; unsupported .invalid placeholder cannot be sent |
| File Search | Create one store, upload one owned 2-KiB text, import and ten bounded polls, topK=2/filter fixture=atlas, one model retrieval | LRO done/error, immutable resource IDs, embedding/token meter, exact owned citations | Exact upload artifact/name required; force-delete owned store/documents/raw file and verify separately |
| Cloud Google Search / enterprise web | One eligible exact publisher model/region and one tool only | Cloud usage/source mappings; compare documented attribution surface, not assumed parity | IAM/project/region tariff; enterprise rights distinct; no deployment needed for publisher inference |
| Cloud caller Search API | External SIMPLE_SEARCH POST with exact synthetic query; return owned URI/snippet array | Backend request count and query, Cloud retrieval chunks and span support | Secured endpoint/secret binding; bounded gateway/function/model meters; no automatic deployment of documentation sample |
| RAG Engine | One corpus, three owned small texts, fixed embedding/ranking backend, retrieveContexts topK=2 | Source URI/text/score, import errors/usage, resource IDs | Spanner/backend quote and independent deletion; no tiny-cost assumption |
| Structured Agent Search | Three synthetic metadata records; General pricing; schema category; pageSize=2/category filter | Result order/IDs, totalSize, nextPageToken; one separately reserved page | Exact schema/engine/store ownership; requests/index byte-hours; delete engine/store, verify LRO/absence |
| Unstructured / extractive | Three owned text documents, Enterprise, one answer and segment requested | Actual extractive text/URI/document ID versus generated answer | Edition entitlement/cost; document-level ingest outcome and cleanup |
| Answer | query{text}, includeCitations=true over owned store | State/text/references/citations/skipped reasons/steps | Generated-answer tariff/rephrase fan-out, session retention/delete |
| streamAnswer | Same query/citation request; finite stream/read envelope | Ordered partial/final responses and usage; controlled local disconnect | One mandatory rephrase step; no assumed cancellation/replay; sessions cleanup |
| Agentic streamAnswer | enableAgentInvocation=true; optional owned reasoningEngine/session | Multi-pass/source traces, classification and blended retrieval | GA allowlist, incomplete public fields, IAM/service-agent grants and all model/session meters |
| Website basic | Three owned published pages; include exact site patterns; Enterprise; advanced=false | Which pages exist in Google-backed index; result order/snippets | Domain/page authority; freshness cannot be forced or inferred from local publication |
| Website advanced | Same small owned domain; domain verification; advanced=true; hard page cap | Indexing LRO, verification status, three pages indexed, filters/extracts where supported | Enterprise/storage/crawl bounds; delete target sites/store/engine and revoke only temporary owned verification/grants |
| Ranking / tuning | Three owned records; topN=2; separate tuning labels/corpus | Ordered IDs/scores; tune LRO/state and before/after frozen queries | Ranking batches <=100; tuning training/time quote; model/resource cleanup |
| Enterprise permission retrieval | Synthetic A allowed/B denied; revoke A; scoped connector/custom ACL store | Source/doc IDs plus each allow/deny/revocation observation and synchronization timestamp | Licensed sandbox, Google Identity/IDP mapping/source ACLs; no production tenant or personal account |
| Cloud Search | Synthetic tenant/app/data source + scoped query user; pageSize=2/start=0 | Title/URL/result counts/hasMoreResults and A/B access | Edition/admin scopes/impersonation; source/items/identity cleanup |
| Drive metadata | Exact owned filename q; fields=id/name/page token/incompleteSearch | A/B/revoke behavior and shared-drive completeness | Sandbox OAuth only; delete owned fixture and revoke temporary scopes, never access existing Drive |
| Maps grounding / Places | Fixed public-library geography; one model tool; separate Places text query, pageSize=1 | Maps links/IDs/usage; Places ID-only field mask initially | Separate Maps rights/tariff; field mask frozen, no expensive details fallback |
| BigQuery | Three owned rows/search index, constant plumbing query then SEARCH; separate supplied-vector test | IDs/job statistics/scan bytes/index usage/ANN limitations | maximumBytesBilled, owned dataset/index/table and any vector/model costs; no slot reservation |
| Document AI | Exact owned one-page PDF/OCR processor version; one request | page/text anchor/entity fields and pages | Sample base64 is shape-only; valid PDF must be frozen; no add-ons; processor/GCS cleanup |
| Developer Knowledge/MCP | Public docs query/retrieval; separate authorized initialize/tools/list | Actual catalog/protocol/schema then narrowly authorized tool output | DOC catalog is not DISCOVERED; account/nonbilling and endpoint checks first |
| ADK/Genkit/CLI | Version-pinned offline source first, then synthetic provider run only after bounds | Exact wire calls/tool fan-out/retries and grounded result shape | Framework tooling is not hosted API proof; filesystem/extension commands separately gated |
| Deep Research / managed agents | Preview Interactions agent ID, background=true, fixed synthetic public subject | ID/status/steps/citations, polling/cancel/delete, all intermediate tokens/tools | No established aggregate dollar/query bound; excluded from first tranche |
| Custom Search / specialized APIs | Legacy docs only; Knowledge Graph/YouTube separately proposed corpus tests | Exact entity/video IDs/quota, never raw web-search equivalence | New Custom Search enrollment unavailable; specialist quotas/rights/authority separate |

## Success and failure criteria

No source-quality claim from schema checks or successful HTTP alone. For owned
fixtures, verify returned marker against original bytes and map every citation to
the exact source. For public grounding, assess source support only if terms permit;
otherwise preserve lawful structural observations and explicitly flag the limit.
No provider response is available yet, so no empirical claim of precision, recall,
freshness, ranking quality, ACL correctness or financial settlement is made.

Pre-dispatch holds are immutable and gross across failed/ambiguous outcomes.
Timeout consumes the attempt and fences further workload. Cleanup remains possible
from separately held capacity. Complete evidence needs permitted readable results,
machine projection, exact sanitized request, manifest, redaction/cost linkage and
hash integrity. Delete acceptance/404 observations are not physical erasure or
invoice settlement. A missing bound or right is a blocker, not an invented number.
