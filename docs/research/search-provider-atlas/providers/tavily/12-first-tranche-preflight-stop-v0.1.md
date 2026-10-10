# Approved first tranche: pre-dispatch safety stop

Recorded UTC: 2026-10-10T14:06:18.570642+00:00. Authorization: up to **29 existing Tavily credits / USD0**,
Core basket only, per [document11](11-approved-first-tranche-v0.1.md). Research is excluded.
This report records actual read-only account UI and local preflight findings, not
provider API execution, mocked retrieval or final provider closure.

## Account and dispatch gate findings

Windows user-level TAVILY_API_KEY is available, confirmed by a boolean-only check.
No value was printed or retained. Validity and association with the signed-in account
were not tested. Read-only inspection of the existing [Billing dashboard](https://app.tavily.com/billing)
shows Researcher / Free, usage **10 / 1500**, and PAYGO usage **0 / unlimited**.
The displayed remaining account allowance is1490 by subtraction; this is a UI observation,
not an API balance response or proof of available credits for the environment key.

**PAYGO is selected; Set limit is unselected.** Auto upgrade is unselected/disabled.
This fails the required gate that account billing cannot create incremental cash
charges. No billing setting, subscription, payment method, key or account permission
was changed. The remaining displayed credits do not override that gate.

The account UI lists Search basic1/advanced2 credits per query; Extract basic1/
advanced2 per five URLs; Map basic1 per ten URLs, instructed1 per five; Crawl as
Map+Extract. Instructed-map billing units differ from the frozen plan's2-per-ten
wording; its2-credit hold for <=5 pages remains conservative under either reading.
The displayed free allocation1500 also differs from generic advertised1000.
Neither is evidence of an actual billing discrepancy. Causes, optional feature
pricing and endpoint/key entitlements remain unverified.

Additional offline gates are unmet: the authoritative fixture is still
https://tavily-fixture.invalid, without a bound owned origin, certificate/accessibility,
robots/permissions or deployed graph verification. No network probe, Firecrawl reuse,
TLS bypass or deployment occurred. Existing live transport is hard-disabled; reviewed
single-attempt transport and paid MCP emitted-request interception are absent.
No POC regeneration or scope expansion was performed.

## Exact basket disposition and finances

The documentation and workbench plans match byte-for-byte, SHA256:
`92d7ab0572c2f63884162db0c7be808614816236d7eb343f263f0e4ad3d0c3c4`. Existing schema/tariff checks pass; the17 exact Core
operations have cumulative planned reservations29 credits / USD0. No request was changed.
Crawl definitions retain limit5, depth2, breadth3, external=false; no lifecycle was exercised.

| Operation | Planned credit reservation | Actual disposition |
| --- | ---: | --- |
| search-basic | 1 | NOT_DISPATCHED |
| search-advanced | 2 | NOT_DISPATCHED |
| search-fast | 1 | NOT_DISPATCHED |
| search-ultra-fast | 1 | NOT_DISPATCHED |
| search-filters | 1 | NOT_DISPATCHED |
| search-news-date | 1 | NOT_DISPATCHED |
| search-finance | 1 | NOT_DISPATCHED |
| search-auto | 2 | NOT_DISPATCHED |
| extract-basic | 1 | NOT_DISPATCHED |
| extract-advanced | 2 | NOT_DISPATCHED |
| extract-multi-query | 2 | NOT_DISPATCHED |
| map-basic | 1 | NOT_DISPATCHED |
| map-instructions | 2 | NOT_DISPATCHED |
| crawl-basic | 3 | NOT_DISPATCHED |
| crawl-advanced | 6 | NOT_DISPATCHED |
| mcp-search | 1 | NOT_DISPATCHED |
| mcp-extract | 1 | NOT_DISPATCHED |

**Executed basket requests0; successes0; dispatched failures/rejections0; ambiguous0;
skipped17.** No REST/MCP runtime differences, result counts, citations, Crawl behavior,
request IDs, provider usage or response latency exist to report. Read-only dashboard
navigation may perform internal provider UI reads; it is not an API basket invocation,
and those UI requests were not intercepted. No authenticated API usage/log request
was made or inferred to be nonbillable.

Estimated executed charges **0 credits / USD0**. Permanent reservations and conservative
retained exposure **0 credits / USD0**. Actual account debit was **not independently
measured**: the UI baseline is not a before/after reconciliation, and shared account
activity/key association is unknown. Unused29-credit authorization is not a paid hold
or transferable to additional tests or Research.

The existing persistent ledger was sealed with one event and no reservations, outcomes,
open tasks or speculative refunds. Seal SHA256: `9adcbd5ea3acc2a7c179e8742e6ed75a50d79839d6af6ce2eae854401b826e48`.
The primary location remains the workbench's documented cross-worktree LOCALAPPDATA
path. Do not delete, reset or unseal it. A future continuation must reference this
stop record and preserve the sealed floor; it requires an explicit continuation decision.

## Evidence, rights and validation

[PR64 preflight artifacts](https://github.com/suyog19/personalized-information-brief/pull/64)
include preflight.json, individual operations.json, observations.md, ledger.jsonl and
manifest.json under evidence/TVL-CORE1-PREFLIGHT-STOP. They retain selected nonidentifying
UI facts, the original plan/case hashes, UTC report timestamp, authorization provenance
and sealed ledger reference. Manifest hashes and credential-pattern scans cover all
files. No request.json/response.json or EXECUTED evidence is fabricated.

Personal account identity, credentials, cookies/session tokens, payment data and full
DOM/screenshots were omitted; no third-party result content was returned or stored.
The UI observation is investigator-transcribed rather than captured wire evidence.
This does not resolve performance-disclosure permission, content licensing or product
retention guarantees. Public retrieval claims remain DOC/SRC or earlier local catalog
DISCOVERED observations; there is no new retrieval execution evidence.

Offline safety tests, Ruff/format, strict typing, source/evidence/hash/link checks,
credential scans and relevant repository unit tests are rerun after this stop.
Head-specific outcomes and GitHub CI links are recorded in both PR bodies.
PR63/64 remain open and unmerged. This is a first-tranche stop report, not final closure.
Research220-credit experiments and Microsoft/Google remain out of scope.

## Concrete continuation prerequisites

1. Account owner establishes a no-incremental-cash configuration; agent-side billing
   changes remain prohibited. Verify key/account attribution, existing allowance,
   account-specific tariffs and relevant endpoint availability read-only.
2. Supply/approve an owned public HTTPS fixture and verify strict TLS, deterministic
   contents/graph, robots/access permissions, missing-page behavior and origin binding.
   Do not silently adopt Firecrawl's separately authorized, certificate-unresolved origin.
3. Review the existing workbench activation change for one-attempt fixed-origin REST,
   credential redaction and exact MCP outbound interception/no retries or fallback.
4. Explicitly continue with the same finite Core scope using the sealed stop as history;
   no extra tests, reopened ledger or Research spending follows from unused headroom.
