# Perplexity first-pass capability matrix

Checked 2026-10-10. This is the current reconciliation of documents 01–08, [PR #59](https://github.com/suyog19/personalized-information-brief/pull/59), and the [v0.2 evidence protocol](../../evidence-preservation-protocol-v0.2.md). Earlier discovery documents describe the state when written; their “docs only” statements do not supersede executed evidence.

**DOC** means published official documentation/specification. **SRC** means inspected published implementation, with a pinned revision. **DISCOVERED** means actual protocol initialization/catalog capture, without executing a tool. **EXECUTED** means the specific provider operation actually ran successfully. Labels accumulate; none implies the next. “Unverified” identifies missing live evidence.

## Final inventory

| Surface or capability | Evidence | Exact established boundary / remaining gap |
| --- | --- | --- |
| Standalone `POST /search`, web and fast | DOC, EXECUTED | Eight synthetic REST successes in PR #59; one Standard/Fast comparison is not a quality or performance benchmark. |
| Multi-query Search | DOC, EXECUTED | Two complementary queries in one request; pooled ranked list, no per-query attribution observed. Docs allow up to five; that upper bound was not exercised. |
| Domain, publication-date, recency filters | DOC, EXECUTED | Selected accepted cases; domain hosts matched, returned dates consistent with windows. Dates were not independently checked. |
| Language and country | DOC, EXECUTED | Accepted together; causal ranking/language/location behavior remains unverified. Standalone country does not establish city-level location. |
| Counts, result fields, pagination | DOC, EXECUTED | Fast returned 20 objects. Observed `id`, `results`, title/URL/snippet/date/last_updated; no usage, cost, cursor, warning or pagination metadata. Schema permits 50, but docs restrict counts above 20 to people search. |
| People Search | DOC | No personal-data query or entitlement test. Not enabled by ordinary web verification. |
| Agent `/v1/agent` and compatibility `/v1/responses` | DOC, SRC (local MCP client) | Model plus autonomous tools, distinct from Search. No Agent request executed. Lifecycle/cost assessment in [10](10-agent-lifecycle-and-cost-v0.1.md). |
| Managed presets / research | DOC, SRC | Current names fast/low/medium/high/xhigh; local MCP still selects fast/**medium**/high for ask/reason/research. No preset executed; dynamic configurations are not version pinned. |
| Agent `web_search`, `fetch_url`, `image_search` | DOC | Typed tools, limits and usage schemas captured; no live tool/output/citation verification. |
| Agent people/finance/sandbox, remote MCP, connectors, functions, skills | DOC | Separate tools and permissions. Skills automatically enable sandbox. No execution or account entitlement proven. |
| Local API MCP 1.3.0 | DOC, SRC, DISCOVERED | Four exact schemas captured in [local catalog](../../../../../research-poc/search-provider-atlas/perplexity/evidence/PPL-MCP-local-catalog-file-url/response.json). Network-denied in-memory discovery, not STDIO/HTTP transport verification. No tools executed. |
| Hosted API MCP `https://api.perplexity.ai/mcp` | DOC | Streamable HTTP; OAuth API organization or bearer API key. Intended same four tools, but deployed names/schemas/protocol version/retries remain unverified. No authenticated request dispatched. |
| Documentation MCP `https://docs.perplexity.ai/mcp` | DOC, SRC | Published in official developer plugin configuration; distinct documentation service. No live catalog or tool invocation. No tool names inferred from the endpoint. |
| Computer MCP `https://www.perplexity.ai/rest/computer/mcp` | DOC | OAuth user account, account credits, external actions and persistent task threads. No initialization, account authorization or tool execution. |
| Orchestrator | DOC | Private preview, model routing and provider failover; Chat Completions/Responses/Messages and model-list specs captured. No access or execution established. |
| Standard/contextualized Embeddings | DOC | Vector generation for supplied content, not live web retrieval. No execution. |
| Decisions | DOC | Probability/choice/rubric scoring of supplied state; no execution. |
| Python/TypeScript SDKs | DOC, SRC | Versions 0.43.8 / 0.38.8; prior source inspection retained. Python Search types omit fast, TypeScript includes it; this is not a runtime rejection. Default two retries. |
| Search SDK | DOC, SRC (wrapper/distribution) | `pplx-srch-sdk` 0.2.0. Public wrapper/native packages; native internals not inspectable from public tree. No Windows wheel or SDK execution established. |
| CLI | DOC, SRC (installer/distribution) | `perplexity-cli` v0.2.3: macOS ARM64/Linux x86_64/ARM64 assets, no native Windows asset. Public tree contains installer and binaries, not retrieval implementation. Not installed or executed. |
| Published developer skills / Agent skills | DOC, SRC (developer skills) | Official CLI, Search SDK, Sonar migration guidance inspected; instructions are not independently executed capabilities. Agent built-in/inline/custom skills are a different server-side surface. |

## REST versus API MCP

| Property | Standalone REST | Local MCP 1.3.0 (DISCOVERED schema / SRC behavior) | Hosted API MCP |
| --- | --- | --- | --- |
| Search input | string or query array | `query`: string only | Intended parity; actual schema unverified |
| Limits | max_results, total max_tokens, per-page max_tokens | max_results: number 1–20; per-page tokens: number 256–2048 | Unverified |
| Filters | domain, recency, publication/update windows, language, country | domain, recency, country | Unverified |
| Search modes | web/fast; people separately documented | `search_type`: web/fast | Unverified |
| Results | typed ranked objects | `results`: formatted string, including title/URL/snippet and available date; no tool executed | Unverified |
| IDs/usage | response ID observed; usage/cost absent | formatter drops Search response ID and last_updated; no billing object in tool output | Unverified |
| Agent tools | Separate API, not Search REST features | ask/reason/research forward managed presets; text plus citations, progress and best-effort cancellation in source | Unverified |
| Authentication | API bearer key | process env key or embedded per-request key provider; missing provider key fails closed | bearer key or OAuth/API organization; no account flow performed |
| Retry/transport | POC single attempt, no redirect/proxy | one fetch in inspected request helper; timeout/proxy behavior exists; MCP client retry behavior external | deployment and client retry semantics unverified |

The local seven-field Search schema is authoritative for that discovered package only. Hosted parity is a documentation intention, not a live observation. Exact definitions, versions and source hashes are linked from [closure records](closure-20261010/README.md).

## Computer tool names (DOC only)

Published names are `call_perplexity_computer`, `answer_question`, `confirm_action_approve`, `confirm_action_deny`, `notify_connected`, `create_attachment_upload`, and `models.list`. Task arguments include message/thread_id/attachments and mode or model/effort. These are documented names and parameter tables, **not an exact discovered JSON Schema catalog**. Progress notifications/elicitation, account model availability, upload envelopes and timeout continuation differ from API MCP. No Computer action fits the current Search authorization.
