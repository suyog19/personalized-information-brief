# User-Facing Intent Representation Contract v0.1

**Status:** Target implementation contract  
**Recorded:** 7 October 2026  
**Architecture:** [User-Facing Intent Representation v0.1](../architecture/user-facing-intent-representation-v0.1.md)

## 1. Purpose

Define the application-facing contract that converts one accepted CanonicalIntent into a natural, user-friendly representation without changing semantic meaning.

This capability is presentation, not interpretation.

It sits outside Responsibility #1 and outside the UI.

## 2. Input

Conceptually:

~~~yaml
IntentPresentationRequest:
  principal: trusted Principal
  canonical_ref: reference
  canonical_version: positive integer
  presentation_context: PresentationContext
~~~

The service resolves the exact owned CanonicalIntent version from authoritative persistence.

The caller must not provide CanonicalIntent payload text as an untrusted substitute for the stored canonical artifact.

### PresentationContext v0.1

v0.1 has no required personalized fields.

Conceptually:

~~~yaml
PresentationContext:
  language: null
  locale: null
  conversational_style: null
  verbosity: null
  accessibility_preferences: null
  channel_or_form_factor: null
~~~

Absence is valid.

The shape must be extensible without making future preferences part of CanonicalIntent.

## 3. Output

Conceptually:

~~~yaml
UserFacingIntentRepresentation:
  canonical_ref: internal attribution
  canonical_version: internal attribution
  presentation_version: string

  title: string
  summary: string

  details:
    - key: stable presentation key
      label: user-facing label
      value: string

  unresolved_information:
    - string
~~~

The Product API may project this into its existing response shape initially.

Internal attribution fields do not need to be exposed to the browser.

## 4. Semantic obligations

The representation MUST:

1. preserve the accepted CanonicalIntent meaning;
2. use natural language suitable for an ordinary user;
3. avoid internal architecture terminology;
4. avoid transcript/provenance narration as ordinary display content;
5. avoid adding facts, requirements, preferences, scope or certainty;
6. avoid dropping material meaning when the representation claims completeness;
7. preserve REQUIRED/PREFERRED/ALLOWED/EXCLUSIVE distinctions;
8. preserve INCLUDE/EXCLUDE semantics;
9. preserve geography/time/cadence/delivery meaning where surfaced;
10. keep unresolved meaning unresolved;
11. never imply fulfilment/monitoring has started merely because Intent formation completed.

## 5. Renderer

Define a PII-owned port, conceptually:

~~~text
IntentPresentationRendererPort.render(
    canonical_intent,
    presentation_context,
    version_attribution
) -> PresentationCandidate
~~~

The initial adapter may use the existing model provider infrastructure.

The renderer may:

- paraphrase;
- reorder;
- compress;
- choose natural labels;
- choose natural sentence structure.

The renderer may not:

- reinterpret;
- infer absent values;
- resolve uncertainty;
- change requirement strength/polarity;
- invent monitoring state;
- use hidden user context not supplied through authorized PresentationContext.

The renderer output must be structured.

## 6. Fidelity check

A separate presentation fidelity capability must evaluate the candidate against the exact CanonicalIntent.

Conceptually:

~~~text
IntentPresentationFidelityPort.review(
    canonical_intent,
    presentation_context,
    candidate
) -> PresentationFidelityReview
~~~

Conceptual review:

~~~yaml
PresentationFidelityReview:
  status: PASS | REVISE | FAIL
  findings:
    - code
      target
~~~

Minimum checks:

- no unsupported addition;
- no material omission;
- no strength/polarity change;
- no scope change;
- no uncertainty resolution;
- no fabricated fulfilment/monitoring state;
- no internal/provenance narration;
- language/style preferences, if present, affect presentation only.

### REVISE

The capability may perform a bounded renderer revision using the findings.

Do not loop indefinitely.

### FAIL

If faithful model-backed presentation cannot be obtained within the bounded attempt policy, use the conservative fallback defined below.

## 7. Bounded generation

v0.1 should use a small fixed budget.

Recommended maximum:

- initial render: 1 model call;
- fidelity review: 1 model call;
- optional revision after REVISE: 1 render call;
- optional final fidelity review: 1 review call.

Do not perform broad retries for style preference.

Technical retries remain Runtime/model-adapter concerns.

Record usage/cost attribution.

## 8. Durable derived representation

A successfully fidelity-approved representation should be durably reusable.

Define a presentation key from at least:

~~~text
canonical_ref
canonical_version
representation_contract_version
presentation_context_fingerprint
renderer_version
fidelity_version
~~~

Normal Product API GET/list operations MUST use the stored approved representation and MUST NOT trigger a fresh model call.

Generation should occur when:

- a canonical version first needs presentation;
- a relevant PresentationContext changes;
- renderer/fidelity version intentionally invalidates prior derived output.

Presentation persistence is derived state.

It is not evidence or canonical truth.

## 9. Generation timing

For the current product flow, after Responsibility #1 reaches accepted canonical completion:

~~~text
CanonicalIntent accepted
      |
      v
ensure user-facing representation exists
      |
      +--> approved representation -> product SAVED view
      |
      +--> rendering failure -> conservative fallback / bounded product error
~~~

Do not make canonical commit transactional with model rendering.

Canonical acceptance must survive presentation failure.

The service must also support lazy regeneration for historical records that predate this capability.

## 10. Conservative fallback

A fallback must require no model call and must not paraphrase.

It may select/format canonical values conservatively, for example:

- title from clean subject text, otherwise goal text;
- summary from goal text;
- directly labelled geography/cadence/time values;
- omission of optional fields when safe rendering is unclear.

The fallback must never use raw provenance conversation as the normal description.

The fallback exists for availability, not as the preferred UX.

## 11. Existing imperfect canonical text

Presentation does not excuse poor CanonicalIntent quality.

If CanonicalIntent contains conversational narration, Issue #29 remains responsible for correcting Responsibility #1.

The presentation renderer MAY phrase canonical meaning naturally but MUST NOT pretend it has authority to repair ambiguous or materially defective semantics.

When faithful representation is impossible because canonical meaning itself is defective, fail conservatively rather than inventing meaning.

## 12. Ownership and security

- Resolve CanonicalIntent under the authenticated Principal.
- Presentation records must remain owner-scoped.
- PresentationContext must be authorized.
- Do not persist bearer tokens or secrets.
- Cross-user references must fail as absence/denial according to existing product policy.

## 13. Observability

Record bounded events such as:

~~~text
intent.presentation.requested
intent.presentation.rendered
intent.presentation.fidelity_passed
intent.presentation.revised
intent.presentation.fallback_used
intent.presentation.failed
~~~

Include stable refs/versions and cost/latency where available.

Do not record hidden chain-of-thought.

## 14. Application integration

Preferred logical boundary:

~~~text
TrackingService
      |
      v
IntentPresentationService
      |
      +--> CanonicalIntentRepository
      +--> IntentPresentationRepository
      +--> RendererPort
      +--> FidelityPort
~~~

The Product API remains thin.

The UI receives only user-facing representation fields.

Responsibilities #2+ never consume presentation output.

## 15. Initial Product API mapping

For compatibility, v0.1 may map:

~~~text
representation.title   -> title
representation.summary -> description / summary
selected detail        -> frequency_label where applicable
~~~

A later Product API version may expose structured details directly.

Do not force every presentation detail into one paragraph merely to preserve the current API shape.

If the current Product API shape materially limits a good implementation, extend it deliberately and update the product contract/tests.

## 16. Testing

### Deterministic

- presentation key/fingerprint;
- owner/version lookup;
- persistence/reuse;
- stale canonical version invalidation;
- fallback;
- product mapping;
- no provenance transcript leakage.

### Renderer/Fidelity

Use a frozen evaluation set covering:

- simple subject;
- multi-subject;
- requirements and preferences;
- exclusions;
- source semantics;
- geography;
- temporal scope;
- cadence;
- unresolved meaning;
- canonical revisions;
- empty PresentationContext;
- future mocked language/style context.

Check semantic fidelity, not prose similarity.

### End-to-end

Verify:

~~~text
create/edit
 -> canonical acceptance
 -> presentation generation
 -> fidelity approval
 -> Product API
 -> UI
~~~

and confirm subsequent GET/list reads use stored representation without new model calls.

## 17. Explicit non-goals

v0.1 does not implement:

- persisted user language/style preferences;
- multilingual UX;
- automatic style inference;
- arbitrary personalization;
- presentation as input to downstream responsibilities;
- Product feedback learning;
- rewriting historical CanonicalIntent;
- Responsibility #2+.

## 18. Acceptance criteria

1. User-facing saved-item text comes from this capability, not raw provenance concatenation.
2. Model-backed rendering is natural enough for ordinary users.
3. Fidelity prevents material semantic drift.
4. The same canonical version/context reuses a stored approved representation.
5. Normal reads incur zero presentation-model calls.
6. Canonical acceptance survives renderer failure.
7. Fallback is conservative and never transcript-based.
8. Presentation remains non-authoritative and independently regenerable.
9. Future PresentationContext can be added without changing CanonicalIntent.
10. Existing Agent/Runtime/canonicalization boundaries remain intact.
