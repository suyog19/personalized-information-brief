# Tavily consolidated campaign: actual Search evidence and safety closure

2026-10-10. **Campaign closed; full provider verification incomplete.** The
[249-credit authorization](12-consolidated-execution-authorization-v0.1.md) remains
the authority record. No additional cost approval was requested for Research.
Execution stopped at material fixture and Research safeguards, not at a phase budget
approval boundary. PR63 and PR64 remain open and unmerged; no production PII changes.

## Executed, reconciled and sealed

Nine provider POSTs were attempted and all nine returned HTTP200: eight exact REST
Search cases and one pinned local MCP Search case. No failed or ambiguous dispatch,
automatic paid retry, Research creation, other-provider call or cash transaction.

| Case | Reported credits | Permanent reservation | Returned sources |
| --- | --- | --- | --- |
| basic | 1 | 1 | 3 |
| advanced + optional fields | 2 | 2 | 3 |
| fast | 1 | 1 | 3 |
| ultra-fast | 1 | 1 | 3 |
| combined filters | 1 | 1 | 3 |
| news/date | 1 | 1 | 3 |
| finance | 1 | 1 | 3 |
| auto parameters | 2 | 2 | 3 |
| local MCP basic Search | absent | 1 | 5 |

Before dispatch, refreshed Billing showed Researcher/Free,10/1000 used,990 remaining,
PAYGO disabled and Auto upgrade off. The Windows user-environment key exactly matched
the dashboard key in a local comparison; credential and comparison hash were not
persisted. After execution, refreshed Overview showed21/1000 used and the same key
usage21; Billing still showed both cash switches off. **Aggregate debit11; balance979**.
REST usage totals10, so MCP is attributed1 by aggregate difference, not a per-request
invoice. Attribution assumes no concurrent account use. No invoice/Logs call was made.

The fresh ledger contains19 hash-chained events, nine permanent reservations, nine
observed outcomes and one seal; exposure11 credits/USD0, no open jobs or unresolved
dispatch. Its sealed snapshot hash is in `closure.json`; the seal event is
`6a196c21fbc694578c3c616b082b4bf619ad86856a76adf462a5f18f8e7115bc`.
Original sealed ledger and first-stop evidence are unchanged.238 authorized credits
were not dispatched; neither refunds nor unused authority open a new tranche.

Evidence, exact requests and activation are in [PR64](https://github.com/suyog19/personalized-information-brief/pull/64),
under `research-poc/search-provider-atlas/tavily/campaign/consolidated-20261010-v1/`.
Each executed bundle records real request ID, sanitized request, safe response facts,
response field types, UTC timestamp/latency, wire hash, reservation hash and readable
source order. Source prose, raw/generated answer and image bytes are not archived.
Only provider-provided metadata is recorded; links/content were not independently
inspected. The repository is private; public performance disclosure still requires
the permission in [Platform Terms section3.2(x)](https://www.tavily.com/terms).

## Observed interfaces and limitations

All four requested depths and all three topics were accepted. Advanced exposed string
answer/raw content, favicon, top-level and per-result image objects. Some requested
image descriptions were null; per-source images also had description_source and
integer score fields not present in the minimal primary schema. News source dates
were within the request window. Filters used domain preference, so out-of-preference
domains do not establish a hard-domain-filter failure. One returned source used HTTP;
strict provider HTTPS does not guarantee HTTPS for every result URL.

Auto reported2 credits and a string auto_parameters.search_depth field. Its selected
value was not retained by the factual projection; no reconstruction or repeat call.
HTTP200 for a combined-options case does not separately verify each filter, chunk
bound, country, language, safety toggle, ranking effect, citation correctness or
freshness. No comparative quality or performance conclusion is asserted.

The pinned MCP0.2.22 server negotiated2025-03-26 and returned text content without
tool error. The package emitted the exact prepared body; the guarded bridge removed
its legacy dummy body credential and made one real parent HTTPS POST. Node networking
remained denied; the real key never entered Node. The parent did not forward the
generated X-Session-Id, and no X-Human-Id was present. This establishes tool serialization
and result processing through the bridge, not native Axios/hosted MCP equivalence.
Its narrower schema requested5 results and no usage field; REST cases requested3 with
include_usage. The literal simulated_exchange field in `mcp.json` names the replaced
Node adapter, while parent_provider_posts=1 and the provider request ID establish
real provider execution. Original nine interception checks remain SYNTHETIC evidence.

## Dedicated fixture: authorized publication, rejected activation

The owner separately approved a new public repository and default-domain GitHub Pages
publication. Existence check returned GitHub404; no existing repository was overwritten.
[Fixture repository](https://github.com/suyog19/tavily-atlas-fixture) contains only six
reviewed CC0 synthetic files at commit `f154652ce8720c32946db53fd96c07a71e26f609`.
Pages built from main/root, with no CNAME or DNS change. GitHub nevertheless inherited
the account custom domain and reported `http://suyogjoshi.com/tavily-atlas-fixture/`.

Strict-TLS GET to `https://suyog19.github.io/tavily-atlas-fixture/atlas/` returned301
to `https://suyogjoshi.com/tavily-atlas-fixture/atlas/`. **Redirect not followed; origin
not admitted.** Per the owner's condition, no changed-origin content/robots/table/graph
or404 checks, production-domain changes, or Tavily use followed. Firecrawl's separate
fixture still failed strict TLS hostname verification and was not reused.

This blocks three Extract, two Map, two Crawl and MCP Extract: eight cases,18 credits.
Source hashes are pinned, but source inspection is not successful live-content evidence.
Resolution needs an approved isolated host whose HTTPS origin does not inherit the
production domain. Do not remove or alter the existing account Pages domain. There is
no Crawl lifecycle evidence to report, and no async Crawl task was invented.

## Research: approved budget, unresolved mandatory safety gates

The [current pricing page](https://docs.tavily.com/documentation/api-credits) still
publishes model=mini4-110 credits per request. This bounds published financial planning;
it does not establish task duration, cancellation, retained-state expiration or deletion.
The Free dashboard confirms Core tariffs but does not independently establish Research
entitlement or an account-specific override. No entitlement-probing Research POST.

Experiment A was NOT_DISPATCHED: mandatory finite underlying work/duration and
retained-state lifecycle guarantees remain unresolved. No source-backed maximum
search/fetch count, enforced task duration, cancel route, TTL or deletion route was
established. Its pollable create contract has a request_id, but that does not resolve
the remaining [Research gates](04-research-lifecycle-and-maximum-exposure-v0.1.md).

Experiment B was NOT_DISPATCHED for those reasons and unsafe disconnected-create
recovery. [Streaming documentation](https://docs.tavily.com/documentation/api-reference/endpoint/research-streaming)
defines envelope id as a stream-event identifier and shows evt_* examples. It does not
promise a durable task ID before interruption, idempotent POST or replay/resume. No
streaming request, intentional disconnect, fallback POST or substituted experiment.
Structured output, source citations, file grounding and intermediate activity remain
DOC/SRC, not EXECUTED. There are zero Research tasks, so no cleanup/recovery claim.

Exact follow-up: obtain official confirmation that Free mini's110 maximum includes
all backing work and lifecycle reads; establish task/work lifetime, retained-state/file
TTL/deletion and account availability; establish a pre-disconnect durable task ID or
idempotent lookup/recovery for streaming. These are material contract clarifications,
not another routine budget approval. Both110-credit holds remain unspent.

## Remaining portfolio, evidence review and validation

The current official index is byte-identical to the prior preserved index, SHA256
`c11757543f173ec302d462c77a128fbb3a3d09b306212a1f434c28c712b62b62`, with no additional
index link absent from the previous register. Public pricing, create, streaming and
terms were rechecked and hashed separately; no remote MCP/catalog quota was consumed.
The full [inventory](03-capability-inventory-and-contracts-v0.1.md),
[client/skill audit](05-mcp-sdk-cli-skills-and-integrations-v0.1.md),
[rights analysis](06-pricing-privacy-and-account-constraints-v0.1.md) and
[functional schemas](10-functional-field-appendix-v0.1.md) remain the source-level dossier.

Feedback writes and training/licensing side effects, Usage/Logs nonbillable basis,
paid Logs and enterprise entitlements, hosted/documentation MCP, keyless quotas, x402,
SDK/CLI automatic retry paths and toolkit/framework fan-out remain explicitly outside
executed evidence. Tutorials invoking external LLMs are not Tavily-hosted products.
No blanket ZDR, processing-region, training opt-out or third-party page license inferred.

Review distinguishes DOC/SRC inputs, DISCOVERED network-denied metadata, SYNTHETIC
control tests, EXECUTED calls, and UNVERIFIED/BLOCKED outcomes. Missing auto-selection
value, source inspection and per-request MCP debit are stated, not filled with guesses.
Historical records, old code/manifests and ledgers are byte-identical; new hash-pinned
adapters were added separately. Default CLI remains disabled and the campaign is sealed.

Local validation:33 deterministic workbench tests; nine pinned denied-network MCP wire
checks plus parent-mailbox synthetic check; Ruff and strict typing19 workbench files;
source/evidence/activation/ledger integrity and credential-pattern scans pass. Repository
suite737 passed/166 prerequisite skips; typing150 source files and src/tests Ruff pass.
[CI validation record](17-campaign-validation-record-v0.1.md) records passing Windows/Linux
and Foundation checks plus explicit draft-policy skips. The [current matrix](16-final-capability-matrix-and-residual-gaps-v0.1.md)
states the exact coverage. **Search campaign closure is complete; Tavily provider closure
is incomplete until fixture and Research gates yield approved, reconciled evidence.**
