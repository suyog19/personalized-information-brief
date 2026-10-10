# Exa operational contracts and source discoveries

Checked 2026-10-10; DOC unless expressly SRC. Full parameter constraints, response
unions and errors are in the [42-path public specification](../../closure-20261010/exa-openapi.json)
and [separate Team specification](../../closure-20261010/exa-team-openapi.json).
The [source revisions](../../closure-20261010/source-revisions.json) pin this audit.
No SDK, CLI or provider operation was executed.

## Durable Agent versus synchronous deep Search

| Question | Agent contract and limit | Supporting source |
| --- | --- | --- |
| Start and authority | POST /agent/runs accepts query; provider plans queries, uses web/selected Connect data, synthesizes text/JSON. input.data/exclusion support enrichment/discovery. No permission to arbitrary customer tools inferred | [Create](https://exa.ai/docs/reference/agent-api/create-a-run) |
| Modes and budget | Seven efforts; auto/ultra metered, other tiers fixed. maxCostDollars applies auto/ultra; duration and stop apply Ultra only. Limits are not universal across efforts | [Ultra](https://exa.ai/docs/agent/agent-ultra), [pricing](https://exa.ai/docs/admin/pricing) |
| Evidence and validation | output content plus field grounding/citations/confidence, usage and costDollars; schema requests shape. No independent fidelity audit or enforceable output count established | [Agent](https://exa.ai/docs/agent/quickstart) |
| Inspect, stream, resume | GET run by ID; list cursor/limit; events JSON cursor or SSE Last-Event-ID replay. MCP runId polls same job; previousRunId creates follow-up work | [Events](https://exa.ai/docs/reference/agent-api/list-run-events), [MCP](https://exa.ai/docs/get-started/exa-mcp) |
| Cancel, stop, failure | Cancel queued/running; Ultra stop returns gathered results and usage billing. stopReason differentiates schema_satisfied, budget_reached, time_limit_reached, stopped, error, cancelled. A client timeout does not stop work | [Cancel](https://exa.ai/docs/reference/agent-api/cancel-a-run), [stop](https://exa.ai/docs/reference/agent-api/stop-a-run) |
| Retention and deletion | Stored get/list/events/delete; no universal default retention duration or deletion SLA established. Enterprise ZDR availability must be reconciled with continuation/event storage | [Delete](https://exa.ai/docs/reference/agent-api/delete-a-run), [ZDR](https://exa.ai/docs/admin/security/zero-data-retention) |
| Retries, charging, hard exposure | Connect handles retries and partner call selection. Partner credits/contact enrichment add charges; fixed effort is not a complete bound on arbitrary add-ons. Need written cap coverage including in-flight work, partner calls and ambiguous retries | [Connect](https://exa.ai/docs/agent/connect/overview), [pricing](https://exa.ai/docs/admin/pricing) |
| Events/webhooks | Agent events are published; do not import Search Monitor/Websets webhook guarantees into Agent runs. No Agent-specific webhook contract established from public run spec | [Operation inventory](../../closure-20261010/exa-operations.md) |

Synthetic conceptual request, **not executed**:

```json
{"query":"Explain the documented lifecycle of Python itertools.batched","effort":"minimal","metadata":{"case":"synthetic-lifecycle"}}
```

Create returns a run object identified by `id`; later retrieval returns status,
output and usage when available. Do not fabricate a completed response or assume
all optional grounding fields appear. For Ultra a documented budget can be added,
but this is not an admitted spending proposal.

Search is not the same lifecycle: deep modes finish within a synchronous Search
request and return ranked pages plus optional synthesis/grounding. Their additional
queries and provider reasoning are not caller-owned durable subtasks. Publication
date, cache age and historical snapshot time are different controls. Snapshot
uses current candidate ranking with historical page content, supports only specified
types, forbids livecrawl/livecrawlTimeout/maxAgeHours/subpages combinations, and
returns CONTENT_NOT_CACHED for missing versions. [Snapshot contract](https://exa.ai/docs/search/snapshot).

## Three different monitoring surfaces

Search Monitors use `/monitors`: query, optional trigger, outputSchema and required
webhook. Minimum interval one hour; anchored schedule may slip 30 minutes. They
remove prior pages/findings and use temporal filtering. Pause retains manual
triggers; overlapping prior run is cancelled. Output is null until completion.
The creation response returns webhookSecret once. Verify Exa-Signature HMAC-SHA256
over timestamp plus raw body; HTTPS final destination required. Duplicate delivery,
retry count, missed-run backfill, precise dedup identity and deletion retention
remain unverified. [Guide](https://exa.ai/docs/monitors/quickstart),
[run](https://exa.ai/docs/reference/monitors/runs/get-a-run).

Websets Monitors are `/v0/monitors` in the separate persistent dataset surface;
they operate Websets searches/enrichments and consume Websets credits. They are not
Search Monitor billing or Agent Monitors.

**SRC-only newly identified beta Agent Monitors:** Python and JS clients expose
`/agent/monitors` with `agent-monitors-2026-08-04`. The JS
[client](https://github.com/exa-labs/exa-js/blob/6adbb40af48dd7ddf894b31e1b237901afa0af62/src/agent/monitors/client.ts),
[types](https://github.com/exa-labs/exa-js/blob/6adbb40af48dd7ddf894b31e1b237901afa0af62/src/agent/monitors/types.ts)
and base client describe:

- create/list/get/delete a monitor, add/list entities, list changes;
- entity name/domain/description, typed fields and cadence (source minimum 6h);
- static/live-web versus dynamic/news refresh, with mode becoming internal;
- creating/pending_first_refresh/active, progress counts, cell citations/updatedAt;
- lifetime and last-refresh ACUs; no published total dollar cap verified;
- Idempotency-Key for create; body mismatch 409 and resumed unfinished ingestion;
- opaque nextCursor for changes, distinct from head version; since filter;
- POST /agent/monitors/backtest with entities/fields/startTime/endTime and GET by
  job ID; running/completed/failed, failedEntities/warnings, expiresAt then 404;
- createAndWait polls every 2s with default one-hour client timeout; no cancellation
  follows from that timeout.

These are implementation declarations, absent from the current public OpenAPI
and captured MCP. No tariff, entitlement, source-specific legal terms, server-side
retention duration, hard backtest cost or cancellation endpoint is established.
Do not upgrade to DOC or DISCOVERED; seek provider clarification before a live test.

## Batch and Websets recovery

Batch is Enterprise-enabled beta with mandatory header. Only POST /search and
/agent/runs item bodies are allowed. customId correlates lines, not global
idempotency. Batch completed means processing finished; each JSONL line may hold
response OR error. Counts must be reconciled against requested IDs. Cancellation
drains in-flight work. A resultsUrl expires sooner than stored results: re-get the
batch for a fresh presigned URL; expiresAt bounds retained results. List pagination
uses nextCursor/hasMore; completed-only listing has a distinct cursor order.
Retry billing, server retry count, all-or-nothing guarantees and numeric retention
duration remain gaps. [Batch guide](https://exa.ai/docs/batch/quickstart).

Websets creation can auto-start search/import/enrichment. Item counts are targets,
not promises. Criteria verification, typed enrichments and cited source metadata
are provider conclusions. Individual search/enrichment and Webset cancellation
routes exist; imports, item deletion, events and webhook attempt reads support
resource management. externalId links customer identity but is not proof of
exactly-once writes. List routes use cursors. Current guidance reserves Websets
for existing integrations and requires a separate paid API plan. Dashboard Free
25-result text does not grant Free API access. Credits for previews, imports,
results, contact fields and enrichment are separate from Search credits; exact
account price schedule remains inaccessible without billing access. Websets ZDR
is explicitly unsupported. [Websets](https://exa.ai/docs/websets/quickstart),
[imports](https://exa.ai/docs/websets/imports-and-search).

## Compatibility routes omitted from main OpenAPI

DOC: [OpenAI compatibility](https://exa.ai/docs/integrations/openai-sdk) maps
POST /chat/completions (model exa, messages, optional text/stream) to Answer.
POST /responses (model exa-agent, input, reasoning.effort, stream/background,
previous_response_id) maps to Agent. GET /responses/{id} resumes polling and
POST /responses/{id}/cancel cancels. Sync high/xhigh/ultra returns 400: use stream
or background. **Responses has no budget field**; Ultra uses the default cap.
SSE has monotonic sequence_number, response.completed and no [DONE] sentinel;
continuation creates a new run. No universal OpenAI parameter parity, retention,
replay/cancel-charge guarantee or strict output-schema mapping is inferred from
the prose guide. These routes are absent the captured main specification and
unexecuted. Prefer native Agent when documented budget/time controls are needed.

The Python [wrap implementation](https://github.com/exa-labs/exa-py/blob/525e004f635d208b3c1d6bb73319473fa41b7a03/exa_py/api.py)
also enhances a supplied OpenAI chat client using search/chunking/prompt context.
This is client orchestration, with Exa plus external-model billing/authority, not
the same as sending a request to Exa Answer. No wrapper was invoked.

## Connect partner inventory and additive exposure

DOC only; no partner request. Attach up to five providers to Agent; Exa selects
queries/calls and handles partner auth/retries. Provider charges add to Agent
compute/search. [Overview and tariff](https://exa.ai/docs/agent/connect/overview).

| Partner | Material data / operations | Published provider charge beyond Agent |
| --- | --- | --- |
| [Fiber](https://exa.ai/docs/agent/connect/fiber) | Company/people search, lookup, reverse-email, contact reveal | $0.02/credit; search 2+1/result, company lookup roughly 2/candidate, person/reverse email 2, reveal 2–5. No-match/refunded calls free |
| [Similarweb](https://exa.ai/docs/agent/connect/similarweb) | Traffic/rank/referrals/countries/pages/keywords/audience/technology | $0.30/credit; parameter/data-point dependent, e.g. traffic up to 7/month, sources 10, demographics 8, technologies 10; no-data calls free |
| [Baselayer](https://exa.ai/docs/agent/connect/baselayer) | KYB registrations/officers, liens/litigation/watchlists, classification/web presence | Business $1; liens $2/state; litigation $1/category; watchlists $0.10–0.25/list; classification/website $0.35; presence $0.15–0.35/analysis; international $4; follow-up reads free |
| [Polymarket](https://exa.ai/docs/agent/connect/polymarket) | Odds/history/trader positions | No provider per-call charge; Agent still billed |
| [Macrobond](https://exa.ai/docs/agent/connect/macrobond) | Economic/financial series, metadata/releases | Currently no provider per-call charge |
| [Affiliate.com](https://exa.ai/docs/agent/connect/affiliatecom) | Product/price/brand/merchant catalog | $0.015/call |
| [Particle](https://exa.ai/docs/agent/connect/particle) | Podcast transcripts/speakers | $0.015/call |
| [Financial Datasets](https://exa.ai/docs/agent/connect/financialdatasets) | Statements/metrics/prices/ownership/filings/news/screener | $0.01/call |
| [Jinko](https://exa.ai/docs/agent/connect/jinko) | Live flight/hotel offers and flexible destination/date discovery | $0.005/call |

[Additional partners](https://exa.ai/docs/agent/connect/additional-partners)
Crunchbase, Definitive Healthcare, Faraday AI, Harmonic, Intellizence, Kernel and
ZoomInfo require enablement; tariff/permissions are unverified. Main pricing
summarizes Baselayer at $0.15–$4, while its operation page includes $0.10 watchlists.
Multiple states/lists/results/months/retries amplify exposure. No universal hard
addon call/credit bound or invoice-retry policy established; partner access does
not convey content redistribution or personal-data permission.

## SDK, MCP and access details

Python/JS source versions are 2.25.0. Python synchronous request helper calls
requests without an explicit transport timeout or retry loop in that path; async
client uses a 600s timeout. JS request helper invokes fetch once; Agent
createAndWait/pollUntilFinished and listAll/getAll issue multiple reads, not one
request. SDK client supports beta header plumbing and more families than four
MCP tools. No shared response cache or end-to-end idempotency promise is inferred.
[Python helper](https://github.com/exa-labs/exa-py/blob/525e004f635d208b3c1d6bb73319473fa41b7a03/exa_py/api.py),
[JS helper](https://github.com/exa-labs/exa-js/blob/6adbb40af48dd7ddf894b31e1b237901afa0af62/src/index.ts).

MCP upstream e9c3b0 remains the earlier pinned source; its three-attempt retry
helper and Promise.race timeout are unchanged. Hosted observed objective input
still differs from source. No source declaration supersedes captured deployment.
Deprecated findSimilar remains in public schema/SDK; guidance recommends Search.
Legacy MCP code/company/people/deep-research/crawling names are deprecated registry
aliases, not extra current live tools. Resources/prompts were not enumerated.

Public billing: Search/Answer/chat 10 QPS, deep 5, Contents 100, Agent starts 5
and 50 concurrent, Websets 20; team-level and shared capacity apply. Agent start
counts twice against QPS; polling does not. PAYG purchasing threshold for higher
QPS is a commercial condition, not trial entitlement. API-key budget exhaustion
returns 402; auto-recharge can be uncapped. Standard errors include validation,
auth/feature denial, payment, 429 and server failures; WAF HTML is possible outside
API JSON. [Billing](https://exa.ai/docs/admin/billing),
[errors](https://exa.ai/docs/admin/error-codes),
[security](https://exa.ai/docs/admin/security/overview).
