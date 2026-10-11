# Trial-funded Search proposal

Historical proposal/admission snapshot. [The current execution report](11-search-execution-results-v0.1.md) supersedes its earlier no-provisioning/no-transport status; original frozen artifacts remain unchanged.

**2026-10-11.** The user expressly approves Azure paid resources funded by trial credit and selects a **US$5 operational target**. This supersedes the earlier zero-cost restriction for this separate proposal. No PAYG upgrade, subscription purchase, model deployment, Bing, Microsoft 365, enrichment, Marketplace purchase or production access is authorized. No resources have been provisioned. This remains **NO-GO for dispatch** until the remaining prerequisites and live integration review are complete.

## Billing policy now established

DISCOVERED through authorized read-only Azure Portal Resource Explorer: the intended subscription has `state=Enabled`, `subscriptionPolicies.quotaId=FreeTrial_2014-09-01`, `subscriptionPolicies.spendingLimit=On`. The Portal GET was `https://management.azure.com/subscriptions?api-version=2021-04-01`; its visible response contained only the intended subscription. Account identifiers/credit balance stay private. No token or payment credential was inspected and no resource mutation was submitted. The older spending-limit removal blade's authorization error is superseded by these policy fields.

The user registered Microsoft.Search and a read-only refresh confirmed Registered. Exact trial-credit expiry remains UNVERIFIED. [Free account policy](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/spending-limit) protects most spending up to the account's credit amount; it is not a US$5 custom limit. [Upgrade](https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/upgrade-azure-subscription) remains an explicit action and is excluded. Never claim the credit banner alone establishes these policies.

The unsubmitted Japan East pricing palette currently offers selectable Dedicated Free and Basic to this subscription. The agent left resource group/name blank, closed the palette/form without applying a tier or submitting creation, and confirmed zero Search services. This resolves current UI selection eligibility, while actual allocation and premium-feature acceptance remain unverified. The original Free option can still be preferred; Basic is a separate approved proposal, never automatic fallback.

## Exact candidate and cost admission

Keep the [original Free proposal](execution-prerequisites-20261011/execution-plan.json) and its offline controls unchanged. The separate [Basic proposal](trial-funded-20261011/execution-plan.json) freezes 21 operations / at most 34 experimental requests, a different `b0` group/service name, Japan East, one Basic Search Unit (`replicaCount=1`, `partitionCount=1`), `semanticSearch=free`, `knowledgeRetrieval=free`, `disableLocalAuth=true`. It preserves six synthetic supplied-vector documents, four Search queries, two stable extractive retrieval calls and explicit object/service DELETE plus GET-404 reconciliation. No automatic tier, capacity, region or name fallback is allowed.

Anonymous [Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices) discovery is captured in [the complete USD response](trial-funded-20261011/japaneast-usd-retail.json) and [capture metadata/hash](trial-funded-20261011/retail-capture.json), with no continuation page. Japan East Basic Unit is **US$0.133 per SU-hour**, effective 2019-07-01; the prior INR catalog observes **INR12.7666 per SU-hour**. These are public retail observations, not the subscription's negotiated/conversion/tax quote. Basic is only the smallest paid candidate; public regional support does not promise allocation.

| Estimate/control | Proposal |
| --- | --- |
| Useful run | 30 minutes; nominal Basic capacity cost US$0.0665 |
| Cleanup allowance | Reserve 90 additional minutes operationally; two-hour total nominal US$0.266 |
| Local budget admission | Reserve the complete US$5 target durably before any future creation; retain it on failure/ambiguity |
| Premium meters | Both plans Free; reject unexpected Standard settings/paid dependencies before data operations |
| Provider hard US$5 cap | **Not established**; Azure does not offer a custom US$5 subscription spending limit |
| Resource deletion deadline | **Not established**; bounded GET checks do not guarantee termination/physical erasure |
| Larger billing backstop | Verified credit-sized Azure spending limit, not the US$5 target; no upgrade or external-charge product is admitted |

US$5 nominally covers about 37.6 SU-hours at the catalog capacity rate, but that arithmetic is not permission for a long-lived service or a worst-case bill. [Dedicated cost guidance](https://learn.microsoft.com/en-us/azure/search/search-sku-manage-costs) describes hourly prorating and deletion to stop billing; it supplies no maximum deletion delay. A service left after failed cleanup can continue consuming trial credit beyond US$5. **A hard maximum trial-credit exposure of US$5 cannot currently be guaranteed.** The operational target and account-credit backstop must remain distinct. No out-of-pocket or tax guarantee is inferred from public retail prices.

## Offline readiness and next authorization boundary

PR #66 adds a separately pinned Basic plan and private binding; the Free admission validator rejects it. The existing positive funded-lease ledger reserves all US$5, preserves ownership, fences ambiguity/expiry and retains holds during cleanup. The original zero-cost lifecycle and all historical evidence remain unchanged. No transport, credential loader, Azure SDK/CLI/MCP client or model dependency is introduced.

Before dispatch: establish exact trial-credit expiry and account-specific pricing disposition; verify exact frozen name/target absence, current Basic allocation, scoped Search management/data roles and independent cleanup access; review live request/response validation including six ingestion outcomes; refresh tariff/policy evidence; and review the private plan digest and cleanup recovery scope. Metadata/name checks and any new role grants are separate from the 34 experimental requests and require their own reviewed manifest. Do not use subscription-wide Owner as an implicit data-plane grant. The user's spending approval is recorded; it does not resolve technical prerequisites or prove a hard US$5 cap.

Current executable work is network-denied proposal/contract/budget/recovery validation. No provisioning, data-plane calls or billing changes occurred. Keep PRs #65/#66 open and unmerged; no production PII change.
