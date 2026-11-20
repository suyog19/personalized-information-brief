# Intent Formation Agent Contract v0.1

**Status:** Target contract candidate  
**Responsibility:** #1 — Conversational Intent Formation  
**Recorded:** 6 October 2026  
**Charter:** `docs/architecture/intent-formation-agent-charter-v0.1.md`  
**Flow:** `docs/architecture/intent-formation-agent-flow-v0.1.md`  
**Runtime capability dependency:** `docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`  
**Runtime implementation ADR:** `docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md`

Shared definitions for production, canonicalization and downstream consumption:
[Canonical Intent Semantic Contract v0.1](canonical-intent-semantics-v0.1.md).
Deterministic acceptance and commit boundary: [Canonical Intent Canonicalization Boundary v0.1](../architecture/canonical-intent-canonicalization-boundary-v0.1.md).
Formation and Fidelity use the same packaged projection of this semantic contract.

---

## 1. Purpose

This contract defines the stable semantic interface and behavioral obligations of the PII Intent Formation Agent.

It specifies:

- trusted inputs;
- Agent working state;
- semantic actions;
- allowed capability classes;
- clarification semantics;
- Fidelity Review;
- proposal/completion semantics;
- deterministic authority boundaries;
- semantic outcomes;
- semantic observability;
- evaluation expectations.

It does not define Dapr workflows, persistence schemas, retry loops, locks or other Runtime implementation mechanics.

The Agent is a **new target architecture**.

Existing #1 capabilities and correctness rules remain valuable and should be preserved in meaning, but they may be redistributed across Agent, Runtime and deterministic domain authority boundaries. Current component names, sequencing and service topology are not normative.

---

## 2. Contract Boundary

Conceptually:

```text
trusted runtime/domain input
        ↓
Intent Formation Agent
        ↓
semantic reasoning / capability use
        ↓
Intent Proposal or semantic wait/outcome
        ↓
deterministic domain authority boundary
        ↓
CanonicalIntent
```

The Agent must never infer trusted identity from natural-language content.

The Agent must never directly mutate canonical state.

---

## 3. Trusted Input Envelope

A logical Agent run receives a trusted input envelope conceptually equivalent to:

```yaml
IntentFormationAgentInput:
  agent_run_id: stable runtime-provided id
  conversation_id: stable PII conversation id
  authenticated_user_id: trusted runtime context
  latest_user_input:
    kind: NATURAL_LANGUAGE | STRUCTURED_RESPONSE
    evidence_ref: stable reference
  working_intent: WorkingIntent | null
  conversation_evidence_refs: [reference]
  authorized_context_refs: [reference]
  pending_interaction: PendingClarification | null
  policy:
    clarification_budget: integer
    consequence_confirmation_rules: ...
    semantic_guardrails_version: string
```

The exact transport/schema may differ.

Normative rules:

1. trusted identifiers originate outside model reasoning;
2. natural-language content is semantic evidence, not identity;
3. protected context must pass authorization before exposure to the Agent;
4. absence of optional context is valid;
5. additional context may be requested only through an allowed bounded capability.

---

## 4. WorkingIntent

`WorkingIntent` is the Agent's temporary semantic representation of the user's emerging information need.

It may include:

- goal;
- subjects;
- requirements and exclusions;
- source requirements/preferences;
- geography;
- temporal scope;
- recurrence/monitoring semantics;
- delivery-related intent only where Responsibility #1 owns it;
- unresolved semantic items;
- provenance/support references;
- clarification targets;
- formation metadata needed by the Agent.

`WorkingIntent` may be incomplete and revised.

It is not CanonicalIntent.

### 4.1 State-class invariant

```text
Agent Working State
!=
Runtime Execution State
!=
Canonical PII Domain State
```

Runtime persistence of `WorkingIntent` does not make it canonical.

---

## 5. Semantic Action Vocabulary

The Agent reasons in semantic actions. The implementation may combine/decompose them internally while preserving equivalent behavior.

### 5.1 UNDERSTAND_INPUT

Interpret the latest user expression relative to existing working meaning and evidence.

Expected behavior:

- preserve explicit meaning;
- identify additions, refinements, corrections and reversals;
- preserve provenance;
- avoid uncontrolled replacement of supported meaning.

### 5.2 UPDATE_WORKING_INTENT

Apply a semantic revision to Agent Working State.

This update must preserve:

- source authority;
- provenance;
- polarity/strength;
- unresolved uncertainty;
- prior explicit meaning unless superseded by stronger/newer user evidence.

### 5.3 ASSESS_UNCERTAINTY

Determine whether ambiguity, contradiction or missing information is:

- materially blocking;
- useful but optional to resolve;
- safely preservable.

Missing fields are not automatically gaps.

### 5.4 SEEK_AUTHORIZED_CONTEXT

Request narrowly relevant context when it could materially improve interpretation or reduce unnecessary questioning.

The Agent must specify why the requested context is relevant.

### 5.5 REQUEST_USER_INPUT

Ask the user for clarification because the uncertainty should not be guessed.

The Agent supplies semantic clarification intent; the Runtime owns durable waiting/resume.

Conceptual request:

```yaml
ClarificationRequest:
  target: string
  reason: string
  candidate_refs: [reference]
  response_mode: OPEN | SINGLE_SELECT | MULTI_SELECT | CONFIRM
  allow_other: boolean
  allow_skip: boolean
```

### 5.6 REVIEW_FIDELITY

Challenge the current interpretation before proposing completion.

This is the Agent's internal Critic capability.

### 5.7 PROPOSE_INTENT

Emit a structured Intent proposal believed ready for deterministic canonical validation.

### 5.8 COMPLETE

End semantic work only when the integration boundary recognizes an accepted terminal outcome.

The Agent must not call an unvalidated proposal canonical.

---

## 6. Capability Model

The Agent may use registered capabilities that support its mission.

Capability names are implementation choices; the contract cares about semantics.

Allowed capability classes may include:

### 6.1 Reasoning / interpretation

- structured model reasoning;
- semantic normalization;
- contradiction detection;
- relation/entity interpretation.

### 6.2 Context access

- bounded conversation retrieval;
- authorized Personal State lookup;
- contextual candidate retrieval.

### 6.3 Deterministic validation

- schema validation;
- provenance validation;
- authority validation;
- semantic invariant validation.

### 6.4 Clarification support

- candidate shaping;
- response-control generation;
- question policy enforcement.

### 6.5 Canonicalization

- Intent proposal validation;
- version/ownership checks;
- atomic canonical commit.

The Agent may decide *when* to invoke allowed capabilities.

It cannot bypass a deterministic capability's authority.

---

## 7. Clarification Semantics

### 7.1 Principle

Ask only when the answer can materially improve responsible Intent formation.

### 7.2 Clarification budget

The default Responsibility #1 policy should remain intentionally bounded.

Recommended v0.1 behavior:

- normally 0–2 Agent-initiated clarification questions;
- hard maximum 3 system-initiated clarification/confirmation interactions unless an explicit future policy changes this.

The Agent decides semantic necessity.

Runtime/policy enforces the hard limit.

### 7.3 Question quality

Prefer:

1. one consequential target at a time;
2. reliable bounded choices when available;
3. recognition over recall;
4. `Other` where choices may be incomplete;
5. `Skip` only when proceeding is safe;
6. direct wording tied to the unresolved meaning.

Avoid:

- questionnaires;
- questions about optional metadata;
- repeated requests for the same unresolved target without new basis;
- asking because a schema field is empty.

### 7.4 User authority

A clarification response becomes current explicit user evidence.

If it conflicts with previously suggested or inherited context, the current response wins unless the user explicitly scopes it otherwise.

---

## 8. Context Authority

A practical authority ordering is:

1. explicit current user statement;
2. explicit current structured response;
3. explicit earlier conversational statement still applicable;
4. authorized explicit Personal State/context;
5. bounded inferred hypothesis;
6. unresolved.

Rules:

- weaker authority must not silently override stronger authority;
- context may suggest, not silently decide, when user authority is required;
- model confidence does not create authority;
- conflict among equally plausible context should remain unresolved or be clarified;
- intentional breadth must not be collapsed into specificity just because context exists.

---

## 9. Fidelity Review Contract

Before `PROPOSE_INTENT`, the Agent must perform a Fidelity Review.

The review emits bounded structured findings, not chain-of-thought.

Conceptual shape:

```yaml
FidelityReview:
  status: PASS | REVISE | CLARIFY
  findings:
    - code: string
      target_ref: reference | null
      evidence_refs: [reference]
  unresolved_material_items: [reference]
```

### 9.1 Minimum checks

The review must test:

- explicit goal preserved;
- subjects preserved;
- requirement polarity/strength preserved;
- exclusions preserved;
- source semantics preserved;
- recurrence/one-shot semantics preserved;
- explicit geography/time scope preserved;
- no unsupported broadening;
- no unsupported narrowing;
- no inherited-context override;
- no manufactured specificity;
- remaining uncertainty is acceptable or explicit;
- material interpretation has provenance;
- semantic value fields express intended meaning directly without conversational/process narration, as defined in the shared semantic contract.

### 9.2 Outcomes

`PASS`
- Agent may propose Intent.

`REVISE`
- Agent continues semantic work without user interruption when possible.
- Narration-contaminated semantic values require revision even when underlying meaning is correct; existing sufficient evidence permits repair without asking the user again. Preserve authority, evidence and conversation history separately.

`CLARIFY`
- Agent requests user input if allowed by policy/budget.

The Agent must not loop indefinitely.

---

## 10. Intent Proposal

The Agent completion proposal should conceptually include:

```yaml
IntentProposal:
  semantic_payload: ...
  provenance_refs: [reference]
  unresolved_items: [reference]
  formation_metadata:
    fidelity_review_status: PASS
    clarification_count: integer
    agent_definition_version: string
```

The proposal is not canonical until accepted by the deterministic domain boundary.

---

## 11. Canonicalization Boundary

Required conceptual sequence:

```text
IntentProposal
    ↓
schema validation
    ↓
domain invariant validation
    ↓
provenance / authority validation
    ↓
authorization / ownership checks
    ↓
version / concurrency checks
    ↓
atomic canonical commit
    ↓
CanonicalIntent
```

The Agent cannot:

- write CanonicalIntent directly;
- bypass authorization;
- bypass version/concurrency control;
- reinterpret rejection as success;
- silently alter user meaning merely to satisfy validation.

---

## 12. Semantic Outcomes

### 12.1 NEEDS_USER_INPUT

A justified clarification is required.

This is a semantic state, not an infrastructure failure.

### 12.2 PROPOSAL_READY

The Agent believes Intent formation is semantically complete and has emitted an IntentProposal.

### 12.3 CANNOT_FAITHFULLY_RESOLVE

The Agent cannot responsibly form a proposal within available authority, clarification budget or semantic constraints.

This outcome should be rare and explicit.

### 12.4 COMPLETE

The Agent task reached its accepted terminal outcome according to canonicalization/integration rules.

---

## 13. Runtime / Control Outcomes

These are not semantic Agent judgments:

- authorization denied;
- model/provider unavailable;
- persistence failure;
- tool timeout;
- resource limit reached;
- run cancelled;
- concurrency conflict;
- invalid Runtime operation.

The Runtime/platform owns retry and failure-control behavior.

The Agent may receive a controlled result and choose a semantic alternative if one exists, but it must not implement unauthorized retry loops.

---

## 14. Replay and Idempotency Semantics

The Agent must behave correctly under Runtime replay and duplicate delivery.

Normative requirements:

1. duplicate user-response delivery has one logical semantic effect;
2. repeated completed consequential operations should reuse durable results when available;
3. side-effecting operations use Runtime/domain idempotency controls;
4. semantic outcome must not depend on assuming exactly-once framework execution;
5. replay must not silently strengthen or weaken user meaning.

The Runtime owns execution mechanics.

---

## 15. Durable Human Resume

When the user responds after seconds, hours or days:

- the same logical Agent run may resume;
- pending clarification context is supplied by the Runtime;
- the response is new explicit evidence;
- stale/duplicate responses are rejected or deduplicated outside semantic reasoning;
- WorkingIntent is reassessed;
- Fidelity Review reruns before completion.

The Agent is transport-neutral.

---

## 16. Semantic Observability

The Agent should emit structured semantic events without hidden reasoning transcripts.

Examples:

- `intent.agent.input_understood`;
- `intent.agent.uncertainty_detected`;
- `intent.agent.authorized_context_requested`;
- `intent.agent.clarification_requested`;
- `intent.agent.user_response_applied`;
- `intent.agent.fidelity_review_passed`;
- `intent.agent.fidelity_review_revise`;
- `intent.agent.fidelity_review_clarify`;
- `intent.agent.proposal_ready`;
- `intent.agent.cannot_faithfully_resolve`.

Events should contain bounded metadata and stable references.

Runtime telemetry separately records execution mechanics such as model/tool calls, retries, latency, cost, resume and cancellation.

---

## 17. Versioning

Each logical run must be attributable to:

- Agent definition version;
- this contract version;
- prompt/instruction version;
- model/provider;
- capability/tool contract versions;
- semantic policy version;
- schema version;
- Runtime version/configuration.

A suspended run must not silently resume under incompatible semantics.

---

## 18. #1 Capability Continuity and Re-Homing

This contract preserves the **responsibility capabilities** already established for #1 while redefining where they belong in the Agent-native architecture.

The intent is not to discard working concepts. It is to remove accidental coupling between capability and implementation topology.

### 18.1 Capability allocation

| Responsibility #1 capability | Primary home in target architecture |
|---|---|
| Understand user turn | Agent |
| Preserve/update emerging Intent meaning | Agent |
| Detect gaps/ambiguity/contradiction | Agent |
| Decide semantic importance of a gap | Agent |
| Seek/use bounded contextual evidence | Agent requests/uses; Runtime/platform authorizes |
| Decide whether clarification is necessary | Agent |
| Formulate clarification/question controls | Agent |
| Preserve explicit-user-over-context authority | Agent + deterministic validation |
| Enforce hard question/resource budgets | Runtime/policy |
| Validate schema/provenance/authority invariants | Deterministic domain boundary |
| Commit/version CanonicalIntent | Deterministic domain boundary |
| Retry transient provider/infrastructure failures | Runtime |
| Persist checkpoint and resume after crash/user wait | Runtime |
| Deduplicate repeated submissions/responses | Runtime + domain boundary |
| Protect concurrent updates | Runtime + domain boundary |
| Collect execution trace/cost/latency/retry facts | Runtime |
| Preserve semantic provenance/fidelity facts | Agent/domain |

### 18.2 Existing component mapping is non-normative

Current components such as Turn Interpreter, DraftIntent Mutator, Gap Analyzer, Resolution Hint Builder, Conversation Policy, QuestionSpec and Finalizer may be:

- retained as reusable capabilities;
- merged into broader Agent-native behavior;
- split into Agent and Runtime responsibilities;
- retained only as deterministic safety/authority boundaries;
- replaced where a simpler design preserves the same capability and evaluation standard.

The contract does not require the current sequential pipeline.

It **does** require that no proven Responsibility #1 capability or correctness guarantee be lost without an explicit architectural/evaluation decision.

---

## 19. Evaluation Requirements

At minimum, evaluate:

### Meaning fidelity
- explicit current meaning preserved against conflicting context;
- required/preferred/excluded semantics preserved;
- one-shot/recurring semantics preserved;
- intentional breadth preserved;
- unsupported entities/geography/time not invented.

### Clarification
- blocking ambiguity asks;
- optional uncertainty does not ask;
- reliable candidates produce bounded choice;
- question budget enforced;
- repeated gap is not asked indefinitely.

### Context
- context assists without silently becoming Intent;
- user rejects contextual suggestion;
- conflicting context remains unresolved;
- unauthorized context is inaccessible.

### Fidelity Review
- catches unsupported narrowing;
- catches unsupported broadening;
- catches lost exclusion;
- catches context override;
- permits safely broad Intent;
- triggers revise/clarify appropriately.

### Runtime interaction
- long WAITING_FOR_USER resume;
- duplicate response;
- crash after model operation;
- cancellation while waiting;
- resource-limit outcome;
- stale resume.

### Canonical boundary
- invalid proposal rejected;
- duplicate/lost-ack canonical commit remains idempotent;
- concurrent update handled safely;
- Agent cannot bypass authorization/versioning.

---

## 20. Promotion Principle

Do not promote the Agent because it demos well.

Promotion requires evidence that it satisfies:

- final Intent fidelity;
- clarification quality;
- authority correctness;
- provenance;
- deterministic canonicalization boundaries;
- reliable wait/resume and replay behavior;
- Runtime conformance.

Evaluation criteria must remain independent of implementation success.

---

## 21. Non-Goals

This contract does not define:

- #2 fulfilment planning;
- #3 research;
- Personal State learning;
- representation/delivery;
- Dapr workflow topology;
- persistence schema;
- model provider choice;
- UI transport;
- a mandatory internal reasoning algorithm;
- preservation of the current #1 component pipeline or component topology.

The contract preserves Responsibility #1 capabilities, not today's implementation shape.

## Implementation attribution: bounded recovery (#237)

New `semantic-v0.14` / prompt `v0.13` admissions implement the existing resumed
clarification authority rule with a versioned common instruction projection.
Bounded application feedback returns eligible representation defects to Agent #1;
every amended proposal requires a fresh revision and Fidelity. Canonical validation
does not rewrite meaning or grant repair for denied evidence. Terminal controls,
unknown accounting and original resource limits remain authoritative. Explicit
legacy instruction/operation handling remains available under Runtime's existing
version compatibility policy. The [implementation and verification matrix](../implementation/issue-237-intent-recovery.md)
defines the two-round ceiling, checkpoints and additive product projection. This
records implementation of the existing contract, with no canonical semantic or
Agent/Runtime responsibility amendment.
