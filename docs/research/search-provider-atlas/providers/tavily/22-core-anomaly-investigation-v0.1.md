# Core anomaly investigation and smallest follow-up proposal

Reviewed 2026-10-10. No new Tavily operation, fixture change or ledger reservation.
All seventeen historical operations and all sealed evidence remain unchanged.
The reproducible offline analyzer and review capsule are in PR64 under
`research-poc/search-provider-atlas/tavily/analyze_core.py` and
`followup/core-research-review-20261010-v1`. This is analysis of executed artifacts,
not another execution. Current classifications supplement
[the final matrix](21-final-capability-matrix-and-closure-v0.2.md).

| Observation | Established explanation | Remaining uncertainty |
|---|---|---|
| Advanced table extraction | HTTP200 contains zero results and `Failed to fetch url` in failed_results; this is an unsuccessful extraction. | No fetch status, provider trace or detailed failure reason establishes its cause. |
| Map, both variants | Accepted requests returned empty URL lists. Their domain/path regexes and numeric bounds follow documented syntax. | Which discovery/fetch/filter stage produced the empty list is unknown. |
| Crawl, both variants | Accepted requests returned no content or URL results. | The artifacts do not distinguish discovery failure from downstream extraction failure. |
| REST versus MCP Extract | Both returned the invented A calibration facts; MCP additionally retained navigation links. The requests differ in timeout, include_images and include_usage. | Different time/request options prevent a causal adapter comparison. A 0.01-second response does not establish caching. |
| One displayed credit over eight calls | The seven REST usage values sum to one; MCP did not request/expose usage. | Per-call account debit, accumulation boundaries and MCP attribution remain unavailable. |

The [Extract contract](https://docs.tavily.com/documentation/api-reference/endpoint/extract)
allows an all-failed result inside HTTP200. Advanced depth supports tables; text and
image options are permitted, and the supplied 20-second extraction timeout is valid.
The table failure is not evidence that tables are unsupported. The owned table has
two calibration rows, A/30 and B/60. Historical strict-TLS readiness returned its
expected HTML hash with HTTP200, without a redirect on the canonical URL. This
proves availability to the readiness client, not Tavily's fetch infrastructure.

Local analysis resolves every fixture link against its page URL. All links stay on
the approved hostname, match the supplied domain/path selectors, avoid the private
exclusion and are permitted by the reviewed wildcard robots rule. These regexes
match the [documented Map semantics](https://docs.tavily.com/documentation/api-reference/endpoint/map).
HTML links use `.html` aliases, which historically returned same-origin308 to clean
paths. That is a concrete redirect dependency worth asking Tavily about; no retained
provider trace shows whether Tavily followed it. The seed itself returned200.
Neither robots denial nor a demonstrably invalid selector explains the evidence.
Provider-specific bot blocking, thin-page treatment and redirect handling remain
hypotheses. No fixture edits are justified as a proven correction.

Usage has an important documented qualification: Extract may report zero below
five successful extractions, and Map below ten successful pages. The
[pricing contract](https://docs.tavily.com/documentation/api-credits) charges grouped
successes; failed extraction is uncharged under that published tariff. Thus the
one-credit counter change is compatible with the reported REST sum and batched
accounting, rather than proof that eight calls cost eight credits. The exact
accumulation/rounding scope is not documented by these observations. No fractional
debit, refund, free MCP call or recovered spending headroom is asserted. Across all
seventeen calls, the displayed counter moved10 to22; this remains an aggregate
observation, not an invoice-level12-credit reconciliation. Retained exposure is29.

The evidence projection preserved per-URL failures for owned pages and top-level
field types/counts, but discarded the original response wire. Hashes cannot recover
omitted diagnostic values. Empty Map/Crawl contain no retained error explaining
their result. Future authorized follow-up should preserve every safe diagnostic
value, base URL, returned headers, request ID and owned content, as well as hashes.

Smallest useful proposal: two new, single-attempt requests, maximum **3 existing
credits/USD0**, exact JSON in the PR64 capsule:

1. Advanced Extract with the original text/images/20-second settings, but paired
   A and table URLs in one request. Reserve2. This contrasts a previously readable
   page and the failed table under one configuration; it does not establish a sole
   cause or automatically retry the historical operation.
2. Map from the same canonical index, with selection filters omitted, external
   results disabled, depth1, breadth3, limit4, timeout30 and usage enabled. Reserve1.
   The reviewed graph is bounded and owned. This tests discovery without the
   combined selection filters; it does not isolate each individual filter.

These are **proposed, unapproved and unexecuted**, with distinct IDs and an empty
zero-authority ledger floor. Core's29-credit allocation is fully and permanently
reserved. Executing both Research tasks plus this proposal would exceed249.
An owner allocation amendment could defer streaming Research B and allocate3 to
this diagnostic pair:29 historical +110 Research A +3 follow-up =142, leaving107
unallocated, insufficient for another110-credit creation. No amendment is assumed.
Obtain vendor explanations first; they may eliminate the need for paid diagnostics.

Draft support questions, not sent: for request
`3a4d6839-0ef1-4ded-a5bf-365491751544`, what fetch-stage status caused the failure?
For Map IDs `1f05a776-6220-4e70-ab87-2e2705498afe` and
`b56d7df1-5ec2-4d20-b00d-462c7399ba10`, did the seed fetch succeed, were links
discovered before filtering, and are same-origin308 aliases followed? For Crawl IDs
`54d84e81-7ec0-425b-97da-b0e049787227` and
`bb16c694-ac54-4c26-9eec-23b082d71eba`, which stage returned no pages?
For all eight IDs in document20, supply the charged successes, batch/carry scope,
rounding and account debit attribution, including MCP ID
`37fa9b28-1c2f-4ab3-8666-36b29a2140f8`. Send sanitized requests and owned fixture
URLs only; never the API key.
