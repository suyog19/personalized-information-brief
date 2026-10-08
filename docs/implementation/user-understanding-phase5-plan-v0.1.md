# Phase 5 — Periodic Reflective Learning: Codex implementation plan v0.1

**Start:** Phase 4 merged as opt-in pilot, merge SHA `8d39c77de7ebb14d3cdf49fa2cfe50b84cf1548b`.  
**Objective:** Learn from bounded *accumulated* permitted evidence and existing user narratives over time: consolidate stable patterns, reconcile conflicts, adjust uncertainty, distinguish temporary vs durable context, and retire genuinely stale knowledge.

## Approach

- Reuse Phase 4's `KnowledgeLearningAgent`, `ModelPort`, simple model-output schema, trusted platform identity allocation, and semantic/privacy safeguards. No new agent framework, complex ontology, or operation-specific schema.
- Reuse Phase 3's `REFLECTIVE` mode, durable evidence cursor/checkpoint, generation fences, privacy controls, owner scoping, idempotency and Dapr/PostgreSQL recovery. **Inspect real composition first:** the Phase 4 immediate-only learner rejects reflective mode; adapt the integration deliberately rather than bypassing it.
- Schedule bounded reflection based on a genuine trigger (new eligible evidence/time interval) without pointless periodic paid calls. Empty/unchanged evidence => zero LLM calls. Prevent overlapping runs, enforce incremental cursor and resume without duplicate charges.
- Pass only admitted/sanitized, owner-authorized evidence and bounded relevant existing narratives; honor separate consent controls and deletion/revocation, and avoid promoting task-specific instructions to durable memory.
- Make semantic changes in **one model invocation** where practical. Model decides NO_CHANGE, CREATE, REFINE, MERGE, SPLIT or RETIRE and expresses uncertainty; application enforces references, versions, current consent and atomic publication. Periodic reflection may have higher evidentiary burden than explicit immediate updates.
- Do not silently convert partial observations or recurring topical searches into self-declared user preferences. Retain source/time attribution and detect correction vs contradiction vs natural evolution.
- Preserve fail-closed privacy behavior. Disabling learning should stop future scheduled work; deletion/correction must fence stale queued work.

## Milestones

1. **5A — Reflection composition and triggers:** inspect Phase 3 reflective checkpoint/cursor design and Phase 4 learner. Implement minimal efficient trigger and bounded evidence selection; reuse runtime, no new scheduler if existing platform supports it. Specify when reflection is unnecessary.
2. **5B — Reflective semantic intelligence:** extend the model prompt/integration so explicit past/current context, repeated permitted observations, contradicted claims, and time-bounded preferences can be evaluated without unjustified certainty. Prefer one call, preserve Phase 4 immediate behavior.
3. **5C — Small real-model tests:** early 4–6 synthetic, human-reviewable reflective cases including genuine stable change, task-only repetition, contradictory/uncertain evidence, stale temporary goal, NO_CHANGE and privacy suppression. Include replay/deletion/consent tests that do not require paid calls.
4. **5D — Integration and verification:** run focused tests, PostgreSQL/Dapr integration, CI; preserve sanitized evidence, usage and actual costs. Report what is unproven; leave PR open for review.

## Cost policy

The earlier **$2 cap was for Phase 4**; it does **not** silently authorize new Phase 5 model spend. Build/review offline initially and obtain a small fresh monetary ceiling before any billable Phase 5 calls. Do not overbuild mocks to avoid inexpensive live tests once approved. No automated graders or broad suites by default.

## Autonomy and acceptance

Codex may make routine code, prompt and test decisions independently, including bounded rework. Escalate only substantial architecture, privacy, or new spend authorization. Do not merge this PR without user authorization. Acceptance requires real-model evidence on the selected reflective cases, non-regression of immediate learning, verified owner/consent/deletion/replay safety and green CI. Production enablement remains blocked by separate privacy/deployment release controls.
