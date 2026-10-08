# Phase 4 — Immediate Semantic Learning: implementation handoff v0.1

**Status:** Implementation direction; no paid provider calls authorized  
**Date:** 8 October 2026  
**Starting point:** main includes Phase 3 via PR #36 (merge 455e100d)

## Mission

Implement the real **immediate** User Knowledge Learning Agent using the existing PIB ModelPort and Phase 3 SemanticLearningPort. It evaluates eligible sanitized user evidence together with relevant current narratives and outputs grounded, versioned narrative-change proposals; then the existing runtime/service enforces privacy, fidelity, consent, versioning and atomic commit.

**Do not implement Phase 5 reflective scheduling, Phase 7 UI, or new frameworks here.**

## Architecture and semantic requirements

1. Read `docs/architecture/user-understanding-and-personalization-v0.1.md`, `docs/contracts/user-understanding-minimal-contracts-v0.1.md`, `docs/architecture/user-understanding-privacy-retention-v0.1.md` and `docs/implementation/user-understanding-phase3-status-v0.1.md`.
2. Implement `SemanticLearningPort.evaluate(principal, signal)` through a model-independent Learning Agent package and a small `ModelPort`-based adapter/composition. Do not make direct OpenAI SDK calls inside the Agent.
3. **Prefer one model invocation for integrated assessment + change decision + narrative generation + semantic self-review.** Multiple semantically related decisions may be returned as one atomic batch.
4. Supported outcomes: CREATE, REFINE, MERGE, SPLIT, RETIRE, NO_CHANGE; user-directed CORRECT/DELETE have separate management authority already present in Phase 3. Preserve uncertain phrasing and all non-superseded meaning.
5. Distinguish explicit self-disclosure from a one-off task, repeated behavior and unsupported inference. Do not infer sensitive personal traits from subject searches. Never let user narratives become authority to override current explicit intent.
6. Return typed structured model output, validated at the boundary. Only evidence refs that were actually supplied and authorized may support a proposal. Reject fabricated narrative refs, revisions, unsupported evidence, and unexpected operations. Existing deterministic control should check identifiers, authority and structure, **not** implement semantic classification.
7. Semantic fidelity must check complete affected narratives + new evidence for omissions, added certainty, scope changes, unsupported inferences and prohibited data. A self-review in the same call is the default, with bounded fail-closed behavior. Compare an independent reviewer **only after** evidence of need and approved budget.
8. Privacy screen and technical secret/card checks are still mandatory at Phase 3 write boundary. No unreviewed proposal can publish. Avoid storing raw inputs/prompts in logs or evaluation artifacts.
9. Reuse existing Dapr/runtime cost and retry boundaries. No new orchestration service.

## Cost-first implementation and verification

**Cost-minimal real-model development, not a mock-first mandate.** Phase 4 begins with the real ModelPort adapter and an early small, instrumented provider smoke after agreement on a strict spend ceiling. Unit mocks remain only for infrastructure behavior. First steps:
- Definition of versioned Agent prompt, minimal structured output schema and typed mapping to `NarrativeProposal`.
- Run an early 3–5-case *real-model* DEV smoke (CREATE, REFINE, NO_CHANGE, uncertainty) to expose actual provider/schema/semantic problems, without waiting for an elaborate mock harness.
- Mocked deterministic schema/adapter tests, privacy-fail-closed tests, replay/concurrency tests.
- Offline expansion/adjudication of a *small* representative DEV subset from `evals/user-understanding/`; no HOLDOUT tuning.
- A bounded dry-run cost envelope estimator with explicit planned maximum provider calls, retries, prompt+output token assumptions and model pricing attribution. Do not invent price figures; source them from configured published prices when a real model is chosen.
- No automatic broad DEV/VAL/HOLDOUT evaluations.

Before paid testing, agree a small **total USD/INR spending ceiling** and instrument the run to enforce it. Use only the calls needed to verify a meaningful semantic decision; broaden beyond the first 3–5 cases only if warranted. Record baseline cost/latency/semantic defects and stop on critical privacy/fidelity error. There is **no** implied approval for additional critic calls or repeated runs.

## Practical implementation checklist

- Keep source under a focused agent package, version instructions/prompts, typed response model; adapter translates ModelPort output to validated proposals.
- Ensure strictly compatible JSON schema with existing `structured_schema` and existing exact `ModelPort` output.
- Build no-provider test runner/harness for a small frozen DEV subset, with human review rubric.
- Verify knowledge-changing outputs receive PASS from semantic fidelity, with REJECT/REVISE/NO_CHANGE meaningfully distinguished.
- Strictly check grounding references and existing-version refs before allowing Phase 3 service commit.
- Unit/integration tests for explicit fact, task-only, tentative goal, correction, scope, information loss over revisions, merge/split, prohibited sensitive inference and no-change.
- Run Ruff, format, mypy, unit tests, PostgreSQL/Dapr integration, and CI without *unnecessary* paid calls; semantic DEV smoke uses real calls within its ceiling.
- Open PR for review; report actual test numbers, zero-spend confirmation, unresolved semantic quality and approval-required cost envelope.

## Acceptance

Phase 4 code readiness: real-model-capable adapter wired via `ModelPort`, schema/grounding/fidelity safe in offline tests, stable privacy and runtime integration, no regressions.

Phase 4 semantic acceptance: separately approved small real-model evaluation demonstrates learning decision accuracy and fidelity on adjudicated DEV/VAL with no critical privacy breaches. **Mock passes do not satisfy this second gate.**

Keep production enablement behind existing restore/privacy/consent deployment gates; production privacy verification remains an independent later milestone.

## Cost philosophy correction — approved 8 October 2026

The user clarified that **cost minimization, not zero LLM calls, is the requirement**. Real-provider calls should be introduced early and sparingly. Do not build additional mock interfaces, simulation pipelines, or elaborate scaffolding merely to avoid a few actual LLM calls. Reuse existing ModelPort, employ deterministic tests for infrastructure, and make a small real semantic sample the first proof of intelligence. Budget control, logging of measured usage, and avoidance of repeated full evaluations remain mandatory. This clarification supersedes contrary zero-spend language elsewhere in this handoff.
