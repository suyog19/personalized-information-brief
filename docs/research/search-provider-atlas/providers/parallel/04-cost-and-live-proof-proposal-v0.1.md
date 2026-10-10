# Parallel — preliminary verification evidence plan and cost gate

**Prepared:** 2026-10-10  
**Status:** Research proposal only. **No Parallel expenditure authorized.**  
**Basis:** official published pricing and the Atlas evidence protocol.

## Source-backed prices
- PAR-PRICE-001: https://docs.parallel.ai/getting-started/pricing (verified 2026-10-10).
- Search `turbo`/`fast`: $0.001 per request up to 10 results; `basic`/`advanced`: $0.005 per request; additional results $0.001 each.
- Extract: $0.001 per URL.
- Image Search: $0.001 (`fast`) or $0.005 (`advanced`) per request, including up to 20 results.
- Entity Search: $0.005/request, 100 results included.
- Responses: $0.01 low / $0.05 medium / $0.25 high per successful response.
- Task: $0.005 lite through $2.40 ultra8x per successfully completed run, depending on processor.
- Monitor: $0.003 lite / $0.010 base per check.
- FindAll: fixed plus per-match and possible enrichment fees; not suitable for an open-ended first experiment.
- Provider's 'failed Task not billed' statement does **not** establish client-side cancellation/idempotency or exact invoice impact in ambiguous cases.

## Proposed small proof basket (not authorized)

| Capability | Test count and charge assumption | Base USD |
| --- | --- | ---: |
| Search modes | 2 turbo, 2 fast, 2 basic, 2 advanced (10 results or fewer) | 0.024 |
| Search objective/query variations and filters | 4 advanced + 2 fast | 0.022 |
| Extract known URLs | 6 URLs | 0.006 |
| Image Search | 1 fast + 1 advanced | 0.006 |
| Entity Search | 2 calls | 0.010 |
| Responses low | 1 call | 0.010 |
| Task lite/base | 1 each | 0.015 |
| **Published tariff base subtotal** | | **0.093** |

**Estimate only:** $0.093 plus possible extra results, content, retries and unmodeled account-specific charges. For a future approved representative proof suite, recommend a separate **$0.50 absolute accounting allocation** with isolated first tranche **$0.15**, retaining worst-case reservations, not claiming the allocation is a provider invoice cap. Prefer beginning with Search/Extract/MCP before paid Task/Responses. The final test matrix should be adjusted after exact OpenAPI and MCP schemas are captured.

## Priorities before seeking execution approval

1. Capture Parallel's machine-readable OpenAPI and published SDK signatures with dated hashes.
2. Capture free/keyless Search MCP initialize/tools/list without paid tool execution if its documented free nature is applicable; record exactly which tools/schemas are returned.
3. Inspect Search MCP billing behavior for authenticated search and retry ambiguity; distinguish protocol discovery from tool execution.
4. Define a concrete authorized operation basket with worst-case search-results and request counts, context limits, and persistent budget ledger.
5. Do not transmit user CanonicalIntent, personal knowledge or real account data; synthetic queries only.
6. Execute in independently isolated `research-poc/search-provider-atlas/parallel/` code, NOT PII application/Runtime.
7. Do not consume or transfer any Exa authorization.

## Explicitly excluded from first live round

FindAll creation, persistent Monitors, high-cost Task processors, Responses high, non-Parallel data connectors, enterprise subscriptions, uncontrolled multiple-agent MCP research and paid platform integrations.

## Evidence requirements

Request manifest and provider response (sanitized/rights-respecting), SHA fingerprints, timestamps, accepted JSON fields, session and usage identifiers, latency, pricing method, ambiguous charges, full outcome status and reproducible PowerShell commands. Repository code and data privacy preservation per Atlas charter.

**No actual Parallel API/MCP provider calls were made during this budget planning.**
