# Tavily — Consolidated execution authorization and mandatory safety boundaries

**Decision date:** 2026-10-10. **Project-owner instruction:** “Don't be too conservative... finish all Tavily execution in one go.”

## Interpretation and authorized ceiling

This supersedes the *separate-approval cadence* for the two already proposed Tavily verification groups, **not their safety gates**. The user authorizes a coordinated Tavily verification program based on the previously reviewed [07 exact proposal](07-exact-live-verification-proposal-v0.1.md), with these hard limits:

- **Aggregate Tavily reservation ceiling: 249 existing credits**, composed of **29 Core** (Search/Extract/Map/Crawl/selected MCP) plus **220 Research mini** (two task creations, reserve <=110 each).
- **Incremental cash spending: USD $0**, including no PAYGO, top-up, subscription or plan change.
- Current user-verified account: Free, PAYGO off, Auto upgrade off, key matching Windows user-level `TAVILY_API_KEY`, 990 existing credits after a displayed 10/1000 used. **Reverify before dispatch**; account facts can change.
- This instruction authorizes both sets under a **single coordinated campaign**, but preserves separate ledger partitions/operation IDs and requires phase-wise safety checks. Existing **sealed original 29-credit preflight-stop ledger is immutable**; do not reopen/reuse it. Build a new immutable approval/activation manifest for the combined run, and ledger(s) with full 249 ceiling and exact per-operation holds.
- No borrowing from Exa/Brave/Parallel/Perplexity/Firecrawl; no unplanned retries, hidden MCP fallback, changed models/tool use, or operation substitutions.
- User's request is *not* permission to exceed the 249 ceiling, incur cash, ignore personal/source rights, create uncontrolled public infrastructure, or use external LLMs.

## Execution target and stages

**Stage A:** Reconcile 29-credit Core plan and 11-credit Search-only recovery plan without double-dispatch. Execute each distinct planned operation at most once, reserving from one **aggregate** ceiling. Start with direct REST Search, Extract, Map, Crawl when owned HTTPS fixtures permit; selected MCP cases require exact outgoing-body interception and single-attempt enforcement.

**Stage B:** Two proposed **Research mini** experiments, each with its published 110-credit ceiling, if the account tariff, request/streaming recovery, rights/retention and async job ownership can be bounded and verified. Do not confuse published upper price with hard runtime cancellation/duration guarantee. Run one task first, inspect actual IDs, progress, usage and evidence, then authorize the *second within the approved allocation* only if the observed semantics support safe distinct-task recovery. No duplicate create on timeout.

**Stage C:** Reconcile actual invoice/usage signals, job state, ownership, legally permissible evidence and cleanup; seal campaign and report. Provider tasks that remain unresolved must remain fenced, not silently treated as cancelled.

## Required gating (do not weaken)

1. Fresh account confirmation of available **>=249 credits**, PAYGO disabled, Auto upgrade off, key-to-account match, $0 cash overflow. If any unverified, no dispatch.
2. Activate reviewed real single-attempt REST adapter and exact outbound guarded local MCP adapter; tests must demonstrate no hidden retry, fallback, body override, unauthorized destination or extra charge. **Skip unsafe MCP rather than masking it as REST success**.
3. Verify an **owned, rights-approved, public HTTPS synthetic fixture** appropriate for exact Extract/Map/Crawl/Search constraints: strict TLS, robots, known graph, content hashes, deterministic missing URL and no off-origin recursion. Existing Firecrawl fixture cannot be silently reused (previous TLS failures and missing Tavily calibration/table pages); separate publication/DNS/site modification still needs owner approval if required. If no compliant origin, execute only independent eligible cases, record exact blockers.
4. For Research, confirm per-task tariff/credit maximum applies to this Free account, model=mini, fixed input/tool bounds, task state, polling/event identity and stored-file/public fixture usage rights. If streamed creation could succeed without recoverable task ID, **do not execute streaming**; preserve its explicitly unverified status rather than retry creation. Never store third-party source prose without valid rights.
5. Conservative pre-dispatch durable reservations totaling <=249, USD cash zero, immutable stable IDs/payload hashes, cross-process locking, no auto retries, stop/seal on ambiguity or unexpected charge.
6. No prohibited public performance disclosure/benchmark, sensitive queries/user context or production PII changes.

## Additional-family boundaries

The plan lists twelve families blocked by missing entitlement, rights or pricing (Feedback/enterprise mutation, x402, hosted/keyless MCP, administrative writes, toolkit auto-fan-out, etc.). **Explore all through DOC/SRC and offline execution**; live execution requires new explicit authorization if it falls outside the exact 249-credit basket or an independently established finite tariff. The word “all” in the user's message cannot make unknown-cost operations safe or authorize provider account mutation.

## Required result

Run as many of the approved cases as safely possible in one coordinated pass, rather than returning for repeated routine cost approvals. Distinguish EXECUTED, DISCOVERED, INCONCLUSIVE, SKIPPED, BLOCKED with evidence. If essential preconditions fail, stop/record root cause and bring only that material decision back; no fictional completion claim.

**Documentation authorization is not actual execution proof.** No Tavily call was made by recording this decision.
