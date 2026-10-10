# Perplexity — Completion audit: Agent, MCP variants, rate limits and legal gates

**Checked:** 2026-10-10. Evidence classes: **DOC** official published docs, **EXEC** previous PR #59 REST results and local MCP catalog, **UNVERIFIED** hosted deployments/model-backed calls. No further API charges.

**Reconciliation:** This dated audit is supplemented by the [final matrix](09-final-capability-matrix-v0.1.md), [Agent lifecycle/cost assessment](10-agent-lifecycle-and-cost-v0.1.md), [governance/discovery boundary](11-governance-and-discovery-boundaries-v0.1.md), and [closure](12-first-pass-closure-v0.1.md). Local catalog discovery is DISCOVERED, not executed tool evidence. Current preset names include low and xhigh; the pinned local reason tool still forwards medium. No hosted catalog or Agent operation was subsequently executed.

## API family taxonomy, with new discovery

1. **Search REST:** `POST /search`, direct ranked results, web/fast/people modes documented; first two execution-verified in PR #59. Single or up-to-five queries in one request; pooled results had no per-query attribution.
2. **Agent API:** `POST /v1/agent` and compatible `/v1/responses`; model providers, tool plans, grounding/citations, presets, streaming/event lifecycle. Agent `web_search` (standard/fast), `fetch_url`, `image_search`, `people_search`, `finance_search`, sandbox are distinct from standalone Search. These remain docs/source only, not execution proven.
3. **Orchestrator API:** separate token-priced model routing; not web-index discovery by itself.
4. **Embeddings:** standard and contextualized embedding models; document retrieval/re-ranking building blocks, not live web search.
5. **Decisions:** structured probabilistic yes/no/choice scoring, not search evidence.
6. **API MCP:** hosted `https://api.perplexity.ai/mcp` (Streamable HTTP, OAuth/API bearer key) or official local STDIO `@perplexity-ai/mcp-server`. Four tools: search, ask, reason, research; only **local** catalog was actually discovered in PR #59.
7. **API documentation MCP:** `https://docs.perplexity.ai/mcp` published in official developer tooling; for docs, not web retrieval, actual hosted catalog not captured.
8. **Perplexity Computer MCP:** **NEW DISTINCT CAPABILITY**, hosted `https://www.perplexity.ai/rest/computer/mcp`; OAuth user account and **Perplexity account credits**, not automatically tied to `PERPLEXITY_API_KEY` or our provider Search authorization. Offers open-ended agent tasks, browser, code, files, external connected services, conversation `thread_id`, progress and approval/elicitation events. Its published tools include `call_perplexity_computer`, `answer_question`, action approve/deny and upload/connection controls. Not an interchangeable API Search endpoint; **excluded** from current spending authority. DOC only.
9. Official CLI/SDK/Search-SDK and agent skills: source-inspected in PR #59; platform scaffolding or client implementations rather than independent result-quality proof.

Primary official references:
- https://docs.perplexity.ai/docs/getting-started/integrations/mcp-server
- https://docs.perplexity.ai/docs/getting-started/integrations/computer-mcp-server
- https://docs.perplexity.ai/docs/agent-api/quickstart
- https://docs.perplexity.ai/docs/getting-started/pricing
- https://github.com/perplexityai/modelcontextprotocol
- Prior EXEC evidence: https://github.com/suyog19/personalized-information-brief/blob/dfb6e019a968b07f6a6209ecc607d5bd99f24bcf/research-poc/search-provider-atlas/perplexity/REPORT.md

## Billing, rate limiting and safety

Published Search: $0.005 standard / $0.001 fast **per successful request**, up to five queries bundled. Critically, **Search rate limits count every query**, not request: 50 query units/s with burst 50; a 5-query bundle consumes 5 rate units but remains one billable request.

Agent tool calls are metered separately from model tokens: web standard $0.0025, fast $0.001, fetch_url $0.0005, image_search $0.0025; multi-tool/research can accumulate model-token charges. The $0.0055 example for a low research preset in pricing is illustrative, **not a safe hard upper bound**. Agent sandbox starts $0.03 per session, with additional calls. Usage.cost.total_cost can appear post hoc; it cannot substitute for advance bounds.

Computer MCP account-credit charging and unconstrained task scope **cannot** share our $0.30 API Search authorization. No Computer tasks should run under this POC.

Sources:
- https://docs.perplexity.ai/docs/getting-started/pricing
- https://docs.perplexity.ai/docs/admin/rate-limits-usage-tiers

## Privacy/legal gating

Search Addendum (2025-09-22) states Search obligations differ from general API terms, permits provider business use of Search Data, and prohibits submission of Personal Data absent **explicit written authorization**. No written account-specific permission established. Public docs assert ZDR for Chat Completions; **do not generalize this promise to standalone Search, Agent, hosted MCP or Computer** without relevant product/contract proof.

Perplexity Search output includes third-party snippets/metadata and is not customer-owned; storage and onward distribution must be resolved separately from technical retrieval. We recommend synthetic inputs only in POC. These are architectural/legal risk findings, not an assertion all Perplexity uses are prohibited.

Sources:
- https://www.perplexity.ai/en-GB/hub/legal/perplexity-api-terms-of-service-search
- https://docs.perplexity.ai/docs/resources/privacy-security

## Closure matrix

| Capability | DOC/SRC captured | Actual EXEC | Remaining gap |
| --- | --- | --- | --- |
| Standalone Search modes/filters/batching | Yes | 8 REST successes | Quality, entitlement for people, broader dates/language |
| Local API MCP | Yes | Local tools/list | Tool execution and output verification |
| Hosted API MCP | Yes | No | Hosted initialize/tools/list and deployment schema |
| Agent web-grounded answers | Yes | No | Controlled cost/citations/tool trace |
| Agent research medium/high | Yes | No | Cost/lifecycle/trace/grounding/citation performance |
| Embeddings, Decisions, Orchestrator | Yes | No | Optional if not material to research-agent search capability |
| Docs MCP | Yes | No | Remote live catalog; docs-only |
| Computer MCP | Yes | No | OAuth account credits and autonomous action boundary |
| Licensing, personalization safety | Public terms | Not account-specific | Written personal-data authorization, retention and output rights |
| Actual billing | Published tariff | Only estimated | Invoice/account balance reconciliation |

## Research exit rule

The **provider capability inventory is now broad enough to freeze for the first Atlas pass**, subject to PR review. Selected REST capability execution is complete; **provider verification is not complete**. The most material unverified items are hosted API MCP and model-backed Agent/research execution. We should *not* burn exploratory usage merely for closure: first assess whether exact per-request hard controls can cap token/tool spending. If they cannot, explicitly keep them DOC/SRC, do not falsely mark them tested.

No current provider ranking, final PII tool architecture, user-data transfer, or production implementation decision is made.
