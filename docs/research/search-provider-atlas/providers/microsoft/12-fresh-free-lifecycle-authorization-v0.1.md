# Fresh Free-only lifecycle — approval pending

**2026-10-11: prepared, NOT dispatched.** Both previous attempts and their journals remain immutable historical evidence. This proposal has a fresh identity and private binding; neither prior authorization is reusable. No authenticated request, name check, creation or billing change was performed while preparing this proposal.

| Boundary | Proposed exact scope |
| --- | --- |
| Attempt ID | `0e8c45bf79a944d0950b32c86c3e105a` |
| Service | `pib-atlas-ms-f0-0e8c45bf79a944d0950b32c86c3e105a` |
| New resource group | `rg-pib-atlas-ms-f0-0e8c45bf79a944d0950b32c86c3e105a` |
| Region / SKU | Japan East (`japaneast`), Dedicated Free only |
| Premium settings | `semanticSearch=free`, `knowledgeRetrieval=free`, `disableLocalAuth=true` |
| New dispatch authorization | **PENDING explicit user approval**; no approval file exists |
| Resource mutation attempts | One group PUT, one service PUT; no automatic mutation retry |
| Workload | Same six synthetic supplied-vector documents; four Search queries; two stable extractive calls; no model |
| Polling / lifetime | Five ready GETs, three service-absence GETs, three group-absence GETs; 30-minute lease, cleanup immediately after success or failure |
| Request ceiling | 26 operation records, **34 maximum scoped REST requests** including preflight and cleanup |
| Spend / fallback | Free-only nominal US$0; no Basic, Serverless, region/name fallback, paid feature activation or paid dependency |
| Account boundary | Intended sandbox bound privately; spending protection preserved; no PAYG upgrade, tenant/role change or production access |

The new name contains a newly generated 128-bit identifier. It is a candidate intended to be globally unique, **not a verified availability claim**. After approval, GET the exact new ARM group and service paths and require 404 before any creation; any existing resource, unknown absence, capacity failure, name rejection or other create error stops this attempt. ARM absence does not guarantee global name acceptance, as the historical result demonstrates.

The [pinned plan](fresh-lifecycle-20261011/fresh-plan.json), [canonical digest](fresh-lifecycle-20261011/fresh-plan.sha256), [pending attempt record](fresh-lifecycle-20261011/fresh-attempt.json) and [byte manifest](fresh-lifecycle-20261011/manifest.json) are reviewable offline. Plan SHA-256: `a066d113cfa1831df3fb6f8a26c57dac625b2237554bfb3903b4f5686e5a5017`. The derivation changes only group/service targets and bounded polling/cleanup; all ten data-plane request bodies and their hashes are identical to the original six-document experiment. The original frozen plan is not edited.

PR #66's persistent controls require a separate approval record bound to the new attempt, private authorization digest, bound-plan digest and adapter bytes. It must be created only after the user's new approval, with a new fixed lease expiry. The record cannot renew/change after durable admission. Pending proposals cannot authenticate or start the independent cleanup process. A private directory identity prevents copying an approval to another run. Historical journals, floors and authorization files are hash-checked without rewriting them.

After approval, start and authenticate the separate cleanup process before creation; persist every request intent before dispatch; accept only the pinned Free response identity/settings and `Japan East`/`japaneast` region equivalence. Wait for running readiness before indexing. Inspect all six ingestion outcomes. A failed or unsupported request is evidence and a stop condition, not permission for an add-on, alternate API or role grant. No paid retry, OAuth credential logging, model, Bing, M365, storage or enrichment is admitted.

Cleanup deletes only children with owned creation intent, then the service, requiring GET 404. For this fresh lifecycle only, list the newly owned group and require an empty complete inventory before its DELETE; reconcile group GET 404. If any unexpected resource exists, group deletion is denied. No old group or deployment is modified. Bounded reconciliation is not a physical deletion/name-release guarantee; unfinished cleanup remains a reported blocker. Response JSON, headers and original wire bytes are retained privately, with sanitized public execution evidence added only after actual dispatch. Account identifiers, credit balances and card details stay private.

The new proposal uses a zero-cost ledger rather than reusing or refunding the historical US$5 reservation. Preparing this record does not authorize execution. Keep PRs #65/#66 open and unmerged; obtain approval for the exact new attempt before any provider dispatch.
