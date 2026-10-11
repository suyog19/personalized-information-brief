# Azure Search execution results — 2026-10-11

**Actual management execution; six-document Search/retrieval verification remains incomplete.** The user authorized Japan East Free first, capacity-only Basic fallback funded by at most US$5 trial credit, and immediate cleanup. The subscription's previously observed FreeTrial offer, spending limit On and Microsoft.Search registration were preserved. No PAYG upgrade, role grant, Foundry/model, Bing, M365, storage, enrichment or production operation occurred. Unknown credit expiry was not a gate.

## Observed operations

The isolated PR #66 adapter authenticated through normal Azure CLI sign-in. It persisted request intent before dispatch using the existing exclusive lock, fsync, hash chain and history floor. A separate process authenticated for management cleanup before creation. Private immutable account bindings, exact ARM IDs, authorization manifests and journals remain outside Git. The [manifest](execution-20261011/manifest.json) and [initial](execution-20261011/initial.json)/[recovery](execution-20261011/recovery.json) captures retain sanitized actual requests and provider response fields, timestamps, request IDs and original wire hashes. Raw wire byte buffers were **not persisted**; the captures must not be described as verbatim wire-byte archives.

| Invocation | Actual result | Evidence and implication |
| --- | --- | --- |
| Target group/service GET before first creation | Both 404 | EXECUTED target absence; no existing deployment overwritten |
| Create owned group | 201 | EXECUTED, Japan East, research tags |
| Create Search, `sku=free`, both premium plans Free, local auth disabled | 201 | EXECUTED accepted Free creation; not proof of a ready service |
| Service GET | 200; `location="Japan East"`, `provisioningState="Provisioning"`, `status="provisioning"` | Free SKU and both Free premium settings returned; running readiness never established |
| Initial independent cleanup | DELETE 200, GET 404 | EXECUTED logical ARM absence |
| Explicitly approved additional Free-only lifecycle | Owned group GET 200; service GET 404; create PUT 400 | EXECUTED `ServiceNameUnavailable` despite ARM absence |
| Recovery independent cleanup | DELETE 204, GET 404 | EXECUTED absence reconciliation; no successful second allocation |
| Final inventory of only the owned group | 200, `value=[]`, no nextLink | EXECUTED zero contained resources; empty unbilled group retained |

The initial adapter expected the canonical region code `japaneast` but ARM returned the display label `Japan East`. **This was an agent implementation error**, not a Microsoft permission, capacity or billing failure. The adapter fenced work and cleaned up before indexing. A regression now accepts exactly those two equivalent labels and still rejects other regions. The user then explicitly approved one additional Free-only lifecycle using the same name and frozen document basket; its separate journal retains the original request history/reservation. No Basic fallback was permitted in that recovery.

The second PUT returned: `ServiceNameUnavailable`, with a message that the name is already in use or another provisioning request is still in progress. This is an actual creation blocker, **not a Free-capacity-unavailable response**. The original authorization did not permit name/region changes or automatic create retries. Work stopped at this error. The data-plane name-release/physical-deletion state is INCONCLUSIVE: ARM GET 404 proves logical absence, but does not guarantee immediate global name reuse. No fixed release delay is inferred.

## Workload, spending and cleanup

**13 scoped ARM requests:** seven initial experimental requests, five recovery experimental requests and one final owned-group inventory audit; below the combined 34-request allowance. There were **zero documents uploaded, zero indexes/sources/knowledge bases created, zero Search queries and zero retrieval calls**. The four Search/two stable extractive calls are still the frozen intended workload, not observed outcomes. OAuth/sign-in and CLI subscription discovery were not instrumented and are not included in this experimental request count; no authentication call is represented as Search capability evidence.

Only Free creation was accepted. No Basic Search Unit or billable dependency ran. **Nominal Search infrastructure cost: US$0.** The post-cleanup Portal displayed `$200 in credits remaining` (a rounded banner, not an itemized invoice). Actual posted invoice/usage settlement remains UNVERIFIED. The earlier user-reported ₹2 signup card-verification debit is separate from this Search experiment; refund status remains unverified and no payment credentials were inspected. A US$5 durable reservation remains retained for the original authorization; the Free recovery adds no reservation or paid exposure. It is not a reported charge.

Both service DELETEs were followed by GET 404. Final group inventory contains zero resources. There are no experiment-created child resources to delete. The empty owned group was retained because recursive resource-group deletion is excluded from the frozen plan. No subscription protection was altered. These observations do not establish a general physical-erasure/deletion-delay guarantee.

## Remaining capability gaps and next execution boundary

Free creation and Free billing-property acceptance now have EXECUTED management evidence. Running readiness, synthetic ingestion, lexical/vector/hybrid/semantic responses, stable knowledge-source/base acceptance, extractive activity/citation output, scoped data-plane roles and Free feature entitlement remain UNVERIFIED. The six-document experiment produced no retrieval-quality evidence. Basic allocation and billing were not tested. Bing/M365/model experiments remain separately scoped.

Both approved Free creation attempts are exhausted. Do not silently rerun, switch names, use keys, grant roles or provision Basic. A subsequent lifecycle requires an explicitly approved attempt/name policy after the `ServiceNameUnavailable` observation; the corrected adapter is not a new authorization. Keep PRs #65/#66 open and unmerged. Production PII remains untouched.

Run `python docs/research/search-provider-atlas/providers/microsoft/verify_execution.py` for public evidence integrity. Original source, Free-plan and Basic-plan hashes remain unchanged.
