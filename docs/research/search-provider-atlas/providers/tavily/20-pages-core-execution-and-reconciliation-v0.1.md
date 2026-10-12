# Verified Pages fixture and remaining Core execution

2026-10-10 UTC. Owner publication approval received; no additional spending approval
was requested. The fixture is live at
https://tavily-atlas-fixture-20261010.pages.dev/atlas/ on the approved default origin.
Deployment ID: `91dfbcf5-51a2-43a8-a393-0442424e4668`.

Exactly seven approved CC0 assets were uploaded through Pages Direct Upload. Strict
TLS validation passed. All four canonical pages and robots returned 200 with exact
content hashes; table/calibration contents and bounded links match reviewed files.
Three HTML aliases returned same-host 308 canonical redirects. HTTP upgraded to
the same HTTPS origin; four missing/private URLs returned genuine 404s with the
reviewed 404 body. No automatic redirect following was used. Thirteen observations
are captured under PR #64's `hosting/cloudflare-pages-deployment-20261010-v1`.

Only the new project was created. Refreshed inventory contains the unchanged
`suyogjoshi-dev` and new Tavily project. The new project has no custom domains, Git
connection, variables, secrets, bindings or uploaded Function/Worker code. No DNS,
existing project, route, account-wide, development/production website or billing
settings were changed. Static-only hosting remains on the observed Free arrangement.

Refreshed Tavily Billing showed Free, PAYGO disabled and both PAYGO controls/Auto
upgrade off. Overview showed 21/1,000 used (979 available). Exact Windows user-key
equality was verified in volatile local memory; no key/fingerprint was retained.
Account-specific displayed tariffs: Extract basic 1/5 URLs, advanced 2/5; Map basic
1/10, instructions 1/5; Crawl combines Map and Extract. The original conservative
per-case reservations were preserved, including over-reservation where appropriate.

| Operation | HTTP | Results / failure | Reported credits | Permanent reservation |
| --- | --- | --- | --- | --- |
| Extract basic | 200 | Calibration A extracted | 0 | 1 |
| Extract advanced | 200 | Table fetch failed; no result | 0 | 2 |
| Extract multi/query | 200 | A and B extracted; missing URL reported 404 | 1 | 2 |
| Map basic | 200 | Empty result | 0 | 1 |
| Map instructions | 200 | Empty result | 0 | 2 |
| Crawl basic | 200 | Empty result | 0 | 3 |
| Crawl advanced | 200 | Empty result | 0 | 6 |
| Local MCP Extract | 200 | Calibration A; tool error false | Not exposed | 1 |

Eight provider POSTs, each attempted exactly once, with real request IDs, exact
sanitized requests, UTC/latency, structures, usage, integrity hashes and ledger links.
No rejected HTTP request, ambiguous dispatch, retry or fallback occurred. Successful
HTTP transport does not establish successful extraction/traversal in every case.
No cause is established for the table fetch failure or empty graph results. The
site passed independent public readiness, but provider-side accessibility/filter
behavior remains unresolved. No extra probe or substitute experiment was dispatched.

The local MCP 0.2.22 process retained denied networking. Its exact emitted Extract
payload was intercepted before the parent performed one admitted provider POST;
no second POST or fallback was allowed. The JSON-RPC wrapper returned text content
and no tool error. Its narrower input omitted `include_usage`; the provider response
did not expose usage. This is guarded local MCP evidence, not native Axios or hosted
MCP equivalence. Owned CC0 extraction text is retained; unrelated third-party prose
and credentials are excluded. Extract multi preserved the missing-URL failure.

Crawl returned synchronously, with IDs and empty results, without a task lifecycle
or open resource. Exact requests enforced depth 2, breadth 3, URL limit 5, no external
links, selected fixture domain/path and output constraints. Empty output cannot
empirically validate recursion, cap enforcement, partial traversal or extraction.

The fresh external ledger and committed snapshot contain eight permanent holds,
eight outcomes and a seal with no unfinished dispatch or open job. Reservations:
18 new + 11 sealed historical = 29 credits/USD0. Research's 220-credit allocation
remains unexecuted; aggregate authorization is 249. No speculative refund or reuse.

After refresh, the same account/key usage counter showed 22/1,000 (978 remaining).
Displayed delta: 1; REST usage fields sum to 1; MCP usage absent. Across both Core
campaigns, displayed usage changed 10 to22, a delta of12. This is an aggregate UI
reconciliation, not an invoice or per-operation debit audit; fractional precision,
concurrent use and eventual billing are not independently established. Zero usage
fields never release reservations or authorize another request. No cash purchases
or settings changes occurred.

The nine accepted Search executions were not repeated and all prior sealed evidence
is unchanged. Both Research mini creations remain blocked on the requirements in
[document19](19-research-contract-guarantees-and-vendor-questions-v0.1.md); no task,
stream or simulated successful provider evidence was created. All actual outcomes
are reconciled before [the updated matrix and closure](21-final-capability-matrix-and-closure-v0.2.md).
