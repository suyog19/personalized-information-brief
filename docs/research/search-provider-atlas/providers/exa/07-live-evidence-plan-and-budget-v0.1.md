# Exa — Bounded execution evidence plan and cost estimate

**Date:** 2026-10-10
**Status:** Proposed only. **No live Exa operations authorized by this document.**
**Purpose:** Upgrade selected DOC/SRC capability claims to EXEC-verified using real requests and saved responses.

## Current official tariffs (checked 2026-10-10)

Source: https://exa.ai/docs/admin/pricing (modified 2026-09-25)
- Search instant $0.004; fast/auto $0.007 each for <=10 results.
- Deep-lite/deep $0.012; deep-reasoning $0.015 each for <=10 results.
- Contents $0.001 per page **per content type** (text, highlights, summary), plus applicable page-summary extra fees.
- Answer $0.005/request; Monitors $0.015/request.
- Fixed Agent effort: minimal $0.012, low $0.025, medium $0.10, high $0.50, xhigh $1.00 per run.
- Metered Agent auto and ultra **not** in initial tests: defaults cap $5 and $20 respectively, plus Connect/enrichment fees.
- Batch has underlying request charges; discounts, if any, require separate confirmation.
- Websets and Exa Connect have variable resource/storage/provider charges; **exclude live creation** pending specific cost, lifecycle and deletion validation.

## Proposed representative test basket (illustrative; not run)

| Test group | Count / calculation | Estimated USD |
| --- | --- | ---: |
| instant/fast/auto base search | 3 instant + 3 fast + 8 auto | .089 |
| deep search variants | 2 deep-lite + 2 deep + 2 deep-reasoning | .078 |
| Contents | 30 single content-type page units | .030 |
| Answer | 3 responses | .015 |
| Monitors | 2 billable search runs | .030 |
| Batch | 4 underlying auto searches | .028 |
| Agent | 1 minimal, 1 low, 1 medium, 1 high | .637 |
| **Indicative subtotal** | | **.907** |
| Extras / experiments / rounding contingency | Content combinations, >10 results, additional follow-up | **up to 1.093** |
| **Proposed TOTAL hard ceiling** | Per-experiment and aggregate enforcement mandatory | **2.000** |

Notes:
- Some tests may need repetition to establish behavior; **not** quality or reliability statistics.
- “All evidence” cannot be claimed from this basket; it proves representative behavior only.
- Hosted MCP initialize + tools/list may be non-billable protocol operations, but confirm auth/terms and zero cost before using credentials. An MCP **tool execution** may invoke a billable provider request even if it is called “MCP”.
- API-key availability is not spending authorization. Never put API key in Git.
- Exa may grant monthly free credits, but do not treat such credits as an authorization substitute or guaranteed credits for this account.
- For a truly exhaustive sweep (every category, parameter combination, auth mode, data source, service tier, enterprise limits), cost is **not reasonably bounded** without a separate scope and plan. Some access may be unavailable on self-serve.

## Evidence to save per executed call

1. Stable evidence ID, timestamp, provider/API/SDK/MCP version, logical operation ID, request method and URL.
2. Sanitized exact request fields, input variants, selected capabilities, auth mode (never credentials).
3. Raw response in controlled storage **only if license and retention terms permit**; public/shareable redacted response, hash, HTTP/MCP status, error codes, latency.
4. Provider reported requestId and costDollars (estimate); settle against provider dashboard separately.
5. Claim proven, status (DOC/SRC/LIVE_DISCOVERED/EXEC_VERIFIED), limitations and impossible-to-conclude properties.
6. Capture error/ambiguous requests separately; never blindly retry paid calls if provider idempotency is unknown.

## Sequential approval and safety gates

A. **Now, no spend:** finish references, public source schemas, compare REST/MCP interfaces, and prepare test cases.
B. **Before live API calls:** user explicit spending approval; confirm account balance/available credits, pricing, provider rights and allowed data. Use *synthetic, nonsensitive queries*.
C. **Technical spending guard:** aggregate cap and per-operation admission/fencing. Reserve worst-case response charges before dispatch; block if cap unavailable; track ambiguous exposure rather than retry.
D. **First tranche:** execute basic Search/Contents/MCP proof with an allocation e.g. $0.30, review results and actual billed spend before deeper tools.
E. **Second tranche:** if separately approved in the same ceiling, Agent high and managed workflows only after case-by-case maximum exposure checks.
F. **Excluded until separate authorization:** Agent auto/ultra, xhigh (unless deliberately substituted), third-party Connect/enrichment, Websets persistent dataset creation, Enterprise capabilities or paid subscriptions.

## Sources
- https://exa.ai/docs/admin/pricing
- https://exa.ai/docs/reference/search
- https://exa.ai/docs/reference/get-contents
- https://exa.ai/docs/reference/agent-api/create-a-run
- https://exa.ai/docs/get-started/exa-mcp

No paid provider execution performed.
