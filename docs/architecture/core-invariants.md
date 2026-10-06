# Core Invariants

**Status:** Canonical bootstrap summary for the new repository  
**Source:** Distilled from the predecessor repository's architecture scope/invariants, domain model, conversation/context/Intent proposal, and later consolidated Core architecture.  
**Purpose:** Preserve only cross-cutting rules that remain valid after the post-evaluation architecture direction. This is not a persistence schema or complete domain model.

## 1. Information need before implementation capability

Canonical Intent represents what the person wants to know.

- Do not weaken, broaden or rewrite an Intent merely because the current implementation cannot fulfil it.
- Capability limitations belong to planning/execution assessment.
- One-shot, bounded and recurring semantics must remain distinct.
- Missing implementation capability does not erase a user requirement.

## 2. Preserve original expression and interpreted meaning

Natural-language user expression is evidence.

- Preserve original wording alongside normalized interpretation.
- Summaries or normalized forms must not silently replace the original basis.
- Interpretation should remain attributable to the supporting turn/context.
- Derived translations, transliterations, transcripts and other transformations retain provenance and must not overwrite the original expression.

## 3. Explicit Intent outranks inherited context

Context may fill genuine gaps but must not override the user's explicit current requirement.

Examples:
- explicit Mumbai scope outranks a Pune home-context entry;
- an explicit source requirement outranks a generic source preference;
- user wording in the current Intent outranks a default.

When equally plausible context conflicts, preserve ambiguity or clarify rather than guessing.

## 4. Contextual resolution requires evidence

Core may resolve generic concepts from conversation, Intent and authorized Personal State only when the basis is sufficient.

- Do not silently manufacture geography, entity identity, timeframe, source or lifecycle.
- Preserve explicit, context-resolved, inferred and unresolved status where material.
- Ask clarification only when unresolved information materially blocks responsible fulfilment.

## 5. Requirement strength and polarity are semantic

Required, preferred and exclusive source/constraint semantics are not interchangeable.

Likewise include/exclude/exception meaning must survive interpretation and planning.

Examples:
- "BookMyShow minimum" means required inclusion, not exclusivity.
- "prefer X" is not "require X".
- "do not exclude negative results" must not become an exclusion.

## 6. Shared truth and personal state remain separate

Learning about a person must not rewrite learning about the world.

- Shared/bounded factual intelligence is established from Evidence.
- Personal relevance/applicability is a scoped derived judgment over shared intelligence plus authorized Personal State.
- User feedback about importance/usefulness does not alter shared factual truth.
- User-specific applicability must not be promoted into shared intelligence.

## 7. Signal is distinct from source material

Source locators, acquired observations, immutable artifacts/content, Evidence and Signals are separate concepts.

- Multiple pages about one development do not automatically mean multiple Signals.
- Multiple pages with common origin do not automatically mean independent Evidence.
- Search/model/tool output is not automatically Evidence.
- New content does not automatically mean new information.

## 8. Evidence and provenance survive downstream

Material factual conclusions remain traceable to their supporting Evidence and source artifacts.

- Do not detach claims from provenance during synthesis or representation.
- Preserve material uncertainty, contradiction and evidence limitations.
- Downstream representation must not strengthen certainty beyond what Evidence supports.

## 9. Information boundary precedes reusable processing

Every acquisition/reusable-intelligence flow operates within an explicit information boundary.

Examples may include:
- public/shared;
- user-private;
- organization-private.

Information must not be silently promoted to a broader boundary.

## 10. Identity and continuity are conservative

Canonical Signal identity and continuity decisions must be auditable and revisable.

- False merges are worse than temporary duplicates.
- New Evidence does not necessarily mean world change.
- Improved knowledge does not necessarily mean world change.
- Corroboration, contradiction, amendment, cancellation, supersession and related occurrence remain distinct.
- Corrections to identity/continuity preserve decision history and Evidence lineage rather than silently rewriting history.

## 11. Temporal truth is explicit

Where relevant, distinguish:
- world/effective/valid time;
- observation time;
- processing time;
- planned/scheduled future state.

A future state superseded before becoming effective must not be represented as if it had historical validity.

## 12. World novelty and user novelty are different

A development may be new in the world but already known to a user.

Likewise an existing Signal may undergo a material state change that is new to the user even though the Signal identity is old.

Exposure should therefore be state/change-aware, not merely URL- or Signal-seen.

## 13. Relevance and communication are different decisions

A Signal can be relevant without being communicated immediately.

- Hard requirements gate; preferences rank.
- Relevant-but-deferred remains relevant.
- Communication disposition and rationale should be traceable.
- Explicit communication obligations cannot be silently defeated by attention optimization.
- Silence is a valid outcome when nothing deserves attention.

## 14. Representation and delivery are downstream concerns

First establish what the information means; then decide how to communicate it.

- Text, audio, chart, timeline, map or another representation may express the same intelligence.
- Delivery channel is separate from Canonical Intent and shared factual intelligence.
- A briefing is one representation/output form, not the architecture's defining information unit.

## 15. Feedback is not preference

Feedback records what the user actually said or did.

A durable Preference/Personal-State change is an interpreted result and must preserve:
- scope;
- authority;
- provenance;
- duration/expiry where applicable;
- reversibility/history.

Explicit instruction outranks inferred behavior. One weak behavioral signal must not masquerade as an explicit durable preference.

## 16. Adaptation is scoped and reversible

Learning may apply to:
- one item;
- one Signal;
- one Intent;
- one domain/context;
- the user more broadly;
- a temporary period.

Ambiguous feedback should produce narrow adaptation or clarification rather than broad durable learning.

Undo/reversal is a new attributable change restoring prior effective state; it does not delete history.

## 17. Canonical state changes are controlled

LLMs may interpret and propose.

Deterministic application logic controls authorization and canonical mutation.

Canonical mutations should support:
- provenance;
- versioning where semantics change;
- idempotent retry;
- safe concurrency;
- preservation of prior history.

Provider/framework objects do not become canonical domain state merely because a specific implementation uses them.

## 18. Personal State remains specific and explainable

Avoid an undifferentiated generic memory blob.

Durable user state should retain the semantic reason it exists: Intent, preference, knowledge/context statement, exposure, feedback, interaction-derived hypothesis, etc.

Inferred hypotheses must remain distinguishable from explicit user statements.

## 19. Evaluation expectations are independent of implementation success

Contracts define desired behavior. Evaluation measures it. Implementation improves against it.

- A failing implementation must not cause automatic weakening of the benchmark.
- A genuine specification/evaluator correction is a separate explicit, versioned decision.
- Hard correctness/governance violations are not averaged away by softer quality scores.

## 20. Provider-bound schemas require two independent validation gates

A model-backed schema is not production-proven until both of these are true:

- repository/domain validation accepts the schema and resulting artifact;
- the configured external provider accepts that exact production schema version through its structured-output boundary.

Local JSON Schema validity does not imply provider compatibility. Provider acceptance evidence is invalidated by a schema change and must be re-established before treating the new version as production-proven.

See `docs/architecture/provider-schema-acceptance.md`.

## 21. Architecture remains capability-led and implementation-independent

These invariants do not select:
- model/provider;
- agent framework;
- orchestration technology;
- database type;
- deployment topology;
- monolith vs services.

Implementation choices are replaceable as long as the observable contracts and invariants remain satisfied.

## Deliberately not carried forward as canonical

The predecessor repository contains richer historical entities and implementation designs. They remain useful reference material but are not automatically canonical here.

In particular this document does **not** freeze:
- the old full domain entity set;
- the old persistence model;
- the old evaluator harness;
- earlier domain-specialization hierarchy;
- old technical service boundaries;
- old implementation roadmap.

Such concepts should be reintroduced only when current contracts, evaluation evidence or implementation needs justify them.
