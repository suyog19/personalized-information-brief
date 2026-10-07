# Intent presentation implementation v0.1

CanonicalIntent remains the only semantic truth. The general defect addressed is
using evidence/history as saved-item copy and formatting revisions through a
different path. Every version now goes through a dedicated presentation capability.
Responsibility #1, its cleanliness rules, and downstream semantics are unchanged.

`application/presentation` owns typed context, candidate, approved representation,
review, ports and service. `FormationProjection.saved` maps the service's output;
the Product API transports it; React renders title, summary, labelled details and
surfaced uncertainties. No presentation package is imported by Agent/core/Runtime.

The service resolves `CanonicalIntentRepository.get_version` with the authenticated
Principal, product conversation, exact canonical version and matching canonical ref
before reading derived state. It does not use `current`, evidence ordering, original
expressions, transcripts or frontend state. Renderer and reviewer receive that
immutable persisted artifact and explicit context only. Context defaults are valid;
the public API exposes no presentation preference input or profile persistence.

Two separate capability adapters use the existing ModelPort and structured output.
The renderer paraphrases accepted meaning; an independent reviewer checks additions,
omissions, strength/polarity, scope, uncertainty, execution claims, internal narration
and context effects. Correctable copy returns REVISE; unfaithful output returns FAIL.
A detected canonical defect never invokes a repair engine. It is recorded as a terminal
presentation failure and publishes the conservative direct-canonical fallback for
that presentation key, so the background reconciler cannot repeatedly spend model
calls on a persistent upstream defect. Regeneration requires explicit derived-state
invalidation, a new canonical version, or a presentation-relevant version change.

Generation is at most render/review/revised-render/final-review: four logical calls,
3072 output tokens per call, 64 KiB request-data limit, 180 seconds per generation.
There are no stylistic or technical retry loops in presentation. ModelPort adapters
retain their existing one-attempt conventions. A technical failure uses fallback.
No user clarification is requested for presentation.

Migration 0006 adds `pii.intent_presentations`. Owner scope and SHA-256 presentation
key form the primary key. `key_metadata` retains canonical ref/version, contract
version, context fingerprint, renderer version and fidelity version. Capability versions include the presentation model provider/model identity. Unrelated
Agent Runtime configuration changes are deliberately excluded so they do not
invalidate otherwise identical presentation copy and trigger paid regeneration. `body` contains typed
approved output or explicitly marked fallback, review and available usage/cost.
The table has no foreign key or cascade capable of deleting canonical state.

Unique, ten-minute fenced leases deduplicate concurrent workers. Publication requires
the current unexpired token and an empty body; first publication is immutable for
that key. New canonical versions/context/capability versions select new keys. No
mutable presentation "head" can override canonical/product version linkage. Deleting
derived rows allows regeneration. A crash during an unfinished provider call can
require another attempt after lease expiry; exactly-once external execution is not
claimed. Completed persisted presentations are reused after process restart.

The existing monolith lifespan adds a presentation reconciliation task separate
from Runtime and removal recovery. Its paginated sweep reconciles canonical
completion and ensures presentation for saved items requested by cache-miss reads.
Historical items are not eagerly generated at startup: an owned read enqueues a
durable demand marker without making a model call. A partial index supports the
pending canonical lookup. Approved or fallback entries leave the pending sweep.
Idle human waits are excluded unless a response command can advance their product
projection; waiting for user input does not become continuous presentation polling.
Canonical acceptance and product linkage are durable before rendering. Pending
presentation uses the existing product `working` view; normal reads never dispatch
generation. Generation failure persists fallback to prevent repeated paid attempts.
During derived-store outages, exact canonical text is an immediate read fallback.

Fallback selects clean canonical subjects/goal directly and formats direct labels
for requirements (including strength, exclusion and conditions), sources,
geography, time, cadence, delivery, lifecycle basis and unresolved targets. It does
not strip phrases, paraphrase, infer, concatenate conversation or repair semantics.
Very large values outside bounded presentation schemas may return unavailable;
canonical truth remains intact. No truncation is used to conceal material meaning.

Presentation events carry refs/versions, latency, fallback status and available
usage/cost. They contain no hidden reasoning or semantic/transcript bodies.

Deterministic fixtures test boundaries and failure control, not model semantic
quality. PostgreSQL/Dapr tests exercise persisted acceptance through Product API;
React/Playwright cover product fields and responsive create/edit/read/remove journeys.
The separately recorded small real-model smoke supplies presentation quality evidence.

Smoke evidence: [intent-presentation-smoke-v0.1.json](intent-presentation-smoke-v0.1.json).
All three cases passed model and manual review: new astronomy, canonical revision 2,
and a historical theatre fixture. Ten successful provider calls cost a calculated
$0.075746 at configured standard prices: four formation calls and six presentation
calls ($0.023). Each case repeated three detail and three list reads with zero
additional calls. Accepted canonical artifacts were byte-equivalent after rendering.
The two presentation schemas were accepted by the real provider. No revision or
fallback was needed. A corrected admission preflight made zero provider calls.

The smoke uses a test-only Principal and direct persisted RuntimeService activities
in an isolated database; real Dapr scheduling and browser journeys are separately
tested. It does not claim a fresh real IAM login or production deployment. The
historical canonical artifact is a frozen trusted acceptance fixture.

Known limits: the initial sweep is serial with batches of 100, so large collections
may take time to backfill; no profile personalization or multilingual UX is added;
failed fallback keys are stable until explicit deletion/version invalidation;
unfinished paid calls may repeat after crash/lease expiry; model fidelity is a
semantic check rather than a proof. No new infrastructure or dependencies are added.
