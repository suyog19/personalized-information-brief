# Fresh Free Search execution: upload denied, cleanup verified

**2026-10-11, EXECUTED.** The user approved the exact new attempt `0e8c45bf79a944d0950b32c86c3e105a` with “Approve this one Free-only lifecycle”. The immutable pending proposal in [report 12](12-fresh-free-lifecycle-authorization-v0.1.md) is a historical preparation snapshot; [approval attestation](fresh-execution-20261011/approval-attestation.json) records the subsequent approval and consumed authorization. Neither historical lifecycle was replayed or edited.

The fresh service `pib-atlas-ms-f0-0e8c45bf79a944d0950b32c86c3e105a` and its dedicated group passed exact ARM GET 404 absence checks. One Free service PUT was accepted in Japan East. The service reached `Succeeded` / `running`, and index creation succeeded. Uploading the six synthetic documents returned **403 with an empty response body**, so execution stopped at that material blocker. No four-query Search basket or two-call extractive retrieval basket ran. There are zero confirmed accepted documents; no ingestion outcomes or indexed-document count were returned or separately inspected.

| Actual operation | Observed response |
| --- | --- |
| New group and service absence checks | GET 404 each |
| Create dedicated new group | PUT 201 |
| Create Dedicated Free Search service | PUT 201 |
| Bounded readiness checks | GET 200 provisioning, then GET 200 `Succeeded` / `running` |
| Create frozen synthetic vector/semantic index | PUT 201 |
| Upload exactly six frozen documents | POST 403, zero response bytes, no per-document results |
| Delete index and reconcile | DELETE 204; GET 404 |
| Delete service and reconcile | DELETE 200; GET 404 |
| Inspect newly owned group inventory | GET 200, `value=[]`, no pagination |
| Delete empty group and reconcile | DELETE 202; GET 200 deleting; GET 404 |

The 16 scoped REST requests ran from **11:54:34 to 11:55:58 IST**, within the fixed 30-minute lease and 34-request admission ceiling. Repeated readiness/deletion GETs were bounded reconciliation, not creation/upload retries. The independent cleanup process completed, and the durable journal records both service and group absence. Existing groups and deployments were untouched.

## Contract and provenance evidence

[Execution records](fresh-execution-20261011/execution.json) preserve all 16 request methods, API versions, exact frozen bodies, response statuses, JSON fields, relevant headers, UTC timestamps, original wire lengths and SHA-256 hashes. Subscription/tenant identifiers and account actors are redacted; a signed asynchronous Location URL query is omitted. Exact identifiers, original response byte buffers, the approval, pinned adapter snapshot and durable journal remain outside Git. [The byte manifest](fresh-execution-20261011/manifest.json) covers the sanitized artifacts; it does not pretend their bytes equal the original private wire responses. `python verify_fresh_execution.py` verifies the public projection offline against the frozen operation basket and cleanup assertions.

The ready service reports Free SKU, `semanticSearch=free`, `knowledgeRetrieval=free` and `disableLocalAuth=true`. The adapter accepted the equivalent returned location label `Japan East` without weakening the `japaneast` request restriction. Successful index creation is actual data-plane setup acceptance, including the supplied-vector and semantic configuration schema. It is **not** successful indexing, semantic ranking, vector/hybrid querying, knowledge-source/KB acceptance or extractive retrieval evidence. No source or knowledge base was created before ingestion failed.

## Permission blocker and remaining gaps

**INCONCLUSIVE cause:** 403 contained no diagnostic body. The previously observed subscription Owner role and accepted index creation do not prove effective document-write permissions. Microsoft documents that direct document upload needs **Search Index Data Contributor**, whereas Owner/Contributor can manage objects but cannot directly upload documents outside the portal import wizard. Missing effective data-role authorization is consistent with this outcome, but role absence, scope, propagation and the precise cause were not verified in this lifecycle. See [Microsoft Search RBAC documentation](https://learn.microsoft.com/en-us/azure/search/search-security-rbac).

No role assignment, API-key access, alternate authentication, paid feature activation or request retry was attempted. Any future lifecycle must be separately authorized, verify an effective narrowly scoped data role, and use a new reviewed admission record. The consumed approval cannot authorize another create. Free acceptance proves allocation for this particular lifecycle, not future regional capacity or retained capacity. The six-document ingestion and all four Search/two stable retrieval results remain **UNVERIFIED**; the originally supplied source and offline fixture evidence is preserved.

## Spending and cleanup

**Nominal Search cost: US$0.** Only Dedicated Free with Free premium settings was created. No Basic/Standard/Serverless fallback, model deployment, Foundry/Bing/M365 call, storage, paid enrichment or subscription upgrade occurred. No spending-protection change was submitted. The original US$5 trial-funded proposal was not used by this fresh zero-ceiling admission.

After cleanup, the refreshed Portal credit banner was inspected read-only and recorded privately. Account credit amounts and account identifiers are excluded from this public dossier. Rounded credit display is not an invoice: posted usage and final charges remain **UNVERIFIED**, with no paid dependency or residual experiment resource observed. Resource-level cleanup is verified by index/service/group GET 404 and complete empty group inventory before deletion; this does not claim undocumented physical retention or immediate global name release guarantees.

PRs #65 and #66 remain draft, open and unmerged. This attempt is finished at a real ingestion permission blocker, with cleanup complete; it grants no further execution or permission-change authority.
