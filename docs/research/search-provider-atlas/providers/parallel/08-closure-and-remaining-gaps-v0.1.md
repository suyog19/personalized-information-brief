# Parallel closure and remaining gaps

Checked 2026-10-10. Public documentation/source investigation is complete within
the captured inventory. Production readiness and execution of every documented
family are not claimed. Additional provider spending: **$0.00**.

## Established surface and newly reconciled interfaces

The [matrix](07-final-capability-matrix-v0.1.md),
[operational dossier](09-operational-contracts-and-interface-gaps-v0.1.md) and
[current operation inventory](../../closure-20261010/parallel-docs-latest-openapi-operations.md)
cover four Search modes, objective/query controls, source/freshness configuration,
Extract, Image/Entity, Task/processor/deep research, groups, Responses, FindAll,
Monitors, Search/Task MCP, Python/TS, CLI/skills, data integrations and accounts.

Important additional surfaces are Memory, licensed Index Partners/explicit
databases/paid Carbon Arc/BYOL MCP, separate account API and legacy suggest/ingest
contracts beyond the latest public specification. Memory is documented enabled by
default for personal completed-job capture; retrieval is explicit. It is not a
generic automatically injected search cache. Grouped tasks are independent rows,
not an established arbitrary dependency DAG. Responses accepts several compatibility
fields but ignores them; background=true is rejected, its stream is final-result
delivery rather than token-by-token generation, and no durable response retrieval/
cancel API was established.

Task SSE progress is nonresumable; group event streams have different replay
semantics. Status vocabulary containing cancelling does not establish a published
individual Task cancel route. FindAll cancellation/extension/enrichment and schema
export have specific partial-billing/replay limits. Monitor event_stream and
snapshot are distinct recurring modes; indefinite checks plus follow-up tasks
have no finite lifetime cost without an externally bounded schedule.

## Historical execution and chronology

[PR #54](https://github.com/suyog19/personalized-information-brief/pull/54)
documented the platform; [#55](https://github.com/suyog19/personalized-information-brief/pull/55)
added the [REST/MCP evidence](../../../../../research-poc/search-provider-atlas/parallel/REPORT.md).
Ten REST requests succeeded: eight Search cases across four modes and controls,
Extract, and fast Image Search. Estimate $0.022; conservative holds $0.044; no
invoice verification. Nullable/unmodeled metadata is not proof of missing service
metadata. `after_date` with null publication fields does not independently prove
freshness filtering; Extract versus fetch dates do not prove origin crawl time.

Hosted Search MCP 1.27.0 keyless and authenticated catalogs exposed web_search/
web_fetch; two keyless tool executions succeeded and authenticated tools were not
called. Live web_search requires both objective and search_queries although REST
does not. Per-call MCP schema lacks REST controls; authenticated connection
overrides are a separate configuration surface, not callable parameters. Task MCP
1.0.5 discovered createDeepResearch/createTaskGroup/getStatus/getResultMarkdown;
none was invoked. Agentic execution authority is therefore DOC/DISCOVERED, not
EXECUTED. Earlier “not executed” statements remain historically accurate.

## Completeness and production blockers

All 173 entries in the captured official index were traversed or explicitly
classified. Current and legacy specification differences, account schema and
version-pinned SDK/CLI/skills/public MCP artifacts were inspected. Published MCP
repos/instructions are not proof of hosted implementation internals. No private
rollout/account balance/subscription or negotiated agreement was queried.
The [coverage/source register](../../closure-20261010/README.md) records unavailable
guessed legal URLs; corrected official legal pages were used. Legacy/beta suggest
availability, Memory tariff/TTL/ZDR compatibility and account rollouts are gaps.

No Task/group/Responses/FindAll/Monitor/Memory write, Entity request, webhook,
cancellation, recovery or licensed connector call was executed. Citation/basis
fields are provider evidence, not independent fact validation. Quota pages conflict
on whether Task GET counts and retain an old Monitor route; no enforcement test
resolved that. Client retry/polling is not exactly-once execution or free billing.

[Rights constraints](../../privacy-rights-and-independent-evidence-v0.1.md) include
single-End-Customer/reuse/caching limits, provider improvement/training license,
evaluation-publication consent and third-party/BYOL rights. Memory guidance must
be reconciled contractually with reuse restrictions. No unrestricted output
redistribution, blanket no-training, retention or selectable-region guarantee is
established. Fixed successful-row processor prices permit narrow estimates;
connector add-ons, enrichment multiplication, new continuation runs and recurring
monitors require additional limits/operative tariffs.

Paid execution is not essential to documentation closure. It is necessary for
stronger claims about long-running behavior, partial billing, structured-evidence
quality and recovery. Those claims remain explicitly unverified.

## Bounded follow-ups — unexecuted, not authorized

1. Obtain operative storage/reuse/evaluation publication permissions, API DPA/ZDR,
   Memory default/retention/price and source licenses; ask support to reconcile
   quota/version and Task cancellation discrepancies without a billable call.
2. One fixed-price base Task, no connectors/MCP/continuation/enrichment, one
   top-level output schema and no automatic retry; published $0.010 per successful
   row, proposed separately approved $0.02 ceiling only with tariff confirmation.
   Inspect ID/status/result/basis and stream-disconnect behavior; do not assume a
   polling timeout cancels the job or permits resubmission.
3. Separately quote one small Task group partial-failure and one FindAll preview
   ($0.10 published base) without extension/enrichment. Reserve a verified finite
   ceiling before approval; do not treat preview as an unlimited dataset budget.
4. Monitor proposal needs explicit finite check count, disabled follow-up tasks,
   signed callback/dedup harness and assured deletion; Memory tests need isolated
   scope and written retention/ZDR terms. Responses external tools/Carbon Arc and
   Task MCP must have separate operation ceilings; none is authorized here.

No new provider tool calls, account top-ups or managed resources were made.
