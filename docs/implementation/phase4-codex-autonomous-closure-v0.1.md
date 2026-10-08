# Codex autonomous handoff — Phase 4 identity-contract correction and closure

**Date:** 8 October 2026  
**PR:** #38, branch `feat/uup-phase4-semantic-learning`  
**Observed failure:** SPLIT rejected `LEARNING_IDENTITY_INVALID`; actual SPLIT prose unavailable; no write.  
**Authority:** User explicitly delegates implementation, debugging, narrowly scoped corrections, test runs, and iteration to Codex without seeking routine ChatGPT review. **Do not merge PR #38** without a final explicit merge instruction.

## Determination

The current model response exposes `DraftNarrative.id: Text | None` although only the application can allocate output identities, and the prompt asks the model to copy an existing ID for REFINE. This is an unnecessary output responsibility. **Do not tighten the schema with operation-specific unions, conditional JSON Schema, or additional validator layers** to address this.

Remove `id` from **model-generated DraftNarrative**. Preserve `AffectedRef(id, version)`: it is the model's reference to an existing authorized narrative and necessary for the semantic choice and optimistic concurrency.

Derive output identities solely in the conversion/application layer:
- CREATE: one proposed narrative gets a platform-allocated stable new ID.
- REFINE: one proposed narrative reuses the sole *affected* narrative's ID (and version is checked).
- MERGE: one result gets a stable new platform-allocated ID; inputs retired via existing change application.
- SPLIT: each result gets its own stable newly allocated ID; source retired via existing change application.
- RETIRE: no proposed narrative; no output ID.
- NO_CHANGE: empty changes; no allocation.
Reuse the existing deterministic ID allocation based on authorized principal/event/change-position so replay and retries remain stable. Keep existing `apply_changes` batch-shape rules, cross-change overlap prevention, ownership/consent, evidence authorization, fidelity, privacy and generation/version fencing. Do not convert arbitrary model-authored IDs into trusted references. Do not change saved domain `Narrative` IDs or prior knowledge versions.

## Execution plan (autonomous)

1. Inspect the entire relevant code/fixtures before editing: agent models/mapper, prompt v0.2, strict schema helper, runner, evidence and integration tests. Identify all model-wire consumers to avoid regressions.
2. Implement the minimal contract: remove draft-output ID field, map REFINE from affected ref, allocate new IDs for other operations. Revise versioned prompt and schema attribution consistently (new versions); preserve prior v0.2 evidence untouched. Update runtime mapping and fixed-response tests.
3. Run offline schema validation and regression tests for all operations, correct predecessor refs and evidence, wrong versions, replay stability, mixed batches, refusal/REJECT outcomes, deletion during model call, and privacy. No new orchestration or heavy mocking.
4. Verify real provider acceptance of the new **simple** schema. Run one targeted real SPLIT test with the existing cost-capped runner. If it succeeds structurally, review its *actual semantic content*, not just the operation. Continue RETIRE and task-local scope, then re-evaluate MERGE only if the changed wire contract makes it necessary. Preserve original two-call failure report and evidence.
5. If any new semantic/generalization defect emerges, correct the *general failure class* by small prompt/mapper changes, not per-case wording hacks. Run only the few additional real calls needed, with documented actual token cost and outcomes. No independent LLM graders or broad sweeps unless justified.
6. Verify all targeted suites and full CI. Update status report with real-model outputs and review uncertainty. If satisfactory, set PR #38 ready for review; leave it **unmerged** and report HEAD, CI, actual model calls/cost and remaining limits. If a critical issue persists, leave it draft, report root cause and remaining steps.

## Cost authorization and stopping

Aggregate previously approved **$2 hard maximum** includes the earlier nine calls costing $0.0069892. For this closure remediation, additionally enforce a **$0.05 incremental cap** across all new calls, including schema acceptance and any retries; compute worst-case reservations before dispatch and refuse further calls that could exceed either limit. No automatic infinite retry, no unapproved grader or unrelated real-model evaluation. Minimal real calls are preferred over elaborate simulation.

## Non-negotiable constraints

- User consent/owner and deletion/restore fences remain intact.
- Never treat an invalid model output as a valid write simply to pass a test.
- Do not infer personal knowledge from task-only requests.
- Do not add more complex operation-specific model output schemas.
- Maintain no-store provider configuration and sanitized captured diagnostics.
- Phase 3 production security/deployment gates remain separate.
- Codex **should not return for routine approvals**. Decide implementation details, fix broken tests and do bounded retesting independently. Only escalate significant privacy/architecture changes or when spending would exceed the caps.

This is the governing instruction for the next Codex execution on PR #38.
