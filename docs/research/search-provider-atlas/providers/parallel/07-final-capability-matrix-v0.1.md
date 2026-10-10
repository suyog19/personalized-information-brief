# Parallel final capability matrix

Checked 2026-10-10. This closes the identified public platform inventory while
retaining execution/entitlement/contract gaps. DOC, SRC, DISCOVERED, EXECUTED,
INCONCLUSIVE and UNVERIFIED are separate classifications; documented citations
are not independent fidelity evidence. No paid or keyless tool call occurred in
this closure. Historical dossiers and POC records remain intact.

Read the [operation contracts](../../closure-20261010/parallel-docs-latest-openapi-operations.md),
[complete current functional specification](../../closure-20261010/parallel-docs-latest-openapi-openapi.json),
[technical lifecycle dossier](09-operational-contracts-and-interface-gaps-v0.1.md),
[rights](../../privacy-rights-and-independent-evidence-v0.1.md), and
[source register](../../closure-20261010/README.md). The specification carries
nested enums/defaults/constraints, request/response unions, pagination and errors
without duplicating them in every matrix cell.

## Full identified portfolio

Standard customer terms permit limited end-customer incorporation while restricting
cross-customer caching/reuse, database/model-training services and publication of
evaluations without consent. Provider training/improvement permission exists in
standard terms; negotiated ZDR overrides must be established per organization.
These constraints apply to each family, including managed persistent resources.

| Family / operations | REST / MCP / SDK / CLI / skills | Configuration and input → output | Execution, persistence and authority | Price, limits, privacy and uncertainty | Evidence / exact sources |
| --- | --- | --- | --- | --- | --- |
| Search four modes | POST `/v1/search`; Search MCP web_search; Python/TS/CLI/search skill | Mandatory search_queries, optional objective; mode, advanced_settings source/fetch/excerpts/location/max_results, max_chars_total, client_model/session_id → ranked results/excerpts/publish_date, IDs/warnings/usage | Synchronous; complementary queries feed one ranked pool | turbo/fast $0.001; basic/advanced $0.005 up to 10, $0.001 extra result/excerpt. Public max 20; advanced omitted-mode default; mode restrictions | DOC, SRC, eight selected EXECUTED requests. [Modes](https://docs.parallel.ai/search/modes), [settings](https://docs.parallel.ai/search/advanced-search-settings), [report](../../../../../research-poc/search-provider-atlas/parallel/REPORT.md) |
| Extract | POST `/v1/extract`; Search MCP web_fetch; SDK/CLI/extract skill | urls; nested advanced_settings fetch_policy/full_content/excerpt_settings → results/excerpts/full_content/errors | Synchronous per-URL extraction, cache/fresh policy; not site crawler job | $0.001/URL. max_age_seconds and disable_cache_fallback do not prove origin fetch from earlier output; publication versus fetch dates unresolved | DOC, SRC, one EXECUTED. [Extract](https://docs.parallel.ai/extract/advanced-extract-settings), [migration](https://docs.parallel.ai/extract/extract-migration-guide) |
| Image Search | POST `/v1/images/search`; SDK/CLI; no captured MCP | query/objective, fast/advanced, max_results/location → image_url/source_page_url/dimensions/title | Synchronous metadata retrieval | $0.001 fast/$0.005 advanced, <=20 included. No image bytes fetched or reproduction license inferred | DOC, SRC, fast EXECUTED. [Image modes](https://docs.parallel.ai/image-search/modes) |
| Entity Search | POST `/v1beta/findall/entity-search`; SDK/CLI; no captured MCP | objective, entity type people/companies, match_limit 5–1000 → entity metadata | Synchronous, separate from async FindAll; beta route remains correct | $0.005 including 100, $0.00005/additional result; people-data/privacy/access not verified | DOC, SRC only. [Entity Search](https://docs.parallel.ai/findall-api/entity-search) |
| Task / deep research / enrichment | POST `/v1/tasks/runs`, GET status/input/result/events; Task MCP createDeepResearch; SDK/CLI/research/enrich skills | processor+input, task_spec schemas, interactions, source policy, advanced settings, optional MCP/events/webhook/memory → typed output/basis/warnings/tool calls | Async provider plan/search/read/reason; durable run ID and interaction chain. Not independent evidence verification | Successful-run tariffs lite $0.005 to ultra8x $2.40; connector/tool extras. No published Task cancel route in current spec | DOC, SRC, Task catalog DISCOVERED; no Task EXECUTED. [Task](https://docs.parallel.ai/task-api/task-quickstart), [processors](https://docs.parallel.ai/task-api/guides/choose-a-processor) |
| Task groups | POST group, add inputs; GET status/runs/events/individual run; Task MCP createTaskGroup; SDK/CLI | default task spec + up to 1000 input runs/post → counts/state snapshots/SSE/bulk outputs | Durable group with independent runs; can add after inactive. Dependencies require caller/interaction orchestration, not proved arbitrary DAG scheduler | Each created row bills its processor; sum N×price plus tools. Group inactive can include failed/action_required; not all-success | DOC, SRC, DISCOVERED creation tool only. [Groups](https://docs.parallel.ai/task-api/group-api) |
| Task suggestion / processor suggestion (Ingest guidance) | Documented POST `/v1beta/tasks/suggest`, `/v1beta/tasks/suggest-processor`; beta legacy schemas/client helpers, not latest public paths | user_intent/previous_task → input/output schema, sample rows/title/warnings; task_spec/choose_processors_from → recommendations | Managed schema/processor suggestion; separate from research creation | lite never suggested; live entitlement/current route status and specific tariff unverified. Do not call this user Intent Formation | DOC, SRC interfaces; unexecuted. [Ingest guide](https://docs.parallel.ai/task-api/ingest-api) |
| Responses research answers | POST `/v1/responses`; stock OpenAI client + SDK; no captured MCP named Responses tool | model parallel, text input/instructions, low/medium/high, structured text format, prior response, domain filters, MCP/data_sources → message/citation/search/tool items/usage | Synchronous or SSE; answer currently one delta, always stored on ordinary accounts; background=true rejected | $0.01/$0.05/$0.25 per success. max_output_tokens and store ignored; no hard token cap from compatibility field. ZDR disables statefulness | DOC, SRC only. [Compatibility](https://docs.parallel.ai/responses-api/openai-compatibility), [state](https://docs.parallel.ai/responses-api/features/statefulness) |
| Legacy Chat compatibility | POST `/v1beta/chat/completions`; SDK; legacy guidance | chat messages/model/options → generated completion | Legacy/beta response surface distinct from new Responses | No extra execution or general parity inferred; use migration/compatibility documentation rather than presumed OpenAI behavior | DOC, SRC. [Chat reference](https://docs.parallel.ai/api-reference/chat-api-beta/chat-completions) |
| FindAll discovery / preview | POST `/v1beta/findall/runs`; get status/result/schema/events/cancel/extend/enrich; SDK/CLI/findall skills | objective, entity_type, match_conditions, generator/match_limit/exclude_list → candidates/match states/field basis | Async persistent candidate dataset; preview evaluates 5–10, not exhaustive result promise | preview $0.10; base $0.25+$0.03/match; core $2+$0.15; pro $10+$1; enrichments extra. Partial completed work billed on cancel | DOC, SRC only. [FindAll lifecycle](https://docs.parallel.ai/findall-api/core-concepts/findall-lifecycle), [pricing](https://docs.parallel.ai/getting-started/pricing) |
| FindAll ingest/enrich/extend/refresh | POST ingest and per-run enrich/extend; GET schema; SDK/CLI | Existing candidates, processor/task spec, exclusions → matched/enriched rows, provenance | Import/validation and async enrichment; terminal enrich can requeue. Refresh creates a new run from criteria and saved enrichment inputs; caller schedules | 10,000 exclusions; extend only supported states/reason. No new fixed fee on extend, per-new-match/enrichment still bills. Schema is not lossless replay of credential-bearing config | DOC, SRC only. [Refresh](https://docs.parallel.ai/findall-api/features/findall-refresh), [enrich](https://docs.parallel.ai/findall-api/features/findall-enrich), [ingest](https://docs.parallel.ai/api-reference/findall/ingest-findall-run) |
| Monitors event_stream / snapshot | REST `/v1/monitors` create/list/stats/get/update/trigger/cancel/events; SDK/CLI/monitor skills | frequency/processor/settings/webhook; query or completed Task baseline → detected events or changed_output/previous_output/basis | Persistent scheduled checks, immediate creation execution; dedup/reasoning. Client can trigger follow-up Task via event interaction | lite $0.003/base $0.010 per check; baseline/follow-up Tasks separately bill. No aggregate finite cost for indefinite schedule | DOC, SRC only. [Monitor](https://docs.parallel.ai/monitor-api/monitor-quickstart), [snapshot](https://docs.parallel.ai/monitor-api/quickstart-snapshot), [follow-up](https://docs.parallel.ai/monitor-api/monitor-task) |
| Memory personal/application | POST `/v1beta/memory/retrieve`, `/evict`, `/clear`; CLI/skills/SDK; no captured Search/Task MCP tool | Explicit retrieve; memory_scope_key isolates application bank for Task/FindAll/Monitor inputs/outputs | Persistent research reuse. Rollout may enable personal saving by default; retrieval never automatic in API runs. Off stops new writes, retains old until deletion | No separately published universal price/retention period established; opt-in app isolation and irreversible delete need auth review. Product guidance vs reuse restrictions unresolved | DOC, SRC only. [Memory](https://docs.parallel.ai/resources/memory), [API](https://docs.parallel.ai/api-reference/memory/retrieve-memory) |
| Data Connectors / BYOL / remote tools | Task advanced_settings.data_sources + mcp_servers; Responses data_sources + tools; SDK | Default Index Partners, selected free/pay_per_use connectors, own licensed Streamable HTTP servers; allowed_tools and credentials → calls/citations/errors | Provider discovers and autonomously invokes tools; no per-call human approval in Responses (require_approval never) | Connector successful-call fees additive; no universal call max for all processors. Credential/data transfer and partner license obligations | DOC only. [Connectors](https://docs.parallel.ai/resources/data-connectors), [Task MCP calling](https://docs.parallel.ai/task-api/mcp-tool-call), [Responses tools](https://docs.parallel.ai/responses-api/features/mcp-tools) |
| Account/OAuth/roles | Separate public Account service specification for balance/apps/keys; OAuth provider/admin docs | balance reads/top-ups, app/key CRUD, auth scopes/roles → credentials/account records | Privileged control plane; no account operation performed | Metadata schema GET only; add balance would spend. Access/roles do not prove product subscription | DOC. [Account](https://docs.parallel.ai/integrations/account-api), [schema](../../closure-20261010/parallel-account-openapi.json), [roles](https://docs.parallel.ai/resources/organization-roles-and-permissions) |
| Data/framework integrations and payment rails | Spark/DuckDB/BigQuery/Polars/Snowflake/Supabase, Sheets, marketplaces, framework tools, MPP/x402 | SQL UDF/UDTF/remote functions or dataframe/agent wrappers → research/enriched rows; payment interfaces | Client/provider orchestration; fan-out follows rows; external services persist data independently | Underlying Task/Search and external platform charges; no universal free integration. No data tool installed or operated | DOC, SRC CLI only. [Data integrations](https://docs.parallel.ai/data-integrations/overview), [payments](https://docs.parallel.ai/integrations/agentic-payments), [index](https://docs.parallel.ai/llms.txt) |
| Gemini grounding / Google Cloud Marketplace | Separate grounding integration and broader API listing | Grounding tool with ordinary or separately subscribed ZDR REST setting; cloud billing/API credentials differ | Request grounding, not a new durable Task processor | ZDR subscription plus enable_zero_data_retention=true for grounding; SDK does not expose flag. Broader API ZDR requires Enterprise agreement | DOC only. [Marketplace](https://docs.parallel.ai/integrations/google-cloud-marketplace), [Gemini](https://docs.parallel.ai/integrations/google-gemini-enterprise) |

Index Partners supplement ordinary web research automatically for eligible
processors. Selected free sources: pubmed, clinical_trials, chembl, biorxiv,
npi_registry, cms_coverage; pay-per-use carbonarc. They are organization rollout
entitlements, not universally available. Third-party tools can have writes,
charges or licensed-data restrictions; an allowlist is not a dollar cap.

## MCP and developer interfaces

Prior actual hosted Search MCP 1.27.0 exposed web_search and web_fetch for keyless
and authenticated connections. web_search requires objective AND search_queries;
REST objective is optional. Mode/count/source/fetch options live in documented
authenticated connection controls, not actual per-call input properties. Keyless
connection overrides are documented ignored. Keyless Search/Fetch succeeded;
authenticated tools were never invoked. Text blocks wrap JSON and omit numeric
usage. Current deployment and retries remain unverified.

Task MCP 1.0.5 authenticated catalog exposed createDeepResearch/createTaskGroup/
getStatus/getResultMarkdown. First two can spend; latter poll existing work.
No task was created. Search/Task public repos are principally setup/source-facing
integration guidance, not full hosted backend code. Resources/prompts were not
enumerated. Community MCP is distinct from these official hosted endpoints.
[Historical exact catalogs](../../../../../research-poc/search-provider-atlas/parallel/REPORT.md),
[Search MCP](https://docs.parallel.ai/integrations/mcp/search-mcp),
[Task MCP](https://docs.parallel.ai/integrations/mcp/task-mcp).

Python and TS parallel-web 1.3.5 cover more REST families than MCP. Both default to
two retries; configure attempts explicitly. Python CLI parallel-web-tools and npm
parallel-web-cli 0.9.3 are different distribution names. Fourteen pinned skills
include search/extract/research/enrichment/findall/monitor/memory/developer guidance;
instructions are not executable entitlement. No SDK/CLI executed during closure.
See [details](09-operational-contracts-and-interface-gaps-v0.1.md) and
[remaining gaps](08-closure-and-remaining-gaps-v0.1.md).
