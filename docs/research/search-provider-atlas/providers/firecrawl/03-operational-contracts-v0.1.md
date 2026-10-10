# Firecrawl operational contracts and version reconciliation

Checked 2026-10-10. **DOC/SRC; no Firecrawl request or resource creation.**
The [contract appendix](09-operation-contract-appendix-v0.1.md) enumerates all 57
operations in the captured public v2 OpenAPI. [Structural JSON](v2-structural-contracts.json)
preserves request/response declarations, nested schemas, defaults, unions, security,
parameters and error codes without copying descriptive prose. These are published
declarations, not observed wire contracts. The schema's own version is `v2`, not
a dated immutable release; its original-byte SHA-256 pins this investigation.

## Search and specialist indexes

`POST /v2/search` requires `query` (maximum 500 characters). `limit` defaults to
10, ranges 1–100, and applies **per source type**. Sources include web, news,
images and Alexandria. Web results expose URL/title/description/position;
images expose image/source-page URLs and dimensions; news has its own metadata.
Sources may be strings in documented clients or `{type, ...}` objects. The
OpenAPI format/source definitions describe object forms while examples/defaults
also use strings; do not treat strict raw JSON Schema validation of shorthand
as proof of service rejection. [Search](https://docs.firecrawl.dev/features/search),
[reference](https://docs.firecrawl.dev/api-reference/endpoint/search).

Controls include mutually exclusive includeDomains/excludeDomains (translated
to query operators), country (US default), location, `tbs`, SafeSearch, categories,
timeout (60,000ms), ignoreInvalidURLs (false), highlights (true), domainTools,
toolDetail and enterprise retention options. `tbs` filters web, not news/images.
Query operators include site/exclusion, phrases, filetype and image-size filters.
Search highlights are distinct from the separately priced **scrape** highlights
format. Search does not itself independently certify freshness or correctness.
`scrapeOptions` adds page collection and per-page costs; published guidance both
says all scrape options work and excludes FIRE-1/change tracking later on the
same page. Treat those exclusions and actual schema differences explicitly.

Current research-category behavior is ordinary web filtering to academic
websites. The docs announce a **2026-11-16** migration to paper records in
`data.research`. This is a future change relative to this investigation; do not
apply it now. Developer and gov categories must each be used alone.
[Research](https://docs.firecrawl.dev/features/research),
[Developer](https://docs.firecrawl.dev/features/developer),
[Government](https://docs.firecrawl.dev/features/gov).

Research has separate `GET /search/research/papers`, `/papers/{id}` and
`/papers/{id}/similar` operations. Published coverage is approximately 43M
abstracts from PubMed, bioRxiv, medRxiv and arXiv, not an independent measured
coverage result. Paper records have canonical paperId, primaryId, source IDs,
abstract, score and ranking signals. Filters include authors, categories and
from/to dates; paper inspection can add a query for passage reads. Related modes
are similar, citers and references, with intent ranking. Primary IDs support
arxiv/pmid/pmcid/doi. Missing full text or citation edges cannot be inferred from
an abstract hit. Per-operation pricing is not established by the captured
feature/reference pages; separate confirmation is required.

Developer supports `GET` or `POST /search/developer`: query, k (default 10),
passages, types (doc/issue/pull_request/readme), sources/repos, skills=only,
language/topic/license/stars/archived/fork. IDs encode artifact kind. Matched
passages retain markdown; titles can be absent. Scope echoes indicate whether
requested repos/sources were indexed. Repository filters can exclude documentation
unless sources are explicitly scoped. The category path returns web-shaped
records and does not expose every dedicated-index filter.

Government supports `GET` or `POST /search/gov`: query, k (1–100, default 10),
unknown-field rejection, standard web result groups; published cost is zero
credits, including ZDR. US federal/state/local material can include bills,
historical versions, guidance and reproductions. A hit does not prove current
governing law. SDK methods require sufficiently recent versions; docs cite
Node 4.44.1/Python 4.49.2, while the local MCP dependency is older Node 4.42.0.

Search feedback is `POST /search/{jobId}/feedback`, distinct from general
`POST /feedback`. The latter supports endpoint-specific reports. Alexandria
feedback requires a team operation within20minutes and refunds1credit subject
to per-website10/day and team100/day caps; all ratings qualify. Refunds never
replenish local experiment authorization.

Alexandria discovery/execution uses **POST /scrape**, not invented standalone
`/find-tools` or `/tools/execute` routes. `alexandria` carries provider, capability
and options (one or a bounded list of invocations); discovery uses provider
`firecrawl`, capability `find-tools`. Results are `data.alexandria[]` with each
tool's contract/price/data/errors; item and top-level next requests differ. SDK
findTools/find_tools and CLI find-tools are conveniences over this envelope.
Search with sources alexandria can return tool contracts without execution.
Terms errors expose requiresAction.url; never open/accept it automatically.
[Alexandria](https://docs.firecrawl.dev/features/alexandria).

## Scrape, rendering, formats and cache

`POST /scrape` has mutually exclusive ordinary URL and Alexandria invocation
forms; `GET /scrape/{jobId}` retrieves retained job results. ScrapeOptions include
onlyMainContent (true), onlyCleanContent (optional beta LLM cleanup), tags,
headers, waitFor, timeout, mobile, location/languages, TLS handling, blockAds,
removeBase64Images, proxy, parsers, actions, cache age/storage, ZDR, profiles,
prompt-injection checking, PII redaction and threat overrides.
[Scrape](https://docs.firecrawl.dev/features/scrape),
[fast scraping](https://docs.firecrawl.dev/features/fast-scraping),
[proxies](https://docs.firecrawl.dev/features/proxies).

Published formats: markdown, summary, html, rawHtml, rawBase64, links, images,
screenshot, json, changeTracking, branding, product, menu, audio, video, question
and highlights. `rawBase64` must stand alone and represents the original body,
not a webpage plus all subresources. Screenshot URLs expire after 24h;
audio/video signed URLs after 1h. Branding yields design-system metadata.
Product is deterministic extraction from page structured data, using identity-aware
priority merging (JSON-LD, microdata, RDFa, embedded state and later fallbacks).
Self-host product requires its separate extraction service. `menu` appears in the
schema but has less narrative documentation: schema presence is not execution proof.
Source types also contain deterministicJson beyond the published format inventory;
this is **SRC**, not an assumed public deployment guarantee.

JSON uses schema/prompt and an LLM. Question produces an answer; highlights
select source passages; media formats can return downloadable media rather than
the transcription suggested by the generic billing table. Preserve that
documentation discrepancy. Format fields are not universal citation guarantees.
Metadata includes sourceURL versus final URL, statusCode/error, scrapeId,
cacheState, PDF counts, warnings and provider-routing attribution where applicable.
A document with metadata.statusCode=404/403 can still be a charged successful
collection. [JSON](https://docs.firecrawl.dev/features/llm-extract),
[PII redaction](https://docs.firecrawl.dev/features/pii-redaction).

Cache age is in milliseconds; published default is two days. Cache hits still
cost a credit. Matching depends on URL/mobile/location/waitFor/blockAds/screenshot/
proxy configuration. Custom headers/actions/profiles/change tracking/custom
screenshots bypass cache. `maxAge:0` requests freshness, but one response cannot
prove all origin-rendering behavior. Map has separate seven-day sitemap caching.

Lockdown is cache-only Scrape, default age two years, no target fetch, implicit
ZDR, no extra ZDR surcharge. A hit costs five credits; a miss costs one and
returns SCRAPE_LOCKDOWN_CACHE_MISS. It is not available on Crawl/Map/Extract/Search.
It still sends a request to Firecrawl; it is not an offline client operation.
[Lockdown](https://docs.firecrawl.dev/features/lockdown).

Change tracking requires markdown, uses team/source URL/tag scope, supports
git-diff and structured JSON comparisons, and returns new/same/changed/removed,
previous scrape time, visibility, diff and optional structured changes. It bypasses
cache and may be missing on lookup warnings. **Snapshots persist without expiry**;
no published snapshot-deletion contract was established. This retention is a
separate approval issue even for a fixed-cost experiment.
[Change tracking](https://docs.firecrawl.dev/features/change-tracking).

## Map, Crawl and Batch lifecycle

`POST /map`: URL required; search ranking, sitemap skip/include/only,
includeSubdomains=true, ignoreQueryParameters=true, ignoreCache=false, limit=5000
(maximum 100,000), optional timeout/location. Returns URL objects with optional
title/description. Discovery combines sitemaps and other methods; neither exhaustive
coverage nor fresh origin retrieval is guaranteed by a result count.
[Map](https://docs.firecrawl.dev/features/map).

`POST /crawl` requires URL. Default limit is **10,000**, not a reservation for
that many pages. Always provide a page limit. Discovery depth is not path depth:
root and sitemap URLs begin at depth zero. Controls include sitemap mode,
include/exclude Rust regex patterns, full-URL matching, query dedup, entire-domain,
external one-hop links, subdomains, delay, concurrency, scrapeOptions, webhook and
ZDR. Pattern limits are 1000 per field/combined, 2000 characters per pattern and
100,000 combined characters; unsupported lookarounds/backreferences fail.
Robots overrides require Enterprise. A delay forces concurrency one.
[Crawl](https://docs.firecrawl.dev/features/crawl).

Create returns ID and status URL. GET status returns lifecycle, total/completed,
creditsUsed, expiresAt, documents and possibly `next`; GET errors includes failures
and blocked/disallowed URLs; DELETE requests cancellation; GET active lists team
jobs. Failed/blocked/discovered counts do not all mean paid documents, and
completed does not prove whole-site completeness. Pagination is response-size
bounded; follow only reviewed same-origin continuation paths. SDK wait methods
poll and can paginate automatically; start methods expose the immediate ID.
WebSocket watchers are a separate integration, not the Agent's protocol.
`POST /crawl/params-preview` generates options from a prompt; it is a semantic
operation with no established finite tariff here, not a free local parser.

`POST /batch/scrape` takes explicit URLs and scrape options, invalid-URL handling,
webhook and concurrency. It has status/results/errors/cancel operations analogous
to Crawl and preserves per-URL partial results. Two URLs do not imply two
successful pages. A returned 404 document can be billable; an invalid URL rejected
before collection is a different failure. Batch and Crawl credits accrue as pages
finish, so submission success/balance immediately afterward is not final billing.
Status polling is documented nonbillable. Results have expiries; preserve exact
expiresAt rather than treating a dashboard history as deletion.
[Batch](https://docs.firecrawl.dev/features/batch-scrape),
[billing](https://docs.firecrawl.dev/billing).

## Parse versus Extract

`POST /parse` is synchronous multipart: required file, optional JSON options;
50MB maximum. Accepts PDF, Office/OpenDocument, RTF, EPUB, CSV and HTML variants;
`GET /parse/formats` supplies the format/MIME inventory. Parsers offer auto/fast/ocr,
maxPages, pages, blocks and pageMarkers. PDF output can include page-numbered
markdown and layout blocks with normalized bboxes, reading order and markdownSpan
character offsets. numPages versus totalPages distinguishes truncation. Browser
actions/location/waitFor/change tracking are excluded. Structured JSON adds an
LLM path. Public document URLs use Scrape with parsing rather than file upload.
Feature text says PDF parsing costs one credit/page while the general table says
base plus PDF-page surcharge; this is a pricing reconciliation gap.
[Parse](https://docs.firecrawl.dev/features/parse).

`POST /extract` remains a distinct asynchronous URL/glob extraction operation:
URLs required, prompt/schema optional, enableWebSearch=false, includeSubdomains=true,
ignoreSitemap=false, showSources=false, ignoreInvalidURLs=true and scrapeOptions.
GET `/extract/{id}` returns status/data/sources/usage/error fields. Token usage
endpoints remain in the spec even though feature docs now convert **15 tokens to
one credit**. No hard maxTokens/maxCredits or cancellation operation was established
for Extract. Tiny input does not prove bounded LLM billable work. Prefer the
separately fixed-price Scrape JSON experiment for the first tranche, without
claiming it validates Extract. [Extract](https://docs.firecrawl.dev/features/extract).

## Agent / deep research

POST `/agent` requires prompt (10,000-character maximum); URLs/schema are optional.
Published default maxCredits is 2500. Spark-1-mini/pro are deprecated aliases
routed to spark-2; effort low/medium/high controls reasoning. strictConstrainToURLs
restricts visited URLs. Every continuation is another run: omitted URLs/schema/
effort/mode/exchange inherit, **maxCredits does not**. Modes extract/chat differ.
Source IDs include job ID, threadId and turn; provider citations/source artifacts
must be inspected, never promoted to independent verification.
[Agent](https://docs.firecrawl.dev/features/agent).

Create/get/list/cancel/trace/snapshots are in the public spec; thread retrieval
is documented and source-routed but missing from that spec. Trace polling and
webhooks supply progress; Agent has no documented SSE/WebSocket stream. Traces
can include tool activity, artifacts and live-view links. Snapshot artifacts are
identified separately. States are processing/completed/failed; cancellation is
cooperative and in-flight work can continue. Credit-limit failure may provide
partial, partialSchemaValid, message and stopReason but never completed data.
Feature docs claim failed runs are unbilled/refunded, yet cancellation timing
can increase interim credits: retain the full reservation and reconcile final
usage rather than assuming a refund.

Alexandria exchange is off when omitted on a new API run; once supplied,
enabled defaults true. Up to five toolkits; maxCalls 1–30, default 16, bounds
**provider calls**, not every web tool/LLM step. requireApproval needs chat mode
and returns pendingApproval; explicit approve/decline is scoped to prior calls.
Terms-required modes skip/ask do not authorize accepting terms. No public hard
overall web iteration/time ceiling or formal overshoot guarantee was found.
Managed Spark-2 Fast parallel cells and CSV playground runs are separately
documented (10 credits/cell claim); they are not evidence that REST Agent has a
fixed 10-credit tariff.

## Browser Interact and persistent state

Standalone: POST/GET `/interact`, POST `/interact/{sessionId}/execute`, DELETE
`/interact/{sessionId}`. Legacy `/browser` aliases are source-routed; use current
Interact paths. Create has ttl (30–3600s), activityTtl (10–3600s), streamWebView,
blockAds, location, profile. OpenAPI default TTL **300s** conflicts with guide
**600s**; specify 60s explicitly. Returned IDs, CDP URLs and interactive live-view
URLs can be access capabilities and must not be published.
[Browser](https://docs.firecrawl.dev/features/browser).

Scrape-bound: POST/DELETE `/scrape/{scrapeId}/interact` reuses a scrape session;
prompt or Node/Python/Bash code, execution timeout 1–300s (default 30), origin,
ZDR and replay-context URL are documented. The captured OpenAPI requires code and
omits several prompt/ZDR fields; preserve that discrepancy. MCP URL mode can
create a scrape before interacting, adding hidden work. A code timeout is not
session TTL or a deletion guarantee. Explicit stop and subsequent verification
are required. Default scrape-bound TTL is ten minutes and inactivity five.
[Interact](https://docs.firecrawl.dev/features/interact).

Profiles save cookies/localStorage on stop, saveChanges defaults true, and only
one writable session per name is allowed (409 conflict). Filesystem downloads
do not persist with the browser profile. Source/SDK code exposes profile deletion
and replay/status routes omitted from the public spec; deployment and erasure
are unverified. ZDR disallows profiles/recordings and cannot retrofit an existing
session. Browser code can change external state; the proposal uses no login,
form submission, external account or arbitrary destination.

## Monitoring, webhooks and administrative surfaces

Monitor create/list/get/update/delete/run/check-list/check-detail operates on
scheduled persistent resources. Targets 1–50 can mix scrape/crawl/search;
minimum schedule interval five minutes, cron or natural language with timezone.
retentionDays defaults 30, maximum 365. Goal can enable judging automatically;
explicit judgeEnabled=false disables it. Search monitors deduplicate new hits;
page/site monitors diff known snapshots. Notifications include webhook/email/Slack;
email recipients omitted can notify eligible team members. Do not configure any
external notification in this phase. [Monitoring](https://docs.firecrawl.dev/features/monitoring).

Checks expose queued/running/completed/failed/partial/skipped_overlap/
skipped_no_credits, estimated/actual credits, page statuses and paginated results.
PATCH supports active/paused; create has no published paused/maxChecks/endAt field.
No balance does not delete the schedule: replenishment can resume checks.
Only a specific revoked-partner-credit condition automatically pauses after
three skips. A monthly estimate is not a lifetime cap. A later experiment needs
a provider-enforced credit cap plus pause/run/delete verification and explicit
finite-check assurance before creation.

Webhooks cover Crawl/Batch/Monitor/Agent with job IDs, event types, data/errors
and custom metadata. Verify X-Firecrawl-Signature `sha256=` HMAC over **raw bytes**
using the account webhook secret and timing-safe comparison. Signing alone does
not prevent replay; deduplicate event/job identities and enforce local lifecycle.
The published delivery contract expects2xx within10s and retries at1,5,15minutes,
stopping after three failures. Delivery retries are separate from paid job retries.
Ordering, duplicates and terminal-event receipt remain live-test questions.
Extract webhook claims in prose are not represented by a webhook field in the
captured Extract request schema; do not fabricate that input contract.
[Events](https://docs.firecrawl.dev/webhooks/events),
[security](https://docs.firecrawl.dev/webhooks/security),
[overview](https://docs.firecrawl.dev/webhooks/overview).

Account GETs include credits/current/history, Extract tokens/current/history,
queue status, 24-hour activity with cursor/filter and active crawls. Threat policy
GET/PUT is Enterprise/admin; PUT is full replacement, omitted fields reset.
SSO/SCIM, key endpoint/format restrictions, IP/CIDR restrictions, SIEM event
delivery and threat protection are team-specific controls. Threat modes include
off/normal and connected Zscaler; scans can charge even when blocked.
[Enterprise](https://docs.firecrawl.dev/enterprise),
[threat protection](https://docs.firecrawl.dev/features/threat-protection).

POST `/support/ask` diagnoses account/jobs and can run validation work;
`/support/docs-search` returns answers with evidence paths and token usage.
Question length 1–8000; Ask accepts rationale/context. Published 60s ceiling is
runtime, not a proved credit tariff. Neither endpoint is ordinary public-doc
download. [Ask](https://docs.firecrawl.dev/features/ask).

Platforms uses a distinct origin `https://integrations.firecrawl.dev` and
platform key: POST `/partner/v1/accounts` (email -> account/team/key),
`/partner/v1/api-keys/validate` (key -> validity/team/email) and
`/partner/v1/api-keys/rotate` (old -> new key). Standard users pay their own plans;
Gateway can bill the platform after user credits. Account creation requires
user terms acceptance; rotation invalidates credentials. These are privileged
changes, excluded from the current execution proposal.
[Platforms](https://docs.firecrawl.dev/firecrawl-for-platforms).
