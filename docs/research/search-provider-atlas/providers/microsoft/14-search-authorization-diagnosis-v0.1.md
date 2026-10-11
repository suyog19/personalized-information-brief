# Search upload authorization diagnosis and scoped repair

**2026-10-11.** Two new read-only ARM requests diagnosed authorization for the intended sandbox principal. No new resource, role assignment or billing change has been submitted. The prior upload token was not retained and the service was deleted; this diagnosis cannot retroactively identify the exact claims or effective service roles at the time of that 403.

## Actual diagnosis

Normal Azure CLI acquisition returned Search audience `https://search.azure.com/` and ARM audience `https://management.azure.com/`. Both token claim projections have the same exact `oid` and intended `tid`, retained privately. The direct inherited Owner assignment's principal ID equals that `oid` and its principal type is **User**. Token bytes were neither persisted nor printed. This is a decoded claim projection from normal credential acquisition, not independent JWT signature validation; future requests must pass matching principal/tenant/audience and unexpired-token gates before dispatch.

The subscription-scope role lookup used `api-version=2022-04-01` and `$filter=atScope() and assignedTo('{principalId}')`. It returned 200, one Owner assignment and no pagination. `assignedTo` includes transitive group assignments according to [Microsoft's REST filter documentation](https://learn.microsoft.com/en-us/azure/role-based-access-control/role-assignments-list-rest). **No inherited Search Index Data Contributor assignment was returned.** Lookup at the deleted historical service scope returned 404; historical service-specific roles remain unverified. No production resource or unrelated principal was inspected.

The preserved ready-service response confirms `disableLocalAuth=true`, `authOptions=null`, Free SKU, Free semantic/retrieval settings and the corrected Japan East label. Microsoft documents `disableLocalAuth=true` as role-only authentication; no API-key listing or auth-setting change is proposed. See [authentication configuration](https://learn.microsoft.com/en-us/azure/search/search-security-enable-roles). The old 403 remains **INCONCLUSIVE** as a retrospective cause; the current principal has no observed inherited document-write role. [Search RBAC documentation](https://learn.microsoft.com/en-us/azure/search/search-security-rbac) documents Search Index Data Contributor for direct upload, querying and knowledge retrieval.

[Sanitized diagnostic contracts](authorization-repair-20261011/diagnostic.json) include both read-only request/response projections and original wire hashes. Exact principal, tenant and subscription identifiers and original wire bytes remain private. These two diagnostic calls have their own records and do not alter any historical lifecycle journal.

## Exact proposed assignment, pending explicit approval

| Item | Frozen proposal |
| --- | --- |
| Fresh attempt | `9ed0bb4ee2644164ac1129eb4ccb9d5d` |
| Dedicated Free service | `pib-atlas-ms-f0-9ed0bb4ee2644164ac1129eb4ccb9d5d` |
| New group | `rg-pib-atlas-ms-f0-9ed0bb4ee2644164ac1129eb4ccb9d5d` |
| Assignee | Exact verified CLI User `oid`, privately bound; not a group/application/new identity |
| Built-in role | Search Index Data Contributor, `8ebe5a00-799e-43f5-93ac-243d3dce84a7` |
| Assignment name | `04cd3436-d622-4ca6-93e3-112361725830` |
| Scope | Only this service's ARM resource ID, never subscription/group scope |
| Permission mutation | One assignment PUT after exact service readiness and missing-role/assignment-absence checks; no retry |
| Propagation | One fixed 300-second wait; refresh token and inspect effective roles once before upload |
| Removal | Exact assignment DELETE and GET 404; independent child/service/group cleanup |
| Resource / billing | Japan East Dedicated Free, Free semantic/retrieval, key auth disabled; no Basic or paid fallback/upgrade |
| Basket / lease | Original six documents, four Search calls, two stable extractive calls unchanged; 30-minute fixed lease |
| Requests / cost | 33 operation records, at most **41 lifecycle REST requests**, plus two already completed diagnostic GETs; nominal US$0, within existing US$5 operational target |

The fresh service must exist for a service-scoped assignment to be applied. Approval will permit creation of this one already requested Free lifecycle, then this exact grant; it does not grant permissions in advance at a broader scope. New group/service GET 404 checks precede one creation attempt. The service-level `atScope()/assignedTo` lookup is repeated before the grant and once after propagation. Only a response matching the pinned principal, role, assignment name and exact service scope is accepted. Unexpected existing roles/assignment, incomplete lookup, creation failure or unsupported feature stops execution and triggers cleanup.

The exact public request template is:

```http
PUT https://management.azure.com/subscriptions/{subscriptionId}/resourceGroups/rg-pib-atlas-ms-f0-9ed0bb4ee2644164ac1129eb4ccb9d5d/providers/Microsoft.Search/searchServices/pib-atlas-ms-f0-9ed0bb4ee2644164ac1129eb4ccb9d5d/providers/Microsoft.Authorization/roleAssignments/04cd3436-d622-4ca6-93e3-112361725830?api-version=2022-04-01
Content-Type: application/json

{
  "properties": {
    "principalId": "{principalId}",
    "principalType": "User",
    "roleDefinitionId": "/subscriptions/{subscriptionId}/providers/Microsoft.Authorization/roleDefinitions/8ebe5a00-799e-43f5-93ac-243d3dce84a7",
    "description": "Temporary synthetic Atlas experiment; delete during cleanup"
  }
}
```

DELETE/GET use the identical assignment URI. No subscription-wide grant, permanent principal, API key, paid feature or M365 consent is included. All workload bodies remain identical; the seven added operations are the two effective-role GETs, assignment preflight GET, PUT, verification GET, DELETE and absence GET. Bounded service/group polling remains unchanged. The workbench reserves 17 requests for cleanup; child or role cleanup failures cannot prevent service deletion, and group deletion requires confirmed role/service absence and an empty complete inventory.

[Plan](authorization-repair-20261011/role-plan.json), [attempt](authorization-repair-20261011/role-attempt.json), [digest](authorization-repair-20261011/role-plan.sha256) and [manifest](authorization-repair-20261011/manifest.json) are frozen pending records. No approval file exists. The runtime binds private account/principal IDs, adapter and dependency bytes, request bodies and fixed lease; missing separate scoped-role approval blocks authentication and mutations. All previous plans, approvals and journals are preserved. No new execution result is claimed.
