# Hosted Exa MCP: authenticated live verification

**2026-10-10, executed; both experimental tranches sealed.** This isolated
investigation continues merged [PR #52](https://github.com/suyog19/personalized-information-brief/pull/52)
and reads the capability definitions in open [PR #51](https://github.com/suyog19/personalized-information-brief/pull/51).
It makes no Search Agent or production integration decision.

## Authorization and accounting

The initial strict admission audit found no documented maximum for authenticated
metadata charges or hosted retry amplification. The user then explicitly stated:
“I accept the risk of unknown max charges. Please go ahead.”
That scoped exception is recorded in [risk-acceptance.json](risk-acceptance.json)
and the append-only ledger. The strict [cost policy](cost-policy.json) remains
unverified; user acceptance is not promoted to provider proof.

The full **$0.15** new tranche was reserved once before any authenticated dispatch.
This is an **accounting hold, not a proven upper bound**. Unknown actual charges
could exceed it or the overall ceiling. The client made exactly nine HTTP requests:
two initialize/initialized/tools-list sessions and one call each for A/B/C.
No automatic retries, Agent execution, local MCP server, other provider, or extra
paid operation was used. A replay of the completed session skipped all network dispatch.

| Financial measure | USD | Interpretation |
| --- | ---: | --- |
| Original retained reservations | 0.232 | Unchanged, unreconciled; original $0.30 seal intact |
| New retained accounting hold | 0.150 | Full hold retained; new tranche sealed |
| Cumulative accounting reservations | 0.382 | Original $2 approval; not a proven maximum charge |
| Original retained REST estimates | 0.086 | Provider estimates, not receipts |
| Newly retained MCP estimates | 0.007 | B only; incomplete basket estimate |
| Nominal overall accounting headroom | 1.618 | No authorization for another session; true headroom unknown |

Actual debits and retry counts remain unverified. A/C replies included numeric
`result._meta["ai.exa/usage"].costDollars`, but the execution-time projector retained
only its type. Numeric content-block `searchTime` was likewise lost for A/C.
Raw replies were memory-only; the values cannot be recovered. We retained their
actual shapes and wire hashes, fixed the parser for future authorized sessions,
and added a deterministic regression test. **No recovery calls were made.**
See [capture gaps](capture-gaps.json), [session summary](session-summary.json),
[ledger](budget-ledger.jsonl), and [execution source hashes](execution-code.json).
The $0.007 estimate must not be presented as total new expenditure.

## Authenticated catalogs

Both sessions negotiated **2025-03-26**, server **exa-search-server 3.4.2**.
Actual responses, descriptions, schemas and annotations are preserved in the
[default catalog](authenticated-default-catalog.json) and
[explicit selector catalog](authenticated-advanced-catalog.json), with their
initialize/tools-list requests and manifests under [evidence](evidence/).

| Session | Actual tools |
| --- | --- |
| Authenticated default | `web_search_exa`, `web_fetch_exa`, **`agent_run`** |
| Authenticated explicit selector | Above plus `web_search_advanced_exa` |
| PR #52 keyless default | `web_search_exa`, `web_fetch_exa` |
| PR #52 keyless advanced selector | Above plus `web_search_advanced_exa` |

**`agent_run` becomes available with authentication. It was never invoked.**
Shared tools' complete input schemas and annotations are identical to the
previously captured keyless catalogs. All tools report read-only, non-destructive,
open-world hints. Search/fetch report idempotent; Agent reports non-idempotent.
These annotations do not establish free billing or safe financial retry semantics.
The explicit selector included all four names; this does not prove that every
possible selector is supported. No new keyless session was required.

## Executed tool cases

All three returned HTTP 200, JSON-RPC results, and no tool/RPC error flag.
All replies used `text/event-stream`. Exact requests and legally conservative
representations of actual outputs are linked below; content bodies/titles/authors
are represented with lengths and hashes rather than reproduced.

| Evidence | Actual input | Returned representation | Wall latency |
| --- | --- | --- | ---: |
| [A](evidence/EXA-HMCP-test-A/request.json) | General search, synthetic Python `itertools.batched` query, objective prioritizing official Python docs, `numResults: 2` | One formatted text block, 3,570 characters; URL references on docs.python.org and github.com | 1,513.45 ms |
| [B](evidence/EXA-HMCP-test-B/request.json) | Same query, `type: auto`, `numResults: 2`, `includeDomains: [docs.python.org]`, `textMaxCharacters: 500`, highlights/summary disabled | One JSON text block, two result objects, both docs.python.org; request ID and $0.007 estimate retained | 1,914.52 ms |
| [C](evidence/EXA-HMCP-test-C/request.json) | `urls: [https://docs.python.org/3/library/itertools.html]`, `maxCharacters: 500` | One formatted text block, 650 characters including wrapper; docs.python.org URL reference | 352.93 ms |

A's exact objective is in the request artifact. Discovery enforces both `query`
and `objective` for general search, and this accepted request supplied both.
We did not omit the objective to provoke a second paid validation call.
B's domain restriction was consistent with both returned result hosts; this
single successful case cannot prove all filter behavior. None of the supplied
parameters was rejected. Whether the objective affected ranking remains unverified.

B's result text lengths were **500 and 504** despite `textMaxCharacters: 500`.
The four-character overrun is observed; its cause is unknown. C's 650-character
formatted block includes a wrapper, so it does not establish that the underlying
500-character content limit was violated. General search has no discovered content
length control. The entire MCP text block is not interchangeable with page text.

## MCP versus previously executed REST

REST reference evidence is unchanged under [the original report](../REPORT.md)
and [original execution index](../evidence/index.json). Requests differ in result
count/configuration/time; latency and retrieval differences do not establish quality.

| Capability or output | Hosted MCP observation | REST reference |
| --- | --- | --- |
| General search inputs | `query`, required `objective`, `numResults` only | Search type, filters and content options exposed directly |
| Advanced search modes | Discovered enum: auto, fast, instant | PR #52 actually exercised instant/fast/auto and deep-lite/deep/deep-reasoning |
| Objective on advanced tool | Not in schema | REST objective accepted; effect inconclusive |
| Advanced filters/content | Domain, date, category, text, location and content controls discovered; domain/text case executed | Domain/date/exclusion/highlights previously executed |
| Known-URL content | Fetch exposes only `urls`, `maxCharacters` | Contents endpoint offers broader livecrawl/highlight/summary controls in captured schema |
| Agent research | `agent_run` live-discovered after authentication | Not executed in either tranche |
| Response form | General/fetch formatted text; advanced JSON inside a text block | REST JSON result objects |
| Source information | General/fetch URL references; advanced result fields include title, URL, ID, text, optional image | REST result fields and content metadata in original projections |
| Request identifiers | B retains `649edd2fbb915b3bdb271608a4f23d88`; A/C have no structured request-ID field in captured shape | Original REST calls retained provider IDs |
| Cost metadata | All tool replies exposed MCP usage metadata; B additionally exposed REST-style `costDollars` in its JSON text | REST `costDollars.total` retained for all eleven calls |
| Resolved type | B returned empty `resolvedSearchType` | Empty in all original REST search replies |

General/fetch simplify outputs into text; advanced preserves a richer REST-like
payload. No exact original REST/MCP page-body pairing was retained, so we cannot
attribute all truncation or transformation to the hosted wrapper. URL references
extracted from text may include image links and are not a reliable result count.

## Unverified and subsequent priorities

No Agent execution, deep MCP search, pagination, OAuth authentication, alternate
tool selections, failure/retry amplification, account billing reconciliation,
semantic objective effect, broad filter coverage or retrieval-quality evaluation
was performed. Deep enums are absent from discovered search schemas; this is a
schema gap, not proof that the service can never support deep search.

Before another tranche: reconcile the account debit and establish a provider-side
spending cap or explicit retry/billing bound if possible. If a future experiment
is separately authorized, prioritize complete numeric MCP usage capture, controlled
REST/MCP input parity, content-limit behavior and a selected validation failure.
The remaining approval does not authorize automatic continuation.

## Reproducibility and verification

See [PowerShell commands](README.md). All **59 deterministic tests** passed,
including the original 30, separate ceiling/seal/replay checks and metadata capture
regression. Mock fixtures prove plumbing only; capability claims above use real
hosted replies. Offline integrity verification covers the old evidence, byte-exact
old ledger prefix, new hash chain, holds, dispatch-intent/outcome links, schemas and
artifact checksums. All 92 originally tracked POC files remain byte-identical.

Ruff check/format, mypy and repository unit tests are recorded in
[validation.json](validation.json). Applicable GitHub CI results are reported on
the separate PR; no merge is authorized. Application/Runtime/migrations/production
configuration remain unchanged.

Official documentation was captured as public document checksums and timestamps
in [sources.json](sources.json), with full prose only in ignored local storage:
[hosted MCP](https://exa.ai/docs/get-started/exa-mcp),
[pricing](https://exa.ai/docs/admin/pricing),
[billing](https://exa.ai/docs/admin/billing).
