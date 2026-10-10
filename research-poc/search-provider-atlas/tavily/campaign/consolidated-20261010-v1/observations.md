# Consolidated campaign execution and safety closure

2026-10-10. Evidence: EXECUTED for nine Search calls; DOC/SRC/DISCOVERED remain
separate. Campaign sealed; provider investigation remains incomplete.

The refreshed Free account showed990 available credits, PAYGO disabled and Auto
upgrade off. The Windows user-level key exactly matched the account key through a
local one-time hash comparison; no key or fingerprint was committed. Both billing
switches remained off afterward. With249 maximum existing-credit reservations,
990 available, no purchase/admin endpoints and no PAYGO, no configured incremental
cash path was observed. This is configuration evidence, not an irrevocable guarantee
against a person later changing settings or concurrently using the account.

| Real operation | HTTP | Reported credits | Hold | Sources |
| --- | --- | --- | --- | --- |
| search-basic | 200 | 1 | 1 | 3 |
| search-advanced | 200 | 2 | 2 | 3 |
| search-fast | 200 | 1 | 1 | 3 |
| search-ultra-fast | 200 | 1 | 1 | 3 |
| search-filters | 200 | 1 | 1 | 3 |
| search-news-date | 200 | 1 | 1 | 3 |
| search-finance | 200 | 1 | 1 | 3 |
| search-auto | 200 | 2 | 2 | 3 |
| mcp-search | 200 | absent | 1 | 5 |

The dashboard counter changed10 to21, leaving979. This reconciles11 total credits;
REST directly reports10. The remaining1 is attributed to MCP by aggregate difference,
assuming no concurrent account use. It is not a per-request invoice assertion.
All11 reservations remain permanent. No failures, redirects, paid retries, Research
tasks or provider-side open resources occurred.238 credits of authorization were
not dispatched; they do not constitute another activated tranche.

## Actual Search findings and limits

Each result included a provider ID, URL, title, score and string content. Basic,
fast, ultra-fast, filters, news, finance and auto had null answer/raw content in the
observed structure. Advanced returned string answer/raw content and favicon fields,
five top-level image objects and per-result image arrays. Several image descriptions
were null despite the description option. Source image objects also exposed
description_source and integer score, broader than the minimal primary schema.

News returned three published dates within the requested range. Filters used
include_domains_mode=prefer: returned URLs outside those preferred domains do not
establish a hard-filter failure. An HTTP source URL was returned; provider transport
used strict HTTPS, but returned source URLs were not fetched or TLS-validated.
Finance accepted the topic and returned sources; relevance and topic ranking were
not evaluated. Auto reported2 credits and an auto_parameters.search_depth string;
the projection retained its type, not its selected value. Do not reconstruct that
value or repeat the paid call to recover it. Combined options cannot independently
prove the effect of each filter, chunk cap, country, language, safety or date toggle.

## Actual guarded MCP execution

Pinned tavily-mcp0.2.22 negotiated2025-03-26, returned a successful text content
block, and caused exactly one parent-dispatched Search POST. All Node network
entry points remained denied. The package emitted a request with a dummy fixture
credential and legacy body api_key; interception verified then removed that key,
compared the entire prepared body, and delegated the verified request to the
parent's real Bearer-authenticated transport after durable admission. The actual
credential never entered Node. No DEFAULT_PARAMETERS override, redirect, retry,
fallback, hosted handshake or provider connection from Node was allowed.

The emitted package request had a generated X-Session-Id, no X-Human-Id. The parent
did not forward the generated session identifier. Therefore this validates pinned
tool serialization and processing through a bounded bridge, not every behavior of
the native Axios transport or hosted MCP service. Its literal simulated_exchange
field refers to the replaced Node Axios adapter; parent_provider_posts=1 and the
real request ID prove the provider request. It must not be read as mock-only evidence.
The narrower MCP schema requested5 sources versus REST3, lacked include_usage,
and the response omitted usage. Original Node and Python interception checks remain
explicitly SYNTHETIC. MCP Extract was not called because its fixture was blocked.

## Fixture publication stop

The repository did not exist (GitHub404), then was created with only the six reviewed
CC0 fixture files, commit f154652ce8720c32946db53fd96c07a71e26f609. GitHub Pages built
from main/root. No CNAME file, custom-domain setting, DNS change or existing-site
modification was made. Pages nevertheless reported the inherited URL
http://suyogjoshi.com/tavily-atlas-fixture/. A strict-TLS GET to
https://suyog19.github.io/tavily-atlas-fixture/atlas/ returned301 to
https://suyogjoshi.com/tavily-atlas-fixture/atlas/. No redirect was followed.

The default-domain requirement failed. Stop conditions prevented content, robots,
table, live graph and404 checks on that changed origin, and prevented Tavily reuse.
The Firecrawl URL independently still failed strict TLS with hostname mismatch.
Published source hashes are pinned in activation; they are not successful HTTP
content verification. A separately approved host that does not inherit the production
domain is needed. Do not alter the existing account Pages domain to solve this.

## Research and other families

Research A was not dispatched. Current global pricing publishes mini4-110 credits,
but mandatory account entitlement, retained-state lifetime/deletion and finite
underlying work/duration guarantees remain unresolved. The published price ceiling
does not prove cancellation, bounded runtime, private-result TTL or deletion.
Research B additionally lacks a documented durable task ID available before stream
disconnect; event IDs are not proven task IDs, and no idempotent create/recovery
contract was found. No alternate nonstreaming second experiment was substituted.
No tasks exist to cancel or delete. Both110-credit reservations remain unspent.

Usage/Logs authenticated reads were not used: a separately established nonbillable
basis is absent, and paid Logs entitlement is not demonstrated on Free. Account
dashboard reconciliation is the available evidence. Feedback, enterprise mutation,
hosted/documentation MCP, keyless quotas, x402, SDK/CLI/Toolkit paid fan-out and
external framework/LLM invocations remain DOC/SRC or blocked, not EXECUTED.

## Evidence and engineering review

All nine bundles contain exact sanitized requests, response facts and field types,
real request IDs, UTC time, latency, transient wire hashes, ledger references and
readable source metadata. Third-party prose, generated answers, image bytes and
raw responses are not archived. MCP's transient response mailbox was deleted when
the child finished. No source inspection, citation fidelity, freshness, cache
behavior or search-quality conclusion is asserted. Private repository records must
not be publicly disclosed as performance analysis without the permission required
by Platform Terms2026-05-04 section3.2(x).

The fresh ledger is outside Git, with a committed sealed snapshot:19 chained events,
9 reservations,9 observed outcomes and1 seal. Original sealed ledger and all old
manifests remain byte-identical. Fenced seal handling preserves ambiguous holds and
open-job identities, never treats them as cancelled. All historical disabled
entrypoints and pinned recovery code are unchanged. The Research transport/polling
code is prepared but has no live validation and cannot activate a blocked case.

Offline verification checks paired case/request hashes, reservations, evidence hashes,
reported-credit bounds, aggregate debit, the seal, original history and credential
patterns.33 deterministic safety tests, Ruff and strict typing19 files pass. Nine
original denied-network MCP interception checks and the parent-mailbox synthetic
path pass. CI and repository validation results are recorded in the dossier.
