# First briefing — implementation gates and bounded build handoff

**Date:** 2026-10-09  
**Status:** Approved design direction; implementation gates remain unresolved where stated.  
**Linked documents:** [Minimum technical design](first-briefing-minimum-technical-design-v0.1.md), [impact analysis](first-briefing-impact-analysis-v0.1.md)

## Concrete findings from source

1. **Runtime already has an operation ledger:** `PostgresRuntimeRepository.begin_operation` reserves costs and model/tool-call budgets; `finish_operation` records outcomes. Identical completed operations replay. An interrupted non-canonical operation in `STARTED` produces `AMBIGUOUS_OPERATION`, instead of blind re-execution. This is a useful safety baseline, **not automatic exactly-once external search**.
2. **Explicit reason for a narrow research adapter:** Research model and web-search calls must use stable operation references, fingerprint requests, persist returned observations and complete ledger entries. If search succeeds remotely but local completion is lost, the adapter must mark the outcome ambiguous, preserve reservation, and stop/reconcile rather than silently making a second paid call.
3. **Runtime steps are checkpointed:** `RuntimeService._advance` checkpoints step identity before executing `ExecutionPort.step`, enforces a step cap and tests current state after execution. An externally side-effecting tool must still use the operation ledger independently.
4. **IAM is an external authorization decision:** `PlatformIAM.authorize` signs policy requests to `/internal/authorization/pii-v0.1`. Research permission cannot be locally fabricated. Confirm the allowed policy action and deployed DEV grant before enabling the browser action.
5. **Evidence retention is not automatically generic:** `PostgresEvidenceLifecycle.expire` and migration `0011_controlled_evidence_lifecycle.sql` govern specific evidence families, retention audit and revocation. New source observations, extracted content, briefing output and trace copies must be enumerated and included in equivalent controlled lifecycle logic.

## Implementation sequence (one user-visible vertical slice, several safe engineering commits)

### A. Contract and safety foundation

- Add PII-owned typed ResearchRun, SourceObservation, SupportedFinding, ResearchOutcome and Briefing contracts with explicit version/owner/Intent lineage.
- Establish URL/source safety and public-web boundary, citation reference validation and evidence sufficiency semantics.
- Design owner-scoped persistence with edit/delete fencing, revocation/retention and migration tests.
- Verify and configure **actual** DEV IAM policy action and denial cases; fail closed. External IAM change is a dependency, not permission for a local authorization bypass.
- Write model/provider operation ledger crash-window tests, including ambiguous-start handling and no duplicate spend.

### B. Research semantic execution

- Register one bounded research execution service with the existing Dapr worker.
- Use a real public search/fetch tool behind PII-owned interfaces and existing operation ledger; test timeout, response loss and replay.
- LLM decides where to investigate next within a small number of steps, maintaining the exact user Intent; evidence validation is independent of the model's assertions.
- Store an attributable ResearchOutcome and citation-linked Briefing. Return honest partial/inconclusive status when evidence is insufficient.

### C. Browser integration

- Add owner-scoped start/status/result Product API routes and client types.
- Show Research now on saved items, truthful progress, sourced findings and limitations.
- Ensure refresh/reauthentication, stale-version notices, duplicates, cancellation/deletion, keyboard/accessibility and safe failure states.
- Avoid implying active recurring monitoring.

### D. Evaluation and acceptance

- Unit/DB/Dapr tests; full CI on latest head; bounded real model/search validation only after budget approval.
- Provide a standard local PowerShell runbook and user-operable failure drill. Do not require special test-only app paths.
- Deliver an explicit manual browser checklist; milestone stays **Ready for User Acceptance** until user personally tests and explicitly signs off.

## Stop conditions before real research calls or user acceptance

- No actual IAM permission for research: **do not enable call**, do not use a permissive stub.
- Research artifacts outside controlled retention/deletion: **do not publish**.
- Tool operation replay/ambiguous outcomes untested: **do not enable paid autonomous loops**.
- No independent citation/evidence fidelity checks: **do not call a briefing trustworthy**.
- No approved model/search budget: **use zero paid calls**.
- Browser experience not manually approved: **do not claim milestone complete**.

## Open numerical parameters

The following must be measured/approved, not invented: per-run model/search-call limits, provider-specific maximum search cost, total Development spend allowance, and minimum evidence sufficiency thresholds. Select conservative defaults *only after* provider capability and failure-envelope verification.

## Scope discipline

Do not split into an infrastructure-only product milestone; these engineering commits are prerequisite work for the **same** end-to-end briefing slice. Preserve all existing Intent and User Understanding regression gates. No redesign of the six responsibilities or irreversible choice of future agent topology is authorized.
