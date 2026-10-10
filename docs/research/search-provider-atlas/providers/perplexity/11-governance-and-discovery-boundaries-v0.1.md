# Governance and safe MCP discovery boundaries

Checked 2026-10-10. Public product terms and documentation only; no account contract, written permission, subscription, balance or negotiated DPA was inspected. No additional provider charges incurred.

## Hosted discovery gate

[API MCP documentation](https://docs.perplexity.ai/docs/getting-started/integrations/mcp-server) publishes Streamable HTTP, bearer API key or OAuth 2.1/PKCE with API-organization selection, and standard API pricing for tool calls. The installed local package routes initialize/tools/list through MCP registration without a Search/Agent fetch; the source catalog shim only changes JSON Schema dialect markers. PR #59 independently discovered that package with network denied.

These facts support **local metadata discovery without provider billing**. They do not establish that the hosted deployment has the same middleware, nor expressly identify hosted initialize/tools/list/session cleanup as nonbillable. No hosted deployment implementation or authoritative zero-fee statement for those methods was found in the inspected official material. Intended hosted/local tool parity and “tool calls are billed” wording do not prove that all other authenticated operations are free.

**Decision: do not dispatch authenticated hosted metadata requests under this zero-additional-charge task.** No key was read for this closure, no MCP session created, no paid tool called, and no hosted response/schema/server version invented. This is an evidence gate, not an observed hosted rejection. The next safe action is obtaining an official endpoint-specific nonbilling statement or inspectable deployed metadata path. Only then may a separate single-attempt client allow initialize, notifications/initialized, tools/list and necessary session cleanup while rejecting tools/call, retries, redirects and non-allowlisted endpoints, with redacted protocol evidence and v0.2 readable records.

The documentation MCP is advertised in the official developer plugin's `mcp.json` without credentials, but its actual tool catalog and explicit billing policy remain uncaptured. It was not contacted merely to fill that gap. Computer MCP uses user OAuth and account credits; even its account-specific model/options discovery must not be treated as authorized API Search spending or as publicly discovered schemas.

## Product-specific data and rights

| Surface | Published commitment / restriction | Required boundary |
| --- | --- | --- |
| Standalone Search, including local MCP Search forwarding | Search Addendum overrides general API terms for `/search`. Search Data includes input/output, may be retained/used for business improvement, is not customer confidential, and personal data needs explicit written provider permission. Customer does not own Search output. | Synthetic inputs only; retain factual operational metadata/links and investigator observations. No blanket right to retain or republish third-party snippets. |
| Agent / API model-backed MCP | General API terms cover Agentic Research; customer content ownership to extent permitted by law, confidentiality and no generative-model training commitment. Public privacy page's explicit zero-retention statement covers **Chat Completions**, not every Agent endpoint. | Obtain Agent-specific retention/deletion/subprocessor commitments. Tools may expose data to Search or external services; contractual scope for internal Search-derived data is unresolved. |
| Agent state | `store:false` hides user-facing retrieval while prior state remains eligible for previous_response_id continuation. | Do not describe this as deletion, non-storage or zero retention. No finite retention period proved. |
| Documentation MCP | Documentation lookup rather than Search/Agent research; public configuration only. | No personal queries or assumption about telemetry, catalog or zero billing. |
| Computer MCP | User OAuth, account credits, persistent thread/files, browser and connected services; general API terms expressly exclude other non-API products. | Separate account/organization authorization and applicable Computer/enterprise/consumer terms required; no inherited API key, API budget or retention guarantee. |

The [Search Addendum](https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search), updated 2025-09-22, specifically defines public-index `/search` and removes ownership and related IP assurances. The [general API terms](https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service), updated 2026-01-23, distinguish customer content from third-party content and confer no universal third-party license. Provider ownership language is not a copyright license for source pages. The [privacy page](https://docs.perplexity.ai/docs/resources/privacy-security) must be read at its stated Chat Completions scope.

For Agent-generated synthesis, original expression and underlying cited material have different rights. Account agreements could change permissions, but none was evidenced. No blanket conclusion that Agent tools inherit Search's contractual exceptions, or conversely escape them, is supported. Before transmitting derived personalized queries, clarify both product coverage and the DPA's personal-data definition in writing. No real user data, CanonicalIntent, account connector data or personalization context was transmitted during this closure.

General API terms also license necessary processing/legal compliance and permit lawful use of anonymized or aggregated operational Usage Data. A no-model-training commitment is not a prohibition on all secondary use. Third-party model terms apply when those models are selected; their account-specific implications and downstream retention were not resolved by this inspection.

## Computer lifecycle distinction (DOC)

Computer task calls can continue with thread_id, receive progress/elicitation or ask_user_question/confirm_action/auth_required checkpoints, and resume through follow-up tools. Its timeout may leave a task running. Files use presigned upload envelopes (documented maximum 200 MB). Available models depend on plan/region/organization policy. These are autonomous account actions and credit exposure, not ordinary ranked Search responses or API Agent cancellation guarantees. Exact catalogs, charge bounds and governing account permissions remain unverified.
