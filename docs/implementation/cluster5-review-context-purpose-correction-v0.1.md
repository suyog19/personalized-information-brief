# Cluster 5 targeted privacy-purpose correction review

17 October 2026. Independent reviewer `/root/system_reviewer`, no production
modifications. This records the implementing agent's pre-paid discovery and the
independent challenge, preserving the prior fixture-only limitations.

## Actual-policy mismatch

The existing `LocalKnowledgePrivacy` EXCERPT contract explicitly removes task-only
instructions and admits only minimal permissible owner context. The reviewed
FeedbackSources used that method both for scoped task feedback and for the accepted
need/published-brief context. An identity sanitizer fixture cannot establish that
this real policy preserves “shorten this brief” or factual-context meaning. The
old approach also copied the full minimized contextual description into durable
learning evidence alongside the actual feedback. That is unnecessary for the
feedback-observation purpose and weakens the separation noted in B2-10.

## Design disposition

**Proceed with the targeted purpose correction under existing approved scope.**
No new privacy category, consent, retention duration, source right or owner authority
is needed to separately minimize an already authorized task's nonsensitive context.
Keep the existing EXCERPT/NARRATIVE contracts and Agent 1 behavior unchanged.
Missing opt-in policy support must fail closed, with no generic raw fallback.

The proposed split is sound: task-feedback/context minimization can preserve
permitted local requests for interpretation; durable learning evidence contains
only the minimized actual feedback observation and trusted label/scope/origin
metadata; authorized canonical/brief meaning is supplied separately to the learner
and independent reviewer to resolve referents, never as user self-disclosure or
World evidence. The learner still decides whether the observation supports future
understanding; a preserved task-only request does not acquire durable authority.

## Required implementation checks

1. **Preserve historical identity.** LearningSignal is fingerprinted via
   `asdict(signal)` in the existing DurableLearningSemantics path. Adding a default
   context field changes even old unpersonalized fingerprints unless empty new
   fields are excluded by the legacy projection. Version and populate new context
   only on the opt-in path; prove ordinary old operation replay/hash stability.
2. **Bind contextual meaning.** Reassemble authorized exact context for dispatch
   and replay, fingerprint it and preserve the same versioned context through
   independent review. A changed interpretation of “this subject” cannot silently
   reuse the old operation identity or be spliced into an already reviewed result.
   Keep generation/origin/current-rights/expiry checks on every use and commit.
3. **Keep transient input out of durable source evidence.** No full canonical/brief
   body in admitted feedback excerpts, Runtime checkpoints, generic telemetry or
   hidden task-context cache. Existing model private outputs remain governed by
   their admitted dependency/retention policy; provider-transmitted input cannot
   be recalled or represented as universally erased.
4. **Screen task outputs by their purpose.** Current raw feedback/research outputs
   are passed to `permit_narrative`. A whole task-response JSON is not an owner
   narrative candidate. Verify that actual policy modes permit safe nonsensitive
   factual/task responses while rejecting secret/high-risk personal material,
   before durable output write. Do not remove privacy screening to avoid false
   rejection; use an explicit task-content privacy boundary if necessary.
5. **Test actual policy envelopes.** Assert the LocalKnowledgePrivacy mode/prompt
   versions and input classifications for local-only, novel future, factual,
   ambiguous and sensitive feedback/context. Poisoned policy/model output must
   not reach durable excerpts or reviewer input. Then separately calibrate real
   policy/semantic behavior under the governed paid plan; permissive fixture
   policies are enforcement evidence only.

These are bounded implementation corrections, not a new Gate A review or a change
to the accepted scenario expectations. Executable correction and evidence remain
subject to the final independent checkpoint 3 assessment.
