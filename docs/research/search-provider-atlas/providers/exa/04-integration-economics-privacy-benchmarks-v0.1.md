# Exa — Integration, pricing, privacy and external evaluation evidence

**Checked:** 2026-10-10  
**Evidence types:** DOC (vendor documentation), INDEPENDENT-BENCHMARK (external evaluation); NO execution-verified Exa requests or MCP session from this Atlas.  
**Scope:** Close the Exa documentation sweep, not an account-entitlement audit, legal opinion or performance certification.

## Official integration surfaces, access modes and tool visibility

**EXA-DOC-006**: https://exa.ai/docs/get-started/exa-mcp (read 2026-10-10, modified 2026-09-22)
- Hosted server: https://mcp.exa.ai/mcp. Three modes: keyless, rate limited; OAuth using `?login`; API key via `x-api-key` header.
- Default exposure on keyless: `web_search_exa`, `web_fetch_exa`. `web_search_advanced_exa` must be opted in through the URL `tools` selector; `agent_run` is automatically enabled when authenticated unless an explicit list excludes it.
- Explicit `tools` list **replaces** the default selection. The actual catalog could differ by auth/entitlements.
- The hosted MCP guide describes Exa Agent's async run/resume, optional structured result schema and reported cost/usage, but does not assert parity with every REST endpoint.
- Supports marketplace-style integrations and self-hosted npm MCP server with API key. No authenticated or live `tools/list` captured.
- No convincing evidence that hosted MCP exposes Monitors, Websets, Batch, historical snapshots or every Contents option; record status as **not established**, not unsupported.

**EXA-DOC-007**: https://exa.ai/docs/get-started/agent-skills/overview (read 2026-10-10; modified 2026-09-15)
- Official skill packages: **Build with Exa**, **Exa Search**, **Exa Contents**, with source in https://github.com/exa-labs/agent-skills.
- These are Markdown guidance packages (Agent Skills specification), *not execution APIs*, MCP tools or authoritative descriptions of available account permissions.
- Documentation also lists direct REST, Python/JavaScript SDKs, and integration ecosystems. Individual feature parity and versions need closer examination.

## Published pricing: granular DOC evidence

**EXA-DOC-008**: https://exa.ai/docs/admin/pricing (read 2026-10-10; modified 2026-09-25).

| API/mode | Published base price | Notes |
| --- | --- | --- |
| Search instant | USD $4 / 1,000 requests | Up to 10 results; extras billed |
| Search fast/auto | USD $7 / 1,000 requests | Up to 10 results; extras billed |
| Deep search deep-lite or deep | USD $12 / 1,000 | Additional results/summaries extra |
| Deep-reasoning | USD $15 / 1,000 | Additional results/summaries extra |
| Contents | USD $1 / 1,000 pages **per content type** | `text`, `highlights`, `summary` count separately; summary fee may also apply |
| Answer | USD $5 / 1,000 requests | Published endpoint base |
| Monitors | USD $15 / 1,000 requests | Extra results/summaries billed |
| Agent minimal / low / medium / high / xhigh | $0.012 / $0.025 / $0.10 / $0.50 / $1.00 per request | Fixed effort tiers |
| Agent auto / ultra | Metered; defaults $5 / $20 caps | Agent Compute Units at $0.10/ACU; search $0.005/call; enrichment extras |
| Connect | Partner-specific charges | Added on top of Agent pricing |

- Search/monitor result count above 10: $1 / 1,000 additional results; AI page summary $1 / 1,000 pages.
- Docs say free $10 balance monthly; **do not treat free credit as authorization to experiment**.
- Do not infer actual billing from response costDollars, or that flat run pricing suffices to govern PII cost exposure.
- Relevant pricing text explicitly notes Enterprise custom indexes, results above 25, higher QPS, SLA and ZDR. Because Search reference may quote 100-result maximum, verify actual **plan-level entitlement** before promising 100 results on self-serve.

## Privacy, rights and retention

**EXA-PRIV-001**: https://exa.ai/pricing and https://exa.ai/enterprise (read 2026-10-10).
- Exa advertises SOC 2 Type II, enterprise MSA/DPA, customizable security terms and **Zero Data Retention on Enterprise**. Do **not** assume ZDR applies to our developer-tier credentials.
- Exa's 2025 announcement https://exa.ai/blog/zdr-search-engine describes ZDR offerings for its search-related products; such announcements do not demonstrate the contract binding a particular account.
- Written provider terms, plan entitlement and subprocessors must be checked before sending sensitive user-context-derived queries or storing raw third-party content. The publicly linked Terms of Service requires separate legal review; this survey **does not establish unrestricted output retention, redistribution or model-training rights**.
- Distinguish provider's handling of *query/user data* from PII's right to retain *third-party source content*. A provider's ZDR commitment addresses neither copyright nor redistribution permission automatically.

## Independent versus vendor-run performance evidence

**EXA-IND-001**: https://artificialanalysis.ai/articles/search-api (published 2026-08-18, read 2026-10-10)
- Artificial Analysis uses identical agent model, harness, tools, and scoring benchmark family for provider comparison; 25 turns maximum.
- Launch scores: Parallel advanced 75, Exa auto 74, Firecrawl 73, Exa fast 68, Tavily basic 66, Brave 65.
- These are **agent-assisted downstream answer benchmark scores**, not direct precision/recall of a full PII candidate corpus and not proof of superior results under our skill/capability strategy.
- The accompanying methodology notes retrieval interfaces are standardized, with up to 10 results and a web_fetch option; query/tool interactions influence overall cost, latency and outcomes. Single-point differences do not establish statistically significant superiority.
- Artificial Analysis live leaderboard may evolve; do not freeze the launch numbers as October's current rankings.

**EXA-VENDOR-BENCH-001**: https://exa.ai/versus/parallel ; https://exa.ai/versus/brave (read 2026-10-10).
- Exa reports its own tests of latency, accuracy, entity retrieval and agentic research; some datasets are externally published while Exa executed comparisons. These remain **vendor-conducted evaluations**, not independent replication.
- Exa's claimed index size, specialized domain superiority and subsecond latency must be marked as vendor claims unless independently reproduced.

## Strengths, limitations, unknowns: evidence-qualified

**Strong documented API breadth:** Search, Contents, deep modes, Answer, Agent, Monitors, Batch, Websets, Connect and skills across multiple interface families. This is documentation depth, **not** confirmed platform quality.

**Meaningful documented limitations:** advanced MCP opt-in, authenticated-only Agent, lack of established REST/MCP parity, tiered metered Agent costs, optional third-party Connect charges, Enterprise ZDR, plan-dependent search counts, provider-side synthesis distinct from corpus discovery.

**Positive independent signal:** Artificial Analysis benchmark places Exa Auto close to Parallel advanced and Firecrawl in its August agent test. The study alone cannot establish PII's recall, contradictory-source discovery, Indian regulatory coverage, or provider complementarity.

**Unresolved before live testing/selection:** current account's tools/list schema; accepted parameters under actual plan; source content extraction fidelity; retention rights and exact agreement; source-index breadth/freshness; cost reconciliation; cross-provider independent-source discovery; observed provider errors and idempotency.

## Evidence preservation / next gate

Evidence identifiers above link to live vendor or evaluator pages, with access date. No fabricated real request/response files. To upgrade a capability to **execution verified**, capture consented test input, auth mode (not credential), raw provider HTTP/MCP response in protected storage where permitted, sanitized copy and hash, timestamp, attempt identity, provider billing metadata and observed limitations.

No account-authenticated calls, billable probes, product implementation, provider substitution, or spending authorization exercised. Continue the Atlas with other providers and compare the actual capability inventories before designing PII's interface.
