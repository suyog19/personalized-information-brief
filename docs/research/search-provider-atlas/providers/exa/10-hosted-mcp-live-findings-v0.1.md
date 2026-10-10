# Exa hosted MCP: independently captured live findings (PR #53)

**Date:** 2026-10-10  
**Evidence grade:** LIVE-DISCOVERED + EXECUTED.  
**Source:** [PR #53](https://github.com/suyog19/personalized-information-brief/pull/53), commit `bc87bf683764109f9c049bf4f97a69f8ecba66a9`; [isolated execution report](https://github.com/suyog19/personalized-information-brief/blob/bc87bf683764109f9c049bf4f97a69f8ecba66a9/research-poc/search-provider-atlas/exa/hosted-mcp/REPORT.md).  
**Status:** PR #53 open, evidence verified through read-only review, CI eight of eight succeeded. This document does not merge it or authorize new calls.

## Authenticated catalog and execution facts

Hosted server: `exa-search-server` version `3.4.2`, negotiated MCP protocol `2025-03-26`. Authenticated default `tools/list` showed `web_search_exa`, `web_fetch_exa`, and `agent_run`; authenticated explicit selector added `web_search_advanced_exa`. These were captured in live requests/responses and schemas. Keyless earlier catalog did not include `agent_run`.

Three tool calls succeeded:
1. General search: query + required objective + 2 requested results; returned formatted text of 3,570 characters, 1,513.45 ms.
2. Advanced search: auto mode with docs.python.org restriction, 2 results and 500-character text limit; returned JSON inside an MCP text block, 1,914.52 ms, reported estimate $0.007.
3. Known URL fetch: requested maximum 500 characters; returned formatted text block of 650 characters including wrapper, 352.93 ms.

**One advanced result had 504 extracted text characters despite the 500-character request.** This is an observed 4-character overrun, not an established systematic provider behavior. Fetch wrapper length does not prove extraction limit violation.

## API/MCP differences corroborated by execution

- General/fetch return rendered text (not full structured REST response). Advanced returns richer JSON text including request ID and reported cost for this test.
- MCP advanced search type enum excludes REST deep-lite/deep/deep-reasoning and does not expose `objective`; general search requires `objective` but has no observed mode/filter/content controls.
- Hosted response meta provided Exa usage values for A/C, but the execution-time evidence projector saved only types, not numeric amounts. The parser is fixed offline with tests; actual earlier numbers cannot be recovered.
- `agent_run` was available after authentication, **never executed**.
- A single request's apparent successful filtering does not establish search relevance, completeness, ranking effect or reliability.

## Budget and reservations

Earlier REST tranche retained $0.232 worst-case reservations (provider estimates $0.086). New hosted MCP tranche retained its entire $0.15 accounting hold. **Cumulative accounting holds $0.382** out of $2 approved. The new $0.15 is **not a proven provider billing cap**: unknown server retries and provider charging risk were explicitly accepted for the scoped experiment.

Only one numeric new MCP estimate of $0.007 was captured; it is **not total MCP cost**. Neither tranche was reopened; no new spending approved by this dossier. Actual billed costs unverified.

## Evidence integrity and safeguards

59 local POC tests; repository unit suite, Ruff, mypy and offline evidence integrity checks reportedly passed. **Eight GitHub CI checks independently confirmed successful for commit `bc87bf6`.** Existing PII app and Runtime code unchanged.

Actual request projections, response shapes/hashes, authenticated catalog metadata and ledger are retained in the isolated POC branch. No raw third-party page content was committed.

## Open questions

- Account billing reconciliation for REST and MCP.
- Complete numeric per-call Exa usage and any retry amplification in future runs.
- Agent-run tool semantics, cost and provenance, without executing it.
- Whether objective changes result quality; precise extraction limits; full REST/MCP tool parity.
- PII-level capability abstraction and production provider selection remain intentionally deferred.

**Conclusion:** Hosted Exa MCP functionality is execution-demonstrated for discovery, general search, advanced search and known-URL fetch. This does not establish suitability for PII production, superior retrieval quality, or unrestricted billing safety.
