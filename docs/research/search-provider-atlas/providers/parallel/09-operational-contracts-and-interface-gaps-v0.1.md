# Parallel operational contracts and interface gaps

Checked 2026-10-10. New evidence is DOC/SRC only. The current specification lists
35 public paths including Memory and legacy Chat; account control-plane schema is
separate. [Complete schemas](../../closure-20261010/README.md) preserve constraints,
security definitions, response/status unions, errors and pagination fields.

## Search, extraction, versioning and dates

POST `/v1/search` requires search_queries; objective guides selection/excerpts.
mode defaults advanced in guidance; turbo/fast/basic/advanced have different
language/path/fetch support. advanced_settings nests source_policy, fetch_policy,
excerpt_settings, max_results and location. Source policy supports domain/path
and after_date, but accepting a date filter does not prove original publication.
max_chars_total bounds requested excerpt context, not entire JSON bytes. Search
returns a ranked pool rather than per-query exhaustive hit lists.
[Settings](https://docs.parallel.ai/search/advanced-search-settings),
[modes](https://docs.parallel.ai/search/modes).

GA Extract nests full_content/fetch_policy/excerpt_settings in advanced_settings;
copying beta top-level fields into GA yields 422. IDs/usage/errors/warnings are
operational metadata, not invoice/freshness guarantees. New Search/Extract use
/v1; FindAll/Entity/Memory correctly remain /v1beta; Monitor has migrated from
alpha to /v1. No blanket route-string upgrade is safe.
[Extract migration](https://docs.parallel.ai/extract/extract-migration-guide),
[Monitor migration](https://docs.parallel.ai/monitor-api/monitor-migration-guide).

Earlier Search had metadata:null absent from schema and null publish_date under
after_date. Earlier Extract and MCP Fetch gave different publish_date values for
the same URL without retained origin-fetch timestamps. That leaves filter efficacy
and date meaning INCONCLUSIVE. It does not prove stale retrieval or incorrect
publication. source_policy, fetch cache age and page dates are distinct dimensions.
[Actual findings](../../../../../research-poc/search-provider-atlas/parallel/REPORT.md).

## Task execution and evidence lifecycle

| Question | Established contract and uncertainty | Exact source |
| --- | --- | --- |
| Start and delegated authority | processor+input required; task_spec/input_schema/output_schema optional at creation. Provider generates searches/subtasks; caller may supply up to ten remote MCP servers and selected connectors | [Create](https://docs.parallel.ai/api-reference/tasks/create-task-run), [tools](https://docs.parallel.ai/task-api/mcp-tool-call) |
| Modes and time | lite/base/core/core2x/pro/ultra/ultra2x/ultra4x/ultra8x; latency/field counts are guidance, not hard deadlines or recall guarantees | [Processors](https://docs.parallel.ai/task-api/guides/choose-a-processor) |
| Output/validation | text or JSON content, field/list-element basis with citations/excerpts/reasoning/confidence. Spec depth 5/properties 100/spec 15k chars/combined input+spec 25k; validation warnings differ from errors | [Task spec](https://docs.parallel.ai/task-api/guides/specify-a-task), [basis](https://docs.parallel.ai/task-api/guides/access-research-basis) |
| Intermediate evidence | enable_events; progress stats and messages (plan/tool/result/search/exec). base+ search events show objectives/queries; output.content remains final values, basis is provider attribution | [SSE](https://docs.parallel.ai/task-api/task-sse) |
| Inspect/poll/result | Durable run_id; GET status/input/result. Result GET can block with timeout. Recover known ID by reads rather than resubmitting POST | [Result](https://docs.parallel.ai/api-reference/tasks/retrieve-task-run-result) |
| Continuation | previous_interaction_id chains new research; response interaction_id continues chain across processors. New turn is additional work/charge | [Interactions](https://docs.parallel.ai/task-api/guides/interactions) |
| Resume streams | Individual Task events are not cursor-resumable and trace unavailable after non-active. Group streams support event_id/last_event_id. No assumption that a reconnect reproduces all progress | [SSE](https://docs.parallel.ai/task-api/task-sse), [groups](https://docs.parallel.ai/task-api/group-api) |
| Cancellation/failure/partial | Shared schema has cancellation/action-required statuses, but current public Task spec has no cancel operation. Do not transplant FindAll cancel. Completed output vs progress/failed job are distinct; live partial/cancel guarantees absent | [Public operations](../../closure-20261010/parallel-docs-latest-openapi-operations.md) |
| Retry/idempotency | SDKs retry; no universal create idempotency guarantee established. Lost POST outcome may duplicate billed work. Provider recovery semantics not executed | [Pinned SDKs](../../closure-20261010/source-revisions.json) |
| Stored data | Task/group runs subject to organization retention; ZDR does not retain completed data. Exact ordinary TTL/deletion API/SLA unestablished. memory_scope_key can add another persistent copy | [Groups](https://docs.parallel.ai/task-api/group-api), [Memory](https://docs.parallel.ai/resources/memory) |
| Billing/hard limits | Per-success processor/row fee plus paid connector/external tools; failed not billed per public tariff. No aggregate dollar/tool/time cap for arbitrary remote servers | [Pricing](https://docs.parallel.ai/getting-started/pricing), [connectors](https://docs.parallel.ai/resources/data-connectors) |
| Webhooks | Standard Webhooks headers/HMAC, duplicate webhook-id handling, retries beginning 5s and doubling over 48h. Delivery retry is not task re-execution or exactly-once delivery | [Webhook setup](https://docs.parallel.ai/resources/webhook-setup) |

Synthetic conceptual request, **not executed**:

```json
{"processor":"lite","input":"Describe Python itertools.batched from official documentation","task_spec":{"output_schema":"A concise explanation with version availability"},"enable_events":true}
```

Create returns a run object with run_id/status/is_active. Result returns run and
output; content is text or JSON and basis is field evidence. These are conceptual
field descriptions, not fabricated result artifacts. Deep research is a Task
configuration/report workflow, not proof of a different exhaustive web engine.

Task Groups organize independent rows, up to 1000 additions per POST, and retain
aggregated counters. Inactive means no queued/running/cancelling rows, not success.
/runs emits immediate SSE snapshots with include_input/include_output; it does
not wait for every result. /events reports non-active changes, not all individual
reasoning traces. Arbitrary dependency DAG execution is not established; caller
chains inputs or interactions. Price adds across completed rows/processors.
[Group contract](https://docs.parallel.ai/task-api/group-api).

## Responses: compatibility fields can be ineffective controls

Model must be parallel and input text-only with a user message. low/medium/high
effort selects research; stream acknowledges/provides items, final text currently
arrives in one delta. Structured outputs are JSON encoded in text; citations are
url_citation annotations. previous_response_id reuses stored context with fresh
research. Ordinary store=false is ignored; ZDR disables statefulness.

`max_output_tokens`, tool_choice, parallel_tool_calls, temperature/top_p/truncation,
user/include and some web-search fields are accepted but ignored. background=true
and multimodal input are rejected. Up to one web_search with domain filters and
ten MCP servers are supported. MCP requires require_approval="never"; supplied
headers/token authorize automatic external tools. allowed_tools filters names,
not financial/side-effect impact. Provider reports mcp_list_tools/mcp_call items;
tool errors are not necessarily whole-response errors. No durable Responses
GET/cancel operation exists in this public spec. [Compatibility](https://docs.parallel.ai/responses-api/openai-compatibility),
[MCP](https://docs.parallel.ai/responses-api/features/mcp-tools),
[state](https://docs.parallel.ai/responses-api/features/statefulness).

Pricing is per successful response tier, plus connector/external calls, not
the exposed token counters. No hard budget follows from max_output_tokens.
Task is the documented long-running/background alternative. Nothing executed.

## FindAll, monitoring, connectors and Memory

FindAll separates generation, match checks and enrichments. Candidate status is
generated/matched/unmatched/discarded; enriched is an event, not match_status.
Run may complete early for low_match_rate or exhausted candidates, not requested
match_limit. Cancellation returns partial candidates and bills completed work.
Extend non-preview queued/running or completed match_limit_met; cannot resume
cancelled/error/timeout runs. Adding enrichment to terminal runs requeues them.
Result snapshots may include generated candidates; SSE/webhooks supply progress.
No independently validated match confidence, completeness or exactly-once callback.
[Candidates](https://docs.parallel.ai/findall-api/core-concepts/findall-candidates),
[lifecycle](https://docs.parallel.ai/findall-api/core-concepts/findall-lifecycle).

Preview $0.10 evaluates 5–10 candidates; it is not free metadata. FindAll base/core/
pro fixed and per-match charges plus enrichment processor × matches require a
complete maximum match/enrichment/extension policy. Extend avoids repeating fixed
fee, not per-match charges. Refresh is caller-scheduled new creation with exclusions,
not a persistent FindAll monitor resource. Saved schema omits metadata/webhook and
can redact MCP configuration; save authorized original enrichment request securely.
10,000-entry exclusions must not silently truncate. [Refresh](https://docs.parallel.ai/findall-api/features/findall-refresh),
[pricing](https://docs.parallel.ai/getting-started/pricing).

Monitor event_stream tracks changes after creation; snapshot re-executes a
completed Task template and diffs content/fields. First check starts immediately.
frequency and lite/base select schedule/depth; event groups, changed_output,
previous_output and basis differ between types. Cancel stops future runs, not
proved refund for active work. Follow-up Task is a new paid caller-triggered
request with event_id as previous_interaction_id. Dedup is provider semantic
reasoning, not a disclosed deterministic identity algorithm. Recurring price must
be bounded by finite horizon and downstream follow-up policy. [Monitor](https://docs.parallel.ai/monitor-api/monitor-quickstart),
[snapshot](https://docs.parallel.ai/monitor-api/quickstart-snapshot).

Connectors distinguish automatic licensed Index Partners, explicit free or
pay_per_use, and BYOL MCP. Paid successful calls add charges, potentially repeatedly;
not selecting a partner is not proof no default partner data is used. Availability
is rolled out per organization. Responses paid/free selection requires medium/high;
Task checks processor/organization. Retired additional_data_providers is rejected.
Task lite/core at-most-one external tool is documented, other processors can
make multiple calls; this does not prove a universal connector fee ceiling.
[Connectors](https://docs.parallel.ai/resources/data-connectors),
[MCP calling](https://docs.parallel.ai/task-api/mcp-tool-call).

Memory stores supported run input/output for personal or memory_scope_key banks.
Personal enablement rollout may default on; application memory is request opt-in.
Retrieval is explicit and does not silently change ordinary API results. Off
retains existing memories; clear/evict/permanent admin deletion differ. No universal
retention/pricing/ZDR compatibility guarantee established. Product reuse guidance
must be reconciled with standard anti-caching/diversion terms. [Memory](https://docs.parallel.ai/resources/memory).

## Client implementation, quotas and source gaps

Interactive Research is a caller loop chaining previous_interaction_id through
new priced Task runs, not a separately established persistent chat agent.
[Example](https://docs.parallel.ai/task-api/examples/interactive-research).
The indexed [Crawler](https://docs.parallel.ai/resources/crawler) page concerns
webmaster robots/IP treatment of ShapBot; it does not establish a client-controlled
crawl-job API. Coding-agent indexed retrieval is Search/MCP guidance rather than
an additional durable resource family. Wrappers/marketplaces have their own auth,
platform charges and retention.

Pinned Python/TS 1.3.5 generated clients default two retries; Python HTTP timeout
600s/connect 5s and execution-result default wait one hour. Status/connection/429/
5xx retry branches and request IDs are client behavior, not provider exactly-once.
Read/poll/pagination helpers add requests. SDK beta/legacy classes exceed the two
Search and four Task MCP tools; type presence does not prove active entitlement.
[Python constants](https://github.com/parallel-web/parallel-sdk-python/blob/5b3a1d2b3fe8a484c1be317c6363a920768071f1/src/parallel/_constants.py),
[TS client](https://github.com/parallel-web/parallel-sdk-typescript/tree/700e90e1d55db812926ef30bce06dfee0ce6d968).

CLI 0.9.3 provides research start/poll, enrichment groups, search/extract, entities,
monitor/memory and auth helpers; polling timeout is not server cancellation. npm
parallel-web-cli distributes the tools interface; guessed npm parallel-web-tools
was wrong. CLI may persist research outputs/auth locally: not safe to run merely
because package exists. Fourteen skill files are instruction/workflow interfaces.
[Pinned CLI](https://github.com/parallel-web/parallel-web-tools/tree/12393045b6a17b32a9a28f68c48f1526066b5c29),
[skills](https://github.com/parallel-web/parallel-agent-skills/tree/92694a248ce444fb74d9bc120a9b93e69316b9f8).

Public default quota page: Search/Image/Extract/Entity 600/min; created Task rows
2000/min; FindAll 300/hour; Monitor 300/min; legacy Chat 300/min. It excludes GET
reads, but Task lifecycle guide says POST and GET share 2000/min. Quota page also
uses old alpha Monitor path. Preserve discrepancy; current OpenAPI/GA migration
controls route selection, not a guess about quota enforcement. No account probe
or throughput test. [Quotas](https://docs.parallel.ai/getting-started/rate-limits),
[lifecycle guide](https://docs.parallel.ai/task-api/guides/execute-task-run).

Suggest Task/Processor docs and legacy SDK/spec remain beyond latest public
inventory. Current release/access/pricing must be confirmed before calling those
beta endpoints. Account schema contains potentially paid top-up routes: inspecting
the public schema does not authorize invoking them. Payment rails and SQL/dataframe
integrations can multiply API calls and platform fees. None was executed.
