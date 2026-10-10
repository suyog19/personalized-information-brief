# Exa, Brave and Parallel completion audit

Research date: 2026-10-10. Baseline current main:
`b6a4988d31821b912ac6c7cd05baaf9696bb2d20`. One coordinated assignment, three
independent provider investigations. No ranking, provider selection, production
implementation, new benchmark, Firecrawl investigation or provider expenditure.

## Review entry points and completion state

| Provider | Final inventory / operational detail / closure | Public research state | Historical execution state |
| --- | --- | --- | --- |
| Exa | [Matrix](providers/exa/11-final-capability-matrix-v0.1.md), [contracts/source discoveries](providers/exa/13-operational-contracts-and-source-discoveries-v0.1.md), [closure](providers/exa/12-closure-and-remaining-gaps-v0.1.md) | Captured official index, current main/team schemas and pinned clients/MCP/skills inspected; source-only beta Agent Monitors identified | Eleven REST successes; three authenticated hosted tools; Agent catalog only; no managed jobs/resources |
| Brave | [Matrix](providers/brave/06-final-capability-matrix-v0.1.md), [contracts/client audit](providers/brave/08-operational-contracts-and-client-audit-v0.1.md), [closure](providers/brave/07-closure-and-remaining-gaps-v0.1.md) | Captured index/rendered endpoint tables and pinned MCP/CLI/skills inspected; no validating OpenAPI inferred | Ten REST successes; two entitlement errors; local catalog; Web tool blocked before network, INCONCLUSIVE |
| Parallel | [Matrix](providers/parallel/07-final-capability-matrix-v0.1.md), [contracts/interface gaps](providers/parallel/09-operational-contracts-and-interface-gaps-v0.1.md), [closure](providers/parallel/08-closure-and-remaining-gaps-v0.1.md) | Captured index/current+legacy schema differences/account schema and pinned clients/CLI/skills/public MCP inspected | Ten REST successes; two keyless Search tools; authenticated Search and Task catalogs, no Task tools/jobs |

All three are closed as **dated public documentation/source investigations**.
None is certified for production or fully executed. Public enumeration is not
proof that private betas, gated partner tariffs, every account entitlement or future
versions are known. Every live-execution gap remains visible instead of being
converted into negative capability claims. Paid follow-up is unnecessary for this
research closure, necessary for stronger operational claims.

## Inventory method and evidence boundaries

Read charter, evidence protocol v0.2, Perplexity closure standard, all three
historical provider dossiers/POC reports and merged PRs #50–#57. Traversed current
official `llms.txt` indexes: Exa 167 entries, Brave 48, Parallel 173. Entry counts
include specification/package/source/account links, not distinct products. Public
GET captures, hashes, retrieval dates and explicit failures are registered in
[closure evidence](closure-20261010/README.md). Relative spec links were resolved
against the index origin. No authenticated metadata query was made without a
reliable nonbillable basis; none was necessary.

Current functional specifications retain material fields, nested definitions,
defaults, constraints, security, responses and paths but omit prose/examples.
Brave projections are rendered reference tables, not executable validation.
Operation indexes prevent a large matrix from obscuring endpoint breadth. Pinned
source supplements schema-only discovery and records client retries/polling/fan-out.
Examples in dossiers are explicitly synthetic; no invented successful response.

Evidence labels are additive, not a maturity ladder:

| Label | Use in this closure |
| --- | --- |
| DOC | Current published contract, product/pricing/legal guidance; provider benchmark claims stay here |
| SRC | Inspected immutable client/server/skill implementation; not hosted deployment or entitlement proof |
| INDEPENDENT | External workload-specific investigations with methodological/conflict limitations |
| DISCOVERED | Historical actual protocol catalog/schema metadata; not a successful tool call |
| EXECUTED | Historical provider request/tool success with preserved evidence only |
| INCONCLUSIVE | Experiment occurred but intended claim not established, especially Brave local pre-network block |
| UNVERIFIED | Explicit missing behavior, legal permission, account access, invoice or live test |

## Corrections without rewriting history

1. Initial “not executed” dossiers predate successful later POCs. Their original
   statements remain; closures explain sequence and link later artifacts.
2. Exa live hosted schema differs from source declarations, including objective
   requirement and advanced mode omissions. Deep REST success does not imply MCP
   Deep exposure. Lost numeric MCP usage cannot be filled in after the fact.
3. Brave local policy rejected the canonicalization mismatch before dispatch.
   It is not a Brave outage. Context snippet counts are soft under the documented
   token-budget caveat; seven chunks do not by themselves establish token-limit failure.
4. Brave’s lawful structural record is not a retained readable search corpus.
   Standard result restrictions also cover generated results; caching advice is
   not an agreement exception.
5. Parallel Search MCP and REST inputs differ; connection-level overrides are not
   tool parameters. Null dates cannot validate freshness. Nonresumable Task events
   differ from resumable group events. Status names do not invent cancel endpoints.
6. Exa source-only Agent Monitors/backtests, Parallel Memory/licensed sources and
   compatibility-field limitations, and Brave official CLI/skills/x402 payment interface broaden earlier
   endpoint-centered inventories. Persistent Memory defaults and product-specific
   legacy/beta status affect production review.

## PR history anchors

| Merged PR | Role | Merge commit |
| --- | --- | --- |
| [#50](https://github.com/suyog19/personalized-information-brief/pull/50) | Charter/atlas scope | `3ee33a83e7c2cd334360f47daa1e344b158d44f5` |
| [#51](https://github.com/suyog19/personalized-information-brief/pull/51) | Exa documentation | `e7173c969453e7c1a169d95d684f8de60c298d3d` |
| [#52](https://github.com/suyog19/personalized-information-brief/pull/52) | Exa REST/keyless discovery | `00537cb27f4e76db39568e93b6be9bbc2711cc13` |
| [#53](https://github.com/suyog19/personalized-information-brief/pull/53) | Exa authenticated hosted MCP | `0152dcb338b71aa236d4b1c86a796dfa34b6ca37` |
| [#54](https://github.com/suyog19/personalized-information-brief/pull/54) | Parallel documentation/protocol | `7904a12502c99f830c399d8a2a348844b84c7db9` |
| [#55](https://github.com/suyog19/personalized-information-brief/pull/55) | Parallel REST/MCP | `b2abf6a8d064c2ff90d6bd90003f9f966916ee1e` |
| [#56](https://github.com/suyog19/personalized-information-brief/pull/56) | Brave documentation | `8a1504688054d4a133de7126814e42185269cd5a` |
| [#57](https://github.com/suyog19/personalized-information-brief/pull/57) | Brave REST/local MCP | `c9719501d43de9f7fdc8c1c14f15db7b8682308e` |

The Perplexity closure is a completeness/evidence standard, not a topology to copy
or a reason to normalize distinct products into Search. No historical artifact,
manifest, ledger, original dossier or POC implementation is overwritten.

## Production gates and bounded next work

See the [rights and independent-evidence dossier](privacy-rights-and-independent-evidence-v0.1.md).
Storage/redistribution, query training, partner licenses, personal-data terms,
stateful ZDR/deletion and Parallel evaluation publication need the operative
agreement. Published tariffs are not account invoices. Client timeouts/retries do
not prove cancellation/free reexecution. Recurring jobs, arbitrary external-tool
fan-out and additive enrichment have no universal conservative lifetime cap.

Each closure proposes separate unexecuted, conditionally bounded experiments.
First obtain applicable rights/entitlements and a verified maximum tariff; then
request a new explicit budget. Existing POC allocations and trial credits do not
authorize any new call. No proposed experiment was performed.

## Verification

The offline closure verifier checks functional references, source/coverage labels,
artifact hashes, internal file links and add-only changes against the immutable
main baseline. Existing provider evidence verifiers and deterministic controls
remain independent and are run without credentials or provider execution. A
dedicated CI job repeats these offline checks; repository Foundation CI supplies
lint, types, unit/full tests, builds, browser and durable-runtime checks. Final local
results and remote workflow conclusions are recorded in the PR, not claimed from
workflow configuration alone. Semantic evaluations are not applicable: production
semantic behavior did not change, and paid model evaluations are prohibited.
