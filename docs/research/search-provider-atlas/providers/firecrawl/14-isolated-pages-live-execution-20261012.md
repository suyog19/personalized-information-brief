# Firecrawl isolated fixture migration and actual first-tranche results

Observed 12 October 2026. **Ready for first-pass Atlas closure with explicit gaps.**
This is limited execution evidence, not whole-platform verification, a provider
ranking, production adoption, or permission to merge either PR.

## Isolation and fixture identity

Created only the new Cloudflare Pages Direct Upload project
`firecrawl-atlas-fixture-20261012`. Fixture:
[alpha](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html),
[beta](https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/page-two.html).
Deployment ID: `702b0d7a-a200-4489-b7f2-1af5a12575a3`.

Both `suyogjoshi.com` and `dev.suyogjoshi.com` were untouched: no DNS/zone,
routing, TLS, deployment, repository, Worker, gateway, or infrastructure changes.
No custom domain was created or changed. Neither existing Cloudflare project
(`suyogjoshi-dev`, `tavily-atlas-fixture-20261010`) was modified. The new project
has no Git connection, Functions, Worker, credentials, environment variables,
bindings, or custom domains. Historical GitHub Pages files/evidence remain intact.

The seven-asset archive contains two original HTML files, the original synthetic
404 and CC0 license, two sitemaps, and `_redirects`. Alpha SHA-256 remains
`511b9fbd725be7cff269d08288fdc904e21758bce8ff1b63628ba9d5ad8c9581`;
beta remains `758ab159789516d9738db9c09db6d5b6cae971d5e7ef389c3f85cd80d61c52df`.
The only changes are sitemap origin binding and same-project static proxy rules
to retain `.html` paths without Cloudflare's default canonical redirects.
No research text was substituted. [Serving behavior](https://developers.cloudflare.com/pages/configuration/serving-pages/)
and [static proxy rules](https://developers.cloudflare.com/pages/configuration/redirects/)
were reviewed before deployment. No CNAME, repository metadata, PDF, private file,
or raw source capture was uploaded.

Independent stdlib HTTPS verification used the default trusted CA store,
certificate/hostname checks enabled, TLS 1.3, no ambient proxy, and redirects
disabled. DNS resolved to `172.66.44.77` and `172.66.47.179`; the valid certificate
covered `*.pages.dev`. All ten checks passed: alpha, beta, both root forms and
sitemaps returned exact hashes/status/content types; missing.html, .git/config,
.env and CNAME returned the exact synthetic 404. Exact markers and internal links
therefore match the frozen bytes. No dependency refers to either protected domain.
Browser and curl independently retrieved alpha. Two failed Python default-UA
probes (403 text/plain) are retained; an explicit Atlas UA passed without any
security-setting change. This is a user-agent observation, not a proven root cause.

## Authority, account and executed basket

The current handoff renews the earlier approval: at most 17 fixed REST cases,
64 existing Free credits, USD0 incremental cash. Original plan SHA-256 remains
`2096d9e5b23d4de80e27b64802bc50fb8cf4cdf95db5673da24a09ff62258ef1`.
Only the fixture-origin placeholder was bound; no request options or limits changed.
The current Browser exclusion overrides the older proposed `browser-code` case:
**16 cases executed, 60 credits permanently reserved inside the 64-credit ceiling**.
Scrape JSON provides the approved structured extraction test; token-metered
`/extract` remains blocked. Agent, Monitor and other variable-cost families did
not run. There were no retries or ambiguous-outcome replays.

Read-only signed-in Usage/Billing showed Free, 1,000 initial credits, no payment
method, no active subscription and Smart Upgrade unchecked. Postflight confirms
the same settings and 976 credits. Free has no pay-as-you-go under the refreshed
[billing contract](https://docs.firecrawl.dev/billing). The dashboard showed one
key, one team member and no prior activity. The existing Windows HKCU
`FIRECRAWL_API_KEY` was read only at activation; its value was never printed,
saved, pasted or committed. External same-user activity cannot be independently
guaranteed absent, but the observed usage reconciles exactly to this basket.

| Case | Requests | API/lifecycle result | Credits reported/reconciled | Actual content observation |
| --- | ---: | --- | ---: | --- |
| search-basic | 1 | HTTP200, success | 2 | One IANA example-domain source URL |
| search-filter | 1 | HTTP200, success | 0 | Empty web results; filter/relevance quality unproved |
| search-news | 1 | HTTP200, success | 2 | One Gigazine news source URL |
| search-images | 1 | HTTP200, success | 2 | One Reddit source-page URL; image itself not retained/verified |
| search-scrape | 1 | HTTP200, success | 0 | Empty results; positive Search+Scrape extraction unverified |
| scrape-basic | 1 | HTTP200, success | 1 | Exact alpha/revision/price markers in markdown; source status200 |
| scrape-json | 1 | HTTP200, success | 5 | JSON `fixture: alpha`; only one-field synthetic schema tested |
| scrape-formats | 1 | HTTP200, success | 1 | Markdown, transformed HTML and absolute internal link returned |
| scrape-cache | 1 | HTTP200, success | 1 | cacheState hit/cachedAt; cache hit still bills |
| map | 1 | HTTP200, success | 1 from CSV | Exactly alpha and beta URLs; no per-response usage counter |
| crawl-complete | 6 | Terminal completed | 2 | Alpha plus XML sitemap consumed limit2; beta missing |
| crawl-cancel | 4 | DELETE + terminal cancelled | 1 | One alpha document charged before cancellation |
| batch-partial | 5 | Terminal completed | 2 | Alpha plus captured404; 404 has error Not Found and costs1 |
| batch-cancel | 4 | DELETE + terminal cancelled | 2 | Both documents finished before cancellation; status cancelled |
| developer | 1 | HTTP200, success | 2 from CSV | Python asyncio-task URL/ID; results envelope differs from Search |
| gov | 1 | HTTP200, success | 0 reconciled | constitution.congress.gov Article1 URL; not authoritative legal analysis |
| **Total** | **31** | **16 API-success cases, no REST rejection** | **24** | Empty/partial/error documents remain explicit |

The 31 requests comprise 16 POST, 13 GET and 2 DELETE. All returned HTTP200;
this does not mean all requested material was extracted. Two Search recipes were
empty, the Crawl coverage expectation failed, and Batch captured deliberate404s.
Provider Usage displayed 18 successful jobs /19 total /1 failed: provider page/job
counts are distinct from the 16 recipes and 31 REST requests.

## Reliability, credits and evidence

The existing hash-chained, fsynced, locked ledger now permits a reservation-owned
request event. The separately frozen live runner writes that event before every
dispatch, enforces exact bodies/routes, single creates, at most12 status reads plus
one errors read per async case, and at most one DELETE. Independent cleanup is
available despite admission fences and respects prior read/delete counters.
HTTP status, provider success/error, transient original response hash, timestamps,
duration, provenance, usage and permitted content are captured independently.
Status counters are cumulative; repeated polls do not multiply billed usage.

All four owned jobs are terminal: completed, cancelled, completed, cancelled.
Independent cleanup audits found no open owned jobs and made no extra requests.
The durable ledger is sealed and its exact bytes archived. Provider result/cache
history remains subject to provider retention; terminal state is not total erasure.
No Browser, Agent, profile or Monitor resource was created.

API counters account for21 credits; the CSV supplies Developer2 and Map1,
yielding24, equal to the 1,000-to976 balance change. Endpoint totals: Scrape8,
Search6, Crawl3, Batch4, Developer2, Map1, Government0. An intermediate22-credit
CSV and the final24-credit CSV are both retained, documenting reporting delay.
No reservation was refunded/reused; USD0 cash, no card/top-up/subscription change.

[Frozen authorization](execution-20261012/authorization.json),
[reconciliation](execution-20261012/reconciliation.json),
[sealed ledger](execution-20261012/ledger.jsonl),
[final usage CSV](execution-20261012/usage-export-final.csv), and
[request/response bundles](execution-20261012/evidence/) preserve actual evidence.
New fixture manifests and both failed probes are in `execution-20261012/sources/`.
The original source registers, evidence bundles, fixtures and failed historical
publication attempts were not rewritten. Refreshed source URL/hash metadata is
separate; full public-source captures remain local and uncommitted.

Rights review retained full owned CC0 responses, factual third-party URL/ID/status
and usage only, and authored observations. Third-party passages/images/content
were transiently hashed and discarded, not persisted as a corpus. Consequently
passage accuracy, source titles/dates and citation entailment cannot be evaluated
from these bundles. Two Batch scrape UUIDs were conservatively over-redacted by
the existing key-pattern scrubber; owned job IDs and ledger linkage remain intact.
Scrape transformed HTML is not a byte-identical original-page capture.

Validation:22 deterministic safety tests, Ruff lint/format, strict mypy15 files,
57-operation/source/evidence integrity, unchanged17-case plan arithmetic,
nine denied Node network entry points, pinned MCP/SDK package-byte verification,
live31-request/ledger/rights integrity, and paired GitHub CI. See PR61/62 for
latest-head CI outcomes. No semantic production code changed; no LLM eval needed.

## Closure scope and remaining gaps

First-pass closure is appropriate for this documentation dossier and executed
core/index tranche, with the limitations above attached to every claim. Positive
Search+Scrape, two-HTML Crawl coverage, advanced formats/actions, changed-content
cache behavior and citation/passages quality remain unverified; no extra paid
requests were added to compensate. Browser is excluded by current instruction.
Parse, token-metered Extract, Agent, Monitor, persistent profiles, research-paper
index, hosted/paid MCP, routed Alexandria providers, enterprise and privileged
administration remain separate unexecuted capability gaps. No whole-platform
execution or production suitability claim follows from first-pass closure.
