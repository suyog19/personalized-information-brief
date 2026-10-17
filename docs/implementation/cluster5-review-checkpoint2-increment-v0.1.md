# Cluster 5 independent checkpoint 2 — feedback/learning increment

17 October 2026. Reviewer `/root/system_reviewer`, independent of implementation;
no production modifications. This reviews the uncommitted feedback/learning
increment after checkpoint 1 resolution. Research consumer/measurement work and
integration evidence are still in progress; this is deliberately **not** a final
Cluster 5 review. Original findings below must remain preserved when corrected.

Actual files reviewed: migrations 0032/0033; core feedback; interpretation and
independent-learning skills; application effect projection; feedback source,
learning and Runtime dispatch/execution; product/runtime composition; modified
learning evidence, knowledge commit/list, reflection and knowledge execution;
existing Runtime ledger and privacy/lifecycle contracts/source. Excluded unrelated
pre-existing integrity.json changes. No model/provider/CI calls or Holdout access.

**Current disposition: REVISE.** The boundary direction remains appropriate, but
the following Major findings block the affected increment's completion. Unit
fixtures and successful superuser migrations do not resolve these findings.

## C5-B2-01 — Major: new invoker triggers/tables lack application-role grants

Migrations 0032 and 0033 create origins, evidence associations, reservations and
private dependencies without granting the existing application role access.
`capture_feedback_eligibility` and `bind_feedback_private_run` are invoker functions.
The feedback trigger runs for *all* new feedback, including ordinary legacy capture
with no Cluster 5 execution opt-in. The Runtime trigger similarly queries new tables
for ordinary knowledge-learning runs. Existing migrations explicitly maintain
`pii_app` grants, e.g. 0018/0021/0022/0027. Under that role, capture/reservation/run
creation can now fail with a permission error. A PostgreSQL container migrating and
testing as `postgres` hides the regression. The current disposable DB has no
`pii_app` role, so restricted-role verification is not established.

Affected: R01/R06/R12; S01/S20/S33/S34; platform compatibility. Resolve with the
minimum existing-role access needed by each new invoker path, preserving no new
public/IAM authority, then run the baseline feedback and learning flows under the
actual restricted application role and purge under its existing lifecycle role.

## C5-B2-02 — Major: DISPATCHED and dependency-blocked effects never reconcile

`FeedbackExecution.step` calls `project_effects`, records its initial results, then
returns `semantic_terminal=True`. `FeedbackLearning.consider` normally returns
DISPATCHED before the learner runs. No effect-transition table/reconciler or read
projection subsequently replaces that status with the actual knowledge outcome.
Repeated feedback sweeps call `runtime.start` on the same terminal feedback run;
they do not rerun projection. A sibling dependent on a dispatched learning effect
is permanently BLOCKED_DEPENDENCY even if learning later commits. Persisting the
learner StartRequest is useful recovery, but does not constitute actual per-effect
outcome history or dependency recovery.

Affected: R03/R10; S08/S09/S24/S25, L04. Resolve by deriving and durably recording
per-effect terminal state from authoritative knowledge/Runtime receipts, with
idempotent transitions/recovery and dependency reconsideration. Do not retry paid
operations merely to update status. Prove crash-after-knowledge-commit and mixed
outcomes across process restart. NO_CHANGE may or may not satisfy a dependency;
that relation must be explicit rather than a universal COMMITTED-only assumption.

## C5-B2-03 — Major: raw model results are persisted before privacy rejection

The new feedback-learning branch uses `DurableModelGateway` directly. It persists
the raw LearningResponse before `proposals_from_response` rejects technical
privacy/grounding defects and before `UserUnderstandingService.accept_batch`
performs semantic privacy review. The independent review can receive proposed
sensitive material before the latter check. `understand_feedback` similarly tests
interpretation privacy only after the gateway has persisted it. This regresses the
existing `DurableLearningSemantics` boundary, which privacy-screens proposed
narratives before its durable result ledger. A denied semantic narrative can
therefore remain in a live private operation body; no generation change necessarily
occurs to trigger purge. Prompt instructions are not an enforcement boundary.

Affected: R05; S07/S22/S23/S27; privacy/minimization contracts. Resolve with a
caller-owned response privacy/grounding gate *beneath* the durable result write,
covering interpreter, learner and reviewer output surfaces. Preserve known usage
and reservation status on rejection; avoid copying rejected prose into error text,
logs, request snapshots or subsequent reviewer inputs. Add poisoned model-result
fixtures that inspect the persisted ledger, not just the final knowledge store.

## C5-B2-04 — Major: current source rights are not revalidated on learned-context use

`PostgresUserKnowledgeRepository.list_active` and `context_still_current` use SQL
`feedback_context_live`, which checks retained local associations/deadlines. External
brief/source-rights and task IAM are checked in `FeedbackSources.load`, but the
existing `AuthorizedPersonalization` retrieval/revalidation path does not call it
for learned-origin dependencies. Revoking an original source's external rights,
without an already-installed local final-brief revocation, can therefore leave the
narrative available for personalized model dispatch. The learner's per-dispatch
check also validates only current signal evidence, not necessarily inherited refs
in current narratives being refined/merged.

Affected: R05/R08/R09; S13/S22/S26/S28; F-02/F-03 and personalization consumption.
Resolve through a trusted dependency-aware current-rights adapter at use and raw
dispatch/replay, including inherited narrative provenance, in addition to local
transaction fences. No assumption of atomic external policy notification is
required, but a current authorized read must actually consult existing rights
ports. This may be addressed with the in-progress research consumer; until then
the affected integration is incomplete.

## C5-B2-05 — Moderate: scoped meaning lacks contextual input

Interpretation receives only the AttentionFeedback expression/label/scope/opaque
brief ID. The learner receives a JSON excerpt with those same fields. Neither sees
the authorized brief's subject, canonical task meaning or relevant historical
content. `FeedbackLearning.consider` also drops the reviewed effect's scope and
rationale, instead reconsidering the whole original feedback independently. For
“For future reports on this subject…” no model input establishes what “this subject”
means. Safe abstention remains preferable to guessing, but it does not establish
context-aware feedback learning across the required scenario families.

Affected: R02/R06/R07; S03/S08/S11/S15/S18/S34. Add bounded authorized contextual
meaning with exact lineage and lifecycle, keeping original observation separate
from the interpreter's proposed conclusion. Alternatively explicitly mark affected
variants incomplete; do not claim scope fidelity from correct opaque IDs alone.

## C5-B2-06 — Moderate: bounded sweep repeatedly selects the same oldest records

`FeedbackDispatcher.sweep` always selects the oldest 20 origin rows with no cursor
or exclusion of terminally dispatched/completed feedback. Once 20 remain live,
later feedback is never considered even when a new approved programme permits it.
An invalid first row also aborts the loop, so one unavailable origin can starve
unrelated eligible feedback for that owner. This is a general liveness defect, not
permission to increase queue limits or delete historical records.

Affected: R10, repeated longitudinal use and S24/S27. Reuse bounded cursor/terminal
reconciliation patterns; isolate per-record failures and preserve evidence/status.
Test >20 retained entries and an unavailable oldest record without broadening the
production bound.

## Additional verification cautions

The new purge wrapper adds `total` to the inner result but relies on the inner
retention audit for idempotency; the stored count does not include that extra count,
so identical purge replay can report a different number. Preserve a truthful stable
receipt when extending the wrapper. Also, new private feedback-understanding runs
bind generation NULL; explicitly justify whether their interpreted preference prose
remains a separately authorized feedback-purpose artifact after knowledge deletion,
or bind/purge it as a personal derivation. Retained original feedback and private
interpreted learning outcomes have distinct purposes.

The review has not yet run integration tests. Parent-reported unit passes establish
fixture controls only. Targeted re-review of substantive corrections is required;
the full checkpoint 2 still needs the actual research/measurement diff and affected
cross-cluster execution paths.
