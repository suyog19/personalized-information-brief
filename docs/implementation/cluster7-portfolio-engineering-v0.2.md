# Cluster 7 RES-02 / RES-08 portfolio engineering v0.2

20 October 2026. Completed offline engineering increment for owner review; not
functional acceptance or live-provider certification. The owner-approved v0.1
behavior baselines remain independently traceable:
[RES-02](cluster7-res02-behaviors-v0.1.md) and
[RES-08](cluster7-res08-behaviors-v0.1.md), each with its own requirement/test table.
The accelerated test mapping below supplements their original checkpoint scope.

## Baseline and bounded implementation

Starting HEAD: `e5fd9047fccc99f17ddff8019028eb5c44466757`, descending from
`sj-integrated@c04a2425d6d22b975e50174a4f7ba5e396d21d3f`. Existing behavior included
Exa metadata search, typed PII discovery contracts, an admitted simulated registry,
adaptive single/sequential research actions, authorized same-tracking research
history and World Knowledge, original-source inspection, provenance, durable
Runtime accounting and independent RES-05 evaluation. General public-web portfolio,
bounded parallel admission and exact redundant discovery prevention were missing.
Existing history retrieval was bounded authorized context, not a general relevance
search service; this increment does not claim to improve semantic retrieval.

The existing Research Agent / ResearchExecution / Runtime now execute a coherent
portfolio: typed provider contracts, an eligible versioned catalog, agent-selected
single/sequential/explicit bounded parallel discovery, original inspection and
unchanged independent review. There is no separate orchestration engine, fixed
provider ranking, compulsory fan-out, new ledger, vector database or supervisor.
Catalog stays `discovery-catalog-v0.1`; Research Agent/prompt v0.12, decision schema
v0.6, reuse guidance v0.2. Architecture and resolved review findings:
[readiness record](cluster7-portfolio-gate-a-v0.2.md). Contract:
[discovery/reuse](../contracts/research-discovery-reuse-v0.1.md).

## Provider operations and preserved differences

| Provider / capability | Implemented wire family and meaningful options | Known exclusions / admission caveats |
| --- | --- | --- |
| Exa `exa.metadata.v0.1` | Existing POST Search metadata discovery retained | Search candidates are not inspected evidence; no new Exa feature entitlement |
| Tavily `tavily.search.v0.1` | POST Search; general/news/finance, basic/advanced/fast/ultra-fast; domain preference/exclusion, language/country, dates, publication filtering, safety | No generated answer/raw-content evidence; domain preference is not a hard source guarantee; authoritative credits required |
| Parallel `parallel.search.v0.1` | POST Search; objective plus bounded additional queries; basic/advanced/fast/turbo; source/date/location and fetch-cache controls | No Task/Extract/monitor/managed research; captured `sku_search` usage required; search snippets discarded as evidence |
| Brave `brave.web.v0.1`, `brave.news.v0.1` | Separate GET Web and News; country/language/freshness; Web safety | Explicit retained/display rights and pinned request tariff required. Atlas account did not establish a storage exception; no assumed retention entitlement |
| Perplexity `perplexity.search.v0.1` | Standalone POST Search; web, separately tariff-admitted Fast, domains/recency/language/country, valid calendar-date bounds and token limits | No Chat/Sonar/answer API; Fast not advertised without separate tariff; request-priced response requires explicit tariff basis |
| Firecrawl `firecrawl.search.v0.1` | POST v2 Search discovery; web/news, domains/categories, tbs, location/country/safety | Acquisition/scrape/extract/crawl are separate capability families and not implemented here; `creditsUsed` and pinned per-credit basis required |

All five new provider adapters are OFFLINE_ADAPTER operations: capability admission
requires `httpx.MockTransport`, explicit tariff reference, synthetic credential
and current query/retention/display grant. Their HTTP clients cannot dispatch via
a live transport. Production composition/configuration is unchanged: DEV supports
only the existing Exa mode or disabled discovery; TEST registries and new offline
operations cannot be admitted as DEV/production capabilities. Adding an adapter
class is not provider enablement. Google/Microsoft, enterprise search, background
jobs and managed research remain outside this batch.

No new reconnaissance was performed. Exact dated Atlas sources used by adapters:

- Tavily `research-poc/search-provider-atlas/tavily/campaign/consolidated-20261010-v1`
  and its captured search executions.
- Parallel `research-poc/search-provider-atlas/parallel/plan.json` and retained
  `evidence/PAR-EXEC-*` executions.
- Brave `research-poc/search-provider-atlas/brave/schemas/web-get.json`,
  `news-get.json`, and BRV-REST web-filtered/news captures (10 October 2026).
- Perplexity `research-poc/search-provider-atlas/perplexity/schemas/search-openapi.json`
  and PPL-REST captures (10 October 2026).
- Firecrawl `research-poc/search-provider-atlas/firecrawl/schemas/v2-contracts.json`
  and `execution-20261012/evidence/search-{basic,filter,news}-01`.

Provider-specific filters retain captured semantics; fixture acceptance does not
prove live filter effectiveness, commercial entitlement or provider quality.

## Selection, financial safety and security

The platform owns eligibility and admission. The agent receives eligible operation
contracts, limits and costs with accepted need, evidence gaps, previous context and
objections. It selects meaningful options and may stop. There is no deterministic
claim that the model now makes intelligent choices: scripted decisions establish
coordination only. Model, prompt and schema attribution remain explicit.

A parallel choice names two or three separately identified operations. Runtime
checks each principal/version/IAM/rights/policy and reserves their aggregate bounds
before any HTTP dispatch. All share one run and accounting authority. Immutable
batch membership and durable dispatch markers in the existing PostgreSQL operation
ledger prevent late member insertion or cross-provider evasion of an ambiguous
operation. Prepared objects are request-bound and single-use. Partial results retain
known receipts; all dispatched siblings are awaited. A failed/revoked sibling can
conservatively block an undispatched sibling; unused reservation is not silently
released as a fabricated success. No retries are introduced.

Financial outcomes are separated by phase:

1. Invalid request before dispatch: typed rejection, no external operation, zero cost.
2. Authoritative known usage, including malformed metadata: retain actual charge;
   withhold unsafe content. Settled failure can inform a justified next selection.
3. Missing/malformed usage, HTTP uncertainty or incomplete dispatched response:
   retain STARTED exposure; no same-identity retry or different-provider fallback.

Exa and the common discovery router now preserve known charges during metadata,
privacy and release-time rights failures. Tariff overrun retains charge and freezes
new run admissions. Revoked replay never redispatches; cross-tenant and unauthorized
operations never reach the adapter. Provider-specific objectives and extensions are
included in privacy checks and complete effective-argument fingerprints.

## Controlled scenarios and independent requirement mapping

U = deterministic unit/control-path evidence, P = actual isolated PostgreSQL,
D = actual Dapr durable application flow with scripted model and mocked providers.
None establishes real-model semantics or live-provider verification.

| Requirements | Positive path | Negative / edge path | Tests |
| --- | --- | --- | --- |
| RES-02-01/02 | All seven public-web operations described; provider options survive wire encoding | Missing tariff/rights/credential/mock transport, unknown capability, wrong contract and invalid dates rejected | U `test_tavily_parallel_discovery.py`, `test_web_portfolio_discovery.py`, `test_portfolio_investigation.py` |
| RES-02-03 | News selection, objective-driven sequential complement, explicit two-member parallel set | No universal fan-out; duplicate parallel choice denied; same URL does not imply independent evidence | U portfolio investigation; D `test_portfolio_research_workflow.py` contract-news, sequential-complement, bounded-parallel |
| RES-02-04 | Independent authorization, aggregate reservation and durable batch receipts | Cross-tenant/unauthorized denial, revoked release/replay, incomplete batch, altered manifest/prepared object, mixed authority rejected | U `test_discovery_financial_batch.py`; P `test_discovery_financial_batch_postgres.py`; original discovery reuse regressions |
| RES-02-05 | Known charged malformed metadata followed by alternate provider | Uncertain usage stops fallback/retry/review; tariff overrun freezes work; successful sibling charge survives partial ambiguity | Same financial tests; D settled-fallback and ambiguous-stop |
| RES-08-01/02 | Authorized retained locator goes directly to fresh original inspection | Historical findings are absent from current observations; gaps and lineage preserved | U `test_repeat_reuses_locator_and_retains_current_evidence_coverage`; P `test_research_history_context.py` |
| RES-08-03/04 | Year-old locator freshly inspected; exact successful same-run search suppressed | Explicit justified revalidation executes; changed provider/options are distinct; same URL origins merge without independent evidence | U portfolio investigation repeat stale parameter, duplicate prevention and complementary-contract tests |
| RES-08-05 | Previous failure/gap/evaluator objection supplied to next contract; stop without further tool spending | Exhausted allowance stops; empty discovery yields honest INCONCLUSIVE; ambiguous outcome cannot synthesize evidence | U portfolio investigation; D no-results/ambiguous-stop; unchanged historical/sufficiency regressions |

Dapr exercises production ResearchExecution, router, Runtime admission, PostgreSQL,
Dapr dispatch, original-source inspection and the existing independent-review flow.
Its discovery counters run inside MockTransport, recording actual HTTP attempts;
inspection counters record actual controlled inspection invocations. Replay and
foreign-owner access checks remain in the existing journey. Cross-tenant denial is
separately asserted in PostgreSQL, including the same user in a different tenant.

## Measured reuse and efficiency

Paired new/repeat/stale fixtures use the same narrowly scoped question and current
original passage, `Measured result 42.`. New research makes **1 discovery + 1
inspection**. Both a relevant repeat and a year-old historical locator make **0
discoveries + 1 fresh inspection**: **one rediscovery avoided in each scenario**.
Searching merely to recover the already retained authorized source URL adds no
coverage in this fixture. The current inspection yields the same passage/content
SHA as the baseline, a new observation identity and current retrieval timestamp.
Previous context remains UNKNOWN/non-current and its unresolved gaps stay visible.
This preserves the fixture's narrow evidence coverage; it does not claim broader
research sufficiency or a monetary saving. Independent sufficiency remains RES-05.

A separate same-run test records one executed search, one identical successful
search suppressed, then one explicitly justified revalidation executed (two actual
HTTP calls for three choices). Provider/options changes remain distinct. Sequential
Tavily/Parallel returns three locators before merging, two distinct URLs, and two
provider origins for the shared URL, with zero observations until inspection.

Dapr observed discovery/inspection counts by case:

| Case | Discovery HTTP attempts | Original inspections | Outcome |
| --- | --- | --- | --- |
| New / contract-news | Tavily 1 | 1 | Existing independent review/publication journey passes |
| Sequential complement | Tavily 1, Parallel 1 | 1 | Same URL merged; additional context locator retained |
| Explicit bounded parallel | Tavily 1, Brave News 1 | 1 | Separate admitted operations and receipts |
| Settled fallback | Tavily 1, Parallel 1 | 1 | Known charge on withheld malformed metadata; justified alternate |
| No useful result | Tavily 1 | 0 | Honest INCONCLUSIVE, no fabricated absence claim |
| Ambiguous usage | Tavily 1 | 0 | FAILED, unsettled exposure, no fallback/review/rerun eligibility |

## Verification, costs and remaining work

Results and source attribution are retained in
[fixture receipt](cluster7-portfolio-fixture-results-v0.2.json). Commands used
`.venv-ci/Scripts/python.exe` (Python 3.11.9), existing TEST composition and synthetic
credentials. No production data, provider key, model response export or ledger is
committed. TEST uses its own PostgreSQL/Dapr containers, network, volumes and native
worker processes; DEV resources were not used or modified. Local TEST state is
retained; owned containers are stopped after verification.

- `scripts/verify.py fast --part python`: Ruff, formatting, mypy, unit/evaluation and
  Development inspection: 2,279 pass, five skip; mypy covers 241 source files.
  Development inspection enumerates 34 scenarios. Final counts are in the fixture receipt.
- `scripts/verify.py fast --part web`: 134 Vitest tests, TypeScript and Vite build pass.
- PostgreSQL: 75 pass across discovery financial batch, discovery reuse, research
  runtime, history context, research budget freeze and PostgreSQL runtime suites.
- Dapr portfolio: six scenarios pass, including the unchanged RES-05 reviewer flow.
- Separate RES-05 closure: 45 deterministic quality/registry checks pass. Browser
  verification was explicitly OWNER-DEFERRED; never PASS. No semantic re-test.

Actual external expenditure **USD 0**; no vendor credits, paid model/provider calls,
subscriptions, hosted CI, deployment or provider enablement. Monetary receipts in
tests are synthetic accounting inputs, not actual charges. Five Windows ACL skips
and two existing negative-fixture Pydantic warnings remain in the Python suite.
Sealed Holdout and live semantic evaluation were not inspected or executed.

Remaining live gates: separately approved transport implementation and provider
selection; personal credentials/entitlements and authoritative account tariffs;
query/retention/display/source rights (especially Brave storage); fresh live schema
compatibility and failure/usage reconciliation; real-model structured-output,
selection, complementarity, freshness, authority and stopping evaluation. Request
and credit pricing assumptions must be reconciled to the chosen account before
live admission. Existing authorized World Knowledge is reused unchanged; no new
cross-item semantic retrieval quality or freshness policy is asserted.

No actual Critical/Major blocker remains for this bounded offline batch. Live
eligibility and semantic acceptance remain unverified gates, not a claim of release
readiness. Five review lanes and cross-boundary review still apply. Owner decisions:
accept/reject this engineering checkpoint, choose the next live portfolio subset
and rights/tariff basis, and approve a separate bounded paid execution only if desired.
No paid provider is selected or enabled by this implementation.

## Separate RES-05 closure and integration readiness

RES-05 is owner-accepted Complete. Its housekeeping branch
`docs/res05-owner-accepted-closure@7231fae3d395acb48d165a2f531da3f3b5b53bda`
contains documentation, B04 witness and authoritative workbook closure separately,
with accepted evidence from `1d24463636e9f829e5ba7dddf079042385bc4a59`.
It is pushed, not merged. Provider engineering does not incorporate that branch or
promote RES-02/08 in the workbook. Reconcile cleanly when closure enters
`sj-integrated`; do not merge acceptance histories implicitly. This branch already
descends from the integrated RES-05 engineering baseline.

Active QA mapping digests were refreshed only for reviewed changed test files
(version assertions and preservation of a known provider charge on unsafe
metadata); derived coverage was regenerated. Historical Atlas evidence, checkpoint
receipts, frozen corpora, evaluator criteria and ledgers remain untouched.
The user's modified Microsoft Atlas integrity file and local review ZIP are excluded.
The feature commit containing this report is the reproducible implementation
revision; exact local/remote SHA is reported at handoff. No merge, PR, hosted workflow,
`main` change or RES-02/08 workbook promotion is part of delivery.
