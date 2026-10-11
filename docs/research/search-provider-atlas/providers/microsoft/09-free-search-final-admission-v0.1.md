# Free Search final admission

Historical proposal/admission snapshot. [The current execution report](11-search-execution-results-v0.1.md) supersedes its earlier no-provisioning/no-transport status; original frozen artifacts remain unchanged.

The Free-only proposal remains immutable. The user subsequently authorized trial-credit-funded paid resources with a US$5 operational target; see [the separate trial-funded proposal](10-trial-funded-search-proposal-v0.1.md). This is a scope revision, not automatic fallback or a PAYG upgrade.

**2026-10-11: NO-GO for cloud execution.** This supersedes the account-absent status in [08](08-execution-readiness-and-zero-cost-proposal-v0.1.md). The user completed Azure Free signup and authorized read-only Portal inspection and offline readiness engineering. The user subsequently registered Microsoft.Search; the agent verified Registered read-only. Further provider registration, resource creation, role changes, Search queries, paid APIs and upgrades remain unauthorized. PRs #65/#66 remain open drafts. No production PII change is proposed.

## Evidence and remaining prerequisites

Account metadata was DISCOVERED through the authenticated Portal UI in the expressly supplied new sandbox. That is not EXECUTED Search/retrieval evidence. Tenant/subscription IDs and the bound operation URLs are stored only in a private local file outside Git. Account identity, credits, billing identifiers and card information are excluded from this public dossier. No token, password, payment method or CLI credential cache was read. No account screenshot was captured.

| Admission fact | Evidence | Decision |
| --- | --- | --- |
| Intended account exists and is active | DISCOVERED: intended subscription overview; signup is complete | Private account binding completed; this does not grant execution |
| Exact offer | DISCOVERED: read-only Portal Resource Explorer returns subscriptionPolicies.quotaId = FreeTrial_2014-09-01 and state = Enabled | Resolved; generic Azure Plan labels were insufficient |
| Spending protection | DISCOVERED: same authoritative subscription policy returns spendingLimit = On | Resolved through metadata; earlier removal-control denial did not establish state |
| Trial expiry | UNVERIFIED: no exact trial-credit expiry found in inspected views | Annual free-services expiry is a different entitlement; never substitute it |
| Auto-upgrade | DOC: Free account requires explicit PAYG upgrade; Portal exposes that action | No upgrade was selected; account-specific policy remains unverified |
| Existing workload exposure | DISCOVERED: no resources or resource-emitted usage in intended subscription | No production inventory inspected; not proof of final invoice settlement |
| Search provider registration | DISCOVERED: initially NotRegistered; user then registered it and refreshed Portal now shows Registered, RegistrationRequired | Prerequisite resolved by the user; the agent submitted no registration |
| Japan East Free support | DOC: region matrix explicitly marks Free-tier agentic retrieval and semantic ranker | Eligible candidate; not an allocation guarantee |
| Subscription Free selection | DISCOVERED: after user registration, the unsubmitted Portal form offers selectable Dedicated Free and Basic for Japan East; Search inventory is empty | Current selection eligibility observed; allocation is not reserved or accepted |
| Search data-plane roles and independent cleanup identity | UNVERIFIED | Subscription Owner does not substitute for scoped Search data roles |

The [spending-limit documentation](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/spending-limit) says new Free accounts normally have credit-sized limits, which are not custom zero-cost limits and do not protect every external charge. Its documented direct Portal view was inspected without submitting a change. The [upgrade documentation](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/upgrade-azure-subscription) requires an explicit upgrade; no automatic upgrade is part of this plan. Absence of an offer or expiry field is an evidence gap, not proof of a paid conversion.

## Free service and features

The [current regional matrix](https://learn.microsoft.com/en-us/azure/search/search-region-support) identifies Japan East with the Free-tier agentic/semantic footnote and does not mark it as constrained. Other listed high-demand regions are constrained. Capacity can change; provider location metadata is not a SKU reservation. Do not open a creation wizard to infer capacity if it could register the provider automatically.

After the user completed provider registration, the agent inspected the Portal form with resource group/name blank, selected Japan East locally, and opened only the pricing palette. Both Dedicated Free and Basic were selectable. No tier was applied, no Review + create or final Create was submitted, and both panes were closed. The service list still showed zero services. This is DISCOVERED selection availability, not successful provisioning or Free-premium acceptance.

“Dedicated Free” means the Free SKU under the Dedicated pricing-model family. It does not mean physically dedicated infrastructure: [tier documentation](https://learn.microsoft.com/en-us/azure/search/search-sku-tier) describes shared tenant resources, no scaling, one Free service per subscription and possible inactivity deletion. Firewall/private endpoint and outbound managed identity are unavailable on Free. Synthetic content and Entra authentication remain mandatory.

Stable `2026-04-01` existing-index knowledge-source retrieval is extractive and does not support an LLM; the [KB guide](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-create-knowledge-base) reserves non-web LLM planning for preview APIs. Supplied vectors remove embedding calls. Lexical, vector, hybrid and semantic queries use the one synthetic index. The [retrieval](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-enable-disable) and [semantic](https://learn.microsoft.com/en-us/azure/search/semantic-how-to-enable-disable) billing guides document separate Free allowances with rejection on exhaustion. Exact returned Free properties must still be checked before ingestion/querying. No Standard activation is proposed.

No Foundry model, Bing, M365, storage, indexer, skillset, vectorizer, enrichment, diagnostic destination, support purchase or Marketplace dependency is permitted. Proposed incremental experimental exposure is INR 0, conditional on these server-side Free settings. Trial credits do not authorize paid tiers. Signup verification is outside this experiment; its financial details remain private.

## Immutable experiment and reconciliation

The existing [canonical 21-operation plan](execution-prerequisites-20261011/execution-plan.json) and its hashes are unchanged. The private binding substitutes only tenant/subscription IDs, resolves the exact service ARM ID and URLs, and pins the complete bound plan with another canonical SHA-256. Public IDs stay null. Binding drift is rejected even if someone recalculates a changed plan's hash.

| Stage | Operation IDs | Maximum requests |
| --- | --- | --- |
| Creation/readiness | create-rg, create-service, verify-service | 12 (including ten bounded GETs) |
| Index/ingestion | create-index, upload-six | 2 |
| Search | query-lexical, query-vector, query-hybrid, query-semantic | 4 |
| Indexed knowledge retrieval | create-source, create-kb, retrieve-one, retrieve-two | 4 |
| Object cleanup | delete/check-absent knowledgebases, knowledgesources, indexes | 6 |
| Service cleanup | delete-service, check-service-absent | 6 (including five bounded GETs) |
| **Total** | **21 operation records** | **34** |

Six owned synthetic documents and four Search/two stable retrieve requests remain fixed. Creation admits only exact `sku.name=free`, `semanticSearch=free`, `knowledgeRetrieval=free`, `disableLocalAuth=true`, Japan East and the frozen resource ID. Basic, Standard, Serverless, additional fields/resources, paid dependencies, region changes and retries of mutations/queries are rejected. Thirty minutes is a client lease target, not a provider deletion guarantee.

PR #66 adds a separate zero-cost ownership/lifetime rehearsal using the existing durable lock, fsync, hash chain and rollback floor. Positive funded-lease controls are unchanged. Creation intent persists before simulated dispatch; a lost response prohibits re-creation and data calls. Expiry/failure/partial retrieval fences further experimentation but permits exact owned cleanup. A lost DELETE response reconciles through bounded GETs. Only service GET 404 closes ownership; DELETE success alone does not. Missing absence after the allowance leaves cleanup unresolved, requiring a separately approved recovery tranche; there is no automatic budget reset, second service or name replacement. Physical erasure and deletion latency remain UNVERIFIED.

The rehearsal contains no transport. Even all-true local readiness assertions return NO-GO. Future live integration still requires reviewed authentication, authoritative response validation, per-document ingestion result checks, independent cleanup access, and provider acceptance evidence. Offline lifecycle tests are not semantic or cloud execution evidence.

## Separately scoped next steps

1. Preserve the verified FreeTrial_2014-09-01 / spendingLimit On policy. Establish exact credit expiry through the billing administrator's read-only view or approved sandbox metadata export. Do not remove a limit or change billing.
2. Review a separate read-only preflight and role manifest. [Provider guidance](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/resource-providers-and-types) requires registration and notes it can add a provider application. The user has completed that prerequisite; do not repeat `POST .../providers/Microsoft.Search/register`. A future separately bounded `GET https://management.azure.com/subscriptions/{subscriptionId}/providers/Microsoft.Search?api-version=2021-04-01` can confirm it remains registered. This is outside the 34-request experiment and cannot trigger automatic role grants. Registration alone creates no Search service and proves no regional capacity.
3. Establish global-name availability, absence at the exact owned target, Free-slot entitlement, current regional catalog and scoped Search Service Contributor / Search Index Data Contributor / Search Index Data Reader plus independent cleanup authority. Name/metadata checks need their own frozen preflight allowance. No changes to existing tenant permissions are implied.
4. Only after resolved billing gates and separately reviewed live integration, request authorization for the private bound plan, its cleanup/recovery scope and conditional Free-capacity acceptance. Allocation may remain uncertain until an expressly authorized Free-only create is accepted; failure aborts without fallback. Do not claim guaranteed capacity beforehand.

**Executable now:** offline contracts, pinned-plan/private-binding validation and durable lifecycle simulations. **Not executable now:** registration, provisioning, ingestion or live queries. No Microsoft 365 entitlement or Bing billing permission is included. Keep both PRs open and unmerged.
