# Exa first-tranche capability verification

**Date:** 2026-10-10 (Asia/Calcutta). **Status:** executed, initial tranche sealed.
**Scope:** isolated Atlas research, not a PII Search Agent or provider recommendation.
Read against the Atlas charter and Exa documents 01–08 on
[documentation PR #51](https://github.com/suyog19/personalized-information-brief/pull/51).
No application, Runtime, migration, production configuration, or PII evaluation changed.

## Accounting and execution outcome

Eleven real REST requests returned HTTP 200: ten searches and one Contents request.
Six keyless MCP protocol exchanges captured default and opt-in catalogs. Eight
public documentation/specification/package-metadata downloads and one SDK release
download incurred no paid API invocation. No paid LLM or other provider was used.

| Budget measure | USD | Meaning |
| --- | ---: | --- |
| Initial authorized ceiling | 0.300 | This task's maximum |
| Overall approved Exa ceiling | 2.000 | Separate from PII research budgets |
| Sum of provider-reported estimates | 0.086 | Not a billing receipt |
| Cumulative retained worst-case exposure | 0.232 | Fully retained, including successful calls |
| Reservation above estimates | 0.146 | Contingency/unreconciled difference, not a demonstrated charge |
| Unused initial-tranche headroom | 0.068 | Sealed; no further calls dispatched |
| Remaining overall ceiling after retained exposure | 1.768 | Not authorization to run the next tranche |

No network ambiguity, error, automatic retry, or estimate-over-reservation occurred
in these paid exchanges. **Actual account debit is unverified**: no dashboard receipt
was captured and no balance/free-credit assumption reduces the ledger. All $0.232
remains financially unreconciled. See [append-only ledger](evidence/budget-ledger.jsonl)
and [offline-verified index](evidence/index.json).

## Accepted inputs and returned outputs

Each row links the **actual** request and retained output, with per-call timestamps,
request ID, wire/artifact hashes, cost and ledger references in the adjoining manifest.
Shared query: `Python itertools batched official documentation`; searches requested
`numResults: 3`. There were no fabricated or substituted responses.

| Evidence / capability | Accepted input beyond shared query/count | Actual returned representation | Elapsed ms | Estimated USD |
| --- | --- | --- | ---: | ---: |
| [instant](evidence/EXA-EXEC-instant/request.json) | `type: instant` | [3 result metadata objects](evidence/EXA-EXEC-instant/response.json) | 658.32 | .004 |
| [fast](evidence/EXA-EXEC-fast/request.json) | `type: fast` | [3 result metadata objects](evidence/EXA-EXEC-fast/response.json) | 594.50 | .007 |
| [auto](evidence/EXA-EXEC-auto/request.json) | `type: auto` | [3 result metadata objects](evidence/EXA-EXEC-auto/response.json) | 1540.31 | .007 |
| [domain/date filters](evidence/EXA-EXEC-domain-date/request.json) | Query `Exa search API highlights release`; `includeDomains: [exa.ai/blog]`; publication bounds 2025-01-01 through 2026-10-10 | [3 exa.ai results, all returned publication dates within bounds](evidence/EXA-EXEC-domain-date/response.json) | 2861.24 | .007 |
| [domain exclusion](evidence/EXA-EXEC-exclude-domain/request.json) | `excludeDomains: [reddit.com, stackoverflow.com]` | [3 results with neither excluded host](evidence/EXA-EXEC-exclude-domain/response.json) | 986.57 | .007 |
| [objective](evidence/EXA-EXEC-objective/request.json) | `objective: Find official Python documentation explaining itertools.batched, its signature and version availability; prefer docs.python.org.` | [3 results; same ordered URL hashes as auto baseline](evidence/EXA-EXEC-objective/response.json) | 292.74 | .007 |
| [highlights](evidence/EXA-EXEC-highlights/request.json) | `contents.highlights.query: itertools.batched signature and version availability` | [1 highlight per result; lengths 1147, 1203, 1203 characters](evidence/EXA-EXEC-highlights/response.json) | 585.27 | .007 |
| [known-URL Contents](evidence/EXA-EXEC-known-url/request.json) | `ids: [https://docs.python.org/3/library/itertools.html]`; `text.maxCharacters: 1500`; `maxAgeHours: -1` | [1 result with exactly 1500 text characters and per-input statuses field](evidence/EXA-EXEC-known-url/response.json) | 352.95 | .001 |
| [deep-lite](evidence/EXA-EXEC-deep-lite/request.json) | `type: deep-lite` | [3 result metadata objects](evidence/EXA-EXEC-deep-lite/response.json) | 3320.69 | .012 |
| [deep](evidence/EXA-EXEC-deep/request.json) | `type: deep` | [3 result metadata objects](evidence/EXA-EXEC-deep/response.json) | 6657.93 | .012 |
| [deep-reasoning](evidence/EXA-EXEC-deep-reasoning/request.json) | `type: deep-reasoning` | [3 result metadata objects](evidence/EXA-EXEC-deep-reasoning/response.json) | 11371.14 | .015 |

All returned top-level REST `requestId`, `costDollars`, `searchTime`, and `results`.
All search responses also returned **an empty string** for `resolvedSearchType`,
so this field does not independently attest to which backend algorithm executed.
The chosen deep modes were accepted and produced different price/latency observations;
their internal reasoning, structured synthesis and expansion behavior were not measured.

No requested parameter was rejected. None can be conclusively labeled ignored:
`objective` and exclusions returned the same ordered URLs as baseline, but that is
insufficient to establish either effectiveness or ineffectiveness. The excluded hosts
were absent even in the baseline, so this exclusion case proves acceptance, not
active removal. Domain/date observations support host and publication-window
consistency on three results; response projection does not preserve URL paths,
so path-specific filtering remains inconclusive.

Highlight selection returned nonempty snippets. Two different result URL hashes
shared the same highlight hash. That is a limited duplication observation, not a
retrieval-quality assessment. No page text or highlights were published. Known-URL
retrieval demonstrates text-size behavior, but cache-only enforcement was not independently
observed: no freshness/cache telemetry was supplied to this workbench.

## Live machine definitions and interface differences

The official [OpenAPI JSON](https://exa.ai/docs/exa-spec.json) was captured successfully:
OpenAPI info `Exa Public API` version **2.0.0**, 42 path definitions. Functional schemas,
including request/response definitions, enums and lifecycle metadata, are retained in
[rest-openapi.json](schemas/rest-openapi.json); prose and examples are removed.
The separate Team Management YAML was fetched and hashed but is local-only/unparsed.
No Team Management API operation was invoked.

Live keyless [initialization](evidence/EXA-MCP-keyless-default-initialize/response.json)
negotiated protocol **2025-03-26**, server **exa-search-server 3.4.2**. Initialization
and `tools/list` returned HTTP 200; initialized notifications returned HTTP 202.

| Surface | Observed definition | Evidence |
| --- | --- | --- |
| REST Search | `query` required; `objective` optional; six mode enums | [Captured OpenAPI](schemas/rest-openapi.json) |
| MCP default catalog | `web_search_exa`, `web_fetch_exa` | [Live tools/list](evidence/EXA-MCP-keyless-default-tools-list/response.json) |
| MCP explicit selector | Same two tools plus `web_search_advanced_exa` | [Live tools/list](evidence/EXA-MCP-keyless-advanced-tools-list/response.json) |
| MCP general search | `query` **and `objective` required**; `numResults` optional; no type/filter/content fields | [Live input schema](schemas/EXA-MCP-keyless-default-tools.json) |
| MCP advanced search | `query` required; type enum `auto/fast/instant`; date/domain/content controls; **no objective**, deep enums, systemPrompt or outputSchema | [Live input schema](schemas/EXA-MCP-keyless-advanced-tools.json) |
| MCP fetch | `urls` array required; `maxCharacters` optional; no cache/snapshot/highlight controls | [Live input schema](schemas/EXA-MCP-keyless-default-tools.json) |
| Python SDK 2.25.0 | Optional `objective`, snake_case filters/content controls, `system_prompt`, `output_schema`, `extra_body`; Contents options include snapshots | [Checksum-verified release AST inventory](schemas/sdk-python-release-definitions.json) |
| JavaScript SDK 2.25.0 | Package release/version/gitHead captured; detailed code parity not inspected | [Registry metadata](schemas/sdk-js-version-manifest.json) |
| MCP npm package 3.4.2 | Package version matches observed server version; matching number does not prove identical deployed code | [Registry metadata](schemas/mcp-package-version-manifest.json) |

The required MCP `objective` is a **live-discovered difference** from PR #51's
SHA-pinned source audit, which described its absence. Preserve both observations
as evidence from different surfaces/times; source registrations are not live availability.
The catalogs retain names, descriptions and full input schemas. An `idempotentHint`
does not establish safe billing retries.

No MCP tool was executed. Its output formatting and metadata preservation therefore
remain **source-backed, not execution-verified**. No authenticated MCP session was
opened: the sources reviewed do not explicitly guarantee zero billing for authenticated
metadata discovery. Keyless discovery is documented free. The authenticated/keyless
catalog difference and `agent_run` entitlement remain unverified.

## Limits, retention and evidence classification

The [pricing source](https://exa.ai/docs/admin/pricing) was reviewed immediately before
execution. Search highlights had no additional reported fee on this three-result call;
standalone text retrieval reported $0.001. No pricing generalization beyond these inputs
or account billing settlement follows. Reservations conservatively included possible
content charges and retained contingency.

The [public terms](https://exa.ai/assets/Exa_Labs_Terms_of_Service.pdf) and Atlas guidance
do not establish unrestricted redistribution of third-party source pages. Wire output
was processed in memory; factual metadata/field shapes/content lengths/hashes were
saved. This is a **legally conservative representation**, not a complete raw-response
archive. Published schemas and metadata are the requested capability definitions.
Gitignored local files contain only public documentation/registry captures, never
credentials. Requests use synthetic, nonsensitive queries, with no PII application data.

- **DOC:** public specifications, pricing/source references, package release metadata.
- **SRC:** Python SDK release definitions extracted without executing the SDK.
- **DISCOVERED:** actual MCP initialization/catalog outputs, limited to keyless visibility.
- **EXECUTED:** eleven actual REST requests, with retained output representations.
- **UNVERIFIED / INCONCLUSIVE:** billing receipts, parameter effectiveness, deep synthesis,
  authenticated catalogs, MCP execution, general search quality or provider superiority.

Thirty deterministic unit tests validate CLI/dry-run behavior, sanitizer, durable admission,
both ceiling checks, locking, seal, ambiguous reservations, replay, checksum floor,
and redirect prevention. They establish no semantic Exa capability. Offline integrity
checks verify request/output hashes, request fingerprints, ledger references, computed
reservations, the complete eleven-call basket, and schema derivation.

## Subsequent-tranche priorities (not executed)

1. Obtain provider confirmation of authenticated MCP metadata billing and hosted
   retry limits. Then capture authenticated catalog differences and consider a
   single bounded advanced MCP execution. No finite hosted retry cost bound was proven.
2. Use a controlled objective contrast and a domain exclusion targeting a host actually
   present in the baseline. The current objective/exclusion observations are inconclusive.
3. Test Contents `urls` alias, query-focused highlights, and cache/snapshot controls
   with explicit bounded single-page requests. Capture minimally necessary telemetry.
4. Assess deep structured-output/expansion controls only after confirming any synthesis
   add-on maximum; no assumed bound or new paid LLM service.
5. Reconcile dashboard billing against request IDs before relaxing any retained exposure.

A concrete next REST basket could use **four auto searches and two single-page
Contents calls**, reserved at **$0.084** under the current policy. Exact requests
and any changed ceiling must be reviewed after explicit user approval. No second
tranche, budget increase, high-cost Agent/Connect/Websets/persistent resource,
or automatic merge occurred.
