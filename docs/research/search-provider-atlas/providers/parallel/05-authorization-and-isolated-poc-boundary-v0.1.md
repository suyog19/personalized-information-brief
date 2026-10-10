# Parallel Capability Atlas — Live Verification Authorization

**Date:** 2026-10-10
**Decision:** Project owner explicitly approved a separate Parallel POC budget.
**Status:** Authorized ceiling recorded; this document records no provider execution.

## Authorized scope

- **Total new Parallel provider spending allocation:** **USD $0.50**.
- **Initial execution tranche:** **maximum USD $0.15** in reserved exposure, including ambiguous calls and plausible billable extras.
- Remaining USD $0.35 is reserved for later explicitly scoped tranches; do not automatically consume it after the first tranche.
- **Exa's separately approved budget and exposure are unaffected.** No pooling, transfer or use of PII Research Agent's evaluation/browsing reserve.
- This authorizes a **controlled capability-verification POC** for Parallel only, using synthetic and non-personal inputs; it is not authorization for arbitrary Task/FindAll/Monitor/Responses runs or subscriptions.
- Never treat a tariff estimate, provider-reported usage or unused free credits as a guaranteed invoice limit.
- If the maximum exposure of a requested operation cannot be credibly bounded, omit the call and report the limitation. Do not dispatch an operation merely because $0.50 was approved.

## Required isolation and secrets handling

- Keep all POC code in `research-poc/search-provider-atlas/parallel/` (or equally isolated directory), separate from `src/pib/`, Runtime, migrations, API/UI, production config and application dependencies.
- `PARALLEL_API_KEY` exists as a **Windows user-level environment variable**. Read it only at runtime. Never commit, print, persist, or forward the secret except the intended authenticated Parallel call. Check child-process inheritance safely.
- First capture current API/OpenAPI schemas, release identifiers, MCP keyless/authenticated tool catalogs where their billing model permits safely.
- Implement conservative pre-dispatch accounting and append-only durable ledger, including ambiguous or timed-out exposure, no automatic retries, idempotent replay fence, explicit seal, and separate first-tranche and aggregate authorization checks.
- Save actual requests and legally retainable response evidence with timestamps, request IDs, HTTP/MCP status, elapsed time, redaction and hashes; separate raw/controlled artifacts from sanitized Git-eligible evidence.
- Do not run mock LLM outputs as evidence that real Parallel capabilities work. Local tests may verify engineering safety only.
- Reconcile actual vendor billing separately before claiming exact realized spending.

## Execution sequence

1. **Documentation/schemas only:** obtain current GA `/v1/search` and `/v1/extract` contracts, MCP server tools, SDK and pricing/retention references. Prefer freely accessible public metadata without credentials.
2. **POC build and offline safety tests:** independent CLI, deterministic lint/unit/integrity tests, dry-run requests and reservation plan; no paid dispatch until tested.
3. **First tranche:** bounded, representative Search modes/objective/complementary queries/source controls/Extract and permitted MCP operations, under the USD $0.15 exposure limit. Prioritize low-cost capability proofs.
4. **Report:** actual execution evidence, verified and unverified capabilities, latency, result shapes, observed charges vs holds, any provider/API/MCP drift, remaining headroom and recommended next tests.
5. **Stop and seal:** do not advance into the remaining USD $0.35 or any unknown-cost service automatically. Open separate POC PR, do not merge without review.

## Boundaries

Exclude irreversible/persistent resources, high-cost and unknown-cost Task processors, FindAll generation, ongoing Monitors, third-party enrichments, uncontrolled retries, other LLM vendors, production integration or provider selection unless separately approved after a concrete cost proposal.

### Source of cost estimate

See [04-cost-and-live-proof-proposal-v0.1.md](04-cost-and-live-proof-proposal-v0.1.md), with a published-tariff illustrative basket of USD $0.093 before extras and retries. The originally proposed USD $0.50 is **now approved**; USD $0.15 first tranche remains the immediate execution cap.

**Evidence status:** decision record; no Parallel provider calls reported by this document.
