# Perplexity — sealed first-tranche verification

**Verified:** 10 October 2026. **Scope:** independent capability research, not a
provider ranking or PII implementation. Documentation PR #58 remains separate.

## Actual Search executions and accounting

Eight real authenticated `POST https://api.perplexity.ai/search` requests ran once
each; all returned HTTP 200 and validated against the captured Search response
contract. No paid retry or ambiguous paid outcome occurred. Every original hold
remains retained. The tranche is sealed with **USD $0.064 retained exposure** against
**USD $0.032 published-tariff estimate**. Billing receipts/account debits, credits,
taxes and account-specific rates are unverified. First-tranche ceiling $0.15,
aggregate $0.30; $0.086 first-tranche headroom was left unused. The subsequent $0.15
was not consumed or automatically authorized.

| Evidence suffix (`PPL-REST-`) | Single latency ms | Results | Tariff USD | Hold USD |
| --- | ---: | ---: | ---: | ---: |
| standard | 435.74 | 3 | 0.005 | 0.010 |
| fast | 379.30 | 3 | 0.001 | 0.002 |
| multi-query | 457.76 | 3 | 0.005 | 0.010 |
| domain | 431.55 | 3 | 0.005 | 0.010 |
| date | 1491.41 | 3 | 0.005 | 0.010 |
| recency | 1867.24 | 3 | 0.005 | 0.010 |
| language-location | 462.55 | 3 | 0.005 | 0.010 |
| limit | 469.38 | 20 | 0.001 | 0.002 |

Published [pricing](https://docs.perplexity.ai/docs/getting-started/pricing) states
that Standard costs $0.005 and Fast $0.001 per successful request, including a
multi-query bundle. No token charges apply to standalone Search; successful empty
responses are billed. Each request reserved twice that fixed tariff before dispatch.
The raw wire responses stayed in memory only. Actual responses, projections,
source links, request IDs and dates are available in each evidence directory.

## Observed behavior and limits of proof

All eight responses had only `id` and `results` at top level. Each result exposed
`title`, `url`, `snippet`, `date`, `last_updated`; publication dates were sometimes
null. No response exposed usage, cost, warning, per-query attribution, ranking score,
pagination cursor or `server_time`. The manifests retain actual provider IDs and
allowlisted response headers. Their absence from these requests does not establish
that every account/option behaves identically.

Standard and Fast used the same synthetic Python itertools query, three-result
limit and content-token settings. Both returned the same ordered source locators:
the current Python itertools manual, its Python 3.12 version, and a Persian-path
development manual. Snippet lengths were 852, 1008 and 764 characters. Fast was
56.44 ms quicker in this pair; this is a single observation, not a performance
benchmark or quality comparison.

The multi-query request combined batched and pairwise documentation queries in
one HTTP request. It returned one three-entry ranked array, beginning with the
Python 3.10 manual, then current and 3.12 manuals. It did not return separate query
groups or attribution. Acceptance and pooled output are execution-verified;
complementary coverage and improved retrieval quality remain unmeasured.

The allow-domain request returned three `docs.python.org` locators, including a
Persian-path 3.13 manual. This verifies the observed host restriction in this call.
Exclusion lists, path-level domain matching and language effects were not isolated.

The publication-date request specified 01/01/2026 through 10/10/2026 for a synthetic
NASA Artemis technology query. Its three provider dates were 2026-08-11, 2026-02-27
and 2026-08-05, consistent with the requested range. The month-recency request
returned dates 2026-10-09, 2026-09-22 and 2026-09-24, also consistent with the
requested recency. These are provider-supplied dates; origin publication and
freshness were not independently verified. Last-updated date filters were discovered
in schemas but not executed.

The combined `search_language_filter: ["en"]` and `country: "IN"` request succeeded
and returned current/3.12 manuals plus their source-text URL. The Persian-path
locator observed in the baseline disappeared. Returned prose was not retained or
independently language-audited. This does not establish geographic ranking efficacy,
causal isolation between settings, or correctness over other languages/locations.

Fast Search with `max_results: 20` returned exactly 20 ranked entries. The preserved
sequence identifies technical manuals, documentation mirrors, tutorials and package
release pages. Snippets were shorter with the same total-content-token setting.
Character counts are observed; exact token counts/coverage cannot be established
without provider token usage or its tokenizer. No above-limit rejection was probed.

## Captured REST and Agent contracts

Functional OpenAPI 3.1 definitions were extracted from the current official API
reference; descriptions/examples were omitted. Search spec info version is 1.0.0.
The Search request schema composes query/content/country/language properties,
domain filters and date filters. Query is string or string array; documentation
limits bundles to five, though OpenAPI does not encode `maxItems: 5` on query.
Search modes are `web`, `fast`, `people`; `max_results` schema reaches 50 but docs
restrict web/Fast to 20 and reserve larger counts for people Search. People Search
was not authorized or executed. No pagination parameter is published in this schema.

The standalone Search schema exposes country, result/token limits, language/domain
filters, publication before/after, update before/after and hour/day/week/month/year
recency. It exposes no city/region/coordinate location object. These fields are
separate from Agent API configuration.

Agent OpenAPI captures `POST /v1/agent`, model/preset/tools inputs, streaming events
and response/usage definitions. `WebSearchTool` exposes web/Fast, filters,
`user_location`, token controls and up to 50 results; `FetchUrlTool` exposes
`max_urls` 1–10 and typed fetched-content output/events. Agent tool charges and model
tokens are distinct from standalone Search pricing. None of these Agent capabilities
were execution-verified or implemented in PII.

Additional functional specs capture standard/contextualized Embeddings, Decisions,
and Orchestrator Chat Completions, Responses, Messages and model-list routes.
They are **DOC only**. No models, embeddings, decisions or persistent resources were
created. The documentation index also reveals skills, authentication-token and
organization analytics routes; these were inventoried, not invoked.

## REST versus official MCP

Official npm package `@perplexity-ai/mcp-server` **1.3.0**, Git source
`c58e4ad254608952606f09a40934ab6cca65bfad`, was checksum verified before local use.
The successful live local catalog used the actual official server and MCP SDK
in-memory transport with fixture auth and outbound socket/fetch denial. This
transport choice is a harness implementation detail, not a claim about hosted MCP.
Exact negotiated protocol/server metadata, tool names, input schemas, output schemas
and annotations are preserved in the actual transcript.

Four tools were visible: `perplexity_search`, `perplexity_ask`,
`perplexity_reason`, `perplexity_research`. **None was invoked.** Published ask,
reason and research implementations use managed Agent presets fast, medium and high,
with variable tool/token costs; catalog visibility does not prove account entitlement
or a bounded execution price.

| Capability | Standalone REST | Live local MCP Search schema |
| --- | --- | --- |
| Query | String or array (docs: <=5) | Single string only |
| Modes | web, fast, people | web, fast |
| Result limit | Web/Fast <=20; people <=50 | number 1–20 |
| Per-page token limit | Schema 1–1,000,000 | number 256–2048 |
| Total token limit | `max_tokens` | Absent |
| Domain/recency/country | Exposed | Exposed |
| Language filter | Exposed | Absent |
| Publication/update before/after | Exposed | Absent |
| Search output | Ranked objects, `id`, optional date/update/server time | Formatted `results` string |

The pinned source formatter keeps title/URL/snippet/date in a text string, while
dropping REST request ID, last_updated and any usage metadata. MCP also returns
that string as structuredContent.results. Those output statements are **SRC**,
not tool-execution evidence. Local input schemas declare `additionalProperties:
false`, so omitted REST fields cannot be assumed available through the tool.

The published hosted endpoint is `https://api.perplexity.ai/mcp`, with Bearer or
OAuth authentication. **Hosted initialize/tools/list was not attempted**: the
source/catalog establishes the local metadata handlers, but a published explicit
zero-billing contract for hosted metadata was not established. Hosted retry behavior,
deployment/schema parity and account entitlement remain unresolved. The source
request helper contains one fetch and no automatic retry loop; hosted behavior is
not proven by that source. MCP idempotentHint is false; readOnlyHint does not imply
free or safe-to-repeat execution.

The separate `https://docs.perplexity.ai/mcp` is published in the official developer
plugin's connection definition without API-key headers. Its purpose is API-document
lookup. This is a **source-discovered connection**, not a captured live tool catalog;
exact deployed names/schemas and metadata authentication/cost semantics are unverified.

Two local harness bootstrap attempts produced no usable retained protocol response.
The second exposed the Node ESM native-Windows-path problem; switching the preload
to a file URL fixed it. A fixture-only diagnostic also timed out, and a keyless,
network-denied in-memory investigation established the alternative harness. These
were local engineering diagnostics, not Perplexity API executions or Search failures.
Their $0 ledger entries remain preserved, with explicit incomplete/rejected status.
CRLF translation affected readable-file hash declarations in the three local bundles;
append-only integrity amendments preserve the original files/manifests and supply
actual byte hashes. REST bundles are unaffected.

## SDKs and skills

Official general Python SDK **perplexityai 0.43.8** and TypeScript SDK
**@perplexity-ai/perplexity_ai 0.38.8** were fetched as integrity-checked archives and
inspected without installing or executing them. The Python Search annotation allows
web/people but omits Fast. Its additional `display_server_time`, `search_mode` and
`search_context_size` options also exceed the captured REST schema. TypeScript's
generated Search aliases include Fast plus these additional options. SDK definitions
are interfaces, not execution verification of undocumented REST features.
Both general SDKs default to two retries. This workbench uses its own single-attempt
transport, so SDK retry defaults cannot amplify paid exposure.

Search-oriented **pplx-srch-sdk 0.2.0** is a separate SDK with Python wrappers,
fan-out/dedup/checkpoint helpers and a native extension. Wheel hashes, published
Python signatures, repository paths and distribution platforms were captured.
The inspected wheel was macOS ARM64, chosen for source inspection only; it was not
installed. The current release/repository inventory lists macOS/Linux native wheels
and binaries, with no Windows wheel. Native retrieval implementation is not present
as readable source in that public tree. Runtime parity, hidden fan-out/retries and
Windows usability are unresolved; do not use it as evidence for this Windows REST CLI.

Official developer plugin source at
`1f1594c4250bb5cc97e69db78af3757cf2c8bc32` publishes three skills: CLI,
Search SDK and Sonar-to-Agent migration. Their frontmatter/headings, connection
definitions and licenses are preserved. Skills were inventoried as provider
artifacts; none was installed or used to execute requests.

## Rights, reproducibility and remaining questions

The [Search Addendum](https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search)
was reviewed alongside the general API terms and protocol v0.2. Search does not
automatically inherit other-product retention/ownership commitments; personal-data
inputs require separate written provider authorization. Search results are
public-web-derived output not owned by the customer. This POC retains factual
locators/hosts/dates, structure, hashes, counts, timings and investigator observations;
third-party titles/snippets and complete raw Search bodies are discarded. No claim
of unrestricted retention/republication rights follows. Direct legal-page capture
returned 403; browser review is separately recorded in source-reference.md rather
than mislabeling it a successful CLI capture.

Strengths verified in this sample: direct ranked JSON without model synthesis,
Standard/Fast acceptance, multi-query input in one request, usable source/update
metadata, observed domain/date/recency constraints, language/country acceptance and
20-result output. Limitations: no billed-cost/usage receipt, missing per-query
attribution, nullable publication dates, fewer local MCP controls, SDK type drift,
unverified hosted behavior, and no broad relevance or reliability study.

Open questions include hosted/docs MCP metadata billing and deployed catalog parity;
invoice reconciliation; exact token-limit semantics; excluded domains and update
filters; independently verified dates; other languages/locations; model-backed
Agent lifecycle/costs; native Search SDK internals; retention rights beyond factual
metadata; service reliability and broad retrieval quality. No further budget was
spent to answer these questions.

## Verification

Offline POC safety/integrity tests, Ruff lint/format and POC mypy are recorded in
validation.json. Repository checks with the repository virtual environment passed:
Ruff, formatting, mypy (150 production files), 625 unit tests and package build.
An initial run with the global Python environment found an unrelated predecessor
package installed under the same name and missing runtime dependencies; using the
repository environment resolved it without source changes. Dedicated Windows/Linux
CI runs controls and evidence checks without credentials or network provider calls.
Full foundation CI outcomes and final commit are reported in the PR/chat.

No production code/configuration, Runtime, migrations, UI, prior provider evidence
or documentation PR branch was modified. No merge is authorized or performed.
