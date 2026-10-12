# Offline recovery and proposed replacement Core activation

2026-10-10. No Tavily API/keyless/hosted/documentation MCP calls, account writes,
purchases, DNS changes or production changes. Public documentation downloads,
read-only GitHub fixture source inspection and six direct hosting HTTPS readiness
requests are distinguished from provider dispatch. No current account dashboard
refresh or credential read occurred; billing state below is the sealed prior observation.

Original first-tranche evidence and ledger remain byte-for-byte unchanged. Original
plan and source snapshots remain frozen; recovery is additive. [Prior safety stop](12-first-tranche-preflight-stop-v0.1.md)
remains the history, not reopened execution authority.

## Owner actions to recover the cash gate

# Owner billing actions and verification

No account settings were changed in this recovery. The prior signed-in Billing
observation (sealed tranche) showed PAYGO selected twice, Set limit off, usage10/1500,
PAYGO0/unlimited and Auto upgrade off/disabled. This is not a fresh billing observation.

Preferred route (owner only):

1. Sign in to https://app.tavily.com/billing and select the same Personal/workspace
   account as the environment key. Verify the key association privately; do not share
   the key or display it in evidence. Open the Plan view.
2. In the Pay as you go section, switch Pay as you go OFF. Complete only a prompt
   explicitly confirming PAYGO disablement. Do not buy credits, upgrade, add a card,
   cancel an unrelated subscription or accept a changed paid plan. The visible toggle
   is established; the post-toggle confirmation dialog is not inspected or assumed.
3. Reload Billing. Confirm both displayed PAYGO controls are OFF, Auto upgrade remains
   OFF, and the free/prepaid plan remains active with >=29 available credits (>=11 for
   the proposed Search-only tranche). Record nonidentifying timestamped settings and
   allowance facts. Independently verify the environment key belongs to this account
   and has enough headroom; account-level credits alone are insufficient.
4. Verify persisted disablement and provider behavior/documented enforcement: no
   billable overflow, automatic top-up or charge accrual. A card absence, notification,
   $40 invoice threshold, or local ledger ceiling is not a provider-side $0 cap.
   If the UI still shows enabled/unlimited, or disabling only affects the next cycle,
   stop and obtain Tavily confirmation before any API use. No exhaustion experiment.

Alternative only if PAYGO must stay enabled: use Set limit ON, inspect the field's
units/minimum, enter exactly0 only if accepted, and Confirm. Reload to verify a
persisted zero allowance. Do not substitute a positive amount or the free-plan total.
Official instructions describe monthly usage limits and alerts, but do not establish
zero acceptance, immediate effectiveness or hard no-overrun enforcement. This route
remains BLOCKED until those properties are explicitly documented or confirmed.
Cancellation of a paid subscription can leave PAYGO enabled; it is not equivalent.

Question for owner to put to support if needed (not sent by this agent):
?Can this account retain existing free credits while disabling all billable overflow
immediately? If PAYGO limit0 is supported, is it a hard provider-enforced zero additional
cash/accrual ceiling, including concurrent/in-flight requests, or an alert/soft limit?
What nonbillable account fields prove the persisted state??

Sources retrieved2026-10-10; dated/hash references in public-register.json:
- [Limit steps](https://help.tavily.com/articles/8280756099-how-to-set-a-limit-for-pay-as-you-go-option)
- [PAYGO resets and charging](https://help.tavily.com/articles/3950309978-understanding-pay-as-you-go-and-billing-resets)
- [Cancellation can retain PAYGO](https://help.tavily.com/articles/6650653032-how-to-cancel-your-current-plan-and-keep-the-pay-as-you-go-plan-active)
- [Pricing/free exhaustion](https://www.tavily.com/pricing)
- [Usage contract fields](https://docs.tavily.com/documentation/api-reference/endpoint/usage)

Usage documents account plan_usage/plan_limit, paygo_usage/paygo_limit and key usage/
limit. It does not expose a contractual PAYGO enabled boolean or guarantee that a
zero value proves disablement. No usage API call is made or approved in this recovery.

## Firecrawl fixture suitability, without reuse

Read-only candidate inspection of https://github.com/suyog19/firecrawl-atlas-fixture
at commit0b368ca33361c5df3e2d2e94d0533666da6dec0a confirms public owned original CC0
alpha/beta pages. Source graph contains two HTML pages linking to each other,
no external links/dependencies and a synthetic inline button. Source licensing and
bounded graph are suitable in principle, but do not prove public serving/ownership of
DNS or Tavily reuse permission. No fixture binding, upload or provider use occurred.

[Fresh strict-TLS checks](sources/recovery-fixture-readiness.json) cover index,
page-two, robots, both sitemaps and missing page. All six fail certificate hostname
validation; no HTTP response/content/hash or404 could be verified. No insecure fallback,
redirect following, certificate bypass, DNS or hosting change. Published repository
root has no robots.txt; serving behavior remains unverified rather than assumed allowed.

This is not a drop-in Tavily fixture: original cases require /atlas/a.html, b.html,
table.html and calibration/table content, while this host serves /atlas-v1/ markers.
Explicit owner permission to reuse the origin is required. A separately approved
publication of Tavily's existing CC0 pages could preserve test intent, after strict
TLS, exact content hashes, robots, missing404 and bounded graph checks. No publication
is performed or authorized here. Altering paths/content is a reviewed plan change,
not silent substitution of alpha/beta for table/query cases.

## Actual offline wire/interception findings

28 deterministic safety tests pass. REST serialization checks cover all15 original
REST payloads, method/path/body equality and header-only fixture Bearer. Injected
HTTP connection tests prove prior durable admission, fixed HTTPS443, verified TLS
context/hostname,30s deadline,1MiB receive cap, one attempt and no redirect/retry.
Redirects,401/429/500, timeout, oversize and malformed JSON retain exposure and
fence uncertain outcomes. Tests deny sockets and use synthetic results only; no
HTTPSConnection or real credential reader is bound to live CLI.

Pinned released MCP0.2.22 actual local code is exercised under the network-denying
preload and synthetic Axios adapter in nine checks: Search/Extract success,429,500,
timeout each emit one adapter attempt; a Search default Advanced override is denied.
An immutable wire transcript is in PR64 recovery/mcp-wire.json, clearly SYNTHETIC.
This is actual client-code observation with simulated responses, not provider execution.

The interceptor compares exact expected route/body, verifies fixture Bearer and duplicate
body key, then removes the legacy body key before hypothetical egress. It forces proxy
false, redirects0, timeout30000 and rejects any second adapter invocation. Generated
session header presence is recorded; no human ID is inherited. These changes are
explicit egress transformations, preserving prepared arguments. Direct package outputs
still lose typed provenance/usage; future real paid adapter must independently preserve
intercepted HTTP results, billing and rights projections. No package retry/fallback for
these two tools occurred in the offline checks; this makes no Research claim.

## Immutable proposal, fresh ledger and case disposition

[New proposal](sources/recovery-activation-plan.json) id tavily-core-recovery-20261010-v1
has authority0 credits / USD0 / dispatch=false, original17 Core cases byte-identical,
prior evidence/ledger hashes and no bound fixture. It is an immutable proposal, not
live authorization. PR64 recovery/manifest.json also pins reviewed code and all recovery
artifacts. New empty persistent ledger and committed empty floor use the separate
LOCALAPPDATA/PII-Research-Budgets/tavily-core-recovery-20261010-v1 namespace, independent
of the sealed original. No authorization events, holds or execution were created.
The historical primary ledger and five original evidence files match their recorded hashes.

| Candidate group | Exact original cases | Maximum proposed credits | Current status |
| --- | --- | ---: | --- |
| Search first | search-basic, search-advanced, search-fast, search-ultra-fast, search-filters, search-news-date, search-finance, search-auto, mcp-search | 11 | Offline verified; BLOCKED pending new finite authorization, no-cash account/key/tariff/rights checks and reviewed live adapters |
| Fixture-dependent | extract-basic, extract-advanced, extract-multi-query, map-basic, map-instructions, crawl-basic, crawl-advanced, mcp-extract | 18 | Same gates plus valid HTTPS, explicit origin reuse permission and approved matching fixture/path binding |
| Full original Core ceiling |17 cases |29 | No operation currently dispatchable; no unused-credit substitution or Research |

[Per-case disposition](sources/recovery-case-disposition.json) preserves hashes and
remaining gates. Search does not require a fixture URL; this new proposed segmentation
is explicit, rather than silently bypassing the old global fixture gate. Prefer a new
**11 existing-credit / USD0** Search authorization only after account conditions are met.
Keep the remaining18 separately blocked; full aggregate29 remains the original Core
ceiling. This recovery itself grants no authority and makes no spend request executable.

Any authorized origin/paths, account proof, live adapter/code change or ceiling must be
captured in a superseding immutable activation record and bound fresh ledger; never
rewrite approved history or replace a sealed floor. No additional scenarios, usage/log
calls, Research, feedback/admin/keyless/x402, SDK/CLI or hosted MCP execution added.

## Verification and unresolved gates

Passed locally:28 deterministic tests; Ruff/format; strict mypy14 workbench/150 production
files;625 repository unit tests;63 artifact checks;18 documentation source hashes and
local links; source package integrity; nine denied network entry points; nine local MCP
wire checks; frozen prior evidence and primary-ledger equality; zero-authority fresh-ledger
inspection; credential-pattern scan. Head-specific GitHub CI results are in PR bodies.

Remaining: provider-enforced no cash overflow, key/account/available-credit attribution,
endpoint/optional-feature entitlements, provider performance-disclosure/content rights,
owned fixture permission/TLS/content/robots/path binding, and reviewed live adapter with
response/usage reconciliation. A local ledger or synthetic interception cannot prove
provider enforcement, retrieval semantics or actual credit debits. No independent
human review, provider execution or final closure is claimed. PR63/64 remain unmerged.
