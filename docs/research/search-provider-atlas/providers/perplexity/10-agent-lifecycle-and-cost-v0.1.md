# Agent and managed research: lifecycle and cost admission

Checked 2026-10-10; DOC unless explicitly SRC. No Agent, research, or MCP tool request executed. Official references and byte hashes are in [sources.json](closure-20261010/sources.json); functional schemas omit narrative/example content and retain types, constraints and references.

## Configuration and autonomy

[Presets](https://docs.perplexity.ai/docs/agent-api/presets) now map former fast-search/pro-search/deep-research/advanced-deep-research/ultra names to fast/low/medium/high/xhigh. Published current values are:

| Preset | Model | Steps | Output-token setting | Tools |
| --- | --- | ---: | ---: | --- |
| fast | openai/gpt-6-luna | 1 | 8192 | web_search (fast) |
| low | openai/gpt-6-luna | 5 | 32768 | web_search, fetch_url (max_urls 1) |
| medium | openai/gpt-6-luna | 15 | 128000 | web_search, fetch_url (max_urls 1) |
| high | openai/gpt-6-sol | 15 | 128000 | web_search, fetch_url (max_urls 1) |
| xhigh | anthropic/claude-opus-5-5 | 100 | 128000 | web_search, finance_search, sandbox |

These are settings at inspection time, not immutable service guarantees. Named presets can change; copying explicit current model/tools/parameters and omitting preset freezes the submitted configuration. A versioned organization profile is another configuration surface. `models` supports up to five fallbacks and takes precedence over `model`; use a single model for cost analysis. Preset tool overrides **merge per tool**, leaving other preset tools enabled. Instructions replace the preset prompt. A prose instruction to search once is not an enforced invocation ceiling.

[Run configuration](https://docs.perplexity.ai/docs/agent-api/building-agents/define-the-run) bounds `max_steps` to 1–100. Each step can call tools; reaching the step cap adds a final answer pass. A direct model defaults to one step. Thus steps are neither total model-turn count nor a proved total tool-call cap. `max_output_tokens` limits generation, but inspected text does not establish its accounting across every loop turn, hidden reasoning, retries and fallback attempts. No `max_tool_calls`, `max_cost` or equivalent global spend ceiling appears in the captured request schema.

Agent web_search supports standard/fast, max_results 1–50, total/per-page search context tokens, domain/date filters and structured user_location. fetch_url bounds URLs **per invocation** to 1–10; no byte/token extraction cap is in its tool schema. image_search allows 1–30 results and domain/format filters. People, finance, sandbox, custom functions, remote MCP and connectors introduce distinct execution and governance boundaries. Selecting Agent skills enables sandbox; they must be omitted from a narrow experiment.

## Execution lifecycle and observability

[Background mode](https://docs.perplexity.ai/docs/agent-api/background-mode) documents POST `/v1/agent` with background=true; GET `/v1/agent/{id}` polls queued/in_progress to completed/failed/cancelled/incomplete. A disconnect does not stop background execution. SSE supports event sequence numbers and resumption with `stream=true&starting_after=N`; an expired reconnect window returns 400, with plain retrieval as fallback. Its duration is not specified in the inspected page. The create schema's background description instead mentions `/v1/responses/{id}`; this path inconsistency is preserved, not live-resolved.

POST `/v1/agent/{id}/cancel` acknowledges `cancelling`; terminal `cancelled` requires subsequent observation. Already-terminal cancellation returns 400; unknown/cross-account IDs return 404. Cancellation is asynchronous with no published maximum stop latency. Client timeouts, stream disconnects and acknowledged cancellation therefore cannot serve as monetary ceilings. Retrieve/cancel schemas are captured, but billing for those metadata/lifecycle operations is not separately established here.

Output schemas expose search_results with queries and typed source records; fetched/page and image outputs are separate. SSE includes search/image result events and thought fields alongside text deltas and terminal response events. Final usage can include input/output/total tokens, cache counts, per-tool invocations and `cost` with currency/input/output/tool/total components. Cost and tool-detail fields are optional in the schema. A citation URL or model-generated link is not proof of source support; trace/source IDs and actual passages must be checked when an authorized run is possible. No trace, citation correctness, post-cancellation accounting or final usage was observed live.

SRC: the pinned local MCP streams Agent requests, reports progress, formats text/citation lists, and attempts best-effort server cancellation when it has a response ID. Default deadline is 300000 ms. Cancellation exceptions are swallowed; no confirmed terminal state is returned by that helper. Its request helper contains one fetch, not an automatic paid retry loop. This does not prove hosted deployment behavior. SDK defaults add two retries unless disabled. No documented idempotency key/paid-request deduplication guarantee was found in the inspected Agent create specification or SDK configuration; replaying POST after an ambiguous failure is unsafe.

## Conservative financial admission

Published Agent fees per invocation: standard web $0.0025, fast $0.001, fetch $0.0005, image $0.0025, people/finance $0.005; model tokens are additional. Sandbox starts at $0.03 per session/billing window and can add retrieval charges. These prices, average examples and post-run usage do not bound an autonomous run. Search context limits bound returned context, not the number of billed searches.

A defensible reservation must cover **all** model turns (including finalization, reasoning, cache creation and any server retries), bounded input/output tokens at each price, total tool invocations, fan-out and any sessions. The current sources do not prove the required total invocation or token-accounting bounds. One step may contain parallel calls, and fetch per-call limits do not solve repeated invocation. Unknown quantities cannot be set to one merely because the prompt asks for that.

**Admission decision: no meaningful Agent/deep-research experiment is presently admissible under a proved conservative maximum.** Neither the untouched $0.15 allocation nor a larger guessed reservation remedies absent bounds. No executable Agent proposal is offered for approval yet.

## Prepared design, pending provider guarantees

Use one explicit model, no preset/fallback/profile, one standard web_search tool constrained to docs.python.org, max_results 3, max_tokens 900 and max_tokens_per_page 300; max_steps 2, max_output_tokens 512; synthetic question comparing Python asyncio TaskGroup and gather. Omit fetch, sandbox, skills, functions, remote MCP, attachments and saved-state continuation. Capture accepted configuration, every tool event/source locator, response ID, sequence numbers, terminal status and final usage/cost; preserve limited readable metadata under v0.2. Disable client retries and retain the whole reservation after ambiguity. Evaluate citation support rather than fluency.

This is a **non-dispatchable test design**, not a separately approvable costed experiment. Required before approval: contractual/documented enforceable total tool-call cap, exact across-turn output/reasoning accounting, bounded input context and finalization turns, fixed pricing and server retry charging, plus separately safe retrieval/cancel billing and bounded cancellation accounting. After those facts exist, calculate the worst case and request a specific new authorization. No current request body or command can accidentally execute this design.
