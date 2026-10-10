# Perplexity — First-tranche execution evidence reconciliation

**Date:** 2026-10-10. **Evidence class:** EXECUTION-VERIFIED for specific REST cases; LIVE-DISCOVERED for *local* official MCP catalog; DOC/SRC for hosted tool behavior.

**Primary evidence:** [PR #59](https://github.com/suyog19/personalized-information-brief/pull/59), tested head `0db1319c2f3a6b15a6b9dc5b510008cf25996558`, squash-merged as `dfb6e019a968b07f6a6209ecc607d5bd99f24bcf`. [Execution report](https://github.com/suyog19/personalized-information-brief/blob/dfb6e019a968b07f6a6209ecc607d5bd99f24bcf/research-poc/search-provider-atlas/perplexity/REPORT.md).

## Real Search API behavior

- Eight authenticated standalone REST /search requests succeeded once each with no paid retries: Standard, Fast, multi-query, domain, publication date, recency, language/country and 20-result Fast.
- All responses exposed only top-level `id` and `results`. Result entries included title, URL, snippet, date and last_updated; no billing/cost/usage, warning, cursor or per-query attribution metadata was returned.
- Single Standard and Fast sample returned identical ordered source locators, although latency differed modestly. This is no performance benchmark.
- One multi-query request combined complementary documentation queries and returned one pooled ranked list, with no attribution for which sub-query produced each result. That is a real capability plus a real transparency limitation.
- A domain-constrained call returned only docs.python.org hosts. Returned dates for date/recency cases were consistent with requested windows but original source publication dates were not independently verified.
- Language and India country settings were accepted, but their actual causal impact on ranking and content language was not established.
- Fast with max_results 20 returned exactly 20 ranked objects; this does not prove universal range/limit behavior.

## MCP and SDK facts

- Official installable MCP package `@perplexity-ai/mcp-server` version 1.3.0 was actually initialized in a **network-denied, in-memory harness**. Four tools were discovered: `perplexity_search`, `perplexity_ask`, `perplexity_reason`, `perplexity_research`; none executed.
- Hosted API MCP at `https://api.perplexity.ai/mcp` and separate docs MCP remained **unverified live**, as no hosted initialize or tools/list was attempted.
- Local MCP Search accepted a single query string and omitted REST multi-query, language, publication/update date windows, result total-token control and people search. Published REST, Agent and MCP are not equivalent interfaces.
- Official SDK source inspections revealed Python types omit Fast Search while TypeScript includes it. SDK type differences are static observations, not execution-proven rejection of Fast by Python clients.
- SDK default retries may amplify uncertain paid exposure; actual POC used single-attempt HTTP.

## Financial reconciliation and legal limits

| Measure | USD |
| --- | ---: |
| Perplexity aggregate authorization | 0.300 |
| Initial tranche ceiling (now sealed) | 0.150 |
| Provider tariff estimate, eight successful requests | 0.032 |
| Permanent conservative reserved exposure | 0.064 |
| First-tranche unused headroom (sealed) | 0.086 |
| Remaining subsequent tranche allocation (untouched) | 0.150 |

Actual provider billing remains unreconciled. Perplexity's Search Addendum separately limits use of personal data and assumptions about provider use/output rights. Only synthetic, nonpersonal queries were sent; factual locators/metadata/observations were retained subject to the POC's conservative interpretation. Do not claim that all source excerpts may be freely stored or redistributed.

## Verification

- 33 standalone POC tests, 625 repository unit tests, Ruff, mypy, evidence/secret integrity, and all nine GitHub CI checks passed at tested head.
- No production PII application, Runtime, migrations, UI or other provider evidence altered.
- Unverified: hosted MCP catalog/execution, account billing, Agent/Sonar research lifecycle and costs, long-tail retrieval, independent relevance/recall, full content rights and broad operational reliability.

**No additional Perplexity provider calls were made to produce this summary.**
