# Exa closure and remaining gaps

Checked 2026-10-10; main baseline `b6a4988d31821b912ac6c7cd05baaf9696bb2d20`.
The public-documentation/source investigation is complete for the captured index,
with explicit exclusions below. This is not execution completeness or a claim of
production readiness. Additional spend in this assignment: **$0.00**.

## Established and reconciled

The [matrix](11-final-capability-matrix-v0.1.md),
[operational dossier](13-operational-contracts-and-source-discoveries-v0.1.md) and
[functional API inventory](../../closure-20261010/exa-operations.md) cover Search,
Deep, Contents/highlights, snapshots, Answer, Agent/Ultra/continuation, Connect,
Search Monitors, Batch, Websets/search/import/enrichment/events/webhooks,
administration, official MCP, clients, skills and compliance modes.

New source investigation also establishes **SRC-only beta Agent Monitors**:
entity/typed-field ingestion, current cells/change cursors, idempotent creation and
async historical backtests. These are distinct from Search and Websets Monitors,
absent the current main OpenAPI and captured MCP. Source presence is not rollout,
pricing or entitlement evidence. Public documentation now explicitly positions
Websets as maintained for existing integrations while directing new work to Agent;
this is provider lifecycle guidance, not a repository architecture decision.

Snapshot restrictions, Ultra cost/duration/partial-stop controls, stream replay,
Batch row failures/expiry, Monitor jitter/dedup and Enterprise compliance restrictions
have DOC evidence. Separate client poll deadlines from server cancellation and
separate customId from idempotency. Exa/Connect add-ons and recurring resources
cannot be assumed to fit a single Search price or universal dollar cap.

## What was executed (historical only)

[PR #51](https://github.com/suyog19/personalized-information-brief/pull/51)
created the initial documentation; [#52](https://github.com/suyog19/personalized-information-brief/pull/52)
added eleven successful REST requests (ten Search cases and Contents) and keyless
MCP discovery; [#53](https://github.com/suyog19/personalized-information-brief/pull/53)
added authenticated hosted catalog/execution. Thus early “not executed” statements
describe their original time, not today's evidence state. All originals remain.

The [REST report](../../../../../research-poc/search-provider-atlas/exa/REPORT.md)
and [hosted MCP report](../../../../../research-poc/search-provider-atlas/exa/hosted-mcp/REPORT.md)
establish selected auto/fast/instant/deep variants, filters/objective/highlights and
Contents, plus three successful hosted tools (general Search, advanced Search,
fetch). Agent was discovered, never invoked. Live hosted 3.4.2 differs from public
source: general Search requires objective; advanced accepts auto/fast/instant and
omits deep/objective. General/fetch text and advanced JSON-text formatting differ.
One fetched excerpt exceeded the requested character count. These observations
do not establish global semantics, quality, latency, retention or billing.

Historical REST estimates are $0.086 with $0.232 exposure holds. Hosted exposure
hold is $0.150; only $0.007 numeric estimated usage was durably captured. Lost
numeric observations cannot be reconstructed from console recollection. Combined
conservative holds $0.382 are not invoiced charges. No old ledger was adjusted.

## Documentation/source completeness and exclusions

All 167 entries in the captured Exa official index were traversed or explicitly
classified in the [coverage register](../../closure-20261010/index-coverage.json).
Current main/team schemas and pinned Python/JS/MCP/skills were inspected. Linked
dashboard billing, Enterprise enablement and negotiated documents were not
authenticated. A guessed Team JSON schema returned 404; the indexed YAML schema
was captured instead. “Complete” is bounded to this dated public discovery surface,
not every private beta, commercial agreement or future release. Agent Monitors
demonstrate why index-only completeness is insufficient.

## Unverified and production blockers

No execution of Agent/Ultra/Connect, Answer, historical snapshots, Batch, any
Monitor/Webset resource, import/enrichment, webhook delivery, cancellation or
recovery was added. Agent's source attribution is not independently validated
claim fidelity. Run/event persistence under ZDR, partner licenses, privacy/training
terms, full output retention rights and regional/deletion guarantees need written
review. Agent Monitor availability/tariff and Websets gated dollar-credit schedule
remain unresolved. Connect price pages contain operation-level differences; use
the operative tariff rather than an assumed single partner price.

Additional paid execution is **not essential to documentation closure**. It is
essential to make stronger operational claims about the unexecuted families.
Unknown retry outcomes, additive tools/credits, recurring schedules and client
timeouts prevent a universal conservative pre-dispatch maximum without narrower
settings and contractual billing guarantees.

## Bounded follow-up proposals — unexecuted, not authorized

1. Obtain written output-storage/partner permissions, operative pricing and ZDR
   behavior for each stateful family; obtain Agent Monitor entitlement/tariff before
   any request. Public/schema questions need no product execution.
2. One low-effort Agent with no Connect/contact add-ons, single fixed-price run
   (published $0.025), no continuation/retry; reserve a separately approved $0.10
   ceiling including any uncertain ancillary billing. Inspect get/events/structured
   output, then delete only after retention evidence is lawfully retained. Do not
   proceed if the account tariff cannot guarantee that ceiling.
3. Separately quote one Ultra stop/cancel/replay test, one snapshot and one Batch
   partial-failure test with item counts/caps fixed in advance. Do not combine
   unknown add-ons into the $0.10 proposal. Monitor/Websets/Agent Monitor proposals
   require finite run counts, disabled recurrence, cleanup ownership and a written
   maximum price before approval; no dollar bound is currently established.
4. Nonbillable hosted catalog rediscovery only after a reliable published/account
   basis; otherwise preserve the dated catalog and record drift.

No resources were created, no paid MCP was called, and no production code changed.
