# Cluster 5 checkpoint 2 — targeted corrections and research integration review

17 October 2026. Independent reviewer `/root/system_reviewer`; production files
unchanged by reviewer. Reviewed the current uncommitted corrections plus research
advisory/independent-review changes, ResearchProgram opt-in, ResearchExecution,
PostgresPersonalResearch, migration 0034, private read gates, and QLT-04 benefit
measurement module. Original increment findings remain preserved separately.

**Disposition: REVISE pending two Major corrections and executable integration
evidence.** No Critical finding. This is not checkpoint 3 or semantic acceptance.
No paid calls or sealed Holdout access by reviewer. Independent local command:
`.venv-ci/Scripts/python.exe -m pytest tests/unit/test_feedback_adaptation.py -q`
returned **21 passed**; these are deterministic controls only.

## Prior findings: source-level correction assessment

| Original ID | Current assessment |
| --- | --- |
| B2-01 application grants | Required existing-role grants added. Restricted-role execution evidence still needed; superuser migration success alone is insufficient. |
| B2-02 effect outcome recovery | Content-free reviewed plans, append-only outcome versions and reconciler now derive learner terminal outcomes without reinterpreting. Substantive source correction; verify duplicate/crash/concurrent reconciliation and dependent transition integration. |
| B2-03 pre-ledger privacy | RevalidatingModel now screens raw interpreter/learner/reviewer outputs before the durable gateway sees them. Substantive source correction; verify poison does not reach ledger/reviewer and financial reservation survives denial. |
| B2-04 current origin access | Trusted source callback now participates in knowledge retrieval/revalidation and inherited learner context. Consumer gap corrected in source; new research private-read gap below remains. |
| B2-05 semantic context | Authorized canonical and original published-brief context added and privacy-minimized. Scope is now resolvable without treating opaque IDs as meaning. Semantic fidelity and context-versus-user-evidence separation remain calibration obligations. |
| B2-06 sweep starvation | Cursor and per-record denial isolation added. Test >20 records and invalid oldest entries without widening production bounds. |

The own feedback retention audit also corrects the earlier purge receipt count
mismatch. Interpreter generation binding addresses deletion privacy but introduces
the separate-purpose regression below.

## C5-B2-07 — Major: interpreter-private liveness imports learning consent eligibility

Migration 0033 now assigns a generation to `feedback-understanding-v0.1` private
dependencies. `feedback_private_live` requires `feedback_origin_live` whenever that
generation is non-null. The latter requires capture learning ON, current learning
ON and unchanged controls revision. `FeedbackExecution.step` invokes that private
liveness check before every interpretation/review dispatch. Consequently scoped
feedback interpretation is denied if feedback was captured with learning OFF,
even when the independent current-task feedback purpose is authorized; turning
learning ON later does not restore ordinary interpretation either.

Affected: R02/R05, F-03, S20/S21 and independent-control semantics. Original capture
may still succeed, but this couples the new current-purpose interpreter to durable
learning permission. Resolve by distinguishing interpreter-purpose dependencies
from learner-purpose dependencies. Generation/cutoff invalidation can protect
personal interpreter derivations without requiring capture-time learning consent.
Only the actual durable-learning effects must require full origin learning
eligibility. Verify interpretation with learning OFF/personalization ON and OFF,
OFF-at-capture/ON-later, no learning dispatch, and unchanged authorized capture.

## C5-B2-08 — Major: raw personalized research reads validate only local SQL state

`PostgresResearchSessions._private_access` checks `personal_research_live` and is
used by runtime_record, events and completion. That predicate validates generation,
consent, programme deadline and local feedback-context predicates, but cannot check
current external origin rights or task IAM. Unlike the model-dispatch path through
PersonalizationPort, these raw private-read paths do not invoke the trusted origin
access adapter. A remote original-source rights withdrawal, before a separate
original-brief read installs any local revocation, can leave personalized strategy,
review or private history readable. Checking the current research run's own sources
does not check the earlier feedback origin's sources.

Affected: R05/R09, S22/S26, F-03 and personal consumption/D1 lifecycle. Resolve via
trusted authorized private-read projection that validates exact binding sources,
task access, restore and current rights before and after release. Keep local SQL
fences as well. Do not expose private dependencies simply because owner identity
matches. Test original-source denial with current-run rights still valid, before
sweep or original-brief read; verify private denial while a separately authorized
source-grounded immutable final brief retains its accepted lifecycle.

## C5-B2-09 — Moderate: measurement validity remains an attested condition, not proven calibration

`BenefitPair` supplies matching/calibration booleans and opaque refs; `measure`
returns measurement PASS for any attributed assessable judgment when both flags
are true. This is a reasonable trusted study-runner seam, but it does not itself
prove calibration, matched opportunity or correctness on harmful/tie comparisons.
`blinded_payload` also preserves supplied output/gate IDs; descriptive IDs can
reveal treatment unless the runner remaps them. No actual calibration cases,
matching adjudication, versioned study runner or frozen matched/longitudinal results
were in the reviewed diff. No new research/measurement-specific test file was
found at review time; existing unit fixtures cannot establish these claims.

Affected: R11, S29/S30/S31/S34, F-06. Preserve BM/BE separation, but require the
planned executable frozen runner/calibration evidence and opaque A/B identity
projection before reporting BM PASS or using this result for acceptance. A correctly
measured tie/harm can pass BM and must not pass BE. No numerical relevance engine
or new acceptance standard is requested.

## C5-B2-10 — Moderate: evidence origin and contextual source text need semantic separation

FeedbackLearning now puts sanitized accepted-need and full published-brief context
inside the same admitted excerpt as the original user feedback. This is useful
context, but prior factual brief content and accepted requirements are not new user
self-disclosure or a durable preference by themselves. The separate original
expression field helps; pin explicit learner/reviewer guidance and calibration that
context resolves referents only and cannot independently establish user attributes
or World truth. Prove local-only instructions do not become permanent preferences
and repeated brief topics do not automatically become explicit personal interests.

## Cross-system observations

The research path preserves CanonicalIntent and existing independent Research,
World and final fidelity/publication boundaries. Advisory context has separate
fingerprint attribution, personal source refs do not enter factual evidence closure,
and programme opt-in preserves legacy serialization. SQL publication fencing binds
the review to the advisory fingerprint and current generation. These are sound
control directions, not semantic proof of no omissions or private leakage.

Private checkpoints currently remove history, objections and candidates. Other
working fields such as World context are intended to remain factual; tests should
verify no personal strategy is copied into any unclassified field, tool receipt,
event projection or historical consumer. The private-state/source-grounded-final
separation stays within existing accepted D1 policy. No change to C4 quarantine or
accepted C1–3 authority was identified in this diff.

Targeted re-review is required for the two Major corrections. Checkpoint 2 closure
also needs actual role/lifecycle/publication/recovery integration tests for the new
research and effect paths. Checkpoint 3, evaluator calibration and real-model
longitudinal evidence remain distinct required gates.
