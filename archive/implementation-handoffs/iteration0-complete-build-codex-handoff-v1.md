# Iteration 0 — Full-build Codex execution charter

**Date:** 2026-10-13  
**Status:** Approved implementation *direction* / ready for Codex execution. This document does not claim implementation, live IAM admission, account spending approval, successful semantic evaluation, or user acceptance.  
**Repository:** `suyog19/personalized-information-brief`  
**Work:** Continue **draft PR #73** on `feature/integrated-research-workbench-iteration0`, based on current PR head. **Do not make a third implementation or merge experimental PR #72.**  
**Objective:** One coherent, *real* end-to-end, prompt/skill/tool-driven Research Agent + owner Research Workbench in the existing authenticated PIB application.

## 0. Operating instruction — complete the entire build in one coherent execution

Codex should **implement, integrate, test, repair, and report the whole Iteration 0**, not stop after each incremental checkpoint, another architecture study, or an offline-only prototype. You may organize commits by capability and run all safe engineering/test work autonomously. Documentation updates must accompany **working code**. No automatic merge or declaration of owner UAT acceptance.

Only stop/escalate for genuinely necessary external actions: new rights/retention permission, signed deployed IAM grant, missing credentials, protected-policy/human changes, new paid budget authorization, or a material change to accepted canonical/security architecture. Do not invent approvals or bypass these boundaries. When externally blocked, finish everything safely possible offline, document precise evidence and unblock steps, and leave a truthful partial result.

**Guardrail:** Agent #1 must remain semantically unchanged: no edits to its prompts, behavioral contracts, clarification logic or fidelity policy to suit research. Existing UI's retained conversation and accepted canonical intent must keep working. Preserve research data's owner/version authority.

## 1. Already implemented — do not rebuild

PR #73 checkpoint 1 (`c8e4f85`) has:
- Existing React PIB user experience with a guarded secondary Research Workbench.
- Authenticated/owner/DEV capability/ETag-checked original Agent #1 conversation projection with explicit historical gaps.
- Read of the **exact finalized canonical ref/version** with readable intent and trusted canonical JSON.
- Truthful `Not researched yet` Research Activity / Result / Evaluation views.
- Regression and browser verification recorded in `docs/implementation/research-workbench-checkpoint1.md`.

Existing MAIN/branch foundations (verify actual code/current versions):
- `pib.core.research` PII-owned ResearchRun, SourceObservation, EvidenceAssessment, ResearchOutcome, Briefing models and provenance closure;
- `pib.persistence.research`, `pib.adapters.postgres.research` owner-scoped run/evidence/publication/retention fences;
- `pib.application.research.ResearchOperationGate` for independent `pii.research.execute` and research-liveness checks;
- `AgentRuntimePort`, Dapr-backed generic execution, durable MODEL/TOOL operation identity, reservations, replay restrictions and error handling;
- `pib.observability.TelemetryPort/TelemetryEvent`, Platform IAM, tracking application/orchestration and PostgreSQL migrations;
- first-briefing documents, especially scoped on-demand adaptive routing ADR and current delivery register.

**Use old PII workbench and draft PR #72 strictly as selective design/test evidence.** Prior SF-01/CP-01 failures, evaluator false approvals, publication veto, source-eligibility and passage-inspection experiments reveal *general* improvement candidates. Import only reviewed, rights-safe general-purpose capabilities behind production ports. No case-specific strategies, hard-coded domain/source winners or wholesale POC imports.

## 2. Finished user journey and executable acceptance contract

A real signed-in user:
1. Enters an information need and, as today, interacts with **unchanged Agent #1**; can inspect original persisted conversation and finalized canonical intent in Workbench.
2. Opens the saved item and selects **Research now**. Duplicate clicks/reloads must not start duplicate billable research. Server—not browser—binds owner, current canonical ref/version, immutable request, execution policy and idempotency.
3. Watches truthful research status/progress; can leave, refresh and reauthenticate without lost results or a second paid run.
4. Research Agent chooses/adapts what to investigate via real model + skills + permitted tools, acquiring authorized original evidence and preserving uncertainties/contradictions.
5. Receives an actual evidence-grounded **SUPPORTED/SUFFICIENT**, **PARTIAL** or **INCONCLUSIVE** result or a distinguishable **TECHNICAL FAILURE/CANCELLED/SUPERSEDED** state. Status labels must correspond to actual semantics and publication decisions.
6. Views a concise briefing with clickable source references, evidence basis, material limitations and observations, or a clear non-supported outcome.
7. Opens the Workbench's **five REAL-data views**: Conversation, Finalized intent, Research execution (time-ordered decisions/checkpoints and evidence), Final result, Independent evaluation + publication disposition.
8. On edit/delete/revocation, stale or revoked research cannot be shown as current, reactivated by a late callback, or read across owners. Existing Intent Formation and User Knowledge flows retain their behavior.

**Definition of complete:** this works through the existing browser, backed by actual local IAM/PostgreSQL/Dapr/provider/model executions—not mocked final answers, a separate CLI-only POC or screenshots of synthetic fixture data. User manual browser acceptance is a separate final sign-off; report `READY_FOR_USER_UAT` until the owner confirms it.

## 3. Architecture / authority boundaries

Use the accepted layers, **not a deterministic six-step PII flow**:

```text
Existing React PIB saved item + Research Workbench
    → existing authenticated Product API
    → research Application Service: command/version/owner/retention/publication
    → existing Application Orchestrator: choose research use case
    → shared AgentRuntimePort: durable start/status/cancel/resume/failure/recovery
    → adaptive Research Agent execution (model + reusable skills)
          ↔ admitted Search/Discovery tools and original-source/passage inspection
          ↔ research scratch/history/authorized evidence
    → bounded proposal and independent Evaluator
    → publication/lineage/fidelity controls
    → persisted outcome, briefing, evaluation, checkpoints
    → Product API projection → same Workbench
```

The **Research Agent** owns research strategy, query/tool/skill choice, investigation, evidence interpretation, reflection, follow-up and stopping. There is no mandatory plan→search→inspect→evaluate sequence, fixed provider fan-out, per-tool evaluator call or fixed minimum source count.

Deterministic code owns IAM/owner authorization; canonical intent immutability; access rights/retention; URL/redirect/robots/public-IP/TLS/size gates; provider contracts; valid source-reference linkage; operation identity, budget/timeout/reservation, replay/crash fencing; persisted read/commit; cancellation/revocation and user-visible projection. An Evaluator may challenge *semantic support* but may not overwrite the canonical intent or bypass hard gates.

Avoid additional infrastructure, new framework, universal RAG store or separate orchestrator unless required by a reproduced gap. Keep replaceable PII-owned ports and existing backend idioms.

## 4. Backend implementation, fully integrated

### 4a. Authenticated command/read surfaces

Implement and verify the concrete API contract, adapting accepted `docs/implementation/first-briefing-minimum-technical-design-v0.1.md`:
- `POST /api/v1/tracking/{id}/research`: one authorized on-demand start bound to saved item's exact current canonical version and owner, with idempotency.
- `GET /api/v1/tracking/{id}/research/{run_id}`: current owner-scoped progress/outcome/briefing and status.
- Extend existing owner-only `GET /api/v1/tracking/{id}/workbench` or add a similarly protected, version-bound research read endpoint for **bounded** timeline/evaluator/trace projections. A user-friendly research result read may have different permissions from DEV diagnostics; enforce each on server.
- Include appropriate bounded safe cancel/retry *only where already supported by Runtime semantics*; do not silently resubmit ambiguous charged work.

Use existing Product API → service → orchestrator → Runtime boundary; avoid direct UI calls to Dapr. Return private/no-store, consistent 401/403/404 concealment and 409 stale-resource semantics. Security/read API design should permit the user to inspect **their own** results but not reveal privileged diagnostics to arbitrary authenticated users.

### 4b. Real durable run

Register a real Research execution service through the shared Dapr Runtime adapter and derive runtime policy/version data from server configuration. Extend rather than duplicate `pib.persistence.research` and `PostgresResearchRepository` as needed for owner-scoped durable state and controlled source observations.

Store the exact versioned run and status, immutable start and logical model/tool actions, approved evidence observations, findings/gaps, **independent evaluator input/result** and publication decision. Provenance and references must have exact closure; persisted events are immutable or explicitly revision-linked. Recover from restart with the same operation/result identity; no invisible second provider charge on lost acknowledgement.

Use migration(s) and retention cleanup in the existing stack only as required; test actual PostgreSQL transactions, Dapr restart and late-event/edit/delete races.

### 4c. Agent and initial skills, prompts, tools

Provide a small, discoverable, versioned catalogue of **genuinely usable** capabilities; these are not five forced phases:

- Generic research-strategy guidance: understand accepted need, decide evidence/coverage questions and appropriate tactics.
- Source discovery/search: at least one real eligible provider with narrow provider-neutral API/metadata; support adding complementary search capability when materially useful, without compulsorily querying it.
- Authorized original-source inspection: sensible human-readable sections/window selection, rights and provenance; allow reused authorized within-run content, avoid the same irrelevant prefix repeatedly; search candidates are NOT evidence.
- Evidence assessment: assess exact claim vs actual inspected passages, uncertainty, reliability/independence/contradiction, date/causal/quantitative boundaries and accepted-intent coverage.
- Research synthesis, stopping and truthful insufficiency: agent can finish when warranted; material missing coverage stays explicit.
- Independent evaluation as a distinct bounded role/invocation, with separate versioned criteria; use source-to-claim reasoning rather than a mere citation-presence check.

Choose whether to implement the initial methods as separate lightweight **skills** or a core research skill plus specialized tools; do not split into additional agents prematurely. Agent may request further investigation based on specific evaluator findings within bounded attempts, not an endless evaluator dialogue. Do not seed SF-01/CP-01/CX-01 URLs or answer keys.

For any content fetch: final live ownership/authorization, host/path/public-IP/redirect/robots/content rights/retention checks at the actual operation (including cache reuse), not only candidate annotations. Source type, offset, retrieved time, passage hash and truncation must be traceable. A title, TOC, provider snippet or uninspected whole-document section is **not** supporting evidence. Source rights determine what may be persisted and shown in Workbench.

### 4d. Independent evaluation and publication policy

The Evaluator checks the actual proposal, exact accepted intent, authorized inspected evidence and unresolved requirements. Record verdict, material objections, caveats, evidence refs, assessment version and time.

A **reported material/critical objection blocks publication of unchanged fully-supported claims, whatever the label**. A corrected supported claim must have a fresh matching independent assessment; empty concerns are not proof of correctness. Honest PARTIAL/INCONCLUSIVE is an **outcome**, not a system crash. The deterministic gate's job is to prevent known unsafe decisions—not to claim it catches SF-01-style silent false approvals.

Include a human/operator source audit in real semantic evaluation to detect evaluator false acceptances; no assertion of production reliability solely from automated evaluator acceptance or green unit tests.

## 5. Observability and checkpoint-level assessment from persisted evidence

No new deterministic research pipeline: **evaluation checkpoints are projections over the agent's recorded flow**.

Persist a compact, schema/versioned **append-only research timeline** with:
- `run_ref`, tracking/owner scope, exact `canonical_ref/version`, monotonically ordered event IDs and relevant timestamps;
- actor/type (researcher, model, skill, search provider, inspection, source, evaluator, publication/runtime), version metadata and bounded safe status/rationale;
- goal/intent coverage aspects, candidate eligibility, tool action/outcome, admitted original-source/passage refs, findings/contradictions/gaps, error/recovery/stop;
- per-action duration, token/provider usage, conservative cost/reservation and cumulative limits where admissible;
- stable linkage across intent → action → observation → evidence assessment → finding → outcome → evaluation → briefing.

Do **not** save/show hidden chain-of-thought, raw credentials, private unapproved memories, prohibited provider snippets/content, uncontrolled prompts or personal account tokens. Bound pagination, payloads, retention and redaction; preserve owner-version read authorization after refresh. Telemetry alone (unbounded ephemeral logs) is not sufficient for Workbench read/after-restart review; reuse durable stores.

Assessment outputs:
- **Checkpoint evaluation:** strategy appropriateness; discovered/inspectable relevant candidates; acquisition and source-content fidelity; actual claim/evidence entailment; coverage of mandatory requirements; contradiction handling; adaptive choices/progress and justified stopping; Independent Evaluator calibration. A checkpoint is *observed only if that behavior occurred*, not a compulsory execution state.
- **End-to-end evaluation:** user's expressed need resolved or honestly qualified, evidence/source fidelity, completeness, useful conclusions, latency/cost, reproducibility and final user readability.

Store versioned evaluations separately from researcher claims. An offline harness may review checkpoints from the preserved run record without interrupting the live Research Agent after every step.

## 6. Full Workbench UI — required implementation, not placeholder

Extend `web/src/ResearchWorkbench.tsx` and the existing saved-item page:
- **Conversation**: persisted original Agent #1 utterances/responses with ordering, accepted-version linkage and truthful historical unavailable markers; no Agent #1 behavior edits.
- **Finalized intent**: exact accepted canonical ref/version, human-readable fields and optional accessible JSON/provenance from the trusted repository; never “latest version” substitution.
- **Research activity**: actual run selector/status, chronological important actions, expandable source/claim references, admitted/denied candidate and inspection outcomes, evidence/coverage gaps, stop rationale, errors/recovery, cost/usage; no spurious generic “working” after terminal.
- **Final result**: saved briefing, source links with valid origin, actual SUPPORTED/PARTIAL/INCONCLUSIVE/FAILED/other run status, material uncertainty and observations; distinguish fully supported publication, qualified deliverable and withheld proposal.
- **Evaluation**: distinct evaluator verdict with issues, source links when permitted, checkpoint/end-to-end review results and explicit publication eligibility/reason; **Not evaluated** must not look like approved.

Keep a simple normal saved-item user experience, with diagnostics behind the existing **server-side DEV owner gate**. Mobile (~360 px) and desktop accessible, keyboard/focus, loading/polling/relogin/deleted/stale/no-data states; avoid exposing internals to ordinary users by default. Use actual backend API in a real browser; mocked frontend fixtures are for regression only.

## 7. Robustness, privacy and failure acceptance matrix

Before any live cost:
- Real signed workload DEV IAM allow **and** deny for `pii.research.execute` and any workbench/context read; platform deployment/source grant must be verified, not presumed from PR #757 merge.
- Current source/provider rights, robots/size/redirect/SSRF safety and retention/purge policy; no real user account integration or copied credentials in research models.
- Exact lifecycle/edit/delete/version/concurrent duplicate request/late callback fences and cancellation/recovery with no resurrection.
- Provider timeout, 429, malformed/truncated response, partial fetch, empty results, unsuitable content, missing rights and unclear charge; preserve authorized statuses/uncertainty, reconcile operation ledger and avoid blind paid retries.
- OWNER A vs OWNER B, disabled diagnostic capability, stale ETag, consent/context disabled/unavailable; fail closed without emitting protected data.
- Evidence-citation closure, unsupported inference, false acceptance, material objection, partial/inconclusive, spoofed source text/prompt injection, expiration/revocation.
- Loss of API/DB/Runtime and frontend reauthentication/restart; retained results reload safely.

Run existing full `ruff`, `mypy`, `pytest`, DB/Dapr, frontend unit/build and Playwright suites, and add focused new tests. Report skipped gates exactly; never say all CI passed without checking PR-head results.

## 8. Live semantic study and generalization (part of full build)

Do **not** stop after all mocked tests and call it done. Live evaluation is necessary for accepted research intelligence and visual UAT.

- Pre-declare a **small diverse set**: approximately 4–6 Development intents spanning (i) precise primary-source fact, (ii) architectural comparison, (iii) contradiction/uncertain empirical evidence, (iv) required source/time constraint, (v) weak/unavailable evidence and ideally (vi) distinct new domain. Use known SF-01/CP-01/CX-01 only as *Development regression* where relevant; include unrelated cases. Protect separate new Validation/Holdout; don't modify tests to match model answers.
- First validate a real browser end-to-end supported case and honest partial/inconclusive case, including source/audit and refresh/relogin/duplicate/restart/edit/delete drills.
- Run the representative **batch without prompt/skill changes between individual cases unless an immediate security/cost/rights hard-stop occurs**. Save complete traces, independent evaluations and a human/Codex **source-to-claim spot audit**. Never treat the automated Evaluator as human gold.
- Synthesize the **whole batch** by recurring failure class and checkpoint locus: research strategy, source admission/discovery, inspection, claim interpretation, synthesis, evaluator, stop, Runtime, UI. Record E2E utility/coverage, material unsupported approval rate, false abstention, source diversity, latency/cost, and per-checkpoint evidence.
- Only then choose **generic improvements** in skill/tool/prompt/model/agent decomposition, implement ones justified by evidence, rerun previous Development cases plus *fresh unrelated* Validation. Keep Holdout sealed until meaningful promotion milestone; report regressions, not only pass percentages. At least one improvement/retest cycle should be attempted if meaningful general defect emerges and its resolution is safe; do not silently promise mature intelligence from one batch.

**Cost:** PR #72's original USD5 budget and its remaining balance are **not** authorization for this new integrated-product program. User wants sufficient live calls, not artificial micro-budgets. Before any paid operation, Codex should calculate current verified model/provider tariffs, plausible number of operations across development/validation/UAT, per-run worst-case and an aggregate proposal; **recommend a single integrated-project envelope of roughly USD25–30 if justified by tariff and experiments**, with a protected UAT reserve. Obtain the owner's **one explicit budget approval** before dispatch. Then keep durable reservations/counters and stop within that approved limit; no purchases, billing setting changes, silent overages or agent-managed external jobs. If approval is unavailable, implement all code/tests/UI and clearly report `LIVE_TESTING_AWAITING_BUDGET_APPROVAL`. No falsely claimed live outcomes.

## 9. Codex implementation workstream order (for execution, not staged user approvals)

These are build/dependency workstreams; **not compulsory Research Agent phases**:

**A. Integrate backend and data model:** authorization/admission, research Product API, Runtime execution registration, actual Postgres records/migration, source rights/tool port, telemetry and persisted ordered events, status/idempotency/version fences.

**B. Implement intelligence:** initial versioned research skills and tool catalog, adaptive bounded agent loop, real search and source reading, findings/uncertainty/stop; independent evaluator, safe publication/briefing composition.

**C. Complete browser UI:** Research now, polling/relogin, real Workbench execution/result/evaluation panels; normal user-friendly briefing and diagnostic owner gate.

**D. Test robustness:** unit/integration/real DB/Dapr/browser/authorization/retention/recovery/negative evidence and source validation. Run full CI and correct failures.

**E. Execute live experiment and reflect:** verified rights/IAM + one approved budget, real model/provider and browser executions, independent source audits, multi-intent checkpoint/E2E synthesis and generalizable correction/retest. Keep developer-visible evidence, report user UAT steps; accept milestone only after owner personally confirms.

Codex may parallelize **independent files/components** or ask specialized coding subagents to review, but retain a single integrated API/schema and combine/test everything on PR #73. Avoid leaving A/B/C subprojects without a runnable app. Do not repeatedly ask permission after workstreams A–D; continue through safe work automatically.

## 10. Acceptance matrix / hard exit (verify every row explicitly)

| # | Exit evidence | Not acceptable as substitute |
| --- | --- | --- |
| 1 | Existing Agent #1 original conversation/accepted CanonicalIntent unchanged, with exact owner/version read | Synthetic transcript, regenerated meaning |
| 2 | Real authenticated Research now from PIB saved item through service/orchestrator/shared Runtime | Standalone CLI/test harness pretending to be integrated |
| 3 | Agent chooses skills/queries/tools/followups/stopping on live sources within rights | Hard-coded provider workflow or case-specific URL list |
| 4 | Authorized source excerpts, provenance/claims, gaps and contradictions persisted | Search snippets, citation-shaped text |
| 5 | Independently assessed supported/partial/inconclusive plus publication veto and honest UI | Technical completion or evaluator label alone |
| 6 | All five Workbench views show real persisted exact-version data; no misleading gaps | Seeded final answers or ephemeral logs |
| 7 | Durable idempotent resume/read, edit/delete/revocation/late reply fences, safe bounded costs | Mock-only unit tests |
| 8 | Full relevant tests and hosted CI verified at final head; realistic local browser drills | A green earlier commit |
| 9 | Diverse live semantic batch with checkpoint/E2E results and independent source audit | Single easy fact, self-grading by same model |
| 10 | Whole-batch synthesis, generic improvement decisions and regression/fresh-case retest | One-case overfitted prompt fix |
| 11 | Separate user manual browser acceptance *requested and subsequently confirmed* | Codex declaration of user acceptance |

If an external requirement blocks later rows, return exact statuses for *all* rows, working verified code and the minimal owner action needed. **Never claim completion by redefining acceptance.**

## 11. Required final report to the user / PR

Update original `docs/implementation/first-briefing-delivery-plan-and-progress-v1.md` rather than introducing a conflicting roadmap. In PR #73 preserve an accurate changelog and evidence links:
- exact final commit SHA and draft PR state;
- end-to-end functionality actually running, UI views, screenshots (rights/privacy-safe), API routes and migration;
- skill/tool/model config and actual decisions; trace schema and where to inspect it;
- all test commands/counts and hosted CI by commit;
- real run IDs (opaque) and checked source-evidence audit, legitimate supported vs insufficient cases, latency and cost;
- independent evaluator and final publication eligibility examples, known silent-false-approval limitation;
- failed/blocked gates with cause, never invented success;
- batch end-to-end and checkpoint summaries; improvements/retest and non-overfitting evidence;
- cumulative integrated-project spend and remaining approved budget;
- concise **local startup and owner browser UAT checklist**, with any human-only IAM/budget/rights steps called out.

Keep PR **draft and unmerged**. It may become “ready for manual user acceptance,” but the user must personally accept the UX/behavior and explicitly ask to merge.

## Authoritative links

- [Iteration 0 user/Workbench contract](./integrated-research-workbench-iteration0.md)
- [Checkpoint 1 actual state](./research-workbench-checkpoint1.md)
- [First briefing current delivery register](../../docs/implementation/first-briefing-delivery-plan-and-progress-v1.md)
- [Scoped adaptive routing ADR](../../docs/architecture/adr-on-demand-adaptive-research-routing-v0.1.md)
- [Application Orchestrator baseline](../../docs/architecture/application-orchestration-product-boundary-v0.1.md)
- [Core invariants](../../docs/architecture/core-invariants.md)
- [Repository AGENTS.md](../../AGENTS.md)
- [Independent experiments PR #72](https://github.com/suyog19/personalized-information-brief/pull/72)

**One-line marching order:** Build the entire real research path and observable five-view Workbench on the existing app, test and evaluate it on several live intents, synthesize generic weaknesses, fix/retest, and present it for owner browser acceptance—without changing Agent #1, creating a deterministic six-step pipeline, inventing evidence, overspending, or silently merging.
