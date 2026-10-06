# Canonical Intent Canonicalization Boundary v0.1

**Status:** Target architecture contract  
**Responsibility:** Responsibility #1 deterministic completion boundary  
**Recorded:** 6 October 2026  
**Depends on:** [Intent Formation Agent Contract v0.1](../contracts/intent-formation-agent-v0.1.md), [Canonical Intent Semantic Contract v0.1](../contracts/canonical-intent-semantics-v0.1.md)

## 1. Purpose

This document defines the deterministic boundary that accepts or rejects an `IntentProposal` and, on acceptance, commits a versioned `CanonicalIntent`.

The boundary exists because the Intent Formation Agent owns semantic interpretation, but it must not own canonical state mutation.

> **The Agent proposes meaning. Canonicalization validates and commits meaning. Canonicalization does not reinterpret meaning.**

The canonicalizer must never decide whether a user's phrase semantically means `PREFERRED`, `REQUIRED`, `ALLOWED`, `BLOCKING`, or another semantic value. Those judgments belong to Responsibility #1 semantic reasoning and Fidelity Review.

The canonicalizer instead enforces deterministic trust, compatibility, authority, consistency, concurrency and persistence rules.

## 2. Boundary

Conceptually:

```text
IntentProposal
    ↓
contract/version validation
    ↓
proposal consistency validation
    ↓
deterministic semantic-invariant validation
    ↓
evidence/provenance validation
    ↓
authorization/ownership validation
    ↓
version/concurrency validation
    ↓
idempotent atomic commit
    ↓
CanonicalIntent + CanonicalReceipt
```

A canonicalization rejection is not permission for the Agent or integration layer to silently rewrite the proposal until it passes.

If a rejection exposes a semantic insufficiency, Responsibility #1 must explicitly reassess it using attributable evidence and the normal Fidelity Review path.

## 3. Inputs

A logical canonicalization request is conceptually equivalent to:

```yaml
CanonicalizationRequest:
  operation_ref: stable logical operation reference
  idempotency_key: stable logical commit key
  principal: trusted authenticated principal
  conversation_id: stable conversation reference
  proposal: IntentProposal
  intent_semantics_version: string
  expected_current_version: integer | null
  version_attribution:
    agent_contract_version: string
    schema_version: string
    semantic_policy_version: string
```

Normative rules:

1. `principal` is trusted runtime/domain input and is never model-generated.
2. `intent_semantics_version` is domain-controlled metadata, not inferred from proposal text.
3. `expected_current_version` is supplied by the integration/domain flow and is used for optimistic concurrency control.
4. `idempotency_key` identifies one logical canonicalization operation.
5. Natural-language evidence is never trusted identity or authorization evidence.

## 4. CanonicalIntent

`CanonicalIntent` is the accepted, versioned semantic state for Responsibility #1.

It should conceptually contain:

```yaml
CanonicalIntent:
  canonical_ref: stable reference
  version: positive integer
  conversation_id: reference
  intent_semantics_version: string
  semantic_payload:
    goal: ...
    subjects: ...
    requirements: ...
    source_requirements: ...
    geography: ...
    temporal_scope: ...
    lifecycle: ...
    lifecycle_basis: ...
    cadence: ...
    delivery: ...
    unresolved_items: ...
  provenance_refs: [reference]
  formation_attribution:
    agent_definition_version: string
    agent_contract_version: string
    prompt_version: string
    schema_version: string
    semantic_policy_version: string
    proposal_revision: integer
    fidelity_reviewed_revision: integer
  committed_by:
    user_id: trusted identifier
    tenant_id: trusted identifier | null
  operation_ref: reference
```

The exact storage schema may evolve, but the semantic obligations in this document are normative.

Canonical state must not contain transient Agent execution mechanics such as:

- model call traces;
- capability-feedback history;
- retry counters;
- workflow checkpoint internals;
- prompt payloads;
- hidden reasoning;
- temporary context-search state.

Those belong to Agent Working State, Runtime state or observability.

## 5. Immutability and versioning

A committed CanonicalIntent version is immutable.

A revision creates a new version:

```text
CanonicalIntent v1
    ↓
new attributable user/context evidence
    ↓
new IntentProposal
    ↓
canonicalization
    ↓
CanonicalIntent v2
```

Do not mutate v1 in place.

This supports:

- auditability;
- replay;
- stale-write protection;
- downstream consistency;
- reassessment;
- historical comparison;
- recovery after duplicate or lost acknowledgements.

## 6. Validation stages

### 6.1 Contract and semantic-version validation

Canonicalization MUST establish that it knows how to interpret the proposal.

At minimum verify:

- supported Intent semantic-contract version;
- supported proposal/schema version;
- supported Agent contract version where required;
- required version metadata is present and internally consistent.

Unknown or missing semantic versions MUST fail compatibility validation.

Do not default an unversioned artifact to the latest semantics.

A changed normative semantic meaning requires an explicit versioned compatibility decision.

### 6.2 Proposal consistency validation

Revalidate `IntentProposal` at the trust boundary even if the Agent already validated it locally.

At minimum:

- proposal validates against its PII-owned schema;
- Fidelity Review status is `PASS`;
- Fidelity Review covers the exact semantic-payload revision;
- proposal semantic payload matches the reviewed payload;
- proposal provenance references are well-formed;
- proposal attribution is present;
- model output does not contain canonical identity/receipt fields that only deterministic integration may create.

Local Agent validation is defense in depth. It does not replace boundary validation.

### 6.3 Deterministic semantic-invariant validation

Canonicalization enforces only semantic rules that are deterministic from the typed representation and the shared semantic contract.

It MUST NOT reinterpret natural language.

Examples of deterministic v0.1 checks include:

- reject undefined strength/polarity combinations:
  - `ALLOWED + EXCLUDE`
  - `EXCLUSIVE + EXCLUDE`
- resolved lifecycle requires a valid lifecycle basis;
- typed enum values must be supported by the declared semantic version;
- no material `BLOCKING` unresolved item may be accepted as a completed CanonicalIntent;
- required structural provenance relationships must be present;
- a proposal must not claim incompatible canonical/semantic versions.

`MATERIAL_BUT_OPTIONAL` and `SAFE_TO_PRESERVE` unresolved items MAY remain canonical when all other requirements are satisfied.

Canonicalization MUST NOT determine whether a phrase such as "quiet", "prefer", or "near home" was semantically classified correctly. That remains Agent/Fidelity/evaluation responsibility.

### 6.4 Evidence and provenance validation

Every material referenced evidence item MUST be deterministically resolvable and accessible.

At minimum verify:

- each referenced evidence record exists;
- the evidence belongs to the expected conversation/user scope;
- the authenticated principal is authorized to access it;
- reference type/kind is allowed at this boundary;
- references are immutable/stable enough for canonical attribution;
- no capability-feedback reference is used as user/world semantic evidence or CanonicalIntent provenance;
- proposal-level provenance covers the material semantic references required by the payload.

Evidence existence does not prove semantic entailment.

The canonicalizer checks:

> "Does this referenced evidence exist, belong to the allowed scope and support the claimed source/authority class structurally?"

It does not answer:

> "Did this sentence really mean PREFERRED rather than REQUIRED?"

### 6.5 Semantic authority validation

Semantic authority is distinct from security authorization.

Deterministic checks MAY enforce rules that can be established from typed authority and evidence metadata, for example:

- `CURRENT_USER` requires current-user evidence;
- `CURRENT_STRUCTURED_RESPONSE` requires an attributable current structured user response;
- `EXPLICIT_CONTEXT` requires authorized context evidence;
- weaker context must not be represented as a current explicit-user source where the evidence metadata proves otherwise;
- `UNRESOLVED` must not be represented as resolved source authority.

The current one-authority-per-`Meaning` representation has a known composite-authority limitation. Canonicalization must not invent per-component authority that the schema cannot represent.

Where complete mixed-source provenance is preserved but one composite authority enum is coarse, treat the representation according to the versioned semantic/authority policy; do not manufacture evidence loss.

### 6.6 Security authorization and ownership

The boundary MUST independently enforce authenticated access.

At minimum:

- principal may create/update CanonicalIntent for the conversation/resource;
- referenced conversation/evidence is within the principal's authorized scope;
- tenant boundaries are preserved where applicable;
- ownership checks use trusted identifiers, never model output.

Semantic `Authority.CURRENT_USER` does not grant security authorization.

Security authorization decisions should be attributable to policy version/reason codes.

### 6.7 Version and concurrency validation

Canonicalization uses optimistic concurrency.

Example:

```text
request expects canonical version 4
database current version = 4
→ commit version 5 may proceed
```

If another operation has already committed version 5:

```text
request expects canonical version 4
database current version = 5
→ STALE_CANONICAL_VERSION
```

Do not use last-write-wins.

A stale semantic proposal must not silently overwrite newer canonical meaning.

The integration layer may route a stale proposal back to Responsibility #1 for explicit reassessment.

### 6.8 Idempotency

Canonicalization must tolerate retry after lost acknowledgement or Runtime replay.

For a stable `idempotency_key`:

```text
same key + same canonicalization payload
→ return the previously recorded CanonicalReceipt
```

```text
same key + different canonicalization payload
→ IDEMPOTENCY_CONFLICT
```

A retry must never create an additional canonical version merely because the caller did not receive the previous response.

Idempotency comparison should be based on a stable canonical request fingerprint, not object identity.

### 6.9 Atomic commit

The canonical repository operation must atomically establish:

- expected current version;
- canonical version allocation;
- immutable CanonicalIntent write;
- operation/idempotency record;
- CanonicalReceipt result.

A crash must not leave a state where the canonical version exists but the idempotency record does not, or vice versa.

The exact persistence technology is implementation-specific.

## 7. CanonicalReceipt

`CanonicalReceipt` is deterministic acceptance evidence.

The existing conceptual shape is:

```yaml
CanonicalReceipt:
  canonical_ref: reference
  version: positive integer
  operation_ref: reference
```

The receipt confirms successful deterministic acceptance. It does not duplicate the full semantic payload.

A repeated idempotent request returns the same logical receipt.

## 8. Rejection model

Canonicalization uses explicit, bounded deterministic rejection reasons.

Initial controlled reason set should include:

- `UNSUPPORTED_SEMANTICS_VERSION`
- `UNSUPPORTED_SCHEMA_VERSION`
- `INVALID_PROPOSAL`
- `FIDELITY_REVIEW_NOT_PASS`
- `FIDELITY_REVISION_MISMATCH`
- `INVALID_SEMANTIC_COMBINATION`
- `BLOCKING_UNRESOLVED_ITEM`
- `EVIDENCE_NOT_FOUND`
- `EVIDENCE_NOT_AUTHORIZED`
- `EVIDENCE_SCOPE_MISMATCH`
- `SEMANTIC_AUTHORITY_INVALID`
- `AUTHORIZATION_DENIED`
- `STALE_CANONICAL_VERSION`
- `IDEMPOTENCY_CONFLICT`
- `PERSISTENCE_UNAVAILABLE`

Implementation may map these to the project's standard deterministic error envelope rather than inventing a parallel exception hierarchy.

### 8.1 Rejection ownership

Rejections fall into different ownership classes:

**Semantic reassessment candidates**
- blocking unresolved item;
- invalid/unsupported semantic representation;
- authority/provenance inconsistency that requires user/Agent semantic reassessment.

**Control/domain conflicts**
- stale version;
- idempotency conflict;
- security authorization denial.

**Infrastructure failures**
- persistence unavailable.

The Runtime/domain integration decides routing. The canonicalizer itself does not repair meaning.

## 9. Component responsibilities

Prefer three narrow components rather than a God service.

### 9.1 CanonicalizationValidator

Pure deterministic logic where practical.

Responsibilities:

- version compatibility;
- proposal consistency;
- semantic invariants;
- evidence/provenance rules that can be checked from supplied repositories/metadata;
- authority invariants;
- validation result/reason production.

No LLM calls.
No persistence transaction ownership.

### 9.2 CanonicalIntentRepository

Persistence abstraction.

Responsibilities:

- read current canonical version;
- atomically commit next immutable version;
- enforce expected-version compare-and-set;
- persist/replay idempotency outcome;
- retrieve canonical versions/receipts as required.

The repository must not expose a permissive generic write API that bypasses canonicalization.

### 9.3 CanonicalizationService

Thin orchestration boundary.

Responsibilities:

- receive trusted CanonicalizationRequest;
- enforce/obtain deterministic authorization decision;
- invoke validation;
- call repository atomic commit;
- return CanonicalReceipt or controlled rejection.

No semantic reinterpretation.
No model calls.
No retry policy beyond explicit domain/persistence semantics; technical retry belongs to Runtime.

## 10. Repository/port design principles

Use PII-owned ports and models.

Do not leak:

- Dapr types;
- PostgreSQL driver types;
- OpenAI types;
- workflow IDs;
- framework-specific transaction objects

into domain contracts.

Persistence adapters implement the port behind the boundary.

The eventual Runtime may invoke the CanonicalizationService as a controlled activity/capability, but the canonicalization domain contract remains Runtime-framework independent.

## 11. Revision and downstream consumption

Downstream responsibilities consume a specific canonical reference/version and semantic-contract version.

They MUST NOT silently mutate it.

If a downstream responsibility cannot faithfully operationalize the CanonicalIntent, it should use the separately defined bounded reassessment outcome (for example `INTENT_REASSESSMENT_REQUIRED`) rather than rewriting canonical meaning.

A downstream plan/result must be attributable to the canonical version it consumed.

## 12. Observability

Emit bounded deterministic events such as:

- `intent.canonicalization.requested`
- `intent.canonicalization.validated`
- `intent.canonicalization.rejected`
- `intent.canonicalization.committed`
- `intent.canonicalization.idempotent_replay`
- `intent.canonicalization.version_conflict`

Useful metadata may include:

- operation_ref;
- canonical_ref;
- expected/current/new version;
- semantic-contract version;
- rejection reason code;
- policy/authorization version;
- principal/tenant references according to privacy policy.

Do not emit hidden reasoning or full sensitive evidence text merely for tracing.

## 13. Initial test contract

The first implementation must prove at least:

### Acceptance

- valid proposal commits CanonicalIntent v1;
- valid revision from expected v1 commits v2;
- `MATERIAL_BUT_OPTIONAL` unresolved item can remain canonical;
- `SAFE_TO_PRESERVE` unresolved item can remain canonical.

### Proposal/Fidelity

- non-PASS Fidelity is rejected;
- Fidelity revision mismatch is rejected;
- proposal/payload mismatch is rejected through schema/boundary validation.

### Semantic invariants

- `ALLOWED + EXCLUDE` rejected;
- `EXCLUSIVE + EXCLUDE` rejected;
- BLOCKING unresolved item rejected;
- resolved lifecycle without basis rejected.

### Evidence/authority

- missing evidence rejected;
- evidence outside conversation/user scope rejected;
- foreign-user evidence is indistinguishable from unavailable to unauthorized callers where security policy requires;
- capability-feedback ref cannot become CanonicalIntent provenance;
- current-user authority with incompatible evidence kind rejected;
- complete allowed mixed-source provenance does not become automatic provenance failure solely because the current schema has coarse composite authority.

### Authorization

- unauthorized principal cannot create/update another user's Intent;
- trusted principal identity cannot be supplied/overridden by proposal content.

### Concurrency

- correct expected version succeeds;
- stale expected version fails;
- concurrent attempts cannot both claim the same next version.

### Idempotency

- same key + same request returns same receipt;
- same key + different request fails;
- simulated lost acknowledgement followed by replay creates one canonical version.

### Persistence failure

- failed atomic commit does not publish a partial CanonicalIntent/idempotency outcome.

All of these tests should be deterministic and require no model/API calls.

## 14. Deferred items

This v0.1 boundary does not yet decide:

- physical PostgreSQL schema;
- Dapr activity/workflow topology;
- exact transaction implementation;
- IAM provider implementation;
- distributed deployment topology;
- long-term event-sourcing strategy;
- schema redesign for composite authority;
- richer typed condition operators;
- compatibility mappings for future semantic-contract versions.

These should be introduced only when required by implementation/evidence.

## 15. Governing summary

> **The Intent Formation Agent owns meaning.**

> **The Canonicalization Boundary owns deterministic acceptance.**

> **The Runtime owns dependable execution.**

A CanonicalIntent is accepted only when the proposal is structurally valid, semantically compatible with deterministic invariants, traceably supported, authorized, current, idempotent and atomically committed.

The boundary protects meaning without becoming another semantic Agent.
