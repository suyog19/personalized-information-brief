# Bounded live verification proposal — authorization pending

**Current authorization: zero credits, zero USD, no provider dispatch.** This is
a reviewable proposal, not an executed experiment. `plan.json` in the isolated
workbench contains exact request bodies, operation IDs, ordered lifecycle recipes
and blocked-family reasons. Its CLI refuses `--execute` before credential access.
Approval requires reviewed activation and fixture binding; editing a budget alone
must never activate transport.

## First tranche

| Stable operation ID | Exact bounded request / observation | Credits reserved | Incremental USD |
| --- | --- | ---: | ---: |
| search-basic | query IANA example domain, web, limit1, highlights=false/domainTools=false | 4 | 0 |
| search-filter | same, includeDomains example.com, tbs qdr:y, safe=true | 4 | 0 |
| search-news | same query, news only, limit1 | 4 | 0 |
| search-images | same query, images only, limit1 | 4 | 0 |
| search-scrape | web limit1, example.com restriction, markdown, parsers=[] | 6 | 0 |
| scrape-basic | owned fixture/index.html, markdown, parsers=[] | 2 | 0 |
| scrape-json | same, JSON fixture string schema, parsers=[] | 10 | 0 |
| scrape-formats | same, markdown/html/links, parsers=[] | 2 | 0 |
| scrape-cache | same markdown, maxAge60000, after basic | 2 | 0 |
| map | owned sitemap only, limit2, includeSubdomains=false, timeout30000 | 2 | 0 |
| crawl-complete | owned index, limit2/depth1, external/subdomains=false; status/errors/results | 4 | 0 |
| crawl-cancel | same bounds; immediate DELETE, terminal status/errors; race may complete first | 4 | 0 |
| batch-partial | owned index + deliberate missing.html404; status/errors/partial results | 4 | 0 |
| batch-cancel | same two URLs; immediate DELETE and terminal reconciliation | 4 | 0 |
| browser-code | ttl60/activityTtl10, code-only goto fixture, timeout10, DELETE/list | 4 | 0 |
| developer | query Python asyncio TaskGroup, k1/passages1/types doc | 4 | 0 |
| gov | query United States Constitution Article I, k1 | 0 | 0 |
| **17 operations total** | No automatic paid retries; conservative margins retained after refunds | **64** | **0** |

Normal published successful fees sum to approximately 32 credits; this is not a
prediction of invoice usage. Full reservations remain held even if a result is
free, absent, refunded or rejected. Poll/status/delete routes are documented
nonbillable; maximum twelve reads per async case at five-second intervals. A
timeout triggers one cancellation attempt, fences the tranche, and requires
manual reconciliation. Do not follow arbitrary returned continuation URLs: parse
provider job/continuation identifiers, allowlist the same origin/path and bound
pages before any continuation. With two pages, a missing continuation still must
be recorded, not quietly called a complete-result test.

Browser lifetime is explicitly 60s; code timeout is not a lifetime cap. DELETE
acknowledgement alone is insufficient; verify absent/destroyed state. On error,
one cleanup attempt occurs if an identifier was obtained. Unknown create outcome
cannot guarantee deletion: register an ambiguous reservation, stop all subsequent
admissions, reconcile account active jobs, and rely on explicit browser TTL as a
fallback. Cancellation cannot refund already completed pages. No persistent
monitor/profile/change snapshot is created in this tranche. Cloud result history
and cache follow provider retention; this is not a promise of total data erasure.

## Access and preconditions

- Dedicated Firecrawl API credential with the minimum core/index/browser permissions.
  Proposed local source is Windows HKCU Environment `FIRECRAWL_API_KEY`; the current
  code refuses before reading it. Presence/validity has not been checked. Never
  paste a key into chat, CLI arguments, a PR or tracked files.
- Existing Free/no-card account with at least64 available credits, or an existing
  paid account whose pay-as-you-go and automatic top-ups are already disabled.
  Existing subscription renewals are outside this incremental experiment budget.
  No new subscription, account change, purchased credits or billing activation
  is requested. Unknown settings, threat-scan surcharge, insufficient balance,
  account-specific tariff or entitlement conflict means stop.
- Dedicated key/team and no concurrent unrelated spend; authoritative balance
  and active-job metadata pre/post, only once read-only access is approved.
- User-approved owned public origin serving the supplied two CC0 HTML pages and
  exactly two-URL sitemap under `/atlas-v1/`. The recorded `.invalid` placeholder
  cannot be used live. No host was provisioned. Bind one reviewed origin, validate
  no redirects/external destinations/PDFs, and recompute plan fingerprint.
- Evidence for owned content may retain sanitized response bytes. Third-party
  search/developer/gov results get only rights-reviewed factual URL/ID/count/status
  projections and authored observations, no copied snippets/body/screenshots.
  Search filters are behavior to verify, not a guaranteed safety boundary; reject
  unexpected routed-provider or non-HTML destinations rather than follow them.
- Tranche authorization record must bind approved64/$0, plan/artifact hashes,
  fixed operation IDs, credential source and fixture origin. Persist ledger outside
  checkout, retain sealed ledger floor in evidence before any later tranche.

## Separate controlled verification — not included in64

| Family | Tiny experiment prepared / required | Missing bound, access or rights |
| --- | --- | --- |
| Feedback | One real searchId, synthetic feedback, inspect refund metadata | Separate state/feedback consent; no credit re-use |
| Remaining Scrape features | Owned action button; headers; PDF maxPages1; each extra format; ZDR/Lockdown hit/miss | Modifier-specific price and entitlement; public schema/source discrepancies; cache rights |
| Change tracking | Revision1 baseline, revision2 diff, inspect unchanged/changed outputs | Snapshots do not expire; no contractual delete API; explicit synthetic retention consent |
| Parse | Owned tiny HTML and rendered one-page PDF, markdown/layout/pages/blocks, maxPages1; offline multipart builder | PDF base+page versus1/page conflict; non-PDF tariff missing; actual cloud response verification pending |
| Extract | One URL, fixed fixture schema, enableWebSearch=false/showSources=true | No published hard token/credit ceiling; request vendor/account hard spending guarantee |
| Agent/deep research | strict oneURL, maxCredits20, effort low, exchange disabled; inspect citations/status/cancel | Hard web-tool/iteration/time bounds and overshoot assurance; maxCredits alone is insufficient for all requested controls |
| Agent threads/chat | One thread+one message with explicit maxCredits on each | No assumed inherited cap; action approvals and cleanup/history contract |
| Scrape-bound Interact | One scrape then code execute/delete; no prompts | Default10min lifetime; separate worst-case40-credit reservation and session contract confirmation |
| Profiles/recordings | Synthetic save/reopen/clear profile; inspect recording metadata only | Source DELETE exists but absent public OpenAPI; retention/deletion guarantee and cost bound |
| Monitor | Exactly two checks, no actions/recipients/judge, disable then delete, inspect no later run | No create-paused/endAt/maxChecks; vendor finite schedule/account hard cap required, external watchdog alone insufficient |
| Research index | k1 search then one inspect/read/related paper | Per-operation prices, safe excerpt limits and citation rights |
| Hosted MCP metadata | initialize/tools/list for three profiles, no tools/call | No public nonbillable guarantee; explicit discovery authorization or vendor assurance |
| Local/hosted paid MCP | One fixed scrape/search/browser tool; capture outgoing attempt count | SDK3-attempt502 retries, search403 fallback, URLInteract fan-out need enforced outgoing reservations/no-retry guard |
| Alexandria/routed data | Discover catalog; select one bounded, no-side-effect tool per provider | Presented versioned terms, price/schema contract, account entitlement, personal-data/retention limits; catalogue Apollo version conflict |
| Webhooks | Owned listener, signed create/page/completed/failed delivery and replay fixture | Listener provisioning consent; three provider retries must be bounded; no third-party notification recipients |
| Support | One synthetic docs search/ask, no job diagnostics | Unknown AI metering/account-data permission |
| Enterprise / self-host | Disposable synthetic environment and entitled test team | No plan change currently; DPA/ZDR/SSO/SCIM/SIEM admin scope and infrastructure separately approved |
| Platform admin | Disposable account creation and key validation/rotation | Privileged account mutation outside present authority |
| CLI/SDK/integrations | One equivalent fixed request per selected adapter; normalize IDs/usage | Adapter retry/fan-out validation first; no automatic auth/telemetry/onboarding scripts |

An exact whole-platform live budget cannot be honestly supplied while these
tariffs and hard limits are missing. Null reservations are deliberate, not zero
costs. The precise first authorization decision is **64 credits/$0 for the17-case
REST tranche**, contingent on the access/account/fixture conditions above. Other
families require vendor answers and separate reviewable tranches; they remain
unverified in the final capability matrix.
