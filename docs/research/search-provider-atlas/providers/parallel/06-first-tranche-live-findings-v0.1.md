# Parallel — First-tranche live verification reconciliation

**Date:** 2026-10-10. **Evidence class:** Real execution and live discovery, from isolated POC [PR #55](https://github.com/suyog19/personalized-information-brief/pull/55), commit `63deead594e07a84a0d1e7671a1ec996ce919bc8`. This document summarizes independently reviewed report and GitHub CI; **PR #55 is open and unmerged at reconciliation**.

## Execution-backed findings

- Ten authenticated REST requests succeeded (HTTP 200), covering four Search modes, objective, complementary queries, domain/path and freshness settings, source exclusion/localization, Extract and fast Image Search.
- Search reports `search_id`, `session_id`, `results`, `warnings`, `usage`. A `metadata:null` field appeared that was absent from the captured response schema. Results with accepted `after_date` had null publication dates; date-filter efficacy is not independently established.
- An objective and complementary query set were accepted. Output differed from some baseline cases, but stochastic variation and other input differences preclude causal inference or claims of superior relevance.
- Extract returned an excerpt plus bounded full-content representation, but origin fetch/cache freshness was not proven by the retained metadata. Image Search fast returned image metadata; no images were fetched.
- Live Search MCP 1.27.0 (keyless and authenticated) exposed `web_search` and `web_fetch`. Task MCP 1.0.5 exposed `createDeepResearch`, `createTaskGroup`, `getResultMarkdown`, `getStatus`. Actual Search and Fetch tools were called only **keylessly**, with documented free access. Task creation was never invoked.
- Search MCP `web_search` requires objective AND search_queries. REST Search requires search_queries but objective is optional. The MCP input schemas do not offer REST's per-call advanced search controls. MCP output wraps JSON inside text content and omitted numeric usage.
- Python/TypeScript SDK 1.3.5 source inspection and 14 published skill files are captured as SOURCE/DOC evidence, not execution proof. TypeScript defaults include automatic retries, so exact client configuration matters for budgets.

## Cost and limits

| Metric | USD |
| --- | ---: |
| Parallel approved aggregate ceiling | 0.500 |
| First-tranche ceiling (sealed) | 0.150 |
| Tariff-estimated cost of paid requests | 0.022 |
| Retained conservative exposure | 0.044 |
| Retained headroom within first tranche (sealed, not reusable) | 0.106 |
| Later reserved authorization | 0.350 |

Retained exposure is not actual billed cost. Provider billing dashboard was not reconciled. No next tranche is authorized for execution automatically.

## Verification and traceability

- [PR #55 report](https://github.com/suyog19/personalized-information-brief/blob/63deead594e07a84a0d1e7671a1ec996ce919bc8/research-poc/search-provider-atlas/parallel/REPORT.md)
- 26 isolated POC tests, 625 repository unit tests, Ruff, mypy, build/evidence integrity and all nine GitHub CI jobs passed at `63deead5`.
- The original Exa evidence and PII application/Runtime remain unchanged.
- No paid Task, Responses, FindAll, Monitors, Entity Search, authenticated MCP tool execution, broader corpus-quality evaluation or extra provider.

## Unresolved

Actual invoices, freshness filtering behavior, authenticated MCP tool execution cost/retries, asynchronous research lifecycle, result relevance and recall, legal limits on source-content retention, operating reliability at scale.

No broad platform ranking or PII architecture recommendation follows from these narrow live capability checks. No additional paid calls were made in producing this reconciliation.
