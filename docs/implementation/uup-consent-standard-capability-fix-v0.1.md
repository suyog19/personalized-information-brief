# Codex handoff — Standard User Understanding and one-time personalization consent

**Status:** Approved design, implementation pending. Branch `fix/uup-consent-and-standard-composition`. Production deployment is NOT authorized.

## Approved user experience and architectural policy

PIB User Understanding must be a standard system capability, rather than a per-user/per-conversation feature toggle. Each owner controls two **persisted** permissions:
- `learning_enabled`: allows eligible conversations to generate new user knowledge.
- `personalization_enabled`: allows existing authorized knowledge to inform new tasks.

Both default OFF until explicit consent. First-time onboarding offers **one** clear opt-in action that atomically sets both ON. Later the user may independently change either flag in Personalization Settings; disabling either does not delete knowledge. Decline/not-now leaves both OFF, and must not nag on every turn. Remove the separate "Learn useful personal context from this conversation" UI checkbox and user-driven request field from normal workflow.

**Do not interpret 'always available' as unconditional learning, use or unrestricted access.** Authenticated, owner-scoped consent and privacy policy remain mandatory. Capability exists even when permission is OFF; operational UNAVAILABLE differs from opted-out DISABLED.

## Verified codebase starting points

- `web/src/App.tsx`: local `learn` UI boolean starts false; POST create sends `{message,learn_from_conversation:learn}`; redundant conversation checkbox.
- `web/src/Knowledge.tsx`: two account controls already displayed and mutation API wired.
- `src/pib/api/product_api.py`: owner-scoped `GET /api/v1/knowledge` and `POST /api/v1/knowledge/controls`.
- `src/pib/adapters/postgres/user_knowledge.py`: durable owner-scoped `pii.user_knowledge_controls`, CAS/receipt handling, default OFF. Reuse these.
- `src/pib/application/services/tracking.py`: currently admits learning only if request `learn_from_conversation` true, plus controls enabled; revise to consent-driven eligibility.
- `src/pib/bootstrap/conversation_learning.py`: durable, sanitized, fenced background dispatch from stored `learning_generation`.
- `src/pib/bootstrap/product_pilot.py`: explicit injection of learning/personalization; `src/pib/bootstrap/durable_runtime.py` and ordinary product assembly can omit capability.

Inspect actual call graph and all tests, adapters, consumers and tracking edit/response flows before editing. These pointers are evidence, not instructions to blindly rename types.

## Design decisions and execution requirements

1. **Onboarding:** Existing controls mutation API may atomically set both booleans with expected generation + idempotency. Do not create a third permanent consent flag unless needed to distinguish 'not yet asked' from 'declined'; if state is needed for coherent onboarding UX, implement minimal persisted owner-scoped decision state/provenance with safe migration, not browser-only storage. Show the consent once at the appropriate authenticated entry point (or accessible discoverable entry); clicking Not Now never enables either option. Existing users with either setting already configured must not have their choices overwritten by an onboarding default.
2. **Settings:** Keep two independently switchable controls and truthful enabled/disabled/unavailable states. Fetch current backend preferences on authenticated session and after mutations. Ensure stale generation CAS and conflicting requests don't silently overwrite a parallel change. Disable learning should invalidate queued writes, not just hide the checkbox; disable use should fence model dispatch/replay from stale snapshots.
3. **No per-conversation opt-in:** UI request is simply the task. Backend determines admission from authenticated owner controls. Remove the per-conversation flag from contract if safe; if compatibility requires temporary acceptance, ignore untrusted affirmative input and never let it override owner consent. Preserve canonical-intent immutability, idempotency and edit/response semantics. A later turn cannot resurrect revoked knowledge.
4. **Always available composition:** Ensure the **normal local development runtime** includes knowledge management API, AuthorizedPersonalization consumer, KnowledgeLearningExecution and dispatcher, using existing ModelPort, Dapr and PostgreSQL. Avoid a separate special pilot command just to make the checkbox effective. Keep explicit required privacy sanitizer, authorization and restore-fence dependencies. Fail closed and surface operational UNAVAILABLE if these are absent; do not substitute a permissive privacy stub or implicitly enable production/cloud rollout. Do not break current production disabled/safe composition as an accidental side effect; document how production will later receive required policies.
5. **Selective learning and cost:** User consent authorizes consideration, **not** compulsory paid evaluation for every task. Reuse existing accepted-turn evidence, sanitizer, semantic learner, durable dispatch/cursors. Inspect existing signals for cheap safe eligibility; do not install brittle keyword classifiers or discard potentially valuable disclosures. If an unavoidable LLM call is necessary to distinguish task-only input, document cost implication and sensible per-user/global bounded rate/budget control. No new paid evaluation calls without fresh explicit authorization.
6. **Privacy/authority:** Preserve owner/tenant isolation, default-off, separate controls, refusal of prohibited knowledge, deletion/clear/correction barriers, restore fail-closed, error handling and traceability. Never promote learned context to CanonicalIntent evidence.
7. **UI behavior:** Remove the redundant checkbox and misleading copy; add one-time consent UI with clear 'Enable personalization' and 'Not now'. After opting in both become ON; Knowledge page remains the place for later independent switches. Don't claim permanent erasure when only logically revoked. Render safe text, no protected evidence.
8. **Testing:** Add focused tests for new user default OFF, onboarding accept/decline and refresh/login persistence; existing user settings honored; four combinations, mutation conflicts, account switching; eligible conversation learning without per-turn flag; task-only NO_CHANGE/no unintended knowledge; edit/response and duplicate dispatch; disabling learning mid-flight, use disable before model invocation/retry, concurrent settings updates, deletion/resurrection, restore outage, owner isolation, missing required policies, normal local composition; UI/browser behavior with real local route where feasible.
9. **Validation:** Run lint, type checks, focused unit/integration, PostgreSQL/Dapr and browser tests, full CI. Demonstrate actual normal local UI/API path (not just `compose_product_pilot`), retaining failure evidence. Use fixed model outputs for nonsemantic mechanics. Small real-model smoke may be proposed separately, but **no Phase 8 or other prior paid budget carries forward**. Keep PR open/unmerged.

## Autonomy

Codex owns investigation, routine design choices, implementation, test repairs and CI iteration; do not ask for small approvals. Escalate only material privacy/design decisions, new real-model spending authorization or safety trade-offs. Report exact changes, tests, actual API calls/cost, residual risks and commit HEAD. Do not merge without user approval.
