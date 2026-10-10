# Firecrawl — Vendor clarification and account preflight checklist

**Prepared:** 2026-10-10. No vendor message sent, no account login, no provider requests, no credit/cash use.

Questions below are required to turn unknown-cost/unbounded families into executable Atlas proof. Responses need contract/documentation links, account-specific price information and date/version.

## Billing and budget enforcement
1. Can an individual team/API key have a **hard, provider-enforced credit cap** with no overshoot, no pay-as-you-go top-up and no postpaid amount? Are running async jobs terminated when it is hit?
2. Can account read-only balance, billing plan, auto-top-up status, job inventory and per-operation debits be fetched without incurring credits? Is a billing receipt associated with request/job IDs?
3. For each of Scrape JSON, Parse HTML/PDF, Extract, Agent, Browser, Monitor and routed Alexandria tools: what is the maximum debit for the exact bounded test in Firecrawl dossier 07? How are failures, partial pages, cancellation, cache hits, tool retries and provider-side fan-out billed?
4. Are the read/status/cancel/delete endpoints credit-free even with repeated polling? Are webhook attempts metered?

## Agent, browser and MCP cost control
5. Does Agent `maxCredits` cap all tools, retries, finalization and token-related consumption without overshoot? Is the bound enforced at dispatch, or only monitored after usage?
6. Are Agent thread/chat budgets inherited or separately enforced for every turn? What is the maximum pending job duration and guaranteed cancel/stop behavior?
7. Can Browser Interact enforce a provider-side 60-second lifetime with no prompt/model actions, auto-extension or background session charges? What happens if DELETE or status times out?
8. Is hosted MCP `initialize` / `tools/list` (keyless/authenticated/search-only) explicitly free? Can HTTP retries and Firecrawl Search fallback be disabled per call or centrally hard bounded?
9. Do create, cancel, completion and webhook events use idempotency keys? Which event streams have replay/resume semantics?

## Stateful products, licensing and deletion
10. Can Monitor be created **paused** or with a provider-enforced `maxChecks=2` or `endAt`, guaranteeing no further recurring billable checks? Can background follow-up actions be disabled entirely?
11. Are historical change snapshots, browser recordings/profiles, Agent threads and job/cache results deletable? Define retention/backup expiry and exact delete APIs.
12. What content, URL/title/snippet/markdown, screenshots, extraction outputs and research citations can be durably retained for one end customer and used for non-public evaluation? What source attribution and redistribution limits apply?
13. Which DPA/ZDR region/training terms apply to Search, Scrape, Agent, Monitor, Browser, specialist indexes and Alexandria routes? Are routed providers governed by additional licenses?
14. Are Government/Developer/Research special search tools in the same billing/terms regime as core Firecrawl, and what limits govern their inspect/read/related endpoints?
15. Does the official CLI/SDK/MCP add implicit telemetry, retries, routing, requests or model calls beyond direct REST, and can those be disabled?

## Decisions that only the user or account administrator can supply

- Confirm Windows user environment has dedicated `FIRECRAWL_API_KEY`; never paste its value.
- Confirm Free/no-card account or documented auto-topups disabled; >=64 available credits, dedicated key/team and no concurrent spend.
- Approve an owned publicly reachable two-page fixture origin (preferred dedicated path/subdomain) and any domain/DNS/hosting changes.
- Explicitly authorize **maximum 64 existing Firecrawl credits, incremental USD $0**, for the first sealed tranche; not any remaining account balance.
- Confirm no subscription/account billing changes are authorized.

Absent these, the 17-case REST tranche remains non-dispatchable. Model-dependent, recursive, stateful or recurring products remain excluded and separately gated.

**Source:** [Full live-verification proposal](07-live-verification-proposal-v0.1.md).
