# Research application and public tools increment v0.1

**Date:** 2026-10-09
**Scope:** Application admission/read/cancel, concrete tools, prompt-first foundations. No adaptive semantic execution, production enablement, paid calls or milestone acceptance.

## Application and Runtime

`ResearchApplicationService` authorizes `pii.research.execute` before owner-scoped access. Start accepts only a bounded idempotency key and the saved item's edit token. The server resolves the exact accepted CanonicalIntent version, selects the execution/version policy and supplies resource limits. It persists an immutable start command before dispatch. Repeated keys preserve the original command and budget; different lineage under the same key conflicts.

Migration 0016 stores launch payloads separately from canonical state and Runtime state. SQL guards bind the command to its research admission, authenticated principal, conversation, exact canonical snapshot and version. Controlled research expiry purges launch payloads even for runs without observations or a publication; revocation identities remain. Existing production/backup retention policy gates still apply.

The existing `DaprAgentRuntimeAdapter.register_execution_service` now routes start admission as well as worker advance. Separate research version policies use the same worker, PostgreSQL operation ledger and delivery outbox. `ResearchExecutionBoundary` fences admission and every semantic step and rejects a launch differing from the stored command. It does not implement a research pipeline or another retry engine.

Product routes, enabled only when a research service is explicitly supplied:

- `POST /api/v1/tracking/{id}/research`: `{idempotency_key, expected_edit_token}`.
- `GET /api/v1/tracking/{id}/research/{research_id}`.
- `POST /api/v1/tracking/{id}/research/{research_id}/cancel`: `{}`.

Views expose product states and exact Intent lineage, with validated briefing/citation URLs when published. No Runtime ID, usage ledger, step state, credentials or raw source extracts enter the Product API. Owner/tenant isolation conceals missing resources. Reads recheck lifecycle before returning a publication. Edited results are `superseded` without briefing content; removed items are unavailable. Cancellation durably revokes publication and future operations before requesting Runtime cancellation; existing reconciliation handles lost acknowledgements and concurrent checkpoints. Late external receipts can settle the ledger but cannot publish into revoked resources.

A Runtime completion without a publication is `failed`, never a supported briefing. A committed publication maps its evidence assessment to `completed`, `partial` or `inconclusive`. These projections do not establish semantic fidelity by themselves. If a process dies between admission and command storage, no external dispatch occurred; repeating the original POST completes command storage. Accepted Runtime work is recovered through the existing outbox; reads can replay a stored but unaccepted start.

## Concrete tool contract

| Capability | Initial implementation | Bounds and cost |
| --- | --- | --- |
| `public_search` | `POST https://api.exa.ai/search`, `type=auto` | Query <=2,000 characters; 1–10 results; reserve $0.007; no contents, summaries, synthesis or deep search |
| `inspect_source` | Direct pinned-IP HTTPS GET | One public HTTPS URL; port 443; <=3 redirects; <=256 KiB downloaded; <=12,000 extracted characters; provider fee $0 |

Verified documentation: [Exa search request/response](https://exa.ai/docs/reference/search) and [pricing](https://exa.ai/pricing). The current Fast/Auto tariff is $7 per 1,000 requests for up to 10 results. Exa's `costDollars` is an estimate, not the billing authority. Adapter cost is explicitly tariff-derived; reconcile actual provider usage separately. No request idempotency or request-status lookup guarantee was found for this endpoint; do not infer either from `requestId`.

The catalog is provider-neutral and supplies descriptions and closed input schemas. Runtime owns reservation, timeout, replay and ambiguous-operation protection; a logical action retains its durable operation identity. The model may select either tool dynamically. There is no automatic provider fallback or SDK retry.

Exa transport disables environment proxies and redirect following, fixes the endpoint, streams at most 128 KiB, validates result count/fields and persists only bounded source locators, titles and dates. HTTP errors, malformed/oversized responses or response loss retain ambiguous reserved exposure on the Runtime ledger; no blind paid retry. Invalid local requests return typed definitive errors without network access.

Source inspection rejects credentials, fragments, non-HTTPS schemes, unusual ports, local/internal names and non-public addresses. Every DNS answer must be public; a numeric validated address is pinned for connection while TLS/SNI and Host retain the original hostname. Every redirect repeats validation and resolution. IPv6 literals and transition addresses are deliberately unsupported. No cookies, authorization, environment proxy or page execution is used. Compression and non-HTML/plain-text media are refused. HTML script/style/template content is excluded; remaining text is explicitly marked untrusted. Injection instructions can remain in plain text as data and never acquire agent authority. Source hashing covers fetched bytes, not a claim of source reliability.

The downloader enforces a 15-second elapsed budget, per-socket limits and byte/character limits. Operating-system DNS resolution can outlive cancellation; an expired deadline prevents subsequent HTTP dispatch. This is a bounded HTTP acquisition tool, not a JavaScript browser, PDF parser or paywall bypass. Missing/unsafe/oversized/unsupported sources return typed errors for later semantic recovery. No source-count ranking or deterministic sufficiency algorithm is introduced.

## Prompt-first and knowledge boundaries

The packaged `pib.agents.research.skills/research-methodology.txt` is reusable guidance for exact Intent preservation, dynamic inquiries, source independence, contradictions, temporal scope, uncertainty, correct stopping and untrusted content. It is not an implemented or semantically validated researcher.

Existing typed `ResearchRepository` operations store/retrieve source observations and narrative-backed publications in owner/run scope. Bounded `observations` retrieval supplies product citation projection and a small evidence access boundary for the future researcher. Future authorized narrative/World Knowledge retrieval can extend a PII-owned capability without changing tool/provider contracts. No unused generic RAG framework, embeddings, shared knowledge promotion or multi-agent platform is added.

Ordinary startup deliberately registers no placeholder researcher. `compose_research_application` requires a supplied semantic execution, exact version envelope and server-owned limits. Future execution must checkpoint each selected action before dispatch, use RuntimeModel/RuntimeTool, and pass independent semantic fidelity before publication. Deployment enablement and the browser Research now flow belong to the next end-to-end increment.

## DEV IAM evidence

Platform PR #757 merged as `c7b5149295e586b1c22fcb2b13b93dcd3888edfe`. Supported DEV deployment [6955118344](https://github.com/suyog19/suyogjoshi-platform/deployments) succeeded at 2026-10-09 07:15:14 UTC through [workflow run 37897129963](https://github.com/suyog19/suyogjoshi-platform/actions/runs/37897129963). The initial signed allow probe returned 400 before rollout; it was treated as a blocker, with no policy bypass.

After deployment, signed real DEV workload checks using an existing authenticated owner's subject passed:

| Case | HTTP | Evidence |
| --- | --- | --- |
| Exact `pii.research.execute`, PII workload | 200 | allowed=true, expected policy version |
| Nonexistent subject, PII workload | 200 | explicit allowed=false |
| Non-workload SSO identity | 403 | denied |
| Near-match `pii.research.execute.extra` | 400 | explicit denial, expected policy |
| Non-null tenant | 403 | denied |

`scripts/smoke_dev_iam.py --action pii.research.execute` provides repeatable checks. Credentials, signed headers and subject identifiers are excluded from tracked evidence. No Platform writes/deployment shortcuts were used.

## Initial live-call allowance and execution

The user explicitly approved **US$0.021 only**, at most 3 searches, 3 inspections and 0 LLM calls, for the initial PR #48 experiment. The broader US$1 proposal remains unapproved. No existing model acceptance budget or free Exa credits imply additional approval.

Initial provider Development probe: at most **3 Exa auto search calls**, up to 10 results each, no optional billable features, plus at most 3 public-source inspections and **0 model calls**. Worst-case provider exposure: **$0.021**. Use one pre-admitted Runtime run with `max_tool_calls=6` and `max_cost_usd=0.021`; each paid operation reserves $0.007 before dispatch. Any ambiguous paid response consumes its reservation and stops that logical operation. No rerun with new IDs or replenishment without explicit reconciliation and approval.

The proposed remaining **$0.979 is unapproved and unavailable to this probe**; preserve it for later semantic Development/Validation and user-operated browser tests. Before those calls, verify exact model pricing, cross-run aggregate accounting and allocation within a separately approved total. A per-run ceiling alone is not an aggregate $1 cap. This increment does not enable an automatically replenishing research service.

Provider probes validate transport/provider behavior, not briefing quality. Real adaptive model evaluations require the future semantic execution, independent fidelity gate and approved allocation. HOLDOUT remains untouched.

**Executed 2026-10-09:** inherited `EXA_API_KEY` availability was verified without displaying or persisting the value. Current endpoint/features/pricing and signed DEV exact allow/missing-owner/non-workload denial were rechecked. One isolated PostgreSQL Runtime run (`pii_exa_approved_tests`) used real IAM, fixed action identities, reservation-before-dispatch checks and a durable local rerun latch. Saved Intent data was explicitly synthetic; no publication or semantic researcher was used.

All **3 real Exa searches succeeded**, with 5 bounded locators each and provider request references. Each reserved and settled $0.007. **0 inspections dispatched, 0 LLM calls, 0 retries**. The first zero-cost inspection was blocked before dispatch with `COST_LIMIT`: the existing Runtime rejects new operations once settled cost reaches the ceiling. No bypass, new run or replenishment was attempted. Live source retrieval is therefore still unverified. Future approved experiments should leave cost headroom while inspecting selected candidates; this observation does not authorize changing Runtime budget semantics.

**Current research costs:** tariff-derived settled cost **$0.021**, outstanding reserved exposure **$0**, initial allowance remaining **$0**. Actual provider billing has not been independently reconciled; Exa documents response costs as estimates rather than invoice authority. See [sanitized live evidence](../development/research-exa-live-evidence-2026-10-09.json).

Candidate titles/URLs are topically plausible and include official sources across three public domains. Thirteen of fifteen results omit publication dates, and several results share a publisher. These metadata observations do not establish currentness, source independence, factual support or briefing quality. Adaptive Development/Validation and normal-browser user acceptance remain outstanding. Overall milestone is incomplete.
