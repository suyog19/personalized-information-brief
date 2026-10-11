# Completed Free Search and stable extractive retrieval experiment

**2026-10-11; EXECUTED.** The explicitly approved [6000-token amendment](18-retrieval-output-budget-amendment-v0.1.md) completed the six-document basket on a fresh Japan East Dedicated Free service. Upload, four Search queries and both stable extractive retrieval calls succeeded. All experiment resources and the temporary role were deleted and independently checked absent. No further creation or role authorization remains reusable.

## Authorization and exact lifecycle

Attempt `ea2d949a4dc74394ad9a4a932d7074cf` used service `pib-atlas-ms-f0-ea2d949a4dc74394ad9a4a932d7074cf`, owned group `rg-pib-atlas-ms-f0-ea2d949a4dc74394ad9a4a932d7074cf`, and temporary assignment `fa501538-d72d-4227-9ffc-deeacd01db6d`. The assignment granted Search Index Data Contributor only at that service to the same privately verified CLI User. Both ARM absence checks returned 404 before the single creation PUT. Service PUT returned 201; readiness reached `Succeeded` / `running`, with returned location `Japan East`, SKU `free`, `semanticSearch=free`, `knowledgeRetrieval=free`, and `disableLocalAuth=true`.

The before-grant effective-role response showed inherited Owner without the data role; the exact assignment PUT returned 201, assignment GET matched the User/scope, and the after-wait effective-role response contained the new grant. The fixed five-minute propagation wait ran once. ARM and Search tokens had their respective audiences and matching privately bound principal/tenant claims. Tokens were never persisted; claim decoding under normal trusted CLI acquisition is not an independent JWT signature verification. The historical upload 403 remains preserved and retrospectively INCONCLUSIVE; current upload succeeded with the scoped grant. See [authorization diagnosis](14-search-authorization-diagnosis-v0.1.md).

The approved amendment changed only `maxOutputSizeInTokens=1000` to **6000** in each retrieval body. Six documents, supplied vectors, index/semantic schema, four queries, existing-index source and KB bodies are otherwise unchanged. Stable data-plane API is `2026-04-01`; ARM uses the frozen `2026-03-01-preview` contract. No model, Foundry, Bing, M365, enrichment, paid plan, upgrade or alternate region was invoked. The retained original `a7f31c9b` tags/object names are workload labels; the immutable new service/group/assignment IDs determine ownership.

## Actual results and response contracts

| Operation | Actual result |
| --- | --- |
| Index / six-document upload | Index 201; upload 200; all six `atlas-001` through `atlas-006` have status true and per-document statusCode 201 |
| Lexical / vector / hybrid queries | 200 each, respectively 5 / 3 / 3 hits; returned scores and document fields preserved |
| Semantic query | 200, 3 hits with reranker scores and nonempty extractive captions; `@search.answers=[]`. The frozen query requests captions, not answers; no answer-extraction success claimed |
| Existing-index source / stable KB | 201 each; returned KB `models=[]` |
| Retrieve one | 200; one explicit semantic intent; 3 references and 3 extract records; activity logs one source search with count 3 and elapsedMs 135, plus `agenticReasoning.reasoningTokens=34` |
| Retrieve two | 200; two explicit semantic intents and retained `maxRuntimeInSeconds=20`; 3 references and 3 extract records; activity logs two source searches, count 2 each, elapsedMs 69 / 225, plus `agenticReasoning.reasoningTokens=68` |

Both retrieval bodies return `response[].content[].type=text`; its `text` is itself a JSON array containing `ref_id`, `title` and `content`. Extract `ref_id` maps to string `references[].id`; each reference has `type=searchIndex`, `docKey`, `title`, `rerankerScore` and `activitySource` linking to the search activity ID. `sourceData` is explicitly null in every reference despite source fields being listed in the activity arguments. Applications must not assume that null field contains the extracted content. Exact search arguments, counts, query timestamps, elapsed times, response IDs and provenance are preserved in [execution.json](retrieval-execution-20261011/execution.json).

The first query's references point to `atlas-003`, `atlas-001`, `atlas-002`; the second to `atlas-002`, `atlas-001`, `atlas-006`. The second call therefore contains a generic synthetic record as well as policy/evidence records: successful execution is not a relevance-quality verdict. Activity exposes **three internal source searches for two REST calls**, and **102 total reported reasoningTokens**. Explicit search strings match the supplied intents; activity order for the second response is IDs 1, 0, 2. This is evidence of exposed fan-out and activity, not a complete trace of internal requests, scheduling, caching or token accounting. No query-planning model was configured, and the reasoning counter alone does not establish LLM consumption, an LLM tariff or hidden processing absence. No generated answer, streaming, partial response, timeout/cancellation or async data-plane behavior was exercised; both responses were complete HTTP 200 JSON.

## Cleanup, budget and preservation

The fixed 30-minute lease was not renewed. **34 / 41** scoped REST requests completed between **07:04:46 and 07:11:31 UTC** (12:34:46–12:41:31 IST), including creation, role checks, workload and independent cleanup. One service creation and one grant PUT occurred; no automatic retry or fallback ran. OAuth acquisition/discovery requests are outside that explicitly scoped REST basket and were not counted as provider operations.

| Cleanup object | Delete result | Independent follow-up |
| --- | --- | --- |
| Knowledge base | 204 | GET 404 |
| Knowledge source | 204 | GET 404 |
| Index | 204 | GET 404 |
| Temporary role assignment | 200 | GET 404 |
| Search service | 200 | GET 404 |
| Owned resource group | 202 | GET 404 after complete, unpaged inventory returned `value=[]` |

The separately authenticated cleanup process completed without errors. Absence observations establish logical resource/assignment removal at that time, not physical-retention guarantees or global service-name reuse. Original existing resources/groups were not modified. No subscription/spending-limit mutation or PAYG upgrade occurred; the existing Free Trial spending protection was preserved.

**Nominal experiment cost: US$0**, using Dedicated Free and Free semantic/retrieval settings, within the US$5 operational target. A refreshed authenticated Portal credit banner was unchanged after cleanup; exact account/credit observations stay private. Posted invoice cost and any delayed meter adjustment remain **UNVERIFIED**; a rounded banner is not a settled invoice. No paid fallback or independent paid dependency was dispatched. The earlier card-verification observation is historical, outside this resource experiment, and not re-inspected here.

The [approval attestation](retrieval-execution-20261011/approval-attestation.json) records the exact new user approval and consumed lease separately from the pending proposal snapshot. [Manifest](retrieval-execution-20261011/manifest.json) hashes the sanitized public evidence. Private records retain original response bytes and hashes, exact identifiers, OAuth claim projections, request/response journal and hash chain, immutable runtime snapshots, account observations and all prior-history digests. Every historical journal and frozen proposal was checked unchanged. Public account/principal identifiers, actors, email/tenant domains and signed asynchronous URL queries are redacted; raw bearer credentials were never captured.

## Capability closure and limits

The selected synthetic basket is complete, including stable extractive retrieval on Japan East Free. The [current capability matrix](15-capability-execution-matrix-v0.1.md) separates this real evidence from all licensed/paid and preview gaps. Broader model planning/synthesis, production quality/PII suitability, ingestion/indexers/enrichment, paid SKUs, Bing grounding, M365 permission-filtered retrieval, SDK/MCP parity and actual paid meters remain DOC/SRC or UNVERIFIED. No vendor ranking or production architecture decision is introduced.

PRs #65/#66 remain open drafts and unmerged. The completed basket and preserved limitations are ready for review; applicable local and draft-PR CI evidence accompanies the changes. Draft-only passing workflows do not substitute for full non-draft Foundation jobs or reviewer approval. No further Azure execution is proposed by this completion report.
