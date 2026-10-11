# Execution readiness and zero-cost proposal

Historical account status below is superseded by [Free Search final admission](09-free-search-final-admission-v0.1.md). Original evidence artifacts and operation hashes remain unchanged.

**2026-10-11.** This narrows the earlier $25 basket; it does not repeat the capability inventory. The user confirms that no Azure account exists and permits account/subscription setup. No account was created: signup requires the user's identity, phone and card verification. Paid upgrades, authenticated research requests, resource provisioning and provider execution remain blocked. No Microsoft 365 sandbox, identities or licenses were supplied. Account-setup permission is separate from workload-execution permission.

## Access needed, with current status

| Stage | Exact access required | Current status |
| --- | --- | --- |
| Azure signup | User-owned Microsoft/GitHub identity, India signup country, phone, non-prepaid supported card, eligibility for Azure Free account | No account; user must complete identity/payment verification directly. Never commit card details, tokens or identity documents. |
| Local access inspection | Exported non-secret tenant/subscription IDs, offer type, credit expiry, spending-limit state, Microsoft.Search registration, role assignments, region/SKU availability, Free-slot usage | Not supplied. No CLI account cache, browser session, credentials or subscription-wide resources inspected. |
| Future scoped preflight | Explicit approval for authenticated metadata access to the new sandbox subscription and named research group/service only | Not authorized. No production-resource enumeration. Provider registration and role assignment are mutations requiring separate authorization. |
| Future Search execution | Search Service Contributor for definitions/service management, Search Index Data Contributor for ingestion and Search Index Data Reader for queries, scoped to the research group/service; management deletion access for independent cleanup operator | No assignments or principal IDs. Do not grant subscription-wide Owner to the workbench. Signup ownership stays with the user. |
| Graph Search | Separate work/school M365 sandbox, SharePoint/OneDrive service entitlement, two synthetic users, approved delegated Files.Read.All for driveItem or ExternalItem.Read.All for externalItem | No sandbox supplied. Personal Microsoft sign-in or an Azure subscription does not establish M365 entitlement. |
| Copilot Retrieval | Same isolated tenant; Copilot add-on license for each first-tranche caller; delegated Files.Read.All **and** Sites.Read.All for SharePoint/OneDrive; ExternalItem.Read.All for connector content | License availability unknown. Application-only and personal-account calls are unsupported. No tenant consent performed. |
| Connector writes | App-owned connection/schema/items and separately approved ExternalConnection.ReadWrite.OwnedBy / ExternalItem.ReadWrite.OwnedBy application permissions, connector indexing entitlement/quota | No app, consent or connector quota established. Group operations require their own permission review. |

Use the [Graph query permission table](https://learn.microsoft.com/en-us/graph/api/search-query?view=graph-rest-1.0), [Retrieval permission reference](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/retrieval/copilotroot-retrieval) and [Search RBAC reference](https://learn.microsoft.com/en-us/azure/search/search-security-rbac). These are required permissions, not claims about the user's access. Missing evidence is UNVERIFIED, not proof that an entitlement was denied.

## Regional prices now captured

Anonymous Retail Prices API calls preserved complete responses, query URLs, UTC capture times, meter IDs, units, tier thresholds and effective dates in the [new evidence bundle](execution-prerequisites-20261011/README.md). No subscription prices or discounts were queried. The catalog still uses serviceName `Azure Cognitive Search`, although productName is `Azure AI Search`; filtering only by the newer service name yielded no rows.

| Meter | East US 2, USD | Central India, INR | Japan East, INR |
| --- | --- | --- | --- |
| Free Unit, 1 hour | 0 | 0 | 0 |
| Basic Unit, 1 SU-hour | 0.101 | 12.7666 | 12.7666 |
| Standard S1 Unit, 1 SU-hour | 0.336 | 42.6193 | 42.6193 |
| Agentic Minimum Reasoning, 1K tokens | 0.000022 | 0.0021 | 0.0021 |

These are retail meter observations, not negotiated quotes, tax-inclusive totals, quotas or proof that a service can be created. Distinct semantic query/overage/daily meters are retained without silently choosing one. A Foundry-model catalog query returned 429; a South Central US query timed out. Neither yielded a tariff. Model costs are eliminated from the first basket rather than inferred from outdated example prices. See [public catalog semantics](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices).

East US 2 is no longer the proposed region: the [regional matrix](https://learn.microsoft.com/en-us/azure/search/search-region-support) marks it constrained for new services. Central India supports agentic retrieval generally but lacks the matrix's explicit Free-tier agentic/semantic footnote. **Japan East** has that Free-tier footnote and is the frozen candidate for synthetic data only. India billing country does not require an India deployment region. If India-only processing is required, this proposal remains blocked until Central India Free-tier compatibility is established; no paid or cross-region fallback is automatic.

## Smallest meaningful basket

Propose one **Free** Search service, one index, six short owned synthetic documents with supplied 3-dimensional vectors, one existing-index knowledge source and one stable knowledge base. Run four Search calls (lexical, supplied vector, hybrid, semantic) and two stable `2026-04-01` retrieve calls (one intent and two intents), preserving activity/references and partial status. This tests basic retrieval, interface provenance and direct multi-intent execution. It does not test LLM planning, answer synthesis, per-user ACL trimming or web grounding.

Stable extractive retrieval requires no customer model deployment for this indexed source. The [KB creation guide](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-create-knowledge-base) separates this stable path from preview model planning. Provision no Foundry account/project/deployment, vectorizer, Blob storage, indexer, skillset, diagnostic storage or managed-model identity.

Set `sku.name=free`, `semanticSearch=free`, `knowledgeRetrieval=free` and `disableLocalAuth=true` at creation; use the separate billing controls with data-plane API `2026-04-01`. The [agentic billing guide](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-enable-disable) says Free is available across tiers and rejects paid usage after the monthly allowance. The [semantic billing guide](https://learn.microsoft.com/en-us/azure/search/semantic-how-to-enable-disable) similarly rejects requests after its free allowance. These server-side plans provide the proposed paid-meter fence; client token limits and budgets do not. The pricing-page conflict remains recorded, but there is now specific regional/plan documentation supporting a Free attempt. Only a separately authorized acceptance check can settle it.

## Frozen operations and cleanup

[execution-plan.json](execution-prerequisites-20261011/execution-plan.json) contains **21 operation records / at most 34 HTTP requests**, including setup, bounded readiness GETs, the six queries, object deletions and absence checks. Every body has a canonical SHA-256; [execution-plan.sha256](execution-prerequisites-20261011/execution-plan.sha256) pins the whole proposal. Resource names, endpoint, region and API generations are frozen:

- Group: `rg-pib-atlas-ms-20261011-f0-a7f31c9b`
- Service: `pib-atlas-ms-20261011-f0-a7f31c9b`
- Index/source/KB: `atlas-index-a7f31c9b`, `atlas-source-a7f31c9b`, `atlas-kb-a7f31c9b`
- ARM ID template: `/subscriptions/{subscriptionId}/resourceGroups/rg-pib-atlas-ms-20261011-f0-a7f31c9b/providers/Microsoft.Search/searchServices/pib-atlas-ms-20261011-f0-a7f31c9b`

**Actual immutable Azure IDs cannot exist yet.** tenantId/subscriptionId are null. Once a user-supplied account snapshot is available, bind exact IDs into a new digest and review that revision. Check global name availability with `POST /subscriptions/{subscriptionId}/providers/Microsoft.Search/checkNameAvailability?api-version=2026-03-01-preview`, body `{"name":"pib-atlas-ms-20261011-f0-a7f31c9b","type":"searchServices"}`; no name change or existing-resource reuse is automatic. Confirm no preexisting service at the frozen ID. Preflight, authentication and role setup are outside the 34 experimental requests and need their own approval/count manifest.

Create the group with ARM PUT `2021-04-01`, then service PUT `2026-03-01-preview`; service creation is a long-running operation in the pinned management contract. Poll only the owned service at 30–60-second intervals, maximum ten checks; accept Succeeded/running plus exact Free SKU/billing/auth properties before data calls. A timeout fences further work and requires cleanup, not another creation.

Delete KB, then knowledge source, then index. Confirm each GET returns 404; then DELETE the owned Search service and check its ARM GET for 404, maximum five checks. The [service deletion contract](https://learn.microsoft.com/en-us/rest/api/searchmanagement/services/delete?view=rest-searchmanagement-2025-05-01) documents 200 success / 204 absent; the pinned preview source has the same status set. Do not infer a deletion deadline or physical erasure guarantee from those statuses. An empty resource group may remain unbilled: recursive group deletion is deliberately excluded to protect any unexpected resources. A future empty-group removal requires an explicit owned-resource inventory and separately hashed operation.

## Lifetime and enforceable admission

Planned lifetime is **30 minutes**, not a provider guarantee or minimum billable commitment. The [cost guide](https://learn.microsoft.com/en-us/azure/search/search-sku-manage-costs) describes prorated hourly Dedicated billing and deletion as the way to stop it; it establishes neither a fixed minimum lifetime nor a maximum deletion delay. Dedicated degraded/error services can remain chargeable according to the pinned management schema. Serverless still has paid compute/storage and no established per-request cost cap, so it is excluded. A two-hour Basic run would nominally consume ₹25.5332 before other meters/tax, but deletion delay prevents treating that as a maximum. No paid lifetime experiment is admitted.

Proposed Search/service/model/tool exposure: **₹0**, conditional on exact Free SKU plus both premium plans staying Free, an available Free slot, fresh rate evidence, no external dependencies, no paid network excess and no fallback. Currently authorized and incurred provider exposure remains ₹0. Signup may cause a temporary card verification hold, distinct from service spending. Azure Free credit/spending protection is useful additional protection, but its $200-equivalent credit limit cannot be replaced with a custom ₹0/₹25 limit and excludes some external charges. Never remove it, upgrade to PAYG or buy Marketplace/support services. See [spending-limit scope](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/spending-limit) and [India signup](https://azure.microsoft.com/en-in/pricing/purchase-options/azure-account).

Admission requires all of: bound sandbox IDs; signup offer/expiry and spending protection; Free-slot/region/feature entitlement; exact scoped identity and independent cleanup identity; immutable approved operation/body/rate digest; proof of Free billing properties; and explicit execution approval. Missing evidence, 402/403/409/429, partial ingestion, unexpected meter/model/tool invocation or ambiguous mutation stops the tranche. Cleanup remains separately allowed only after future authorization. No automatic retry, pagination, tier upgrade or region substitution is permitted.

The POC still has no transport or credential loader and always denies dispatch. Its existing funded-lease resource simulation requires a positive reserved lease; that control is preserved. This zero-cost proposal does not bypass it: a runnable zero-cost resource-ownership/lifetime binding requires a separate implementation review before any live runner exists. Local readiness booleans cannot stand in for authenticated evidence.

## Separate experiments and what runs now

**Executable now:** frozen-plan integrity/blocked-admission tests, prior network-denied contract/ledger tests, source hashes, lint, typing and CI. **No live Azure or M365 test is executable now.** Azure account is absent; M365 sandbox/license status is unknown.

Bing needs a separate Foundry/Bing resource/connection and supported model, tool-transaction and token tariffs, exact identity scopes, output-rights disposition and cleanup plan. Its earlier $14/1K transaction observation does not cap hidden tool fan-out. It is excluded from the ₹0 basket.

Graph Search does not require a Copilot add-on solely for ordinary driveItem search, but needs organizational content entitlement and delegated permissions. Copilot Retrieval requires the add-on for the no-extra-Retrieval-charge path; unlicensed PAYG needs tenant licensing, admin billing linkage and per-call charges, and does not cover OneDrive. Azure Free credits do not grant any of these M365 licenses. No M365 purchase, consent or PAYG activation is proposed; validate supplied license snapshots separately. [Retrieval licensing](https://learn.microsoft.com/en-us/microsoft-365/copilot/extensibility/api/ai-services/retrieval/overview).
