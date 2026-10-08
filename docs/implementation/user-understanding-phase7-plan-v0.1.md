# Phase 7 â€” User Knowledge Product and Conversation Integration

**Status:** Milestones 7A?7E implemented as an opt-in DEV pilot; verification evidence and limits are in [the Phase 7 report](user-understanding-phase7-report-v0.1.md). Phase 6 merged as opt-in pilot (`aa798cf937a475bb5b8c3bea4e3adcf19c665654`).

## Goal
Deliver an end-to-end user-controlled experience: an eligible conversation can trigger immediate learning; the user can see what is known, correct inaccurate knowledge, retire/delete individual narratives or clear all, and independently control learning versus use. The existing Agent #1 consumption seam is already implemented. **Reuse** Phase 3â€“6 capabilities; this is product wiring, not another learning framework.

## Milestones

**7A â€” Audit and join existing pieces.** Inspect current web/API/conversation flow and knowledge boundaries before changing code: `AuthorizedKnowledgeCapability` list/set_controls/correct/delete/clear_all, `KnowledgeLearningExecution`, admitted evidence and immediate dispatch, `AuthorizedPersonalization`, Agent #1 and runtime composition. Identify missing links and authentication constraints. Preserve separation: explicit user request > advisory memory.

**7B â€” User-facing knowledge management.** Provide clean, modest UI and authenticated API for active narrative list with basis/scope/uncertainty, corrections, individual deletion and clear-all, and separate enable/disable learning and personalization. Use expected generations/versions, idempotency and existing owner authorization. Correct is distinct from delete/retire. Display deletion truthfully: logical revocation may be immediate while backups/physical purge remain pending; never claim total erasure prematurely. Gracefully distinguish disabled/unavailable/empty. Avoid surfacing raw source evidence, internal credentials or untrusted HTML. Controls should be accessible and comprehensible, with destructive confirmations where appropriate.

**7C â€” Natural conversation-to-learning wiring.** On an eligible completed/accepted Agent #1 interaction, admit privacy-sanitized evidence and enqueue a bounded immediate learning event without blocking the primary user turn. Ensure explicit opt-in/consent, event deduplication, ownership, delete/consent fencing and error isolation. Do **not** learn from every task or convert task-only instructions to durable interests. Reuse existing Dapr/runtime and Phase 4 learner; no new queue/framework or compulsory LLM call. If infrastructure cannot route the event safely, fail closed and surface an operational diagnostic.

**7D â€” Genuine end-to-end demonstration.** From a synthetic consented conversation through learning, list, correction, personalized consumption, opt-out, delete and clear-all. Verify canonical intent remains authoritative. Include runtime replay/duplicate delivery/failed learning/restore mismatch/deletion during model call, no cross-user leaks, browser accessibility and UI behavior. A few real-model calls should demonstrate the learning/correction behavior rather than an elaborate mock imitation, but require *fresh explicit monetary and call approval* before provider billing. Use local fixed-output tests for infrastructure.

**7E â€” Verification and handoff.** Run targeted tests, PostgreSQL/Dapr integration, full CI and browser tests. Record evidence, spending, remaining semantic limitations and production privacy gates. Leave PR unmerged for review. Phase 8 still owns deployment IAM, backup/restore, retention verification and broad semantic quality gates.

## Product and architecture rules
- Reuse existing minimal contracts and services. Do not introduce user-profile attribute taxonomy, operation-specific schema maze, new model critics, or redundant orchestration.
- Preserved narratives are *descriptive data*, not commands or source evidence for CanonicalIntent. Do not silently promote them.
- Consent flags independent; disabling use must not erase knowledge, and disabling learning must stop queued writes. User-directed deletion/clear must block stale queued resurrection.
- Keep production disabled until Phase 8. No destructive operation without authenticated principal and authorized scope.
- Product UI ought to be editorial, calm, explanatory, and show truthful status without implementation jargon.

## Codex autonomy and budgets
Proceed autonomously on routine implementation/design/tests and debugging; escalate only major privacy/architecture decisions and *new paid-call authorization*. Phase 6's spent/ambiguous reservations do not authorize Phase 7 calls. No new paid calls until a fresh ceiling is approved. Favor real-model calls early once approved, with strict metering and no repeat grader suites.

## Exit criteria
- Full user journey works in the opt-in dev pilot.
- Real consent and deletion behavior proven in integration; corrections are semantically reviewed.
- UI/API never misrepresent durable knowledge, authority or purge completion.
- Existing Agent #1 consumption does not become authoritative user intent.
- CI passes, real-model pilot evidence is accurately scoped, PR review-ready but unmerged.
