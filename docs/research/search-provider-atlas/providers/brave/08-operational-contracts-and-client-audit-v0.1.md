# Brave operational contracts and client audit

Checked 2026-10-10; DOC/SRC only for new research. The fresh
[official index](https://api-dashboard.search.brave.com/llms.txt) contains 48 links,
including service/reference pages and 11 skill links. The pinned skills tree has
additional bx/ClawHub guidance. The index is not an entitlement map.

## REST and schema fidelity

Search services use X-Subscription-Token. Answers supports Bearer auth for
OpenAI-compatible clients. Requests to the actual host use `/res/v1`; reference
tables display `/v1` relative paths. Current Web/News/Video POST references were
checked alongside GET; Images/Places/Suggest/Spellcheck/local/rich remain their
published methods. Existing and fresh reference projections preserve field names,
types and displayed constraints, not invented validation rules.

Web q has word/character restrictions; count/offset pagination is bounded, not a
cursor for complete index traversal. Rich/vertical results can exceed web count.
Date strings/age/fetched metadata are provider labels, not independently verified
publication or origin-fetch dates. Optional response fields vary by vertical.
Errors include type, error.id/status/detail/meta/code and time; 400/402/403/404/
422/429 references must not be generalized into a tested retry or billing rule.
[Web](https://api-dashboard.search.brave.com/api-reference/web/search/get),
[Context](https://api-dashboard.search.brave.com/api-reference/ai/llm_context/get).

Major URL version and dated Api-Version header are separate. Without a header,
latest behavior applies. Adding optional fields/resources and changing string
length/format are considered compatible by Brave; strict downstream parsers can
still break. Context's older pipeline can be selected with 2026-02-06; not tested.
[Versioning](https://api-dashboard.search.brave.com/documentation/guides/versioning).

Context returns grounding groups and URL-keyed sources. enabled source metadata
adds site_name/favicon/thumbnail/description/fetched_content_timestamp. Limits
on candidates and URLs differ from approximate tokens and snippet count. Earlier
GET and POST both returned 4+3 chunks for two sources against requested total 4
and 2/source. Current docs explicitly allow count overrun when token budgets
permit it. This is an observed behavior consistent with the documented caveat,
not evidence that token caps were respected. Token counting, threshold selection,
duplicate snippets, extraction freshness and version pinning remain unexecuted.
[Guide](https://api-dashboard.search.brave.com/documentation/services/llm-context),
[actual projection](../../../../../research-poc/search-provider-atlas/brave/evidence/BRV-REST-llm-get/response.json).

Goggles accepts up to three inline/hosted rules. Documented file maximum 2MB,
100,000 instructions, 500 chars/instruction and wildcard/caret limits require
precise DSL validation. Pin exact rule content/hash, API version, operators,
locale, freshness, offset and time for reproducibility; a hosted URL alone is
mutable. The earlier inline rule changed results but does not isolate quality or
universal domain compliance. [Goggles](https://api-dashboard.search.brave.com/documentation/resources/goggles).

## Managed Answers / Research lifecycle

| Lifecycle question | Established DOC / remaining UNVERIFIED boundary |
| --- | --- |
| Start/authority | POST chat/completions, exactly one user message; provider generates searches, selects/reads URLs and synthesizes. No customer remote-tool/data connector surface established |
| Modes/controls | Single search or enable_research; research requires stream=true and cannot combine enable_citations=true. Query/iteration/time/result/token-per-query controls are not an aggregate cost contract |
| Intermediate evidence | Tagged queries, analyzing, optional thinking, progress, blindspots; final answer has citations. Intermediate drafts are dropped according to skill. No complete source archive or independent citation check |
| Streaming | SSE compatible chunks with richer text tags; parse answer/citation/usage independently. Research may pause for minutes |
| Identification/resume | Completion ID is returned, but no published durable GET/resume/list/events job API established; ID is not proof of resumability |
| Timeout/cancel/recovery | Client disconnection or timeout does not prove server cancellation or stopped billing. No provider cancellation/continuation protocol established; blindly repeating POST can start new billable work |
| Partial/failure | Progress/blindspots may be visible; no promised billable partial-result recovery, persisted checkpoint or retry idempotency |
| Structured outputs | Citation/entity/custom tags and JSON usage are documented; no arbitrary JSON Schema output-validation contract established for Answers |
| Retention | Standard 90-day query logs; output storage restrictions still apply. No per-response retention/deletion route established |
| Usage/billing | Last streaming usage tag or synchronous headers expose request/query/input/output units and costs. Lost terminal usage leaves cost unknown. Published rates $0.004/search and $5/million input and output tokens |
| Hard exposure | Account monthly credit limit is documented: checked before answering, request completes, charge limited to imposed limit. Actual concurrent enforcement/account settings unverified. Per-query tokens and max_completion_tokens do not prove bounds on hidden reasoning, all context or retries |
| Events/webhooks | Streaming tags are not webhook delivery or persistent event replay. No Answers webhook API established |

Sources: [Answers service and limits](https://api-dashboard.search.brave.com/documentation/services/answers),
[reference fields](https://api-dashboard.search.brave.com/api-reference/ai/answers),
[immutable skill](https://github.com/brave/brave-search-skills/blob/62793e0c49ed2fc7c8f0c99a8ab8898abdf32a1d/skills/answers/SKILL.md).
The skill's usage example includes several charge categories; it is synthetic
guidance, not this account's invoice. Results/query default changed 60→30 on
2026-08-21; set explicitly for repeatable breadth. Vendor latency and SimpleQA
claims are not independent findings.

Synthetic conceptual single-search request, **not executed**:

```json
{"model":"brave","messages":[{"role":"user","content":"What is itertools.batched?"}],"stream":true,"enable_citations":true,"max_completion_tokens":256}
```

Response concept: choices[].delta.content plus tagged citation/usage text, ending
in SSE completion. Do not replace research tags with fictional standard OpenAI
annotation fields or invent a durable run ID.

## MCP, CLI, SDK and hidden operations

Actual local release 2.1.4 pin:
[8bcb302657b0f072612c2f3e53182ff17912013c](https://github.com/brave/brave-search-mcp-server/tree/8bcb302657b0f072612c2f3e53182ff17912013c).
Current source HEAD is e4866a9 (recorded separately); release pin remains the
authority for historical source/runtime claims. Local Web schema inserts ui_lang,
offset and spellcheck defaults. Its execute path reaches issueRequest once with
native fetch, no retry loop. Redirect behavior and HTTP deployment authentication
must be configured externally; v2 STDIO avoids a listening service. HTTP mode
is self-hostable and defaults loopback; no general public hosted entitlement.

Local Search retrieves Web-derived POI IDs then POIs/descriptions; it is multiple
billable operations, not merely one tool fee. Legacy Summarizer uses key-driven
summary retrieval and polling up to 20 attempts, with success/failure transitions
distinct from modern Answers. Exact source-derived formatting returns JSON text
blocks and drops some REST fields; no paid MCP output observed. MCP Context adds
header controls but omits REST safesearch. No discovered Suggest/Spellcheck/Answers
tool. Source/actual schemas remain linked from
[parity record](../../../../../research-poc/search-provider-atlas/brave/schemas/rest-mcp-parity.json).

The earlier local block was caused by the POC policy, not API availability. Its
offline fix includes Zod defaults/canonical query order but no live retest. Neither
fixture evidence nor current upstream HEAD is successful provider execution.
The public issue about JSON-RPC amplification is version/deployment-specific
criticism, not a demonstrated incident on this account.

Official bx Rust source 1.7.0:
[api.rs](https://github.com/brave/brave-search-cli/blob/5df7479f457e176baa250b2abad944f19628d0b8/src/api.rs).
GET/POST/stream helpers have explicit transport timeouts. Streaming deliberately
does not set a global deadline; dial and idle-body timeouts differ. A streaming
read loop is not repeated API invocation. No shared result caching guarantee
or provider stop-on-timeout established. Windows installer/source exists; no
installation/platform execution occurred here. Skills are Markdown instructions
and CLI workflows, not user authorization.

Generic OpenAI SDK retries are a client dependency, not Brave server retries;
configure explicitly in a future admitted experiment. No provider-owned general
Python/TS REST SDK established. The integrations directory includes external
framework wrappers and community MCP; ownership of each matters.

## Cost and rights reconciliation

Public payment discovery adds a separate [proxy OpenAPI](../../closure-20261010/brave-payment-openapi.json),
not a complete schema for underlying Brave result objects. Its
[published protocol](https://search.agent.s.brave.app/llms.txt) advertises eight
GET/HEAD paths at 5000 six-decimal token units ($0.005); x402 V2 USDC/Base
eip155:8453 is the enabled rail. Metadata is advisory/cached five minutes; actual
402 challenge is authoritative and expires after 300s. No challenge was requested.
Payment-Required/Payment-Signature/Payment-Response are challenge/payment/receipt
headers; Authorization alongside payment is rejected. Published behavior verifies,
runs search, then settles; upstream/verification/settlement failure is documented
uncharged, result withheld on settlement failure. These are DOC promises, not
EXECUTED settlement or duplicate-payment/retry evidence. No session/balance/top-up;
one payment buys one response. Network uncertainty and chain/facilitator fees still
require client admission controls. Proxy excludes Answers/Suggest/Spellcheck and
explicitly calls Summarizer deprecated. That current notice qualifies historical
Summarizer tool presence: source/catalog availability is not a new-product promise.
Storage/privacy terms for this payment interface require confirmation, not an
assumption that keyless payment grants broader data rights.

Search plan 50 QPS and $5/1,000; Answers 2 QPS and token/search rates are public.
Free monthly credits require an account/payment setup and are not spending
authorization. Suggest/Spellcheck returned OPTION_NOT_IN_PLAN under the earlier
key; local Pro references do not prove access. Error/retry charges and invoices
remain unknown. Single bounded Search can be estimated before dispatch; Local,
Summarizer and Research require complete fan-out/polling/token/attempt accounting.

Answers guide recommends caching, while standard terms restrict persistent
Search Results. This is a documentation/contract tension: guidance is not a
storage exception. Source publisher copyright, generated-output restrictions,
attribution and account order form require separate review. The privacy notice
also says its DPA excludes Search Query Data: do not assume ordinary DPA coverage
for identifiable query content. See the [rights dossier](../../privacy-rights-and-independent-evidence-v0.1.md).
