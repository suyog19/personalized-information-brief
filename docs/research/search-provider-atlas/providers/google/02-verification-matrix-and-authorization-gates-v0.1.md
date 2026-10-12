# Google — Full-surface verification plan and cost/rights gates

**Date:** 2026-10-12. Public DOC research only. No authenticated Google API requests or chargeable operations executed.

| Family | First real proof after approval | Prerequisites | Stop condition |
| --- | --- | --- | --- |
| Legacy Custom Search JSON | None for a new customer; document retirement and migration | Historical docs only | No new-account entitlement |
| Gemini Grounding Google Search | Two tiny synthetic prompts with Google Search grounding metadata and actual internal query counts | Model-specific price, quota, account/project billing, redaction/rights | Unknown model/tool fan-out or cash overflow |
| Gemini URL Context | One owned synthetic page + one known non-sensitive public page | HTTPS, robots, output rights, URL constraints | Hidden multi-fetch or storage rights unclear |
| Gemini File Search / RAG | Minimal owned synthetic corpus, upload/index/retrieve/delete | Storage/embedding/token max and deletion controls | Persistent unbounded storage/add-ons |
| Agent Search structured/unstructured | Tiny synthetic index, search/extractive citation, delete resources | Eligible project/billing, chosen General pricing, index/queries/free allowance | Subscription/multi-meter unbounded |
| Agent Search website basic/advanced | Owned synthetic small domain with domain verification where needed | Explicit domain permission, enterprise edition and advanced-index pricing | Surprise crawl/index lifecycle charges |
| Vertex AI grounding | Bounded deployed eligible Gemini model with Search grounding | GCP sandbox/regions/quotas and tool/token meter | Provider query count not controllable |
| Workspace Cloud Search/Drive | Permission-filtered allow/deny tests with owned synthetic users/content | Separate Workspace sandbox and consent | Personal or production data access |
| Google Maps/Places grounding | Small fixed region query and source IDs | Distinct per-request billing and reuse terms | Unknown rights/cost |
| ADK/Genkit/SDK/MCP | Version-pinned source and network-denied catalog first | Public repos/packages only | No paid tool calls absent authorization |
| BigQuery search / Document AI | Minimal synthetic customer-data operation | Separate storage/query/page pricing and cleanup | No finite resource lifetime |
| Agent Engine/enterprise connectors | Offline schema and lifecycle unless clearly bounded | IAM, tokens, app/session ownership | Unlimited background agents or OAuth scope |

## Execution governance

- Account/source determination first: Google AI Studio vs a new dedicated GCP sandbox vs Workspace test tenant; do not assume the user's existing Google connected data are test fixtures.
- Require explicit provider-specific maximum USD and technical consumption units (model tokens, web grounding internal queries, indexed bytes/hours, API calls, document pages). Free quotas require account applicability verification and do not imply authority to exhaust them.
- Immutable operation IDs, exact requests, durable pre-dispatch reservations, a ledger with process locking, single-attempt transport, own resource IDs, cleanup independent of client, and verified delete.
- Cloud budget alerts and API quotas are *not universal provider-enforced hard cash caps*. Flag unbounded fan-out and model usage.
- Human-readable evidence subject to terms; distinguish raw ranked evidence, grounding citation metadata, generated answer claims and actual source material.
- Do not activate paid monthly configurable Agent Search subscriptions; do not send production PII user data or change production website resources.
- Report all unexecuted families as DOC/SRC with specific missing entitlements rather than claiming general unavailability.

## Research completion

Formal first-pass closure only when all identified public product families have a dated DOC/SRC entry, selected safe authorized executions (or concrete access/cost blockers), legal constraints, operational differences, final evidence-labeled matrix, and verified CI. No cross-provider ranking or PII implementation yet.
