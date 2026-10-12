# Tavily — First live verification tranche authorization

**Decision date:** 2026-10-10. **Authorization:** Project owner explicitly approved the first Tavily verification tranche of **up to 29 existing Tavily credits with USD $0 incremental cash spending**. Approval is restricted to the exact Core basket in [07-exact-live-verification-proposal-v0.1.md](07-exact-live-verification-proposal-v0.1.md) and its machine-readable [live-verification-plan.json](sources/live-verification-plan.json).

## Authorized scope

- Eight Search cases, three Extract cases, two Map cases, two bounded Crawl cases and selected local MCP Search/Extract verification: **aggregate permanent conservative reservation <= 29 credits**.
- Windows user-level `TAVILY_API_KEY` is the credential source; never print, persist or commit its value.
- **No cash top-up, pay-as-you-go incremental charge, subscription change, extra account allocation or key rotation.** This is a credit authorization, not a purchase authorization.
- No other provider's budget, secrets, endpoints or POC resources may be used as substitute without prior approval.
- **Research mini task tranche (220 credits), hosted API MCP, documentation MCP, keyless search, Feedback writes, x402, enterprise key management and administrative mutation are NOT AUTHORIZED**.
- Read-only usage/logs may be inspected only after verifying their nonbillable semantics and entitlements. Paid account Logs are not automatically covered.
- First tranche must be sealed after execution or any safety stop. Unused headroom is not transferable to Research or follow-up work. Published fees are not an invoice.

## Preconditions before provider dispatch

1. Independently inspect actual account plan, available existing credits, billing/top-up settings, charging and entitlement via proven-nonbillable sources or user-verified dashboard. Ensure **>=29 credits available** and no incremental cash exposure is possible. User has approved $0 extra cash, so unknown PAYGO settings prevent dispatch.
2. Reconcile the exact requests and budget ledger against the current workbench; check operation IDs, cumulative reservation arithmetic and single-attempt REST transport.
3. Prepare an **owned, verified, strictly HTTPS** synthetic test fixture, confirming domain ownership, valid certificate, robots/access permissions, requested URL graph, content type, expected missing URL and no unexpected redirects/external links. Firecrawl's fixture must **not** be silently reused: its certificate status was unresolved and its authorization is separate.
4. Bind fixture and approved plan hash in a reviewed activation record and persistent cross-worktree ledger; every pre-dispatch hold must be durable and fail closed.
5. Paid local MCP Search/Extract cases require exact outbound request interception, disabled automatic retries/fallback, source/version pinning, a hard credit bound and provider-specific authorization gate. If those conditions cannot be demonstrated, **skip MCP calls**, preserve the unspent reservations and report the gap; do not broaden REST work to fill the budget.
6. Reject any unsupported pricing assumptions, undocumented fan-out, unknown credit multipliers, unbounded crawling, unexpected job creation, inability to attribute usage, or changed fixture/plan. Stop and seek fresh approval if necessary.

## Execution and evidence safeguards

- Preserve all previously merged Exa/Parallel/Brave/Perplexity and pending Firecrawl evidence/ledgers unchanged.
- POC only under `research-poc/search-provider-atlas/tavily/`, PR #64. No production PII Agent/Runtime/API/UI/migration changes.
- No retries after failed/ambiguous paid call, redirects, replay or repeated job creation. Durable job IDs before polling; timeout != cancellation; unresolved job fences subsequent work.
- Capture real sanitized request/response projections, status, provider IDs, timing, usage, credit ledger references, hashes, legally permitted human-readable source metadata and investigator observations according to Atlas evidence protocol v0.2.
- Where result-content retention rights are unclear, store only allowed factual metadata and authored interpretations; no raw third-party snippets or unlicensed text.
- Verify ledger, evidence integrity, credential scans, deterministic tests and applicable CI; keep PRs open/unmerged.
- Stop and seal after approved tranche or first blocking failure, report operation-by-operation executed/inconclusive/not dispatched statuses, conservative exposure, provider-reported charges and any observed account balance delta.

**Current evidence status:** This document is an authorization record, NOT proof of Tavily execution. No Tavily API calls are made by creating it.

## First-tranche status update

The owner subsequently authorized29 existing credits / USD0 for Core only.
[Actual preflight stop report](12-first-tranche-preflight-stop-v0.1.md) records
PAYGO enabled without a selected limit, unbound HTTPS fixture and disabled live
transport. All17 Core operations were NOT_DISPATCHED; the first-tranche ledger
is sealed with zero reservations. Historical proposed plan remains unchanged;
Research is unauthorized and final execution matrix/closure remains pending.
