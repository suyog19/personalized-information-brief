# Managed Research: lifecycle and exposure

Checked 2026-10-10. DOC/SRC, not EXECUTED. Native hosted research is distinct from
Agent Toolkit/LLM tutorials. The [structural contract](sources/rest-contracts.json)
and [stream field register](sources/research-stream-fields.json) are frozen references.

| Question | Established public contract | Gap / conservative execution decision |
| --- | --- | --- |
| Creation | POST /research, input required; stream false returns 201 with request_id/created_at/status/input/model/response_time | Store ID immediately before any next call. Unknown POST outcome is ambiguous; never recreate automatically |
| Models/effort | mini, pro, auto; auto default. Output length short/standard/long is a target | No separate numerical effort, token, search/fetch-count or max_credits/max_usd parameter. Pin mini; avoid auto for first tranche |
| Search/fetch bounds | Managed service conducts multiple searches and source analysis | No caller-enforced count established; task-level published price ceiling is the available financial basis |
| Billing maximum | Pricing publishes mini 4–110 and pro 15–250 credits per request | Provider-published maximum, not a caller-configurable stop. Confirm account applicability and no additive task charges before activation. mini hold 110, pro/auto 250; one attempt only |
| Progress | GET ID returns 202 pending/in_progress; 200 completed/failed | Poll count/time is client control; no percentage, resumable cursor or retention guarantee established |
| Streaming | stream true on POST /research returns text/event-stream; tool_call/tool_response/content/sources, done, and error examples | A streaming POST is another creation, not a subscription to an existing task. Never POST to recover a lost stream |
| Intermediate evidence | WebSearch queries and tool-response sources, tool IDs, parent_tool_call_id in pro | Tool activity is partial visibility, not proof every fetch/query is exposed or factual entailment |
| Tool stages | Planning, WebSearch, Generating; ResearchSubtopic in pro | No caller tool allowlist or loop count established |
| Citations/output | numbered/MLA/APA/Chicago; output_schema produces object rather than markdown; source url/title/favicon. Files can be cited alongside web | No independently validated citation fidelity or strict arbitrary JSON Schema guarantee. Schema supports documented subset; inspect actual result separately |
| Failure | Failed task union and stream error object documented; status GET includes optional include_usage | Failed example credits=0 is not a blanket refund/partial-failure policy. Hold remains until reconciliation, never recycled |
| Cancellation/deadline | No cancel/delete route in main spec | Client abort/disconnect closes a connection only; do not claim it terminates provider task. No bounded termination SLA established |
| Resume/recovery | GET known request_id can observe the same task | No continuation, event replay, Last-Event-ID or computation-resume route established. Polling again is observation, not resuming execution |
| Usage | GET include_usage=true; usage object documented | Computation/token/internal-tool formula and stream-final usage contract not specified. Reconcile account counters/logs after terminal state |
| Disconnect | SDK destroys HTTP stream when iteration ends; MCP imposes stream timers | Server work/billing cessation unverified; never refund local hold on disconnect |
| Retention/deletion | Provider retains enough task state for subsequent GET | Exact duration, file/output deletion, task ownership across keys, ZDR interaction and expiry remain unresolved |
| Conservative experiment | One explicit mini task can reserve published 110-credit maximum | Financially bounded proposal conditional on account tariff. Streaming task recovery/retention gates remain; not authorized or ready to dispatch merely because price is finite |

Streaming envelope fields are id/object/model/created/choices[].delta; tool_calls
contains type and tool_call/tool_response arrays with name/id/arguments, optional
queries/sources/parent ID. Final sources have URL/title/favicon. Error object carries
id/object=error/error; done is an SSE event. Documentation labels envelope id a stream
event ID and examples use different evt_* values. Do **not** promote it to durable
Research request_id. No complete OpenAPI SSE response schema exists in the captured
POST responses. The separate field register is DOC prose-derived, with absence of
functional validation made explicit.

First basket prepares one pollable mini task (numbered citations, short output,
domain preferences) and one streaming mini task (APA, structured output, owned text
attachment). Each reserves 110; there is no pro/auto call or follow-up creation.
Polls are bounded to 12 observations, then the registered unresolved task fences
all new admissions. An explicit later read-only reconciliation can use the same ID;
it cannot create new work or clear a job without terminal evidence. Streaming remains
blocked until durable task identity/recovery and retention treatment are resolved.
There is no fabricated cleanup route.

Sources: [create](https://docs.tavily.com/documentation/api-reference/endpoint/research),
[status](https://docs.tavily.com/documentation/api-reference/endpoint/research-get),
[streaming](https://docs.tavily.com/documentation/api-reference/endpoint/research-streaming),
[pricing](https://docs.tavily.com/documentation/api-credits),
[released MCP source](https://registry.npmjs.org/tavily-mcp/-/tavily-mcp-0.2.22.tgz).
