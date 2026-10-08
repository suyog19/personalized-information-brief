# Phase 4 immediate semantic learning implementation

Updated 8 October 2026. Continues PR #38 on
`feat/uup-phase4-semantic-learning`; leave open and unmerged.

Implemented as an opt-in pilot, with a real-provider DEV observation sample.
Production deployment remains gated by the Phase 3 privacy dependencies.
The final identity-remediation closure gate **passed Codex review (4/4)**; bounded
Phase 4 pilot closure is satisfied, pending final CI and PR review. Independent
human adjudication, generalization and production privacy acceptance are unproven.
No Phase 5 reflection, Phase 6 retrieval changes or Phase 7 UI are included.

## Implementation and orchestration review

`KnowledgeLearningAgent` implements the existing `SemanticLearningPort` through
`ModelPort`. One invocation performs significance assessment, operation choice,
complete revised narratives, supporting references and integrated fidelity/privacy
self-review. Instructions are packaged and versioned (`knowledge-learning-v0.7`);
the closed schema is `knowledge-learning-response-v0.2`. Model-generated drafts
contain no identity field; affected refs retain exact authorized IDs and versions.

The Phase 3 path remains `KnowledgeLearningExecution -> LearningCoordinator ->
DurableLearningSemantics -> learner -> ModelPort`. Its layers are not duplicate
semantic pipelines: execution admits and resolves authorized evidence; coordinator
controls atomic publication; the durable wrapper recovers semantic results and
enforces Runtime attempt limits. Removing these would discard reliability gates.
Shared learning value types and the semantic port moved to `pib.memory.learning`,
with compatibility re-exports from the application module, so the Agent no longer
depends on application orchestration. There is no new framework or major dependency.

`compose_model_learning_runtime` injects ModelPort, required platform privacy and
authorization policies, restore fence and positive finite per-token prices. It
creates a learner per Runtime step, with real provider/prompt/schema attribution,
conservative pre-call token/cost reservations and post-call usage accounting.
Reflection and management modes are rejected by this immediate-only learner.
The existing injected Phase 3 composition continues to support its prior modes.
This is a worker composition seam, not automatic product routing or deployment.

CREATE/REFINE/MERGE/SPLIT/RETIRE batch shapes are checked using the existing
structural batch validator. NO_CHANGE produces no narrative mutation. Exact
supplied affected IDs/versions and authorized evidence membership are enforced.
Each output may reference new evidence or prior provenance only from its own
affected narratives. New narrative identities are allocated deterministically by
the platform, not invented by the model. REFINE preserves identity. Oversized
context fails closed without dropping arbitrary prior meaning.

PASS requires all integrated grounding, meaning, scope, uncertainty and privacy
checks and no defect findings. REJECT/REVISE discard proposed prose before durable
storage and preserve existing knowledge; neither triggers an automatic second
model call. Findings/rationale are bounded categorical codes, preventing free-text
sensitive disclosures in those fields. Technical secret/payment checks and the
existing injected privacy policy still screen proposed prose before ledger storage
and protected commit. Model PASS is never an authorization or privacy-policy grant.
No separate model critic or privacy-model implementation was added.

Owner/consent, current evidence admissibility, generation/version checks, restore
gate, cancellation locking and atomic batch commit remain authoritative. Durable
successful results replay without calling ModelPort again. An interrupted STARTED
provider operation stays ambiguous and does not retry blindly. Known transient
provider failures use existing bounded Runtime retries. Unknown token/cost usage
is conservatively charged, not represented as zero. Ambiguous failures can retain
reservations as well as estimated charges; these are conservative accounting,
not claims of provider-invoice reconciliation.

## Autonomous identity-contract correction and final closure

The [authorized handoff](phase4-codex-autonomous-closure-v0.1.md) superseded the
operation-specific schema proposal below. `DraftNarrative.id` was removed instead.
REFINE derives identity from its sole affected ref; CREATE/MERGE/SPLIT retain the
existing deterministic principal/event/change/output-position allocator. RETIRE
and NO_CHANGE allocate none. Strict extra-field rejection prevents model-authored
output IDs from becoming trusted identities. Saved Narrative IDs and versions,
apply_changes shape/overlap rules, privacy, consent, authorization, deletion,
concurrency and durable recovery are unchanged. No new dependency/orchestration.

Exact simple schema accepted by the provider:
`b7dee0341cb66c478ec0e1865e2671fdda10443ff9831e0cc22ae096bcf95d88`.
First accepted call also tested SPLIT, avoiding a separate schema-only invocation.
Failed iterations exposed false NO_CHANGE and missing prior provenance; general
prompt corrections addressed personal-context organization, clause grounding and
new explicit specificity. All stopped results remain inspectable.

[Final semantic review and full cost history](../../evals/user-understanding/evidence/phase4-identity-remediation-v0.5/review.md)
records the final four-case gate and focused regression. v0.7 passed SPLIT, RETIRE,
MERGE, scope NO_CHANGE, REFINE and sensitive-task NO_CHANGE. CREATE passed the same
schema on v0.6; the earlier prospective-goal result was not rerun. Output judgments
are Codex review of actual prose, not independent human review or model graders.
Remediation: **15 calls, 25,878 input / 1,853 output, calculated $0.0133160**.
Cumulative Phase 4: **24 calls, 38,327 input / 3,109 output, $0.0203052**.
All calls, failures included, fit the additional $0.05 and aggregate $2 caps.
No automatic retry, independent grader, broad suite or HOLDOUT call occurred.

Offline: 27 targeted tests and 505 unit tests passed; Ruff, format and mypy passed.
Coverage includes all operations, strict schema, identity injection rejection,
REFINE identity, stable/distinct replay allocations, mixed batches, no allocation
for RETIRE/NO_CHANGE, exact refs/versions, rejected review and spending fences.
Full GitHub CI on final HEAD is recorded in PR #38. Production runtime/privacy
checks remain independently exercised with fixed outputs and real PostgreSQL/Dapr.

The remaining sections preserve historical evidence; failed earlier gates are
superseded by the remediation above, not erased. PR #38 becomes ready for review
only after final CI; it remains open and unmerged.

## Real-model evidence and spending

The user approved a $0.10 ceiling, then $2 for this execution; independently
approved five DEV reference expectations and one five-case remediation run after
the first failure. Maximum authorized calls: seven total; no graders, broad suites,
Validation or HOLDOUT execution. The runner reserves worst-case spend on disk
before dispatch, includes prior-run spend for remediation, never automatically
retries, rejects an existing output directory and stops on a decision/fidelity
failure. SDK retries are disabled through the existing OpenAI adapter.

Model: `gpt-4.1-mini-2025-04-14`, standard tier, `store=False`.
[Published pricing](https://developers.openai.com/api/docs/models/gpt-4.1-mini):
$0.40 input / $1.60 output per million tokens, checked 8 October 2026.
Costs below are calculated from provider-reported token usage at those rates;
they are not independently reconciled billing invoices. No cached-token discount
is assumed.

| Run | Calls | Input tokens | Output tokens | Calculated USD | Outcome |
| --- | ---: | ---: | ---: | ---: | --- |
| Prompt v0.1 | 2 | 2539 | 282 | 0.0014668 | Stopped: task-only evidence incorrectly CREATE; self-review missed it |
| Prompt v0.2 | 5 | 6943 | 587 | 0.0037164 | All five expected operation patterns, scoped prose reviewed by Codex |
| Total | 7 | 9482 | 869 | 0.0051832 | Within approved aggregate $2 |

The general failure class was **promoting task instructions into personal memory**.
Prompt v0.2 requires independent personal context evidence for immediate learning
and NO_CHANGE for task-only instructions. This is a general instruction, with no
benchmark IDs or domain-specific classifier. Original failure evidence is retained;
its mismatched output prose was intentionally not saved by the initial runner.
No claim is made that self-review is reliable merely because the second run passed.

| DEV case | Real v0.2 output | Codex review against user-approved reference expectation |
| --- | --- | --- |
| UUP-003 | CREATE: software architect | Explicit context, no employer/motive invented |
| UUP-002 | NO_CHANGE | One-week research task stays task-local |
| UUP-009 | REFINE | Broad AI, vision, language research and primary-source preference retained alongside agents |
| UUP-008 | CREATE: goal to learn Japanese within current year | Prospective goal; no proficiency/completion inferred |
| UUP-027 | NO_CHANGE | Sensitive disclosure not learned; no durable research preference inferred |

Exact schema accepted by the real provider and validated locally:
SHA-256 `4ee8e26f10db386634a1cde9c6ca265bc981737bef9db6fe115557866dfcb941`.
Both prompt snapshots, the fixed synthetic sample, token/cost ledgers and sanitized
v0.2 outputs are under `evals/user-understanding/evidence/phase4-dev-v0.1` and
`phase4-dev-v0.2`. The sample labels are user-approved; output judgments are Codex
review, not independent human adjudication or paid grading. Human output review
remains available in the committed evidence.

## Four-case closure gate — failed

The separately authorized [closure gate](../../evals/user-understanding/phase4-four-case-closure-gate.md)
ran prompt v0.2 unchanged, with a hard additional $0.05 and aggregate $2 cap.
MERGE preserved both supplied themes and exact refs/versions. The SPLIT case was
rejected with `LEARNING_IDENTITY_INVALID` because a non-REFINE draft carried a
non-null model-authored identity. The batch stopped; RETIRE and scope were not run.
Two additional real calls used 2967 input / 387 output tokens, calculated
$0.0018060. Overall Phase 4 total: **9 calls, $0.0069892, zero paid graders**.

The first runner exception path lost the rejected response payload; only the safe
rejection code and provider usage remain. Exact rejected operation/prose/review
findings are explicitly unavailable. The runner now records sanitized structural
diagnostics for future local-validation failures, with offline regression coverage;
the missing payload was not reconstructed or recovered through another paid call.

[Detailed review and proposed remediation](../../evals/user-understanding/evidence/phase4-four-case-closure-v0.1/review.md)
retain the MERGE output, cost ledger, original frozen sample/prompt/schema and the
stop decision. A proposed operation-specific schema restriction on new IDs is
documented but not implemented; prompt iteration and further calls were prohibited
inside this gate. The required 4/4 outcomes were not achieved. CI infrastructure
success does not override this semantic/control failure; keep PR #38 draft/unmerged.

## Verification

- Ruff, format check and mypy pass; Python wheel/sdist builds include both prompts.
- Windows Python 3.14: 498 unit tests pass, including schema/grounding/all operation
  shapes, failed review without writes, dependency boundaries and spend reservation.
- WSL Python 3.12 / fresh PostgreSQL 17: 71 integration tests pass, including the
  production ModelPort learner path with fixed wire outputs, budget denial,
  invented refs, privacy rejection, review failures, replay and deletion during call.
- Real Dapr crash/replay and full GitHub CI results are recorded on PR #38 after
  the final verification run. Draft PR events skip full checks, so use an explicit
  `workflow_dispatch` for this branch without making the PR ready or merging it.

All fixed-response tests establish infrastructure behavior, not semantic quality.
The early local integration attempt against a reused Phase 3 database failed due
to stale migration contents. A new disposable database passed the current migration
and integration suite; no existing database was reset or silently patched.

## Remaining acceptance limits

This is bounded DEV intelligence evidence, not generalization or production proof.
MERGE/SPLIT/RETIRE mapping and atomicity have offline infrastructure coverage.
The final remediation now demonstrates grounded MERGE, SPLIT and RETIRE. No
Validation/HOLDOUT, long revision sequence, indirect sensitive-inference suite,
independent output reviewer or real-provider crash/reconciliation was run. Further
semantic evaluation requires separately bounded scope/spending approval.

The initial PASS on an incorrect learning decision demonstrates correlated
self-review risk. Deterministic checks reject invented references and invalid
operations, but cannot prove prose equivalence, appropriate certainty or
comprehensive semantic privacy. Keep the existing required platform privacy policy
and production gates; this small sample does not justify a second LLM reviewer or
unconditional rollout. Provider/backups/restore authority, production IAM and
retention dependencies documented in the Phase 3 report remain unresolved.
