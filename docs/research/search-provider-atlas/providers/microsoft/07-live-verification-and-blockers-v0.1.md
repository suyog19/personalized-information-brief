# Exact proposed live verification matrix and execution blockers

**2026-10-11. No live stage authorized.** Public docs/SRC and offline tests are authorized. USD 0 currently exposed; no credentials have been read. Future stages require a separately approved sandbox and reviewed operation/rate manifest. No Google investigation or PII changes are included.

The [execution-readiness proposal](08-execution-readiness-and-zero-cost-proposal-v0.1.md) narrows the first tranche to Free Search plus stable extractive retrieval with an INR 0 target. The $25 allocation below is historical, unapproved scope. Account signup is now permitted, but no account exists and no workload execution is approved.

## Shared synthetic fixture and evidence protocol

Use six owned synthetic documents: two policies with overlapping keywords, one explicit exclusion, one unrelated record, and two user-restricted documents. Stable IDs `atlas-001` through `atlas-006`, text marker `atlasfixture`, published test source locators and deterministic supplied vectors (3 dimensions) remain nonpersonal. Do not use emails or actual company policies. Enrichment adds one owned single-page PDF only if admitted separately.

Capture exact sanitized sent inputs and received permitted bytes/projections, HTTP and terminal statuses, timestamps, request IDs, version/model/region/SKU, activity/source references/citations, usage, retries and resource-ledger linkage. Human-readable observations distinguish retrieved text from summaries. Fixture payloads are not EXECUTED evidence. Full Bing/tenant output retention requires prior rights/privacy disposition; do not republish forbidden material.

## Proposed baskets (not dispatched)

| ID | Exact target / finite basket | Evidence and expected comparison | Prerequisites / blockers |
| --- | --- | --- | --- |
| O0 | Verify captured OpenAPI `$ref`s/hash inventory; deterministic request/response and source projections; ledger crash/concurrency/resource tests | Offline engineering only; no semantic quality claim | No cloud/license; runnable in POC PR. |
| O1 | Public Learn MCP tools/list and resources/list only, if separately included in documentation discovery | DISCOVERED public docs catalog, not Bing/tenant parity | No Azure resource normally needed; not done in this tranche. |
| A1 | One Search index definition PUT + one six-document indexing batch; six POST searches: lexical, supplied-vector, hybrid, semantic, OData filter, empty-result; GET schema/status; delete index | Preserve score/metadata and field/filter effects; vector query uses supplied vectors to avoid vectorizer surprise | Sandbox Search service, roles, valid region/rates; semantic entitlement conflict unresolved. Dedicated paid service max planned 2h, one replica/partition. |
| A2 | One existing-index knowledge source PUT + one KB PUT; **two** stable retrieve calls: single intent and two intents; includeActivity=true | Stable extractive/reference/activity contract; no LLM planner assumption | Search/agentic allowance or approved meter; source/KB roles; no web/remote sources. |
| A3 | Preview KB with one supported model; **three** retrieve calls: low, medium, answerSynthesis; two sources max; then **one** SSE equivalent | Compare fan-out/usage to stable; terminal/partial/provenance and stream events | Enforceable planner/retrieval/model cost bound not established; runtime/output limits are not cost limits. No induced provider failure or paid retry. |
| A4 | KB hosted MCP initialize + tools/list + **one** tools/call; official Azure MCP static/fake-transport parity then **one** query and **one** retrieve in approved sandbox | Capture lost REST activity/scores, extra schema calls and wrapper versions | Explicit allowlist; role/resource pin; SDK retries disabled and observed; discovery itself requires approved identity. |
| A5 | **Two** direct Foundry web_search responses (broad and custom-restricted) + **one** connection-backed bing_grounding response + **one** web KB retrieve | Citations/summaries/usage versus raw-search expectation; domain controls | Bing/model tariff; exact max tool transactions required. Custom resource/config persistent cleanup and terms; web summaries billed separately. |
| A6 | One synthetic Blob document, one source/skillset/indexer; one run with at most ten polls; optionally DI and CU **one** analyze each, ten polls each | Extraction/chunk/index provenance; async write versus freshness | Storage/AI/model dependencies and deletion ownership; optional enrichment excluded unless all rates bounded. |
| M1 | Delegated Graph Search **four** queries: driveItem positive/negative user, externalItem positive/negative user; size=5/from=0 | Permission-filtered hits and summaries; no private-content app search | Sandbox M365 tenant/users/app consent and synthetic content; no production tenant. |
| M2 | Copilot Retrieval **six** calls: sharePoint and externalItem each as allowed/denied user, oneDriveBusiness for Copilot-licensed user, one strict valid Path filter | Unordered extracts/optional score; ACL and filter scoping; no invalid-filter experiment over real data | Licenses/permissions; first tranche only existing licensed sandbox users. PAYG branch max ten calls ($1 variable) only after separate activation approval. |
| M3 | One externalConnection, one schema PATCH (ten polls max), two externalItems with distinct ACLs, one externalGroup; queries from M1/M2; delete items/group/connection and verify | Async readiness, ACL grants/denies, source delete propagation | Sandbox admin/app-owned permissions, documented quota and indexing entitlement; source ownership/deletion plan. |
| X1 | Work IQ REST/A2A/MCP read-only discovery and one ask; Fabric data-agent/ontology/semantic-model retrieval; Studio/federated connector | Separate output/protocol/governance evidence | **Excluded** from $25 first tranche: credit/capacity/tenant policy and exact contracts not bounded. No mutations. |
| X2 | Deep research one background run with explicit cancel and status | Research call expansion/tokens/provenance/lifetime | **Excluded** until finite enforced tool/model bound and cancel/cleanup API verified. |

Operation bodies/routes are in the [contract dossier](04-operation-and-interface-contracts-v0.1.md) and immutable source schemas. [Draft offline POC PR #66](https://github.com/suyog19/personalized-information-brief/pull/66) preserves [eight exact synthetic request cases](https://github.com/suyog19/personalized-information-brief/blob/178fd90/research-poc/search-provider-atlas/microsoft/fixtures.json) with version restrictions and source-definition validation. Its provider dispatch always denies execution. These bodies cover A1/A2/A3/M1/M2 contract subsets; they do not authorize all basket operations. Before any live action, replace abstract resource names with immutable exact endpoint/resource IDs, body hashes and a rate manifest, and capture the remaining setup/cleanup payloads. An unreviewed body or resource ID cannot reuse approval.

## Proposed financial exposure

Proposed **USD 25 retained admission ceiling**, unapproved: $10 provisioned Search/resource lease and storage; $5 model/planner/vectorizer/semantic meters; $2 Bing grounding transactions (maximum 142 at $0.014, only if enforceable); $1 optional Retrieval PAYG calls; $7 cleanup/rounding contingency. No new M365 license, Fabric capacity, Studio commitment, dedicated inference hosting, deep research, third-party MCP meter or additional-region resource is included. Unused allowances stay reserved until billing reconciliation.

This allocation is **not a price estimate or enforceable provider-wide cap**. It is a maximum acceptable reviewed workbench exposure. Azure budget alerts are not a hard spending cutoff; unknown planner fan-out or unsuccessful deletion can exceed a local ceiling. Paid provisioning is blocked until actual SKU/hour rounding, tax/currency scope, lease, independent cleanup path and enforceable per-operation bounds fit the ceiling. If that cannot be shown, a finite maximum bill is **INCONCLUSIVE** and the basket must shrink or remain offline. Do not describe $25 as a guaranteed maximum charge.

## Separately scoped blockers

- **B-AZURE:** no sandbox subscription/resource group/approved roles, region/model quota, or cleanup identity. Read-only tenant/resource discovery remains unauthorized.
- **B-RATES:** regional Search/model/add-on prices and published Free/standard contradictions unresolved; no same-day validated rate admission.
- **B-FANOUT:** hidden grounding/planner/remote tool requests lack an established finite billing bound; no server retry/transaction cap observed.
- **B-M365:** no sandbox tenant/users/Copilot licenses/app consent/source data; existing personal connected apps are not authorization.
- **B-RIGHTS:** restricted Bing output retention/display and tenant extract storage require an exact evidence disposition before execution.
- **B-LIFETIME:** resource creation timeout/deletion failure, PAYG propagation and persistent index/store lifetimes cannot be closed by client timeout.
- **B-PREVIEW:** preview service/catalog/source behavior and SDK parity must be observed only after the previous gates; no SLA inferred.
- **B-ADJACENT:** Work IQ/Fabric/Studio detailed operation tariffs, remote catalog and capacity licenses not established; separate investigation/execution scope.

No approval is requested now: the authorized offline work can complete without any of these account details. These blockers identify what a future concrete execution approval would need.
