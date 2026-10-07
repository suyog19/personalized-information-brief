# User-Facing Intent Representation v0.1

**Status:** Accepted architecture baseline  
**Recorded:** 7 October 2026  
**Scope:** Derived presentation of CanonicalIntent for product/UI consumption  
**Implementation contract:** [User-Facing Intent Representation Contract v0.1](../contracts/user-facing-intent-representation-v0.1.md)

## 1. Purpose

Define an explicit boundary between:

- the system's authoritative CanonicalIntent; and
- the representation shown to a person through the Product API/UI.

CanonicalIntent is optimized for semantic correctness, authority, provenance, versioning and downstream machine consumption.

It is not required to be directly suitable as end-user copy.

The user-facing representation exists to make the same accepted meaning easy, natural and intuitive for the user.

## 2. Governing principle

> **CanonicalIntent is authoritative semantic truth.  
> User-Facing Intent Representation is a derived, non-authoritative presentation of that truth.**

The derived representation may improve readability and presentation, but it must not alter meaning.

Conceptually:

~~~text
User conversation
      |
      v
Responsibility #1
      |
      v
CanonicalIntent
(authoritative)
      |
      +---------------------> downstream responsibilities (#2+)
      |
      v
User-Facing Intent Representation
(derived / replaceable)
      |
      v
Product API
      |
      v
UI
~~~

## 3. Separation of concerns

### CanonicalIntent owns

- semantic meaning;
- goal;
- subjects;
- requirements;
- exclusions;
- source semantics;
- geography;
- temporal semantics;
- cadence/lifecycle semantics;
- delivery semantics where applicable;
- unresolved semantic items;
- authority;
- evidence/provenance;
- canonical versioning.

### User-Facing Intent Representation owns

- human-readable title;
- concise natural-language summary;
- readable details;
- optional labels such as "How often" or "Where";
- selective surfacing of unresolved information when useful to the user;
- presentation choices such as wording, ordering and formatting.

It must not become another semantic authority.

## 4. Non-authoritative derived state

A User-Facing Intent Representation:

- MUST be derivable from a specific CanonicalIntent version plus explicitly authorized presentation context;
- MUST retain a reference to the canonical source/version used to generate it internally;
- MUST be safe to discard and regenerate;
- MUST NOT be consumed as authoritative input by Responsibilities #2-#6;
- MUST NOT become evidence;
- MUST NOT replace CanonicalIntent;
- MUST NOT be used to infer that the user explicitly said wording created only for presentation;
- MUST NOT silently add, remove, strengthen or weaken semantic meaning.

If the representation conflicts with CanonicalIntent, CanonicalIntent wins.

## 5. Product boundary

The UI should consume the user-facing representation rather than reconstructing meaning from CanonicalIntent, provenance or conversation history.

Preferred direction:

~~~text
CanonicalIntent
      |
      v
Intent Presentation capability
      |
      v
Product-facing model
      |
      v
Product API
      |
      v
UI
~~~

The frontend should remain a renderer of product-facing meaning.

It should not:

- understand CanonicalIntent structure;
- concatenate provenance;
- interpret requirement strength;
- infer lifecycle;
- synthesize semantic summaries;
- decide how to reconcile conflicting historical expressions.

## 6. Suggested v0.1 representation

The exact implementation type may evolve, but the conceptual model is:

~~~yaml
UserFacingIntent:
  title: string
  summary: string | null
  details:
    - label: string
      value: string
  unresolved_information:
    - string
~~~

Examples may map into the existing Product API fields such as:

- title;
- summary;
- description;
- frequency_label.

The architecture does not require exposing a new public JSON object immediately if the current Product API shape can faithfully carry the projection.

## 7. Example

Canonical meaning:

~~~yaml
goal:
  text: "Track cricket."
subjects:
  - text: "Cricket"
cadence: null
lifecycle: UNRESOLVED
unresolved_items:
  - target: "Whether tracking is one-time or ongoing"
~~~

A suitable user-facing representation might be:

~~~yaml
title: "Cricket"
summary: "Follow information about cricket."
details: []
unresolved_information: []
~~~

The unresolved lifecycle need not automatically be shown merely because it exists.

If later product behavior makes it useful to expose, a representation might say:

~~~yaml
unresolved_information:
  - "You haven't specified whether this should be one-time or ongoing."
~~~

The decision to surface an uncertainty is a presentation/product decision, not a mutation of CanonicalIntent.

## 8. Evidence and conversation history

Conversation evidence and provenance are not ordinary product copy.

Do not use:

~~~text
provenance refs
    ->
join original expressions
    ->
description
~~~

as a general presentation strategy.

Original expressions remain valuable for:

- auditability;
- provenance;
- semantic reassessment;
- debugging/evaluation;
- future "why did you understand this?" experiences.

They are not a substitute for a current-meaning user representation.

## 9. Initial deterministic projection

For v0.1, prefer deterministic projection where it can preserve meaning cleanly.

Examples:

- canonical subject -> title;
- canonical goal -> summary basis;
- geography -> "Where";
- cadence -> "How often";
- temporal scope -> "When";
- explicit source requirement -> an appropriately labelled detail.

The projection may restructure information for readability.

It must not infer absent meaning.

When a useful natural rendering cannot be produced deterministically without semantic interpretation, it is acceptable to show less information rather than guess.

## 10. Future natural-language rendering

Rigid deterministic templates may eventually become insufficient for complex information needs.

A future implementation MAY use a model-based renderer to create more natural user-facing text.

If introduced, that renderer must remain inside the presentation boundary and obey a strict contract:

> **Rephrase accepted meaning; do not reinterpret it.**

A model-based presentation renderer:

- MAY choose wording, language, tone and ordering;
- MAY compress semantically equivalent detail;
- MUST NOT introduce new requirements;
- MUST NOT omit material meaning that the presentation claims to summarize completely;
- MUST NOT strengthen preferences into requirements;
- MUST NOT resolve unresolved meaning;
- MUST NOT change scope;
- MUST NOT mutate CanonicalIntent;
- MUST NOT create evidence;
- MUST be replaceable/regenerable.

Its output remains presentation, not canonical state.

## 11. Presentation Context

The representation capability must allow for future **Presentation Context** without requiring those fields to exist today.

Conceptually:

~~~yaml
PresentationContext:
  language: optional
  locale: optional
  conversational_style: optional
  verbosity: optional
  accessibility_preferences: optional
  reading_level_or_complexity_preference: optional
  channel_or_form_factor: optional
  other authorized presentation preferences: optional
~~~

These are examples of possible future inputs, not fields that must be implemented in v0.1.

### Important rules

1. Presentation Context is separate from CanonicalIntent.
2. Absence of presentation preferences is valid.
3. Presentation preferences may change how meaning is communicated, not what the meaning is.
4. Explicit user content in the current information need outranks presentation preferences if wording/scoping could conflict.
5. Presentation Context must be authorized before use.
6. Inferred presentation preferences, if introduced later, must remain distinguishable from explicit preferences.
7. A presentation preference must never silently become part of the user's information need.

For example:

~~~text
CanonicalIntent:
  subject = Cricket

PresentationContext:
  language = Marathi
~~~

may yield Marathi UI wording while the same CanonicalIntent remains authoritative.

Similarly:

~~~text
conversational_style = concise
~~~

may shorten presentation without dropping material meaning.

## 12. User state and personalization boundary

Future user state may contain many kinds of information.

Not all user state is presentation context.

Keep these concepts separate:

~~~text
Personal semantic context
    -> may influence interpretation only under #1 authority/context rules

Presentation preferences
    -> influence only how accepted meaning is communicated

CanonicalIntent
    -> what the user wants to know
~~~

Do not allow presentation personalization to bypass Responsibility #1 or modify CanonicalIntent.

## 13. Version and regeneration semantics

A representation should be attributable to:

- canonical ref/version;
- representation contract/version;
- presentation-context version or fingerprint where applicable;
- renderer/version if model-based rendering is introduced.

If CanonicalIntent changes, its old representation must not silently be treated as current.

Representations may be generated on read or cached.

If cached, they are derived/cache state and must be invalidated or regenerated when relevant canonical meaning or presentation context changes.

## 14. Persistence and reuse

Because the chosen v0.1 renderer is model-backed, normal Product API reads MUST NOT trigger a fresh model call.

Generate and fidelity-check a representation once for a specific presentation key, then durably reuse it as derived state.

The presentation key must include at least:

- canonical ref/version;
- representation contract/version;
- presentation-context fingerprint;
- renderer version;
- fidelity-check version.

A regenerated representation for the same key may replace cached derived output only under explicit idempotency/version rules; it must never create a competing semantic truth.

Requirements:

- a normal GET/list operation reads an existing representation and incurs no model cost;
- a newly accepted CanonicalIntent version invalidates the prior representation for current display;
- a material Presentation Context change selects/generates a different presentation without changing CanonicalIntent;
- stale presentation must never override newer canonical state;
- deleting presentation state must be harmless because it can be regenerated;
- presentation records must not be promoted into canonical/domain truth or evidence;
- generation failure must not roll back or corrupt an already accepted CanonicalIntent.

The exact storage schema is an implementation decision, but PostgreSQL should be reused rather than introducing another datastore.

## 15. Failure behavior

Failure to create an enhanced user-facing representation must not corrupt or rewrite CanonicalIntent.

Fallback should be conservative.

For example:

- show a safe deterministic title/summary;
- omit optional details;
- return a product-level unavailable error if faithful representation is impossible.

Do not fall back to dumping raw CanonicalIntent JSON or provenance into the normal UI.

## 16. Relationship to Responsibility #1

Responsibility #1 owns formation of the information need.

It should continue to produce semantically clean canonical meaning.

The presentation layer is **not** an excuse to tolerate poor CanonicalIntent quality.

For example, a canonical subject such as:

~~~text
Cricket, confirmed as the subject to track.
~~~

is still a Responsibility #1 semantic-representation defect.

The presentation boundary solves a different problem:

> even a correct CanonicalIntent should not be assumed to be polished user-facing copy.

These concerns are complementary.

## 17. Relationship to Product API

The Product API serves product-facing representations.

It should not expose CanonicalIntent directly.

Existing fields such as:

- title;
- summary;
- description;
- frequency_label

should be produced through this presentation capability.

The Product API remains a transport boundary and should not contain rendering rules itself.

## 18. Suggested source-code direction

When implemented, prefer a logical package such as:

~~~text
src/pib/application/presentation/
    __init__.py
    models.py
    intent.py
~~~

or an equivalent application/product projection package.

The exact package name is less important than the boundary.

It may depend on:

- CanonicalIntent read contracts;
- authorized Presentation Context;
- presentation-owned models.

It must not become a dependency of core semantic responsibilities.

## 19. Testing expectations

Test at least:

- simple one-subject Intent;
- multi-subject Intent;
- requirements/exclusions;
- geography/time/cadence;
- unresolved information;
- initial canonical version;
- later canonical revisions;
- no transcript/provenance leakage;
- no internal terminology;
- no semantic strengthening/weakening;
- missing optional presentation context;
- future mocked language/style context without altering canonical meaning.

If a model renderer is introduced later, add semantic fidelity evaluation specifically for presentation.

## 20. Current projection defect

The current implementation's version-1 behavior that builds description/summary from original conversation expressions conflicts with this boundary.

The correct source for normal user-facing saved-item representation is the current accepted canonical meaning, not its provenance transcript.

That defect should be corrected separately from Responsibility #1 semantic-cleanliness Issue #29.

## 21. Explicitly deferred

v0.1 does not require:

- language preferences;
- conversational-style preferences;
- user-configurable verbosity;
- model-based presentation;
- presentation caching;
- localization infrastructure;
- accessibility personalization beyond the existing UI accessibility baseline.

The architecture must permit these later without pretending they exist now.

## 22. Architecture invariants

1. CanonicalIntent remains authoritative.
2. User-facing representation is derived and replaceable.
3. Presentation never becomes semantic truth or evidence.
4. Downstream responsibilities consume canonical contracts, not presentation.
5. Product/UI consume presentation, not raw semantic/provenance structures.
6. Presentation context affects communication only, never user intent.
7. Missing presentation context is valid.
8. User state must not silently become Intent through the presentation path.
9. Presentation must preserve semantic fidelity.
10. Provenance/history is not ordinary display copy.

## 23. Governing summary

The system should maintain one authoritative understanding of what the user wants and may have many ways to communicate that understanding.

~~~text
CanonicalIntent
      |
      +--> system reasoning / #2+
      |
      +--> English concise presentation
      |
      +--> future Marathi presentation
      |
      +--> future conversational presentation
      |
      +--> future accessibility-adapted presentation
~~~

Different presentations may exist.

The underlying accepted meaning must remain one canonical truth.
