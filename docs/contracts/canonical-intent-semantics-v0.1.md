# Canonical Intent Semantic Contract v0.1

**Status:** Shared contract; Formation/Fidelity prompt integration v0.2

**Semantic version:** `v0.1`

**Governing documents:** [Core invariants](../architecture/core-invariants.md),
[Intent Formation Agent contract](intent-formation-agent-v0.1.md),
[Canonical Intent Canonicalization Boundary v0.1](../architecture/canonical-intent-canonicalization-boundary-v0.1.md)

## 1. Boundary and obligations

CanonicalIntent is a **versioned semantic contract**, not merely a JSON structure.
The same definitions govern Responsibility #1's interpretation and proposal,
deterministic canonicalization, and every downstream consumer. Higher-precedence
architecture rules remain authoritative. This document specifies desired behavior;
it does not certify the current Agent's compliance or change evaluator expectations.

```text
User evidence -> #1 + shared semantics -> IntentProposal
              -> deterministic validation -> CanonicalIntent
              -> downstream responsibility + same shared semantics
```

MUST/MUST NOT are obligations; SHOULD is a recommendation; MAY is permission.
The producer MUST preserve supported user meaning, typed semantics, original
evidence references, authority and uncertainty. Fidelity Review MUST check their
agreement. A passing review alone does not make a proposal canonical.
Canonicalization MUST validate the version and applicable deterministic invariants,
preserve meaning, and reject insufficiency rather than repair semantics by guessing.
Authorization, ownership, concurrency and commit remain deterministic domain duties.

Consumers MAY operationalize meaning into queries, plans, matching and ranking.
They MUST NOT reinterpret it to suit capabilities or results. Unsupported or
contradictory semantics require bounded reassessment, not local Intent rewriting.

## 2. Requirement strength and polarity

Each requirement applies to a **relevant satisfaction unit and scope**, established
by its meaning/evidence: an item, collection, source set, or action. A required
source check need not mean every result originates from that source. Consumers
MUST NOT silently change the unit. If it cannot be determined faithfully, reassess.
Eligibility under one requirement does not override any other requirement.

| Strength | Normative definition and producer obligation | Consumer obligation | Positive example | Counterexample |
|---|---|---|---|---|
| REQUIRED | The represented condition MUST hold for the relevant result/action to satisfy the Intent. Producer MUST have evidence of necessity. | Failure MUST disqualify the relevant satisfaction unit when applicable. | “Only show roles paying at least ₹40 lakh”: lower-paying roles fail. | Using the threshold only as a ranking bonus. |
| PREFERRED | Desirable when feasible; absence alone does not invalidate an otherwise valid result. Producer MUST preserve optionality. | MAY rank satisfaction higher; MUST NOT remove a valid result solely for missing this preference. | “I prefer banking roles, but other industries are okay”: other industries stay eligible. | Filtering every non-banking role. |
| ALLOWED | Explicitly permitted/in scope; permission alone implies neither necessity nor preference. Producer MUST distinguish permission from required inclusion. | MUST keep matches eligible under this requirement; MUST NOT force inclusion or rank higher solely for being allowed. | “Do not exclude negative research results”: they may appear. | Requiring at least one negative result, or rewarding it merely for being allowed. |
| EXCLUSIVE | The relevant semantic category restricts valid output to the represented scope/value; alternatives outside that scope fail. Producer MUST identify the restricted category and evidence for exclusivity. | MUST reject outside-scope units; MUST NOT infer mandatory representation of every allowed value. | “Use only official government sources”: unofficial sources fail. | Treating “include the ministry website” as forbidding every other source. |

REQUIRED specifies an obligation; EXCLUSIVE closes a category. “Check the ministry
website” is a required action compatible with other sources. “Use only official
government sources” closes source scope without requiring every government source.
A per-item salary floor can behave like a scope restriction without making these
concepts interchangeable. An empty result does not prove that required acquisition
actions occurred, nor does exclusivity itself require a nonempty result.

INCLUDE means the represented condition contributes positively to eligibility or
selection according to strength. It does not itself mean mandatory inclusion.
EXCLUDE means matching violates an applicable exclusion; whether that violation
disqualifies or expresses a soft avoidance depends on strength. Producers MUST
encode the positive predicate being matched and its disposition without losing
negation. Consumers MUST NOT swap the predicate or disposition.

| Combination | v0.1 interpretation | Example / prohibited interpretation |
|---|---|---|
| REQUIRED + INCLUDE | Satisfaction is mandatory for the relevant unit. | A shopping result must meet the stated price ceiling; merely ranking cheap items higher fails. |
| PREFERRED + INCLUDE | Satisfaction may improve ranking; nonmatches remain eligible. | Prefer direct trains; do not ban transfers. |
| ALLOWED + INCLUDE | Matches remain eligible, without a quota or ranking bonus. | Include used products in the eligible pool; do not require buying used. |
| EXCLUSIVE + INCLUDE | Outside the named category/scope is invalid. | Government-only sources; do not broaden to commercial summaries. |
| REQUIRED + EXCLUDE | Matches are invalid when applicable. | “Skip sponsored events”: a sponsored event fails. |
| PREFERRED + EXCLUDE | Soft avoidance: nonmatches may rank higher, matches remain eligible. | “Prefer to avoid overnight flights, but they are okay”: do not hard-filter them. |
| ALLOWED + EXCLUDE | No normative interpretation in v0.1; requires reassessment. | Permission to omit is not necessarily permission to exclude matching items from eligibility. |
| EXCLUSIVE + EXCLUDE | No normative interpretation in v0.1; requires reassessment. | “Exclude only sponsored events” constrains the exclusion rule, not output eligibility to sponsored events. Do not invent that reading from the enum pair. |

Unqualified hard EXCLUDE is REQUIRED + EXCLUDE. A preference to avoid is explicitly
soft. This strength-dependent distinction resolves the tension between a general
exclusion and soft avoidance; EXCLUDE alone MUST NOT be used as a hard gate.
The current schema accepts all eight pairs. Schema acceptance does not establish
semantic validity. Reject the two undefined pairs at a future canonical boundary;
do not silently rewrite them. This PR leaves existing schema validation unchanged.

## 3. Authority and evidence

Authority describes the basis of interpreted meaning, **not security authorization**,
truth certainty, model confidence, or permission to mutate canonical state.

| Authority | Meaning / producer obligation | Consumer obligation | Example | Counterexample |
|---|---|---|---|---|
| CURRENT_USER | Explicit current natural-language evidence; cite the supporting input. | Preserve it against conflicting earlier/context evidence. | “For this trip, Mumbai” despite a Pune home city. | Substituting the stored home city. |
| CURRENT_STRUCTURED_RESPONSE | Explicit current selection/answer in its supplied question scope; preserve response and candidate provenance. | Treat as current explicit evidence, not merely the authority of the candidate's context origin. | User selects Mumbai from a clarification. | Attributing the user's selection only to Personal State. |
| EARLIER_USER | Earlier explicit conversational evidence still applicable; retain its scope. | Use unless superseded by current evidence; do not resurrect a corrected value. | Earlier “vegetarian” still applies to this restaurant search. | Restoring meat options after an explicit vegetarian correction. |
| EXPLICIT_CONTEXT | Authorized explicit context supports interpretation; cite the context. | Fill genuine gaps only at the supported level; do not override current user meaning. | City context supports city-level local events. | Inferring a precise home neighborhood from a city. |
| INFERRED | A bounded interpretation/hypothesis with evidence, not explicit instruction. | Preserve its inferred status and limitations. | Inferring an explanation goal from “why does this happen?” | Calling an inferred travel budget explicit user instruction. |
| UNRESOLVED | Basis/meaning is not safely determined. | MUST NOT guess or promote it to explicit authority. | An unidentified regulator remains unresolved. | Choosing a familiar regulator. |

Use the Agent contract's practical order:
CURRENT_USER > CURRENT_STRUCTURED_RESPONSE > EARLIER_USER > EXPLICIT_CONTEXT >
INFERRED > UNRESOLVED. Both current forms are explicit user evidence. A resumed
clarification is current evidence; previous turns become earlier evidence. This
ordering is not a mechanical conflict-resolution algorithm: scope, chronology and
explicit correction matter. Conflicts not resolved by that evidence MUST remain
unresolved or return to #1. Equally plausible context MUST NOT be arbitrarily chosen.

A Meaning currently has one authority label and several evidence refs. For a
composite such as “restaurants near my home,” the request may be current user text
while the location is context-derived. Producers SHOULD separate independently
attributable meanings where existing fields permit, cite all material support and
retain residual uncertainty. A single CURRENT_USER label MUST NOT imply the user
explicitly supplied every contextual detail. Consumers MUST inspect supporting
scope/provenance when authority matters; if the composite cannot be distinguished
faithfully, reassess. Per-component authority is a recorded schema limitation.

Evidence refs MUST remain traceable to original expressions/authorized context.
A reference is support attribution, not proof that interpretation is correct.
Normalization MUST NOT replace original evidence, fabricate refs, or strengthen
certainty. Missing optional meaning is neither a default nor automatically a gap.

## 4. Lifecycle

| Lifecycle | Definition / producer obligation | Consumer obligation | Positive example | Counterexample |
|---|---|---|---|---|
| ONE_SHOT | One information task, without an ongoing monitoring obligation; retain basis. | Execute the task without inventing recurrence. | “Find me good Python courses.” | Scheduling weekly course updates. |
| BOUNDED | Ongoing tracking limited by a supported end condition; retain that boundary. | Preserve monitoring and its end; do not infer cadence or an unspecified year/timezone. | “Track developments through the end of December.” | Stopping after one answer, or continuing indefinitely. |
| RECURRING | Ongoing/repeated information need; cadence exists only to the extent supported. | Preserve recurrence; do not assume weekly frequency when none is stated. | “Every week, tell me what changed.” | Producing one final answer and treating the task as fulfilled forever. |
| UNRESOLVED | Lifecycle is not safely determined. | MUST NOT materialize a guessed lifecycle; preserve it or reassess if execution depends on it. | Unclear whether “follow this” asks for an explanation or monitoring. | Defaulting to recurring because monitoring is convenient. |

An explicitly bounded weekly monitor remains BOUNDED with a supported cadence;
it does not lose repetition. A timeframe for information being sought is not
necessarily a monitoring end condition. Lifecycle and cadence are distinct.
Resolved lifecycle MUST retain its basis; inability to schedule belongs to
capability assessment, not to rewriting lifecycle.

## 5. Uncertainty and unresolved meaning

Producer MUST assess impact, not classify by empty fields. Target, reason and
evidence MUST describe what remains unknown. Consumer MUST retain classification,
scope and material uncertainty rather than replacing it with an assumption.

| Class | Definition | Consumer obligation | Positive example | Counterexample |
|---|---|---|---|---|
| BLOCKING | Responsible fulfilment in the affected scope cannot proceed without resolution. | MUST stop affected fulfilment or request reassessment/clarification through an allowed path; MUST NOT silently choose. | Unknown jurisdiction for applicable tax-rule monitoring. | Choosing the user's likely country. |
| MATERIAL_BUT_OPTIONAL | Resolution materially improves usefulness, but responsible progress can preserve the uncertainty. | MAY proceed only while carrying it forward without a hard assumption; SHOULD expose limitations where relevant. | Shopping alternatives with budget unresolved. | Filtering to an invented price cap and dropping the open budget. |
| SAFE_TO_PRESERVE | Uncertainty/breadth can remain without blocking responsible fulfilment. | MAY continue while preserving it; MUST NOT invent specificity. | Global research with no stated subtopic. | Narrowing to one laboratory for convenience. |

Skipping an optional clarification preserves uncertainty; it does not resolve it.
UNRESOLVED authority/lifecycle and uncertainty classification answer different
questions (what is undetermined versus its impact). Neither licenses guessing.
New evidence may support reassessment by #1; downstream consumption alone cannot
erase an unresolved item. Deterministic checks cannot establish semantic adequacy
of a rich-text target or its classification.

## 6. Conditions and expressive text

Requirement.condition modifies **when/how** the requirement applies. It MUST NOT
silently reverse strength or polarity. The producer MUST preserve the exception,
qualifier, scope and evidence. Consumers MUST assess applicability faithfully;
unknown applicability MUST NOT be treated as false merely to bypass a constraint.

“Avoid academic books unless they are very readable” explicitly identifies academic
books and a readability exception. The word “avoid” alone may leave hard-versus-soft
strength uncertain. If evidence supports a hard avoidance, academic books are
REQUIRED + EXCLUDE when the readability exception does not hold. Readable academic
books then remain eligible under this rule, without becoming required or preferred.
If evidence supports soft avoidance, use PREFERRED + EXCLUDE under the same
applicability. If strength cannot be established, preserve/reassess the ambiguity.
“Very readable,” the matching unit and exception assessment remain semantically
difficult; no invented readability score or ontology is authorized. Current
condition Meaning can preserve this text/provenance, but lacks typed exception
operators and applicability states. Later structure requires demonstrated need.

**Structure what downstream consumers must interpret deterministically; preserve
rich text where formalization would distort or prematurely constrain meaning.**
Typed semantics include strength, polarity, lifecycle, authority, uncertainty
class, evidence refs and semantic version. Expressive fields include goal, subject,
condition, reason, unresolved target and clarification rationale. Rich text MUST
NOT override typed semantics: a PREFERRED description cannot become REQUIRED in a
consumer prompt. Conflicting prose and enums require reassessment, not picking the
more convenient representation. Schema-valid text alone does not prove fidelity.

### Semantic value versus interpretation history

**Semantic value fields MUST express the user's intended meaning directly and
MUST NOT contain conversational/process narration.** This applies to every
Meaning.text: goal, subjects, geography, temporal scope, lifecycle basis, cadence,
delivery, requirement/source-requirement meaning and conditions. These fields
represent the information need or world-facing concept, not how it was established.

Confirmation state, clarification history, provenance, authority, reasoning process
and dialogue status belong in evidence refs, authority, conversation/history,
review findings and dedicated metadata. Remaining uncertainty belongs in
unresolved items and appropriate uncertainty structures. Preserve original evidence,
scope, strength, polarity, conditions and qualifications; clean representation
must not remove supported meaning or conceal uncertainty. This is a semantic
representation obligation, not a concision requirement.

For example, a location is `Kyoto`, not `Kyoto, as clarified by the user`; a
cadence is `Monthly`, not `Monthly, after confirmation`; a subject is `Marine
biology`, not `Marine biology, replacing the earlier tentative topic`. Evidence
and authority must still explain the accepted value's basis separately. A request
to track confirmed scientific findings legitimately contains world-facing
confirmation meaning: distinguish the requested concept from dialogue narration,
rather than banning words. Rich qualifications and conditional meaning remain valid.
Explanatory fields such as unresolved reasons and clarification rationales may
explain a gap or decision; they are not semantic values and must not substitute
for missing uncertainty metadata.

Fidelity Review MUST inspect all semantic value fields for conversation-status,
confirmation, provenance and reasoning/process narration. Even when underlying
meaning is correct, contamination requires REVISE with an affected target and
supporting evidence. When evidence already establishes the meaning, repair the
representation without user clarification and preserve evidence/authority/history.
Canonicalization continues to validate and preserve accepted content; it MUST NOT
strip phrases, semantically rewrite text or use deterministic narration blacklists.

## 7. Cross-responsibility invariants

For consumption/canonicalization of the same Intent, a downstream responsibility
MUST NOT silently:

1. Convert ALLOWED to REQUIRED.
2. Convert PREFERRED to REQUIRED.
3. Convert REQUIRED to PREFERRED.
4. Swap INCLUDE and EXCLUDE.
5. Convert positive inclusion into exclusive scope (including REQUIRED to EXCLUSIVE).
6. Convert UNRESOLVED into a guessed value.
7. Swap ONE_SHOT and RECURRING, or discard BOUNDED end semantics.
8. Override current explicit user meaning with weaker conflicting context.
9. Remove material unresolved uncertainty.
10. Invent unsupported entities, scope, thresholds, cadence, authority or other meaning.

Example: a planner may translate a supported salary floor into a query predicate;
it cannot lower the floor because the search returns nothing. A scheduler may
implement weekly checks; it cannot convert weekly monitoring into a single check.
Semantic revisions require attributable evidence, #1 reassessment/Fidelity Review,
and controlled deterministic acceptance/versioning. They are not consumption.

## 8. Reassessment contract

`INTENT_REASSESSMENT_REQUIRED` is a conceptual downstream semantic outcome, distinct
from #1's existing CANNOT_FAITHFULLY_RESOLVE. No orchestration or new Agent decision
is wired in this PR.

```text
downstream detects semantic insufficiency/contradiction
  -> bounded reassessment need
  -> authorized integration routes to Responsibility #1
  -> #1 may reassess/clarify/review/propose
  -> deterministic domain boundary decides acceptance
```

The need MUST identify canonical reference/revision, intent_semantics_version,
affected field/item refs, supporting evidence refs, a bounded reason code and a
concise insufficiency description. It MUST NOT include a silently rewritten Intent
or demand a particular user answer. Suggested reasons:
UNRESOLVED_BLOCKING_SEMANTICS, REPRESENTATION_INSUFFICIENT,
CONTRADICTORY_CANONICAL_CONSTRAINTS, CONDITION_NOT_FAITHFULLY_OPERATIONALIZABLE.
Unsupported versions instead fail the compatibility boundary; infrastructure and
authorization failures remain control outcomes. Integration enforces access,
budgets and continuity; the downstream Agent gains no canonical mutation power.

Zero fulfilment results alone are **not** a reassessment reason. Compatible hard
constraints may have no matches. Preserve those constraints and report availability
or capability limitations. An actual contradiction in the same semantic scope,
such as simultaneously requiring and excluding the same event, is different.

## 9. Machine-readable version and compatibility decision

`pib.core.intent_semantics.INTENT_SEMANTICS_VERSION = "v0.1"` identifies these
definitions independently of schema, prompt, Agent definition, semantic policy
and canonical revision numbers. Shared enums live in that domain module and are
re-exported through the existing Agent models; model-facing shapes are unchanged.

**Chosen boundary for future integration:** one required
`intent_semantics_version` on the semantic handoff envelope accompanying the
IntentProposal and retained on CanonicalIntent. It is domain-controlled version
metadata, not a model-invented value or repeated nested field. The receiving
canonical boundary MUST verify it and record it on acceptance. A canonical receipt's
integer version is not this semantic version. Current code has only CanonicalReceipt,
so this PR does not invent a full CanonicalIntent schema or attach an implicit
default to historical proposals. Existing unversioned artifacts are legacy inputs,
not automatically compliant v0.1 handoffs.

Consumers MUST explicitly support the declared semantic version. Missing/unknown
versions MUST fail compatibility validation, not default to latest. v0.1 supports
exact equality; future compatibility requires an explicit reviewed mapping that
preserves obligations and evidence. Changed normative meaning requires a new
semantic version, even if JSON shape is unchanged. Migration/reassessment MUST
retain history and must not silently relabel prior state or suspended runs.
The bounded version helper enforces exact support; production handoff wiring is
deferred to the canonical boundary implementation.

## 10. Shared prompt integration

This Markdown document is the normative source of truth. A subsequent PR SHOULD
provide a reusable, versioned packaged prompt fragment/module derived from its
definitions, invariants and selected examples/counterexamples. Formation, Fidelity,
future #2 and other consumers MUST include the same approved version, rather than
manually maintaining separate interpretations. Role instructions may explain
producer/consumer tasks but MUST NOT redefine the primitives.

Recommended mechanism: extract explicitly delimited normative sections into a
packaged UTF-8 fragment via a deterministic build step; record semantic version and
source digest, verify generated content against the source in CI, and use one
loader in all prompt composers. Review the selected examples as part of that
version. Record the fragment digest with prompt attribution; reject missing or
mismatched versions. Do not depend on repository docs being present at runtime.
Enum values and deterministic checks must be checked against the approved source
in review/tests; they do not replace rich-text definitions. Section 13 is the reviewed concise projection used by Formation and Fidelity v0.2.
`scripts/generate_semantic_contract.py` extracts it into `pib.core.semantic_contract`;
the packaged manifest records the semantic version, full source digest and fragment
digest using UTF-8 with LF line endings. CI verifies exact extraction and both
digests; runtime verifies fragment/version integrity without reading repository
docs. The loader supplies version/digests in the shared instructions. Future
consumers can use the same loader. Integration changes model instructions and
requires broad real-model DEV/VAL evidence; it does not change these definitions.

## 11. Static WorkingIntent assessment

Evidence: [current models](../../src/pib/agents/intent_formation/models.py),
[model-facing output](../../src/pib/agents/intent_formation/semantic_models.py),
[canonical boundary stub](../../src/pib/core/canonicalization.py),
[evaluation guidance v0.2](../../evals/intent-formation/evaluation-v0.2/guidance-v0.2.md)
and Development partition of corpus v0.2. No Holdout content was inspected.

| Area | Classification | Evidence and consumer caution |
|---|---|---|
| Strength/polarity | REPRESENTABLE_WITH_CAUTION | Requirement has both enums; all Cartesian pairs pass schema validation, including undefined pairs. No explicit satisfaction-unit/category field. |
| Conditions | REPRESENTABLE_WITH_CAUTION | Optional condition Meaning preserves text, authority and refs; no operators/applicability types. Reassess if faithful application is impossible. |
| Composite authority | POTENTIAL_SCHEMA_GAP | Meaning has one authority and multiple refs; cannot attribute each clause/detail separately within a composite. Do not upgrade context-derived detail to explicit user authority. |
| Lifecycle | REPRESENTABLE_WITH_CAUTION | Lifecycle, lifecycle_basis, temporal_scope and cadence exist; resolved lifecycle requires basis, but schema does not enforce bounded end conditions or distinguish requested content time from monitoring time. |
| Uncertainty | REPRESENTABLE | UnresolvedItem has target, classification, reason and refs. Schema expresses all three classes; semantic appropriateness and preservation still require assessment. |
| Source semantics | REPRESENTABLE_WITH_CAUTION | source_requirements reuse Requirement. Required source acquisition, item origin and exclusive source sets rely on text for unit/scope; they are not interchangeable. |
| Unresolved meaning | REPRESENTABLE_WITH_CAUTION | UNRESOLVED authority/lifecycle, optional fields and unresolved_items exist. Free-text targets lack typed links; an absent field is not explicit unresolved semantics. |
| Provenance | REPRESENTABLE_WITH_CAUTION | Resolved Meaning requires refs; proposal has provenance_refs; lifecycle requires basis. Reference existence, original expression retention, per-clause support and authority correctness are not proved by these validators. |
| Semantic handoff version | POTENTIAL_SCHEMA_GAP | VersionEnvelope has schema/semantic_policy attribution but no distinct intent_semantics_version. CanonicalReceipt has no semantic payload. Future handoff must implement section 9. |

No WorkingIntent redesign is proposed. Follow-up discussion should decide whether
evidence justifies typed condition/exception structure, satisfaction-unit scope and
per-component authority. These limitations MUST NOT weaken current obligations.

## 12. Deterministic evidence and next step

`tests/unit/test_intent_semantics.py` tests eligibility/ranking permissions for
already assessed matches, conditional applicability, primitive preservation,
authority precedence, uncertainty retention and exact version support. Helpers
do not match rich text, validate citations semantically, run fulfilment, or replace
Fidelity Review. They are not LLM-quality evidence and are not wired into production
canonicalization yet.

The original contract-only PR deferred prompt integration and DEV/VAL. Formation
and Fidelity v0.2 now share section 13 to address the general **permission versus
obligation** failure class. Its focused smoke and broad DEV/Validation evidence
are recorded separately; preserve Holdout discipline. Do not special-case negative
research results or declare disputed conditional interpretations solved.

## 13. Shared prompt projection v0.1

This concise projection implements sections 1-7 without adding new meanings.
Examples are illustrative, not keyword routing or a completeness checklist.

<!-- intent-semantics-prompt:v0.1:start -->
Interpret all Intent semantics under this shared v0.1 contract. Preserve supported
user meaning, evidence, authority and uncertainty; rich text cannot override typed
semantics. If text and enums conflict, reassess rather than silently reinterpret.

Semantic value fields express the information need directly, never how the
interpretation was reached. All Meaning.text fields (goal, subjects, requirements,
source requirements, conditions, geography, temporal scope, lifecycle basis,
cadence and delivery) MUST NOT contain conversation-status, confirmation,
clarification, provenance or reasoning/process narration. Keep how we know in
supplied evidence refs, authority and conversation/history; keep remaining
uncertainty in unresolved items and appropriate uncertainty structures. Preserve
supported scope, strength, polarity, qualifications and rich conditional meaning;
this is clean semantic representation, not brevity. For example a location is
"Kyoto", not "Kyoto, as clarified by the user"; a cadence is "Monthly", not
"Monthly, after confirmation"; a subject is "Marine biology", not "Marine biology,
replacing the earlier tentative topic". Requested world-facing concepts such as
confirmed scientific findings are legitimate meaning, not dialogue narration.
Gap reasons and clarification rationales may explain unresolved meaning; do not
move such explanations into value fields or erase uncertainty to clean the prose.
Fidelity MUST return REVISE for narration contamination even if meaning is correct;
when evidence establishes the value, no user clarification is needed. Repair before
proposal while retaining evidence, authority and history. Canonicalization validates
and preserves; no phrase stripping, blacklists or deterministic semantic rewriting.

Strength applies to the evidence-supported unit/scope (item, set, source or action):
- REQUIRED: satisfaction is necessary; failure disqualifies that unit when applicable.
- PREFERRED: desirable but optional; may rank matches higher, never exclude an
  otherwise valid nonmatch solely for missing the preference.
- ALLOWED: explicitly eligible/in scope, neither mandatory nor preferred merely
  because permitted; no forced inclusion, quota or ranking bonus.
- EXCLUSIVE: only the stated category/scope is valid; outside scope fails. Required
  inclusion is not exclusivity and exclusivity does not require every permitted value.
INCLUDE is positive eligibility/selection according to strength, not mandatory presence.
EXCLUDE applies avoidance to matching items: REQUIRED + EXCLUDE is a hard exclusion;
PREFERRED + EXCLUDE is soft avoidance and matches remain eligible. ALLOWED + EXCLUDE
and EXCLUSIVE + EXCLUDE have no v0.1 interpretation; reassess instead of inventing one.
A condition changes when/how a requirement applies, not its strength/polarity.
Preserve exception direction; an exception to exclusion creates eligibility, not
mandatory inclusion. Unknown applicability is not permission to ignore a constraint.

Permission language (may, okay, allowed, do not exclude, can include) must be
interpreted in its full evidence context. Permission alone is ALLOWED + INCLUDE,
not REQUIRED + INCLUDE. Preference is PREFERRED; genuine necessity stays REQUIRED;
only-scope restrictions stay EXCLUSIVE. These are semantic distinctions, not a
word-to-enum dictionary. Do not weaken a hard requirement while correcting permission.

Examples/counterexamples:
- Shopping: "Refurbished devices are okay" -> ALLOWED + INCLUDE; do not require one.
- Careers: "Prefer public-sector roles; other employers are fine" -> public-sector
  PREFERRED + INCLUDE, others eligible; do not filter them out.
- Travel: "I need direct flights" -> REQUIRED + INCLUDE; do not make directness optional.
- Regulation: "Use only official government sources" -> EXCLUSIVE + INCLUDE for
  sources; checking one official source does not make unofficial ones eligible.
- Events: "Prefer to avoid crowded venues, but they are okay" -> PREFERRED + EXCLUDE
  crowded venues; a hard ban would distort it. "Exclude sponsored events" is REQUIRED
  + EXCLUDE; a mere ranking penalty would weaken it.

Authority basis: CURRENT_USER > CURRENT_STRUCTURED_RESPONSE > EARLIER_USER >
EXPLICIT_CONTEXT > INFERRED > UNRESOLVED. Current text and structured answers are
explicit user evidence; earlier statements apply until superseded; authorized
context supports gaps, inference remains inference, unresolved stays unresolved.
Scope, chronology and explicit correction matter. Weaker conflicting context cannot
override current explicit meaning. Model confidence creates no authority. One label
on composite meaning does not make context-derived detail explicit user evidence.
Keep original evidence refs and all material supporting bases; do not fabricate support.

Lifecycle: ONE_SHOT is one task without ongoing monitoring; BOUNDED is monitoring
with a supported end condition; RECURRING is an ongoing/repeated need. Preserve
cadence only when supported. UNRESOLVED means not safely determined, not permission
to guess. Information timeframe is not automatically a monitoring end condition.
Uncertainty: BLOCKING stops affected fulfilment or requires allowed reassessment;
MATERIAL_BUT_OPTIONAL permits responsible progress only while preserving the open
meaning; SAFE_TO_PRESERVE permits continuing while carrying uncertainty. Missing
fields alone are not gaps. Do not erase material unresolved items or invent defaults.

No silent reinterpretation: ALLOWED != REQUIRED; PREFERRED != REQUIRED;
REQUIRED cannot be weakened to PREFERRED; INCLUDE != EXCLUSIVE; INCLUDE/EXCLUDE
cannot swap; UNRESOLVED != permission to guess; ONE_SHOT cannot become RECURRING
or vice versa; bounded ends and material uncertainty must survive. Consumers may
operationalize, never rewrite meaning for capability or availability. Zero results
alone are not an Intent defect. Semantic insufficiency needs bounded reassessment
through Responsibility #1, not downstream canonical mutation.
<!-- intent-semantics-prompt:v0.1:end -->
