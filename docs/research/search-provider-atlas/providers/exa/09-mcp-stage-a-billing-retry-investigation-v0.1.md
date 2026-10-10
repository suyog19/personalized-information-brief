# Exa hosted MCP — Stage A authentication, retry, billing feasibility

Date: 2026-10-10. Evidence: official DOC + SHA-pinned upstream SRC, **no paid tool calls in this stage**.

## Findings

1. Auth: Exa supports keyless, OAuth, and x-api-key header. Keyless is described as free/rate-limited. Authenticated connections bill against the team and expose `agent_run` by default. Explicit `tools=` replaces default selection.
   - EXA-DOC-MCP: https://exa.ai/docs/get-started/exa-mcp (modified 2026-09-22).
2. Public prices charge Search/Contents/Answer/Monitors/Agent operations. The pricing table does not list separate fees for MCP `initialize` or `tools/list`. **Absence of a listed fee is not a provider guarantee of zero charge.** Need account/provider confirmation before claiming billing safety.
   - EXA-DOC-PRICING: https://exa.ai/docs/admin/pricing
3. Retry behavior in pinned upstream MCP source:
   - `retryWithBackoff(fn, maxRetries = 2)` invokes at most **3 attempts** (initial + two), retrying only `ExaError` for HTTP 500, 502, 503, 504.
   - These retries are used in general search, advanced search, and page fetch wrappers. Backoff defaults to 1s then 2s.
   - `withTimeout` uses `Promise.race` against a timer. A timeout alone **does not cancel** pending provider request or prove that charging stops.
   - EXA-SRC-RETRY: https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/utils/errorHandler.ts
   - EXA-SRC-GENERAL: https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/webSearch.ts
   - EXA-SRC-ADVANCED: https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/webSearchAdvanced.ts
   - EXA-SRC-FETCH: https://github.com/exa-labs/exa-mcp-server/blob/e9c3b0126a3373eb1aeaca162e84d0791ff4c7f7/src/tools/webFetch.ts
4. General `web_search_exa` chooses auto unless configured otherwise and always requests highlights. Advanced search defaults to content text. They may have extra content-unit charges relative to bare REST searches.
5. PR #52 has already execution-verified **keyless** initialize/tools/list; live general search unexpectedly requires `objective`. Authenticated schema and paid MCP output behavior remain unverified.

## Cost risk and conservative approach

Published source suggests a simple wrapper may make up to three underlying POSTs. Thus a conservative reserve for an isolated one-off operation would need at least **three times the fully bounded per-POST worst case**, accounting for results, contents and optional summaries, **but this is not a guaranteed hard billing ceiling for the hosted server**.

Uncertainties:
- No attestation that hosted runtime matches inspected Git SHA.
- SDK/client/transport retries could add more attempts.
- Timeout or lost-response semantics could create ambiguous financial exposure.
- Default result counts/content options and account-specific tariff could differ.
- Agent execution and Connect are especially unsuitable for naive fixed-cost assumptions.

## Stage A conclusions and next gate

- **Safe to design a read-only authenticated tool-discovery probe** with no tool execution, provided user account or Exa confirms that protocol metadata discovery is non-billable. This has not yet been proven.
- **Do not execute hosted paid MCP search/fetch/Agent** until either (a) Exa supplies a billing/attempt bound applicable to hosted execution or (b) a narrowly scoped explicit experiment authorizes the calculated worst case while recognizing uncertainty. Do not treat transport timeout as spend fencing.
- **Alternative worth testing separately:** local self-hosted MCP from pinned source with retries disabled/fenced and the same isolated POC ledger; this tests protocol and tool execution semantics, but not the exact hosted service behavior. No change to PII production integration.
- No new charge or authorized tranche used in this stage; PR #52's sealed $0.30 tranche remains intact.

This document deliberately does not decide whether PII should use REST, hosted MCP, or local MCP.
