# Cluster 5 task-purpose correction — executable source review

17 October 2026. Independent reviewer `/root/system_reviewer`; no production
modifications. Reviewed actual LocalKnowledgePrivacy task modes, FeedbackSources
observation/context/context assembly, durable feedback excerpt, separate
FeedbackLearningContext/independent review, KnowledgeLearningExecution checks and
task-output screens against the preceding purpose-correction review.

**Disposition: REVISE for two Major issues.** No Critical finding. The purpose split
itself is implemented appropriately, but inherited-context assembly/dependencies
need correction before claiming the affected behavior safe and backward compatible.

## C5-B2-11 — Major: unconditional context resolution regresses ordinary learning

Evidence: KnowledgeLearningExecution._step assembles `context_refs` from the new
signal plus every current narrative's provenance and invokes `feedback_contexts`
whenever that callback exists, before deciding which learner path applies.
FeedbackSources.learning_contexts calls PostgresLearningEvidence.resolve on the
entire supplied set, then filters returned items to feedback origins. The resolver
requires all supplied excerpts to be present/live/unrevoked. Ordinary narratives
can legitimately outlive the short retained evidence excerpt supporting them;
that existing separation was not changed by Cluster 5 authorization.

Consequence: with Cluster 5 configured, a valid ordinary nonfeedback learning event
can be denied merely because an unrelated current ordinary narrative has an old
expired/missing excerpt. The ordinary LearningSignal shape/hash is unchanged, but
the ordinary execution behavior is not. This also creates an unnecessary full
evidence-resolution dependency for context that will never be used.

Affected: preservation of existing User Understanding; R06/R07/R10; S18/S19 and
accepted independent user-knowledge/evidence lifetime semantics. Resolution: assemble
feedback context only for actual admitted feedback-origin associations; do not
require ordinary inherited evidence bodies to exist simply to filter them out.
Keep ordinary signal evidence validation unchanged. Add a regression with a live
ordinary narrative, expired supporting ordinary excerpt, valid new ordinary event
and feedback configuration enabled; prove the accepted ordinary path remains usable.

## C5-B2-12 — Major: inherited consumed feedback contexts are absent from durable dependencies

Evidence: the new transient context array includes feedback-origin evidence from
current narratives, even when that origin is absent from the new event's evidence.
Migration 0033 `bind_feedback_private_run` still binds knowledge private dependencies
only from the initial Runtime `working_state.evidence_refs`. It runs at initial
run insertion, before current narratives/transient contexts are assembled. No new
reference-only binding for inherited consumed contexts was present in the reviewed
path. A learner can therefore consume an old feedback's original canonical/brief
context while its run has no dependency row for that origin.

Consequence: application pre/post-dispatch checks see the source while current,
but local source expiry/revocation between those checks and the durable operation
write is not covered by the intended SQL late-write/liveness fence for that source.
Existing generic later purge is not an immediate dependency fence. The new full
task context makes correct source provenance particularly important.

Affected: R05/R09/R10, F-02/F-03, S22/S26; private derivation lifecycle and replay.
Resolution: register immutable reference-only dependencies for **every actually
consumed feedback context**, including inherited origins, before model work under
the frozen generation; reuse the existing private dependency/liveness mechanism.
Do not persist the contextual bodies. Validate exact association and protect against
changed rebinding. Test an ordinary/reflective event with feedback-derived current
knowledge but no feedback in the new event refs; revoke/expire the inherited source
at raw-output persistence and prove late output/read/replay denial plus purge.

## Source-level improvements accepted

- Ordinary LearningSignal remains unchanged, avoiding the identified legacy
  `asdict` fingerprint-shape trap.
- Scoped interpretation uses FEEDBACK_OBSERVATION rather than durable-owner
  EXCERPT; learning admission still uses the original separate EXCERPT policy.
- Durable feedback-learning excerpt no longer includes accepted need or published
  brief body. Separate FeedbackLearningContext gives the learner/reviewer labeled
  contextual meaning, with explicit instructions prohibiting promotion into user
  attributes or independent learning evidence.
- Raw feedback/research task output uses a distinct TASK_OUTPUT policy. The old
  EXCERPT/NARRATIVE prompt/version and Agent 1 path remain unchanged. Same excluded
  sensitive/secret categories remain; ordinary public research topics do not become
  private user attributes by subject alone.
- Missing task sanitizer/review methods fail closed via runtime-checkable protocols;
  no raw fallback was found. Context uses content-free privacy verdict caching,
  not a cached task-body copy. Feedback observation caching remains bounded in
  process and original/source access is rechecked before use.
- Raw learner/reviewer dispatch/replay checks rebuild and compare exact contextual
  envelopes; durable request fingerprints bind the opt-in input. This protects
  against silent contextual meaning substitution, subject to the dependency fix.

Actual policy-envelope tests were still being added at review time; no real-model
policy calibration is asserted. The prior independently executed fixture counts
remain enforcement evidence only. Preserve these original findings and request
targeted re-review of substantive fixes, then assess final integration and semantic
evidence at checkpoint 3.
