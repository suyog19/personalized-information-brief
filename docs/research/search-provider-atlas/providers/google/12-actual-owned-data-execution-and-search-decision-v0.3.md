# Actual execution and remaining Search decision

2026-10-12. Owner approved one coordinated $5 gross campaign under
[budget decision](11-approved-five-dollar-execution-budget-v0.1.md), then separately
approved publication of an isolated synthetic HTTPS fixture and a third generation
call funded from the same contingency. No billing activation was performed.
Prior DOC/SRC, proposals, setup receipts and evidence remain dated and unchanged.

## Execution capability matrix

| Capability | Evidence | Actual result and limit |
| --- | --- | --- |
| Dedicated Developer API credential/model generation | EXECUTED | Exact local equality with dedicated AI Studio key row; gemini-3.5-flash-lite HTTP 200; both owned markers correct; does not prove other models |
| URL Context | EXECUTED | One approved owned HTTPS URL, SUCCESS retrieval status, correct version/marker and owned URL attribution; no broad coverage/error/max-size claim |
| File Search store/import | EXECUTED | One store, explicit embedding-001, three resumable uploads/imports of 157 total ASCII bytes; all three LROs completed on first poll |
| File Search filter/topK/attribution | EXECUTED | category=policy/topK=2 accepted; Violet marker with owned source text, metadata and segment support; one result does not establish exhaustive ranking/filter correctness |
| Store deletion | EXECUTED | DELETE 200; two exact-resource GET 404 observations in independent cleanup process; logical absence only |
| Raw-file deletion | EXECUTED / INCONCLUSIVE | Three DELETE 200; exact GETs returned 403, not proof of absence; independent reconciliation obtained two complete empty project Files lists omitting all three owned handles |
| Gemini 2.5 Flash catalog | DISCOVERED | Dedicated-key model GET 200 advertises generateContent and 1,048,576/65,536 limits; actual legacy generation/grounding entitlement remains UNVERIFIED |
| Embedding-001 catalog | DISCOVERED | Model GET 200; 2,048 input-token limit; File Search imports accepted; actual indexing token meter absent |
| Google Search grounding | DOC/SRC, not EXECUTED | No Search request. Current eligible 3.5 model has per-internal-query tariff without proven fan-out maximum; 2.5 is a conditional per-prompt candidate, not established live entitlement |
| Paid billing, Deep Research, Agent Search, Vertex/Workspace/Maps | Not executed | Outside admitted campaign; no production/private Google data accessed |

`groundingMetadata` is not exclusive to Google Search: actual URL Context returned
web chunks/supports for the owned URL, and File Search returned retrievedContext
chunks/supports. Neither was silently relabeled Search grounding or raw ranked
Google Search. SDK/framework integrations remain distinct from hosted APIs.

## Budget and actual usage

One canonical private SQLite ledger serializes dispatch, retains reservations and
ambiguous exposure, rejects replay, links a durable external hash-chain head and
counts all provider attempts. The separate worker had a heartbeat and reserved
cleanup capacity before resource creation; all resources had 30-minute leases.
No redirects, technical retries, agent continuations or background model jobs.

Approved ceiling: **$5 total**, not another allowance. Original allocations remain
$1 generation + $0.01 indexing + $3.99 contingency. The third generation draws
$0.50 from contingency. Retained reservations are **$1.7599**: $1.50 generations,
$0.0099 imports and $0.25 cleanup capacity. Remaining $3.2401 is not generic spend
authority. All **32 provider calls**, including **14 cleanup calls**, use this same
ledger; admitted maxima were 42 calls, 16 cleanup calls, 12 LRO polls.

| Generation | Direct prompt | Tool-use prompt | Candidate | Total |
| --- | --- | --- | --- | --- |
| Synthetic baseline | 32 | 0 | 35 | 67 |
| Owned File Search | 16 | 446 | 38 | 500 |
| Owned URL Context | 98 | 452 | 132 | 682 |
| Aggregate | 146 | 898 | 205 | 1,249 |

At [published standard rates](https://ai.google.dev/gemini-api/docs/pricing),
the generation-only list-price equivalent is **$0.0008257**. This is not an invoice
or the actual charge. The account remains Free, with no attached billing account
observed in AI Studio. Import responses have no indexing-token meter. Storage and
query embeddings are documented free; indexed text embeds at the documented
embedding tariff if charged. Cash exposure from activated billing is zero because
no activation occurred; account invoice reconciliation is unavailable.

AI Studio's dedicated-key usage meter showed requests/errors and the two first
generation calls before the URL invocation, with a one-token direct-input mismatch
and no separately reported tool-use context in the input chart. Its stated
15-minute update lag and aggregation semantics remain reconciliation limits.
Provider response usage is preserved; neither UI nor free quota is called a
provider-enforced $5 account cap.

## Minimal paid Search route: current no-go

The confirmed live model `gemini-3.5-flash-lite` supports Search by documentation,
but API Free Search allowance is unavailable; paid Search is $14/1,000 **internal
queries**, with shared monthly free quota. No request option establishes a finite
aggregate internal-query count. A prompt instruction or client timeout is not a
financial bound. **Do not activate billing to run this unbounded route.**

`gemini-2.5-flash` is the narrow conditional alternative: catalog GET succeeds and
the dedicated UI advertises positive quotas, but
[model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-2.5-flash)
restricts actual access to prior active users. Its $0.30/$2.50 text token tariff
plus $35/1,000 **grounded prompts** gives a finite one-request pre-tax envelope:
$0.30 x 1.048576 + $2.50 x 0.065536 + $0.035 = **$0.5134128**, reserving full native
model maxima and ignoring discounts. Proposed dispatch would request one candidate,
1,024 output tokens, thinkingBudget=0, one googleSearch tool, no retries/continuation.
Exact tax and real entitlement must be established before admission. Published
Free allowances suggest billing might not be needed for eligible legacy users;
do not upgrade merely to test that assumption.

[Billing documentation](https://ai.google.dev/gemini-api/docs/billing) describes
linking a Cloud Billing account and normally a minimum $5 prepayment for new paid
setup. That minimum alone exceeds the ledger's remaining $3.2401 if treated as a
new nonrefundable cash commitment, before any applicable tax. Credits are not extra
budget authority. Actual payment-country tax, exact account choice and existing
linked-project charges were not inspected or established; unrelated production
billing remains untouched. No account-wide change is presently admissible.

If a later paid route is needed, the review must identify the exact billing account,
all linked-project implications, existing charges, payment/tax total and reversible
project association. Prepay balance is shared across linked projects; changing its
plan can affect all of them. Other Cloud services are not covered by Gemini prepay.
Disable auto-reload; account caps/project caps have roughly ten-minute billing
latency and do not hard-stop at $5. Explicit informed billing approval and a
compatible campaign reservation are required; today's authorization does not
approve a card purchase, migration, shared-account plan change or overage.

Search [terms](https://ai.google.dev/gemini-api/terms) additionally require end-user
display with Search Suggestions and restrict analysis/collection/retention of
grounded material. An Atlas source corpus is not covered merely by keeping it
private. The current harness retains owned data only and lacks a compliant Search
display/retention path. Output-rights admission remains a separate blocker even
if legacy entitlement and per-prompt cost are established. No forbidden output
was requested or retained; Deep Research/agent loops stay excluded.

## Evidence, integrity and closure limits

The approved [isolated public fixture](https://github.com/suyog19/pii-atlas-google-url-fixture)
contains one synthetic HTML file, commit `8972f79f0ea31e69f80cf87f51fa0b38024270e8`.
Its raw HTTPS bytes matched the frozen 386-byte SHA-256 before provider dispatch.
No research/private repository files or credentials were published there.

[Actual machine request/response projections](execution-20261012-v3/request-response.json),
[readable results](execution-20261012-v3/response-readable.md) and
[usage/cleanup reconciliation](execution-20261012-v3/reconciliation.json) link to
one private ledger head. POC PR #69 contains the transport, ledger, cleanup worker
and offline evidence verifier. Resource handles are aliased; opaque signatures,
response IDs and upload sessions are omitted; owned excerpts remain readable.
Initial wire-response hashes and exact executed adapter snapshots were not captured.
Canonical sanitized hashes do not replace those missing facts. Final reviewed
source is preserved without claiming it was the exact source of every earlier
phase; requests were not repeated to repair capture gaps. Old evidence remains
immutable. These limitations prevent claiming full protocol-complete Atlas closure.

Unpaid synthetic input/output is retainable subject to general terms and may be
processed for improvement/human review. Optional private projections have a
seven-day local policy; necessary budget/ownership metadata remains durable.
Deletion observations prove API-level absence, not physical erasure or removal
from provider training systems. No broad semantic-quality assessment, provider
ranking, architecture selection or production PII capability is implied.
