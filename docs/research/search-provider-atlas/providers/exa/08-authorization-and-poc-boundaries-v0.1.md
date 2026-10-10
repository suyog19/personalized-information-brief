# Exa live-verification authorization and POC isolation

**Decision date:** 2026-10-10  
**Authorized by:** Project owner in architecture discussion  
**Scope:** Exa Search Provider Capability Atlas — real, representative capability-verification calls only.

## Authorization

- **Maximum cumulative incremental Exa provider exposure:** **US$2.00** for this Exa capability POC, including uncertain/ambiguous requests and provider-side extras.
- This is a **separate authorization** from PII Research Agent's PR #48 evaluation ledger and protected browser-testing allocation. Neither budget may be transferred, pooled or reset.
- Availability of free Exa credits is not itself authorization to exceed this limit.
- Approval does not cover other providers, enterprise subscriptions, metered Agent auto/ultra, external Connect fees, Websets paid persistence, other third-party data or non-Exa LLM services.
- If exact maximum per-call exposure cannot be bounded from provider terms and arguments, **do not dispatch**. Seek renewed approval.
- No claim of actual provider billing may be made solely from an estimated `costDollars` response; reconcile dashboard receipts when available.

## POC separation

Research POC code must remain isolated from the production PII application:
- Dedicated location `research-poc/search-provider-atlas/exa/` (or separate repository if explicitly chosen).
- Its own dependencies, commands and artifacts; **no changes to** `src/pib/`, application routes, Runtime, production compose files, DB migrations or production configuration.
- Read `EXA_API_KEY` only at execution time from Windows environment variables; never print, commit, persist or transmit it except in the authorized provider request header.
- Synthetic, non-sensitive test queries only, with no CanonicalIntent/user data.
- No changes to PR #48/PR #51 semantic research implementation; PR #51 remains documentation-focused unless a separate POC PR is chosen.

## Controlled execution gates

1. First build the exact evidence manifest, request matrix and deterministic cost estimator; run no Exa calls yet.
2. Capture public REST/MCP tool schema and documentation provenance. MCP `initialize`/`tools/list` must be checked for possible billing/authentication before dispatch.
3. Reserve a conservative worst-case amount **before every request**, including optional content, extra results and possible ambiguous provider charges. Enforce a persistent cumulative ledger, including requests that time out or have unknown settlement.
4. Never blindly retry a paid or ambiguous operation, never silently switch modes or reset the ledger. Every request has a stable ID and explicit log of outcome.
5. Execute first low-cost tranche, targeting **maximum $0.30** of the overall $2 authorization. Inspect evidence and accounting before expanding the same approved scope.
6. Do not run high, xhigh, auto/ultra, Connect, Websets, subscriptions, or other open-ended operations without additional case-specific authorization; static cost estimates alone do not make open-ended operations safe.
7. Save actual request and response artifacts with timestamp, auth mode, provider request IDs, reported estimates, redaction manifest and checksum, under a gitignored local proof directory. Commit only sanitized, terms-permitted, non-sensitive evidence and manifests.
8. If precise retention rights are unclear, capture minimally necessary metadata, hashes and controlled excerpts, not entire third-party copyrighted texts.
9. Do not claim unsupported/unchecked features are disproven; record NOT_TESTED or INCONCLUSIVE.

## Source of proposed scenarios

See [Exa cost and execution plan](07-live-evidence-plan-and-budget-v0.1.md). That plan estimates roughly US$0.907 for a selected published-tariff test basket before add-ons/contingency, **not a guaranteed invoice**.

**Status at this decision entry:** Authorization recorded; no POC calls have yet been executed through this handoff.
