# parallel-docs-latest-openapi operation contract index

DOC: functional projection; prose/examples excluded. Resolve nested definitions in [`parallel-docs-latest-openapi-openapi.json`](parallel-docs-latest-openapi-openapi.json). No execution implied.

| Method/path | Parameters | Request schema / required | Responses |
| --- | --- | --- | --- |
| `POST /v1/search` |  | objective, search_queries, mode, max_chars_total, session_id, client_model, advanced_settings; required: search_queries | 200, 422 |
| `POST /v1/images/search` |  | objective, search_queries, mode, session_id, client_model, advanced_settings; required: search_queries | 200, 422 |
| `POST /v1/extract` |  | urls, objective, search_queries, max_chars_total, session_id, client_model, advanced_settings; required: urls | 200, 422 |
| `POST /v1/tasks/groups` |  | metadata; required:  | 200, 422 |
| `GET /v1/tasks/groups/{taskgroup_id}` | taskgroup_id (path) | —; required:  | 200, 422 |
| `GET /v1/tasks/groups/{taskgroup_id}/events` | taskgroup_id (path), last_event_id (query), timeout (query) | —; required:  | 200, 404, 422 |
| `POST /v1/tasks/groups/{taskgroup_id}/runs` | taskgroup_id (path), refresh_status (query), parallel-beta (header) | default_task_spec, inputs; required: inputs | 200, 422 |
| `GET /v1/tasks/groups/{taskgroup_id}/runs` | taskgroup_id (path), last_event_id (query), status (query), include_input (query), include_output (query) | —; required:  | 200, 404, 422 |
| `GET /v1/tasks/groups/{taskgroup_id}/runs/{run_id}` | taskgroup_id (path), run_id (path) | —; required:  | 200, 401, 404, 422 |
| `POST /v1/tasks/runs` | parallel-beta (header) | processor, metadata, memory_scope_key, source_policy, advanced_settings, task_spec, input, previous_interaction_id, mcp_servers, enable_events, webhook; required: processor, input | 202, 401, 402, 403, 422, 429 |
| `GET /v1/tasks/runs/{run_id}` | run_id (path) | —; required:  | 200, 401, 404, 422 |
| `GET /v1/tasks/runs/{run_id}/events` | run_id (path) | —; required:  | 200, 401, 404, 422 |
| `GET /v1/tasks/runs/{run_id}/input` | run_id (path) | —; required:  | 200, 401, 404, 422 |
| `GET /v1/tasks/runs/{run_id}/result` | run_id (path), timeout (query), parallel-beta (header) | —; required:  | 200, 401, 404, 408, 422 |
| `POST /v1beta/findall/entity-search` |  | entity_type, objective, match_limit; required: entity_type, objective | 200, 422 |
| `POST /v1beta/findall/ingest` | parallel-beta (header) | objective; required: objective | 200, 422 |
| `POST /v1beta/findall/runs` | parallel-beta (header) | objective, entity_type, match_conditions, generator, match_limit, exclude_list, metadata, webhook, memory_scope_key; required: objective, entity_type, match_conditions, generator, match_limit | 200, 402, 422, 429 |
| `GET /v1beta/findall/runs/{findall_id}` | findall_id (path), parallel-beta (header) | —; required:  | 200, 422 |
| `POST /v1beta/findall/runs/{findall_id}/cancel` | findall_id (path), parallel-beta (header) | —; required:  | 204, 404, 409, 422 |
| `POST /v1beta/findall/runs/{findall_id}/enrich` | findall_id (path), parallel-beta (header) | processor, output_schema, mcp_servers; required: output_schema | 200, 404, 422 |
| `GET /v1beta/findall/runs/{findall_id}/events` | findall_id (path), last_event_id (query), timeout (query), parallel-beta (header) | —; required:  | 200, 404, 422 |
| `POST /v1beta/findall/runs/{findall_id}/extend` | findall_id (path), parallel-beta (header) | additional_match_limit; required: additional_match_limit | 200, 404, 422 |
| `GET /v1beta/findall/runs/{findall_id}/result` | findall_id (path), parallel-beta (header) | —; required:  | 200, 422 |
| `GET /v1beta/findall/runs/{findall_id}/schema` | findall_id (path), parallel-beta (header) | —; required:  | 200, 422 |
| `POST /v1/monitors` |  | type, frequency, processor, webhook, metadata, memory_scope_key, settings; required: type, frequency, settings | 201, 401, 422 |
| `GET /v1/monitors` | cursor (query), limit (query), type (query), status (query) | —; required:  | 200, 401, 422 |
| `GET /v1/monitors/stats` |  | —; required:  | 200, 401 |
| `GET /v1/monitors/{monitor_id}` | monitor_id (path) | —; required:  | 200, 401, 404, 422 |
| `POST /v1/monitors/{monitor_id}/cancel` | monitor_id (path) | —; required:  | 200, 401, 404, 422 |
| `GET /v1/monitors/{monitor_id}/events` | monitor_id (path), event_group_id (query), cursor (query), limit (query), include_completions (query) | —; required:  | 200, 401, 404, 422 |
| `POST /v1/monitors/{monitor_id}/trigger` | monitor_id (path) | —; required:  | 204, 401, 404, 422 |
| `POST /v1/monitors/{monitor_id}/update` | monitor_id (path) | type, frequency, processor, webhook, metadata, settings; required:  | 200, 401, 404, 422 |
| `POST /v1beta/memory/clear` |  | memory_scope_key; required:  | 204, 422 |
| `POST /v1beta/memory/evict` |  | memory_scope_key, kind, id; required: kind, id | 204, 422 |
| `POST /v1beta/memory/retrieve` |  | query, limit, kind, since, memory_scope_key; required:  | 200, 422 |
| `POST /v1beta/chat/completions` |  | model, messages, stream, response_format, max_tokens, temperature, top_p, n, presence_penalty, frequency_penalty, previous_interaction_id; required: model, messages | 200, 422 |
| `POST /v1/responses` |  | model, input, instructions, previous_response_id, stream, text, metadata, reasoning, background, tools, data_sources; required: model, input | 200, 422 |
