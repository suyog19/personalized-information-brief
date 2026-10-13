# Iteration 0 — Integrated, observable Research Agent + Research Workbench

**Status:** Implementation handoff; NOT implemented or accepted by this document.
**Date:** 2026-10-13
**Implementation home:** `suyog19/personalized-information-brief` on a focused branch from `main`.
**Background:** Existing accepted application-orchestration contract, scoped on-demand research ADR, first evidence-backed briefing milestone, and independent experimental research evidence in draft PR #72. Do not automatically merge research PRs.

## 1. Goal and user-visible deliverable

Build the first **genuine, complete, working one-shot research journey** in the existing authenticated PIB app:

**User conversation → already finalized CanonicalIntent → Research now → adaptive search and source inspection → evidence-backed result (including partial/inconclusive) → independent evaluation and safe publication decision → inspectable Research Workbench UI.**

This is an **end-to-end product milestone**, not another isolated research-only benchmark. The same execution produces both user value and checkpoint-level evidence for subsequent improvement.

The user explicitly wants to **see**:
1. The complete user ↔ Intent Formation Agent #1 conversation, including clarifications and submitted responses, in chronological order.
2. The exact finalized, versioned **CanonicalIntent**, readable by humans and with optional view of its trusted canonical JSON in the owner-only workbench.
3. Important **Research Agent** execution points: chosen strategy/skill/tool, searches, candidates, source inspections, evidence progress, contradictions/gaps, errors/recoveries, and the basis for stopping—without exposing private model chain-of-thought.
4. The research **final outcome/briefing**, linked to citations and limitations, including truthful PARTIAL and INCONCLUSIVE cases.
5. The **independent evaluation**: verdict, criteria/material objections, evidence references, publication eligibility and why an outcome was or was not approved.

All five views must come from **authentic, persisted, owner-authorized records**, not demo data or reconstructed model narration. If an existing historical record is incomplete, indicate exactly what is unavailable; never synthesize an Agent #1 conversation or evaluator approval.

## 2. Governing principles

- **Keep Agent #1 as it is.** Reuse accepted CanonicalIntent ref/version and existing conversation/evidence persistence. Read-only projections or passive event capture may be added if needed to display its real conversation; do not retune or redesign its semantic behavior.
- **Agentic research first:** a bounded Research Agent decides what to investigate, skill/tool choice, searches, revisions and when to stop. Skills and tools are capabilities, **not** obligatory sequential steps or six deterministic responsibility layers.
- **Initial research capabilities**, to be refined by results: strategy/planning skill, general research/evidence assessment skill, search/discovery tool, admitted original-source inspection with bounded passages and caching, and synthesis/stop guidance. Reuse the well-tested research-efficiency experiments selectively after production rights/security review. Skills can be kept together or separated based on observed effectiveness; don't force the example list.
- **Cross-cutting reliability:** existing PII-owned Runtime, authorization, owner-scoped persistence, redaction/rights, budgets, idempotency, tracing, edit/delete/version fencing and recovery. Never replace these with a second custom workflow engine.
- **Generalization:** each improvement identifies a generic failure class, not a special case keyed to PostgreSQL, OAuth, a fixed URL/provider, or a benchmark answer.
- **Evaluation at two levels:** end-to-end need fulfilment **and** meaningful intermediate checkpoints. Capture checkpoint evidence during the flow; compute assessment from durable trace/offline review when possible rather than inserting a mandatory extra model call after every tool action.
- **Quality first with controlled cost:** conduct enough real semantic and provider execution to evaluate complete research. Maintain explicit pre-dispatch provider/model authorization and truthful cumulative cost records. Do not silently inherit the $5 experimental PR #72 allowance as the new integrated-product research/UAT budget.

## 3. Product experience — two layers in the EXISTING React application

Do not create a second UI or a separate research prototype.

**Ordinary owner-facing experience** on a saved item:
- A `Research now` action (only when safely available).
- Useful progress and eventual sourced research briefing, clear incomplete/failed statuses, and ability to resume viewing after browser refresh and OTP reauthentication.
- No misleading “monitoring active” for one-shot research, no unsupported result publication, no internal agent/vendor jargon forced on ordinary users.

**Research Workbench**, a deliberately expandable authenticated *development/inspection* view, linked to that tracking item and exact research run. It may use a secondary “View research details” action with a server-controlled DEV/diagnostic capability gate; **client-side hiding alone is not authorization**. At minimum, show:

| View | Required material | Source / fidelity requirement |
| --- | --- | --- |
| **Conversation** | Original user expression, Agent #1 questions, selected/typed answers, final confirmation, ordering/time; clear omitted/unavailable markers | Owner-authorized persisted turn/evidence records; no invented or paraphrased turns |
| **Finalized intent** | Canonical goal, subjects, hard constraints, exclusions, lifecycle, uncertainty and accepted version; optional raw JSON and provenance | Exact committed canonical ref+version; read-only; differentiate accepted from working state |
| **Research execution** | Timestamped decisions and actions, selected skills/tools/providers, search query intent, candidate eligibility, inspected source/passages, finding links, unmet dimensions, retry/failure, significant checkpoints, cost/limits and stop rationale | Append-only, version-bound persisted event projections; truthful tool outcomes, no hidden chain of thought or raw credentials |
| **Final result** | Status SUFFICIENT/PARTIAL/INCONCLUSIVE/FAILED as appropriate, summary, findings, clickable citations and material limitations; show non-publishable outcome plainly | Exact run/outcome/briefing lineage and source permissions; insufficient results cannot masquerade as supported |
| **Evaluation** | Independent reviewer verdict, specific supported/unresolved claims and objections, publication gate disposition, checkpoint/e2e assessment results, reviewer version and timestamp | Distinct from researcher proposal; do not imply a “pass” from a technically completed run or absent evaluator |

A desktop view can use tabs or adjacent timeline/details panels; on mobile stack into accessible sections. Use existing editorial/calm styling, readable labels, keyboard focus, screen-reader/status support. Keep default product UI simple and diagnostics on demand. No decorative charts unless they serve investigation.

**Suggested owner journey** (illustrative, not a mandatory Agent workflow):

```text
Things I follow → Saved item → Research now
  ├─ Progress / real final briefing (normal product view)
  └─ View research details (owner workbench)
       Conversation | Finalized intent | Execution | Result | Evaluation
```

## 4. Data and service boundaries

1. **Agent #1 history**: inventory actual stored conversation/turn/evidence repositories. If no lawful, complete owner-scoped read path exists, create the **minimal read-only projection/port** (or passive audit capture of subsequent turns) rather than changing Agent #1's reasoning or fabricating dialogue. Respect current consent, privacy and retention requirements.
2. **CanonicalIntent**: resolve the exact committed ref/version through trusted canonical repository with ownership/authority. The original expression and evidence refs remain intact. Edited intents create new versions; old research cannot appear current.
3. **Research start/read**: extend existing Product API and Application Service/Orchestrator using the on-demand research ADR. Keep application routing separate from semantic strategy and technical Runtime execution. Existing research core/persistence contracts are foundations; inspect before extending.
4. **Research Agent**: real model calls via existing ModelPort; admitted tools through PII-owned ports; adaptive, not hardcoded per-intent choreography. Search candidates are not inspected evidence. Relevant source sections, provenance, rights and uncertainty are first-class.
5. **Evaluator + publication**: independent, version-bound evaluation. Material objections cannot authorize unchanged fully supported publication. Note the known limitation: silent false approval is still possible; independent source audits and semantic evaluations are required.
6. **Trace**: correlate user-facing tracking item, exact canonical version, Runtime run, research decisions, tool operations, authorized source observations, claims/evidence, reviewer, cost and publication state. Record **observable decisions and outcomes**, not chain-of-thought; apply retention, redaction and owner gating. Use existing observability/ledger rather than another telemetry database where feasible.
7. **API**: expose bounded, owner-scoped read DTOs for conversation/intent/research timeline/evaluation. Research-run start/status/result and diagnostic read access must be independently authorized; **no raw database objects, infrastructure trace IDs as authorities, secrets, unauthorized source text or developer keys** should leak.
8. **Lifecycle**: reject duplicate paid runs; persist across refresh and restart; handle in-flight edit/delete/supersession, authorization revocation and late responses. User-visible statuses must match actual outcomes.

Before implementation, identify which read records exist and which are genuinely missing. A view cannot claim complete conversation or complete trace if the backend lacks those records. Do not copy old predecessor implementation modules wholesale.

## 5. Execution and improvement programme

**Iteration 0 acceptance — the working integrated baseline:**
- Agent #1 existing conversation and final accepted Intent work as before.
- On-demand research from a saved item executes real, independently evaluated research via shared Runtime.
- At least one genuinely supported outcome AND one truthful partial/inconclusive case can be viewed, with citations/limitations and a readable evaluation.
- The Workbench displays all five categories from persisted authorized records.
- The experience survives refresh/relogin/restart and handles duplicate starts, edit/delete races, denial, retention restrictions and one recovery scenario.
- Unit/integration/Runtime/browser checks pass, plus real semantic evidence and human source spot-checks.
- **Only explicit user manual browser acceptance marks the milestone accepted.**

**Iteration 1 — run a diverse batch before altering research intelligence:** at least 4–6 realistic intents (narrow fact, broad comparison, contradictory evidence, insufficient evidence and fresh domains) with the same instrumentation. Development known cases and separate Validation cases; protect Holdout. Record per-case checkpoint quality, e2e user utility, costs and noncompliance. Do not tune after every isolated failure unless safety is violated.

**Iteration 2 — synthesize the batch:** classify recurring deficiencies; prioritize by semantic correctness/coverage/user effect/frequency. Propose general fixes in skills, tools, prompts, model selection, narrow agent decomposition or Runtime *only when evidence indicates that locus*. Retest previous cases **and** unrelated/unseen cases and compare overall performance/regressions.

Then repeat.

**Checkpoints are evaluation views, NOT a mandatory fixed path**: strategy quality, discovery utility/admissibility, source reading/provenance, evidence interpretation, coverage/sufficiency/stopping, evaluator quality, final result.

## 6. Deliverables and operating sequence for Codex

Work in **coherent vertical slices**, not a month of diagram-only planning:
1. **Inventory & gap map** in this repository: show real existing Conversation/CanonicalIntent read path, Product API/React, Research contracts/persistence/Runtime, authorized model/tool operations and observability. Mark implemented vs proven vs not wired. Verify the current `main` baseline and the signed DEV IAM research grant; do not assert that a prior experiment equals production integration.
2. **Integrated read-only UI skeleton backed by real data**: authenticated existing conversation and accepted CanonicalIntent view, with empty/unsupported research views that explicitly say “Not run” (no fabricated records). Add frontend/backend tests. The default existing UI remains unaffected.
3. **Real on-demand research**: start/status/resume, durable Runner+skills/tools, source passages, independent evaluator and publication controls; wire actual run events into UI views as they become available.
4. **First live end-to-end study** with meaningful call budget approval and run evidence. Run two different cases (sufficient + insufficient) and browser acceptance drills; correct verified system blockers.
5. **Broader batch** (Iteration 1) and checkpoint/e2e analysis (Iteration 2). Do not prematurely split into multiple agents or overfit any named test.

Do **not** mark step 2 a functioning research system. The full Iteration 0 exit is step 4 with genuine persisted model/provider evidence and owner manual acceptance.

Keep implementation changes in a focused draft PR; do not auto-merge. If an IAM, retention, tariff or account permission is not live/authorized, implement all safe offline work, document the exact blocker, and do not bypass it or silently simulate a live result.

## 7. References / non-requirements

- [PIB first evidence-backed briefing delivery plan](../../docs/implementation/first-briefing-delivery-plan-and-progress-v1.md); align and update the existing status register, do not create a competing roadmap.
- [PIB scoped adaptive research ADR](../../docs/architecture/adr-on-demand-adaptive-research-routing-v0.1.md).
- [Accepted application orchestration](../../docs/architecture/application-orchestration-product-boundary-v0.1.md).
- [Existing UX contract](../../docs/product/user-experience-v0.1.md); developer workbench is an explicit restricted extension, **not** replacement with internal jargon everywhere.
- Experimental PR #72: stored source-to-claim false acceptance, CP-01 incomplete research, research-efficiency tools and independent publication-veto evidence. Reuse generalized and rights-reviewed behavior; **do not merge PR #72 wholesale**.
- Earlier PII repository's CLI/trace/planning can inform selective ports; it is not the selected six-step topology.

**No additional paid calls authorized by this document.** New integrated research/UAT budgets must be explicitly admitted before dispatch. Quality should determine sufficient experiment resources within that approved budget, not arbitrary low call caps.
