# Cluster 5 independent engineering review — checkpoint 1

17 October 2026. Reviewer: isolated Codex subagent `/root/system_reviewer`, separate
from implementation; no production files modified. Reviewed actual repository at
base `cfdabd18c0bea2f20885cf0ce2e66cbfbec3cb66` plus the uncommitted minimum design
`cluster5-engineering-design-v0.1.md` and owner decision. This is Gate B design
review, not a repeated Gate A review. The owner-approved scenario artifact and its
historical wording remain unchanged.

## Independent assessment

**REVISE before affected production behavior.** Capability reuse and separation of
feedback, user knowledge, World truth, canonical meaning and publication are sound
directions. No Critical finding. Three Major design gaps remain: source dependency
enforcement, personalized-research data lifecycle, and concrete durable execution
and independent learning review. These are implementation design corrections within
the approved scope, not requests to weaken scenarios or change platform principles.

The review independently read AGENTS/CONTRIBUTING, core and canonical contracts,
current architecture, application/Runtime boundaries, C1/C2 acceptance and final
brief/recurrence contracts, World Knowledge contract, C4 architecture/integration
and obligation semantics, User Understanding/personalization/privacy contracts,
QA standard, accepted C5 specification, and actual feedback, learning, knowledge,
personalization, research and SQL lifecycle paths. No sealed Holdout or paid tools
were accessed. This document does not certify unexecuted semantics or security.

## Findings

### C5-B1-01 — Major: origin liveness needs an enforceable common dependency boundary

Evidence: design integration points 1/4 promise current rights and source lifecycle
revalidation. Existing `PostgresLearningEvidence.append` gives an admitted excerpt
its ordinary lifetime and `resolve` checks only admission revocation and excerpt
expiry. `PostgresUserKnowledgeRepository.accept_batch` checks those same conditions
for proposed evidence refs. Neither resolves a feedback's original brief/task/source
dependencies. The existing generation changes on knowledge/controls management,
not every original brief/source/task change. C4 `attention_live` and purge do not
propagate feedback loss to user knowledge. Merely adding a bridge at admission
therefore creates a time-of-check/time-of-use and reflection/replay hole.

Affected: C5-R05/R09/R10; F-02/F-03; S19/S22/S26; core invariant 17; privacy retention
and minimal Learn contracts. Consequence: admitted feedback can survive removal,
rights withdrawal or expiry and create/re-expose knowledge, even with an unchanged
knowledge generation.

Required resolution: specify one exact feedback origin association and liveness
predicate reused by admission, resolve, every raw model dispatch/retry, learning
commit and reflection. Specify transaction/lock ordering shared with generation,
tracking/lifecycle mutation and expiry evaluation; a preceding async check is not
an atomic commit fence. Bound evidence expiry by every original dependency. Define
logical revocation and existing privileged purge propagation for excerpt, affected
narratives/history, cached/replayed model outputs and in-flight late acknowledgments.
Preserve content-free barriers/accounting and separately authorized original brief
history. Include direct integration negatives bypassing only the application precheck.

### C5-B1-02 — Major: personalized research currently has no defined derived-output lifecycle

Evidence: design point 5 says private derived content uses existing controlled purge.
`ResearchExecution` persists decisions/actions and sends them into independent review;
`ResearchInput` currently has no personalization binding. Research completions,
events, Runtime operation results and historical context are retained on the existing
research lifecycle. Migration 0027's generation-sensitive private purge and late
acknowledgment fence target Attention admissions and its propose/review operations,
not general research operations or research events. Source-grounded immutable final
briefs have the separate accepted C1 history policy. A generic instruction to use
existing purge does not express which of these artifacts becomes personally derived.

Affected: C5-R04/R05/R08/R09; S22/S26/S28/S29; personal consumption contract;
C1 immutable history, C2 historical context and C3 factual knowledge boundaries.
Consequence: deleting a preference could leave its quoted prose or private rationale
in retained research/replay/history, or an overbroad correction could erase valid
immutable factual briefs. Reassessment could also mix a new personal snapshot with
old personal action history while claiming a single consistent context.

Required resolution: enumerate each persistent surface and distinguish private
personal inputs/reasons/reviews from evidence-grounded factual output. Bind private
research operations/events to generation/snapshot and original origin dependencies,
guard reads/replay/late writes, and extend the existing privileged purge narrowly.
Keep personal prose out of World and Composer/final content; preserve independent
research omission review with authorized context. Specify how reassessment discards
or invalidates prior personal reasoning without discarding inspected evidence or
restarting/charging automatically. Conservatively deferring changed preference to
future work is allowed by S28, but revocation/deletion must fence current work.
Demonstrate that publication atomically binds the exact evaluated context, while
already-published factual history follows its accepted separate policy.

### C5-B1-03 — Major: durable composition and independent positive-learning review are unspecified

Evidence: design points 2/3 introduce interpretation and review but name no existing
Runtime execution/composition entry point, persisted operation/dispatch identity,
recovery transitions or authorization/budget interface. Existing
`KnowledgeLearningExecution` delegates to `DurableLearningSemantics` and the existing
learner's `semantic_review` is an integrated result, not an independent model review.
S34 requires independent learning review of the mandatory positive narrative.
Terminal per-effect status alone cannot prevent a duplicate paid dispatch or report
COMMITTED correctly after a crash between knowledge commit and status update.

Affected: C5-R03/R06/R10; S01/S08/S24/S25/S27/S34; Runtime and QA cost contracts.
Consequence: an otherwise sound interpretation module can remain unreachable from
the product, bypass durable accounting, double-dispatch, or falsely count integrated
self-review as the required independent positive-learning evidence.

Required resolution: identify the trusted application-to-existing Runtime path,
opt-in execution/version configuration, immutable input fingerprint and model
operation identities; persist admission before external work. Define stable
per-effect learner event/Runtime IDs and recover knowledge outcomes from existing
authoritative batch receipts before any retry or success acknowledgment. Explain
which review checks interpreter fidelity versus the actual whole learning proposal
and affected narrative set, and how the separately versioned independent learning
review vetoes commit while preserving historical learner behavior. No new agent
framework, autonomous learner or scheduler is needed. Keep all model execution
disabled absent the separately approved financial configuration.

### C5-B1-04 — Moderate: capture generation is not a reusable eligibility generation

Evidence: proposed origin stores captured generation, while every successful learning
batch increments the owner generation. Two eligible independent feedback events
captured at generation N cannot both commit against N. Reusing N forever would
permanently strand the second event; silently substituting current generation could
cross a deletion/correction/consent barrier.

Affected: S21/S24/S28 and R07/R10. Required resolution: distinguish immutable origin
eligibility from per-attempt knowledge snapshot version and deletion/correction
cutoff. On ordinary concurrent learning, reload current authorized narratives and
semantically reconsider only through a separately admitted bounded attempt; never
refresh automatically across a revocation barrier or uncertain charge. Returning a
truthful conflict is safe, but is not evidence of fully functioning concurrent learning.

### C5-B1-05 — Observation: unsupported owner actions can be truthful, but are not execution

The accepted S35 evidence column permits truthful unsupported/clarification status.
Proposed-only cadence, pause/cancel or factual-recheck effects may therefore be
implemented safely without automatically changing accepted C2 controls. Their
receipts must identify the owning supported operation/limitation and must never
state that the schedule, publication, correction or communication changed. A missing
product path for acting on such a proposal remains a documented limitation. Keep
C4 selective-only studies BLOCKED-ON-C4; quarantine refusal is a regression pass,
not an attention-benefit pass.

## Disposition and required re-review

Resolve C5-B1-01 through C5-B1-03 in a concrete design amendment before implementing
those affected behaviors. Targeted review of the amendment is sufficient; no new
Gate A review or trivial edit cycles are requested. Checkpoint 2 must inspect actual
SQL/application/Runtime/provider fences, negative paths and source-to-private-output
purge tests. Checkpoint 3 must challenge evidence coverage and completion claims;
real semantic calibration, DEV IAM journey, BM/BE and owner acceptance remain
separate gates even if all design findings are later resolved.
