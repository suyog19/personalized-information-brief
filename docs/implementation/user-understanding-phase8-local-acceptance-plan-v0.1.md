# Phase 8 — Local Integration & Quality Acceptance (v0.1)

**Status:** Local implementation and acceptance assessment recorded in [the Phase 8 report](user-understanding-phase8-local-acceptance-report-v0.1.md); unconditional semantic acceptance withheld. **Not** a production launch or production-infrastructure hardening phase.
**Baseline:** Phase 7 merged via PR #41; existing opt-in local learning, reflection, management and Agent #1 consumption.

## Objective and exit decision

Establish that User Understanding & Personalization works **reliably and meaningfully in local development** as a coherent user journey. Separate local acceptance from future production readiness. Reuse existing code and test assets; avoid redesign, speculative safety frameworks, unnecessarily large mocks, repeated full evaluations, and excessive model calls.

### 8A — Genuine local end-to-end run
Use actual local API/UI, PostgreSQL, Dapr and existing real ModelPort. Show a consented user conversation triggering admitted background immediate learning, a reflective update, list of original narratives, explicit correction, task-specific personalized Agent #1 interpretation, separate learning/use opt-outs, individual deletion and clear-all. Record reproducible PowerShell setup/demo steps, actual outcomes and evidence. Do not silently substitute canned frontend behavior for the claimed full path.

### 8B — Fresh semantic acceptance
Start from **previously unused** synthetic, realistic cases. Prepare small sealed DEV-like acceptance set covering over-learning from tasks, explicit vs inferred and tentative knowledge, contradictions/lifecycle, semantic drift across revisions, indirect sensitivity, consent/deletion, and personalization benefit vs neutral baseline. Compare outputs **without and with** relevant knowledge; include cases where the right answer is *no change*. Human-adjudicate meaning, uncertainty, authority and actual utility instead of grading by literal string matching or trusting the model's self-review. Do not use HOLDOUT cases already inspected or reuse repeatedly tuned prompts as a false blind result. Use only a few deliberate provider calls with strict ledger.

### 8C — Resilience and recovery
Exercise meaningful local failures: model rejection/timeout and ambiguous debit, PostgreSQL/Dapr restart, duplicate delivery, post-result/pre-commit crash, denied/changed consent, stale knowledge or deletion mid-flight, and replay safety. Reuse existing runtime recovery tests where adequate; prioritize gaps and verified real failure injection over test-count inflation. Preserve bounded retry/cost behavior; no incorrect canonical or knowledge commit.

### 8D — Privacy and authority in local mode
Verify owner isolation, explicit separate learning/use controls, correction authority, prohibited/sensitive knowledge rejection, restore-gate fail-closed behavior, and deletion/revocation preventing local resurfacing. Inspect local copies (DB, checkpoints, logs, Dapr, demo artifacts) sufficiently to avoid falsely claiming complete deletion. Defer cloud provider/backend backup-retention, production IAM, external restore-ledger infrastructure and formal security/compliance certification. Keep those as explicit future gates.

### 8E — Local acceptance and cleanup
Resolve only high-impact proven defects. Record reproducible commands and a concise acceptance matrix: requirement → scenario/evidence → PASS/FAIL/UNPROVEN. Verify CI and local demo. List remaining semantic quality limits, unresolved reservations/billing, and future production rollout controls. Prefer small maintenance cleanup over architecture changes. Do not claim production readiness.

## Working principles
- Real LLM calls where semantic evidence matters; fixed-output testing where resilience/mechanics matter.
- Existing ModelPort, Agent Runtime, knowledge services, and minimal narrative contracts remain authoritative; no extra schema maze, new ranker, embedding stack or mandatory second model critic.
- Current explicit user intent always outranks learned context. Learned narratives never become user-source evidence or world facts.
- Do not presume an amount of inference accuracy from a handful of passing tests.
- No API expenditure without a **new, explicit Phase 8 spending/call authorization**; prior phase approvals do not carry over. Prepare a quantified minimal request and enforce both caps *before* any paid call. Codex may proceed with offline work immediately.
- Codex handles routine implementation/test fixes autonomously, escalates substantial privacy/architectural decisions or budget expansion, and leaves PR open/unmerged.
- Production remains disabled.

## Deliverables
1. Reproducible local demo and smoke evidence.
2. Fresh, independently reviewed semantic acceptance matrix including personalized-vs-neutral comparisons.
3. Focused recovery/security gap closure.
4. Full local/CI verification, measured provider-call and cost accounting if authorized.
5. Final phase report with acceptance decision and separate future-production checklist.
