# Tavily final capability matrix and closure v0.2

2026-10-10 UTC. Final matrix for the coordinated campaigns, including explicit
inconclusive and blocked capabilities. It supersedes document16's current-status
claims without modifying its historical evidence. [Core dossier](20-pages-core-execution-and-reconciliation-v0.1.md)
and [Research vendor questions](19-research-contract-guarantees-and-vendor-questions-v0.1.md)
provide the lifecycle, financial, rights and recovery details.

| Capability family | REST / MCP / clients | Best evidence | What remains unverified or blocked |
| --- | --- | --- | --- |
| Ranked Search: basic, advanced, fast, ultra-fast | REST all; MCP narrower general schema; Python/JS/CLI | EXECUTED four REST depths, real IDs/usage/source facts | Ranking quality, cache/freshness and independent option effects |
| Topic/filter/date/country/language/safety/auto options | REST breadth; released MCP subset; client extensions | EXECUTED general/news/finance, combined filters and auto | Acceptance does not prove each toggle; selected auto depth value not retained |
| Answer/raw/chunks/images/favicon/citations | REST optional fields; MCP subset; SDK transformations | EXECUTED advanced field types and image metadata shape | Prose/citation accuracy and chunk enforcement not validated; image descriptions sometimes null |
| Extract: basic/advanced, batch, query chunks, partial failures | REST; MCP narrower caps; Python/JS/CLI | EXECUTED basic, advanced fetch failure, batch/query partial 404; guarded MCP Extract | Advanced table formatting/chunks not validated after fetch failure; REST usage sometimes zero; MCP usage absent |
| Map: graph, traversal, filters/instructions | REST; MCP narrower controls; clients | EXECUTED two HTTP200 requests; INCONCLUSIVE graph behavior | Both outputs empty with reported usage0; discovery/filter/instruction effects not demonstrated |
| Crawl: capped graph plus extraction | Sync REST; MCP hardcoded chunk behavior; clients | EXECUTED two synchronous HTTP200 requests; INCONCLUSIVE traversal | Both outputs empty with reported usage0; recursion/caps/extraction not empirically demonstrated |
| Research mini/pro, create/status, stream/schema/files | Native REST service; local MCP polling/fallback; SDK/CLI wrappers | DOC/SRC/DISCOVERED; published mini max110 | Mini budget authorized but runtime/state/entitlement gates unresolved; stream task-ID recovery unsafe; pro excluded |
| Feedback beta | REST write; clients/CLI; absent local MCP | DOC/SRC | Mutating improvement/license effects require separate approval; no write |
| Usage, per-key/account Logs | REST /usage, /logs; no captured dedicated client methods | DOC/SRC; actual UI counter reconciliation | API nonbillable basis unestablished; Logs paid entitlement unconfirmed on Free |
| Organization usage / enterprise key operations | Owner-key analytics; separate key-management origin/spec | DOC/SRC | Owner/enterprise entitlements unconfirmed; administration not executed |
| Local API MCP | Five tools, pinned0.2.22 / protocol2025-03-26 | DISCOVERED catalogs; EXECUTED guarded Search and Extract | No native Axios/hosted equivalence; Research unsafe fallback not executed |
| Hosted API MCP, OAuth/key/header configuration | Remote API-backed server | DOC/SRC | No separately admitted metadata-only handshake or tool execution |
| Documentation MCP | Documentation search/read and feedback | DOC | No remote execution; feedback still separately gated |
| Keyless Search/Extract | Header quota, client/CLI paths; five local tools still listed | DOC/SRC/DISCOVERED catalog | Listing is not family availability or execution authority; no quota consumed |
| x402 Advanced Search | Separate origin, wallet/payment path | DOC/SRC | No transaction; outside existing-credit budget |
| Python SDK0.8.5 / JS0.7.14 | API parity plus freshness and transformation extensions | SRC pinned functional schemas/signatures | No independent paid SDK execution; hidden/default retries not admitted |
| CLI0.1.8 / Agent Skills | CLI auth/stream/wait conveniences; eight instructional skills | DOC/SRC | Not separately verified provider capability or safe default execution path |
| Agent Toolkit0.1.0 / integrations | Developer orchestration, external framework/LLM recipes | DOC/SRC | External LLM costs/retries/fan-out excluded; no new hosted product inferred |
| Privacy, security, result rights and retained state | Platform terms/privacy/enterprise guarantees vary | DOC | No platform-wide ZDR/TTL/region/training exemption or page-prose redistribution guarantee |


Campaign disposition: CLOSED AND SEALED. Provider-wide live closure: INCOMPLETE,
with all remaining execution gaps enumerated. Seventeen provider POSTs were
attempted exactly once across two campaigns: nine accepted historical Search calls
and eight remaining Core calls. All returned HTTP200; this does not imply every
functional capability succeeded. No Search replay, paid retry, ambiguous dispatch,
Research creation or unresolved job occurred.

The new Core basket produced three positive extraction operations (basic, batch
partial failure, guarded MCP), one advanced extraction fetch failure, and four
empty Map/Crawl responses. Their real IDs/usage/structures are EXECUTED evidence;
positive advanced formatting and graph/traversal claims remain UNVERIFIED or
INCONCLUSIVE. Empty outputs are not capability success or a provider quality ranking.

Permanent conservative exposure is 29 credits/USD0: historical11 plus new18.
Displayed account usage moved10 to22 across both campaigns (12 displayed credits);
latest remaining978. Per-request REST usage totals11 across both campaigns, with
MCP per-request usage absent. Aggregate UI counters do not establish fractional
billing, invoice-level final charges or exact per-request debits. Published tariffs,
observed usage and conservative reservations remain separate. Research's220-credit
allocation is unused; no funds or held exposure are recycled.

The isolated default Pages fixture is independently HTTPS/content/robots/graph/404
verified. Only the new approved static project was created; existing development,
production, DNS, routing, secrets, account settings and historical fixtures are
unchanged. Owned CC0 Extract text can be retained; third-party Search prose, generated
reports and image bytes remain omitted. No blanket ZDR/training/retention guarantee
is inferred for Research or the platform from Search/enterprise descriptions.

Independent evidence review:

- DOC/SRC capture contracts and pinned implementations, not actual task outcomes.
- DISCOVERED covers local MCP initialization/catalog and inspected account/UI state.
- SYNTHETIC marks denied-network transport/interception tests; it is never paid
  provider evidence. Node adapter interception in the live bridge relays an actual
  single parent provider response and is identified separately from those mocks.
- EXECUTED bundles contain exact sanitized requests, UTC/latency, request IDs,
  structures, factual metadata, usage where exposed, owned permitted text and hashes.
- INCONCLUSIVE covers empty graph outputs and unsupported causal interpretations.
- UNVERIFIED covers withheld families, Research guarantees, source freshness,
  option-specific effects, quality, enterprise entitlements and lifecycle claims.

Remaining actions are contractual/evidence work, not another approval to advance
from Core to Research. Experiment A needs account-applicable mini entitlement/cost,
finite lifecycle and ownership/retained-state guarantees. Experiment B additionally
needs recoverable durable task identity before a disconnected creation can be
retried or identified; stream-event IDs are insufficient. Neither creation is safe
to dispatch on the presently established contract. No cancellation, resume, deletion
or lifetime guarantee has been invented. Vendor questions are drafted, not sent.

Usage/Logs API calls, Feedback, hosted/documentation MCP, enterprise administration,
keyless quota, x402, paid SDK/CLI paths and other providers remain outside this
executed basket. No new tests are substituted for failed/empty cases using presumed
unused credits. Any further graph/advanced-extraction investigation requires a
separately reviewed exact follow-up plan and preserves existing IDs/holds.

Validation is recorded on the PR heads: deterministic safety, strict typing/Ruff,
source/evidence integrity, original-history equality, credential-pattern scans and
Windows/Linux offline CI. No PII semantic implementation changed, so real-model
evaluation is not applicable. Both PRs remain open/unmerged for closure review;
Microsoft and Google work has not begun.

Follow-up reconciliation: [Core anomaly investigation](22-core-anomaly-investigation-v0.1.md)
establishes all-failed HTTP200 and documented usage-threshold semantics, validates
local filter/robots/graph compatibility, and leaves server-side causes inconclusive.
[Research gate resolution](23-research-gate-resolution-v0.1.md) distinguishes the
published110-credit maximum and known-ID polling from the missing account/work/state
and streaming-recovery guarantees. No operation was repeated, no Research task was
created and no historical hold was released. The proposed three-credit diagnostic
pair has zero authority and requires an explicit allocation amendment within249.
