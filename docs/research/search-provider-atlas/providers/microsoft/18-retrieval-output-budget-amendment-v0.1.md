# Exact stable retrieval amendment, pending scoped approval

The authorized run in [report 17](17-authorized-search-results-v0.1.md) resolved document-upload authorization and verified all four Search query modes, source/KB acceptance and full role/resource cleanup. Retrieval was rejected solely with the observed max-output-size validation message. To finish the two-call extraction basket, amend **only `maxOutputSizeInTokens` from 1000 to 6000 in both retrieve bodies**, retaining stable `2026-04-01`, explicit semantic intents, `includeActivity=true`, and the second call's 20-second runtime cap. Six documents, all four Search bodies and source/KB configuration remain unchanged.

The [official retrieval guide](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-retrieve) distinguishes stable `maxOutputSizeInTokens` from preview `maxOutputSize` and includes a 6000-token example. [Service limits](https://learn.microsoft.com/en-us/azure/search/search-limits-quotas-capacity) document runtime minimum 10 seconds, default 90, maximum 600; the retained 20-second cap is within that documented range. Neither source proves this new request's real acceptance; that remains an execution question. This is a token output budget, not bytes or a model deployment, and no planner/synthesis model is configured.

| Boundary | New exact pending proposal |
| --- | --- |
| Attempt | `ea2d949a4dc74394ad9a4a932d7074cf` |
| New service | `pib-atlas-ms-f0-ea2d949a4dc74394ad9a4a932d7074cf` |
| New group | `rg-pib-atlas-ms-f0-ea2d949a4dc74394ad9a4a932d7074cf` |
| Temporary assignment | `fa501538-d72d-4227-9ffc-deeacd01db6d` |
| Assignee / role | Same exact privately verified CLI User; Search Index Data Contributor `8ebe5a00-799e-43f5-93ac-243d3dce84a7` |
| Scope | Only this fresh Search service; no subscription/group-wide grant |
| Workload amendment | Two `maxOutputSizeInTokens` values: 1000 → **6000**; all other workload bodies unchanged |
| Creation / tier | One new Japan East Dedicated Free attempt after GET 404 checks; no retry/fallback/upgrade |
| Premium / dependencies | Free semantic/retrieval, key auth disabled; no model, Bing, M365, storage or enrichment |
| Requests / lease | 41 maximum scoped lifecycle requests; fixed 30 minutes; fixed 300-second role propagation wait |
| Spend / cleanup | Nominal US$0 within US$5 target; delete KB/source/index, exact grant, service and verified-empty owned group; GET 404 reconciliation |

[The new plan](retrieval-revision-20261011/retrieval-plan.json), [digest](retrieval-revision-20261011/retrieval-plan.sha256), [attempt](retrieval-revision-20261011/retrieval-attempt.json) and [manifest](retrieval-revision-20261011/manifest.json) are independent snapshots. The old role/fresh/original plans, response bundles and journals are not edited. The new runtime requires both new scoped-role approval and explicit retrieval-revision approval, privately bound to exact account/principal, resource IDs, adapter/dependency bytes and lease. All previous resources/grants are absent, so none is reused and no overlapping service is admitted.

No new Azure call has run for this proposal. The changed grant target requires explicit user approval under step 3; the frozen-body amendment also requires explicit approval rather than silently replaying the rejected call. This is the next concrete operation proposal following a real parameter blocker, not a broad readiness review.
