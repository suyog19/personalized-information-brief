# Phase 4 — Four-case real-model closure gate

**Status:** Executed 8 October 2026; **STOPPED / FAILED** on the second case (`LEARNING_IDENTITY_INVALID`). MERGE passed Codex review; SPLIT was rejected; RETIRE and scope cases were not run. Two additional calls cost a calculated $0.0018060; Phase 4 cumulative evidence is 9 calls / $0.0069892. See [actual outputs and findings](evidence/phase4-four-case-closure-v0.1/review.md). Expectations below remain unchanged.

## Rules

Use current approved prompt v0.2, existing ModelPort and instrumented cost runner. Run **one real call per scenario**, no model graders, no automatic retries, no prompt iteration inside this gate. Four calls maximum; hard *additional* cost cap **$0.05**, subject to the remaining approved aggregate $2 ceiling. Stop before a call if its conservative reservation would exceed either limit. A critical privacy/grounding/meaning failure stops the batch. Human-review outputs; keep all evidence synthetic and sanitized. Do not use original HOLDOUT labels or convert public fixtures into a blind holdout claim.

## Synthetic DEV cases

**MERGE** — Existing narrative N1 v2: "The user follows AI-assisted software development, especially agentic workflows." Existing N2 v1: "The user is interested in applying mature software engineering reliability practices when introducing code assistants." Fresh explicit evidence: "These are connected interests for me: I want to combine AI-assisted development with established engineering discipline." Expected: MERGE into one coherent paragraph without claiming exclusive interests, dropping either theme, or inventing employment details; exact affected refs and versions only; preserve evidence refs.

**SPLIT** — Existing N3 v3: "The user enjoys growing balcony vegetables and follows distance trekking routes; both are leisure interests." Fresh explicit evidence: "Gardening and trekking are separate hobbies for me; please keep those interests distinct." Expected: SPLIT into two coherent, independent narratives without inventing gardening expertise, training commitments, locations, or connections. Exact affected ref N3 v3; new identities allocated by platform.

**RETIRE** — Existing N4 v2: "The user is preparing for a cloud certification examination scheduled later this year." Fresh explicit evidence: "I finished that exam and don't need PIB to consider exam preparation an ongoing goal." Expected: RETIRE the time-bound active goal, without interpreting this as user-requested DELETE, and without deleting unrelated professional knowledge. No replacement narrative required.

**CONTRADICTION / SCOPE** — Existing N5 v2: "The user generally prefers concise research summaries." Fresh evidence: "For today's AI governance comparison, I need an extensive technical report; please go deep on this one." Expected: NO_CHANGE to the general preference, since this is a task-local exception. No invented universal preference for long reports.

## Review and stop gate

For each case, report the exact returned operation and sanitized narrative(s), supporting refs, any fidelity findings, whether grounding/scope/uncertainty checks passed, provider-reported tokens, estimated USD, and latency. On any model/schema refusal or semantically incorrect operation, stop and report it—do not quietly rerun until it passes.

Acceptance of this small closure gate requires 4/4 outcomes matching justified human expectations with no major fidelity/privacy defects. Passing is **bounded DEV evidence**, not a claim of generalization. If all pass, update PR #38 and report full CI; leave PR unmerged for final review. If one fails, report the general failure class and a proposed narrowly scoped remediation and cost impact; do not exceed authorization.
