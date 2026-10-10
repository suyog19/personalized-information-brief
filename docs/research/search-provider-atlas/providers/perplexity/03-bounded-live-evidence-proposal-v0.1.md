# Perplexity — Proposed proof matrix and budget planning (not authorized)

> Dated investigation record. Consult the [final capability matrix](09-final-capability-matrix-v0.1.md) and [closure](12-first-pass-closure-v0.1.md) for reconciled current evidence and the sealed-tranche status.

**Prepared:** 2026-10-10. **Approval status:** no Perplexity experimental spend approved; no key location confirmed. No API operations executed.

## Published price inputs

- Search API standard: $0.005 per successful request.
- Search API fast: $0.001 per successful request.
- Each request can include up to five queries without changing the per-request Search tariff, based on published pricing.
- Agent API tools bill separately from model tokens; model-backed MCP ask/reason/research require a detailed operation-specific estimate and are excluded from first-pass verification.
- Sources: https://docs.perplexity.ai/docs/getting-started/pricing ; https://docs.perplexity.ai/docs/search/quickstart .

## Representative prospective test basket

| Test area | Quantity | Base estimate |
| --- | ---: | ---: |
| Search standard | 3 | $0.015 |
| Search fast | 3 | $0.003 |
| Multi-query standard and fast | 2 (1 each) | $0.006 |
| Domain/date/region/language constrained Search | 4 standard | $0.020 |
| **Base subtotal** | **12 Search requests** | **$0.044** |

Proposed **first-tranche reservation of USD $0.15** and **aggregate Perplexity authorization of USD $0.30**, not yet approved. This provides room for uncertainties, but is not a guaranteed invoice cap. Workbench must reserve worst-case cost, avoid retries on ambiguous responses, preserve ledger and seal the tranche.

## Metadata-only discovery questions

- Does hosted MCP authenticate via the account's key without incurring charges for initialize/tools/list?
- Exact current tool catalog and input/output schema; version differences from source.
- Are Search requests limited to 20 results in all modes and what per-result metadata is returned?
- Is usage/request ID/cost available in REST vs MCP outputs?
- Does either interface alter the requested query or conduct hidden follow-up work?

## Preserve intelligible evidence

Use Atlas evidence protocol v0.2, while respecting Perplexity's specific terms. Actual permitted title, URL, date, source and short excerpts where reuse rights are established; machine integrity hashes and response shapes regardless. If rights are unclear, record human-readable observations and lawful metadata without copying restricted source text. Never invent or reconstruct content from hashes.

## Stop conditions and approvals

- Need user to confirm where `PERPLEXITY_API_KEY` is supplied (ideally Windows user-level env) or to connect an authorized alternate.
- Need explicit Perplexity-specific cost approval before dispatching billable requests.
- Never use Exa, Parallel or Brave allocation for this experiment.
- Avoid model-backed deep research, paid Agent presets, finance/people tools, long-running jobs, subscriptions or other providers without distinct cost bounds.
- Keep isolated `research-poc/search-provider-atlas/perplexity/`; no PII code changes.
