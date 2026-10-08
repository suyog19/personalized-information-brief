# Phase 4 Execution Plan — Immediate Semantic User Learning

**Status:** Ready for Codex implementation; live API spend requires explicit ceiling approval.  
**Date:** 8 October 2026  
**PR:** #38 (draft)  
**Dependency:** Phase 3 merged into main.

## Outcome and constraints

Prove that PIB can learn and faithfully revise concise natural-language user narratives from real conversations. Use existing ModelPort/Runtime; **do not build elaborate mocks or a new orchestration architecture to avoid a few real model calls**. Privacy, owner isolation, evidence grounding, user control, retries and atomic writes remain mandatory.

## Milestones

### 4.1 — One-call real-model vertical slice
- Inspect Phase 3 call path: KnowledgeLearningExecution → LearningCoordinator → DurableLearningSemantics → SemanticLearningPort. Identify overlapping orchestration responsibilities; simplify only with tests demonstrating unchanged replay/recovery behavior.
- Implement a small real `SemanticLearningPort` via existing `ModelPort`, versioned instructions and exact structured output validated with existing schema conventions.
- One model response handles relevance, CREATE/REFINE/MERGE/SPLIT/RETIRE/NO_CHANGE, draft narratives, supporting evidence refs, and internal semantic fidelity assessment.
- Reject invented evidence refs/versions, inappropriate certainty, unknown operations and unsafe/unreviewed proposals before commit.
- Test with synthetic data and local schema checks; allow a small real-provider smoke **only under an approved cap**.

### 4.2 — Evidence fidelity and privacy controls
- Preserve complete affected narratives and explicit-vs-inferred basis, task scope and uncertainty.
- Retain independently enforceable privacy/security controls; avoid assuming independent LLM privacy calls are needed. Evaluate whether integrated self-review is adequate before adding a second model call.
- Never let a single model call bypass authoritative owner/consent/version/deletion gates.
- NO_CHANGE and failed fidelity must not modify knowledge.

### 4.3 — Cost-controlled semantic evaluation
- Finish human-adjudication of a small *DEV* representative selection. Do not use exposed holdout specifications as blind tests.
- First live smoke: 3–5 cases (explicit interest, task-only NO_CHANGE, REFINE with preservation, tentative goal, privacy-sensitive request), one call/case by default.
- Capture sanitized outputs, token counts, measured cost, failure categories and schema status. Reassess general failure patterns once, not tune per fixture. No repeated full DEV/VAL or graders by default.
- Before any billable call, require user-approved monetary ceiling and runner-side cap; stop on critical failure. Suggested planning ceiling is USD $2, **not yet approved**.
- Independent reviewer is conditional on measured failure of integrated self-review and separate spending approval.

### 4.4 — Runtime integration, verification, report
- Integrate with existing Dapr runtime and PostgreSQL knowledge/evidence boundaries. Avoid changing other responsibilities or implementing Phase 5 reflection, Phase 6 broader retrieval and Phase 7 UI.
- Run Ruff, format, mypy, unit tests, PostgreSQL/Dapr integration and GitHub CI.
- Document semantic-quality findings separately from mocked infrastructure successes.
- Update PR #38; leave draft/unmerged until architectural review.

## Acceptance gates

- The actual model-facing path exists and a single model invocation can produce a valid structured learning proposal.
- Model cannot claim source/knowledge refs it was not given; version and deletion fences still work.
- Real-model behavior demonstrated on bounded, adjudicated DEV sample within approved spend.
- No material loss of narrative scope/uncertainty across tested revisions.
- CI green; no unapproved paid calls; production privacy deployment remains separately gated.
- Transparent record of what is **not** proven (full corpus, production accuracy, provider/backups).

## Codex instructions

Implement the milestones autonomously against current main and draft PR #38. Reuse PR #38 branch `feat/uup-phase4-semantic-learning`. Start with source inspection and the smallest real ModelPort adapter, not an artificial mock pipeline. Use no paid API calls until explicit monetary cap is approved; offline contracts/tests can proceed immediately. If direct Codex invocation is unavailable, this document is the handoff.
