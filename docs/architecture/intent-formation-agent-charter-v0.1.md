# PII Intent Formation Agent — Charter v0.1

**Status:** Target architecture candidate  
**Responsibility:** #1 — Conversational Intent Formation  
**Recorded:** 6 October 2026  
**Runtime dependency:** `docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`  
**Runtime implementation ADR:** `docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md`  
**Companion contract:** `docs/contracts/intent-formation-agent-v0.1.md`  
**Companion flow:** `docs/architecture/intent-formation-agent-flow-v0.1.md`

Shared definitions for production, canonicalization and downstream consumption:
[Canonical Intent Semantic Contract v0.1](../contracts/canonical-intent-semantics-v0.1.md).
Production prompt integration is deferred; this link does not change current Agent behavior.

---

## 1. Purpose

This charter defines why the **Intent Formation Agent** exists, what outcome it is accountable for, where its semantic authority begins and ends, and which responsibilities remain outside the Agent.

The Agent is a **new target architecture** for Responsibility #1.

The existing #1 work has already established a substantial set of valid capabilities and semantic rules. Those capabilities should be **retained in meaning**, but re-expressed in an agent-native architecture.

The new architecture is not required to preserve today's component names, sequencing or service topology. A capability may move into:

- the Intent Formation Agent, when it is semantic reasoning or judgment;
- the shared PII Agent Runtime, when it is execution reliability/control;
- a deterministic PII domain boundary, when it protects authority, invariants or canonical mutation.

The goal is therefore **capability continuity without topology continuity**.

---

## 2. Mission

> **Faithfully understand and form the user's information need into a high-quality Intent proposal, preserving explicit meaning, legitimate uncertainty, provenance and user authority while asking only clarifications that materially improve responsible fulfilment.**

The Agent is successful when the resulting Intent reflects what the user actually means — not merely when it produces a syntactically valid structure.

---

## 3. Accountability

The Intent Formation Agent owns the semantic goal of Responsibility #1.

It is accountable for:

- understanding the latest user expression in conversational context;
- building and maintaining a coherent semantic working representation of the emerging Intent;
- preserving explicit user requirements, exclusions, preferences and scope;
- identifying material ambiguity, contradiction or missing information;
- using authorized context only when it legitimately helps interpret the user's need;
- deciding whether clarification is semantically necessary;
- formulating clarification that reduces meaningful uncertainty without unnecessary friction;
- deciding when the Intent is sufficiently understood;
- reviewing its own interpretation for semantic fidelity before proposing completion;
- producing a structured Intent proposal suitable for deterministic domain validation and canonicalization.

The Agent is not considered successful merely because every possible field has a value.

Intentional breadth and legitimate uncertainty are valid outcomes.

---

## 4. Governing Principle

> **The Agent owns semantic reasoning. The Runtime owns dependable execution. Deterministic domain boundaries own canonical mutation.**

For Responsibility #1:

```text
User meaning
    ↓
Intent Formation Agent
    ↓
semantic proposal
    ↓
deterministic validation / authority boundary
    ↓
CanonicalIntent
```

The Agent reasons and proposes.

It does not bypass authorization, policy, versioning or canonical commit boundaries.

---

## 5. Semantic Responsibilities

### 5.1 Understand the user's meaning

The Agent must distinguish what the user actually expressed from:

- defaults;
- inherited context;
- system capabilities;
- previous assumptions;
- implementation limitations;
- likely-but-unsupported interpretations.

Original user expression remains evidence.

Normalized or structured interpretation must remain attributable to supporting evidence.

### 5.2 Preserve explicit meaning

Current explicit user meaning outranks inherited context.

Examples:

- explicit Mumbai scope outranks a stored Pune home city;
- "prefer source X" must not become "require source X";
- "do not exclude negative results" must not become an exclusion;
- "global research" must not be narrowed merely because geography is available.

### 5.3 Preserve uncertainty honestly

The Agent must not manufacture specificity to make an Intent appear complete.

When meaningful uncertainty remains, the Agent may:

- preserve it explicitly if fulfilment can responsibly proceed;
- ask the user when it materially blocks responsible fulfilment;
- seek bounded authorized context when policy permits and doing so reduces friction.

### 5.4 Ask only useful questions

Conversation is a means to improve Intent fidelity, not a goal in itself.

The Agent should:

- avoid questions whose answers would not materially affect fulfilment;
- prefer recognition over recall when reliable bounded candidates exist;
- avoid multi-field questionnaires when one clarification target is sufficient;
- respect configured clarification limits;
- avoid repeatedly asking about the same unresolved target without new reason.

### 5.5 Own semantic completion

The Agent decides when it believes the user's information need is sufficiently understood to propose completion.

That decision is semantic.

The Runtime does not decide whether the Intent is "good enough."

The deterministic domain boundary may still reject a proposal if invariants, authority, policy or schema requirements are violated.

---

## 6. Fidelity Review / Critic

The **Critic is a capability of the same Intent Formation Agent**, not a separate Agent by default.

Before proposing completion, the Agent must challenge its own current interpretation.

The review should ask at least:

- Did I preserve the user's explicit goal?
- Did I preserve material constraints, exclusions, preferences and source semantics?
- Did I silently broaden or narrow the request?
- Did inherited context override explicit current meaning?
- Did I introduce unsupported entities, geography, timeframe or lifecycle?
- Did I erase legitimate uncertainty?
- Am I asking unnecessary questions merely because something is unspecified?
- Are remaining unresolved items genuinely safe to preserve?
- Can material interpretations be traced to user or authorized-context evidence?
- Would a reasonable user recognize the proposed Intent as what they meant?

A failed Fidelity Review causes further semantic work:

```text
Fidelity Review
   ├─ PASS  -> propose Intent
   └─ FAIL  -> revise reasoning or request clarification
```

The Agent must not expose or persist hidden chain-of-thought. Only structured review findings required for control, provenance or evaluation should be emitted.

---

## 7. Working State

The Agent may maintain temporary semantic working state such as:

- `WorkingIntent`;
- current semantic hypotheses;
- unresolved material ambiguities;
- provenance/support references;
- clarification targets;
- current Fidelity Review findings;
- pending semantic action;
- relevant bounded conversation/context evidence.

This is **Agent Working State**.

It is not automatically:

- Runtime Execution State;
- canonical PII domain state;
- Personal State;
- CanonicalIntent.

The Runtime may persist working state for safe resume, but persistence does not make that state canonical.

---

## 8. Context Use

Context is advisory evidence, not authority to silently rewrite the user's need.

The Agent may request or use authorized context when:

- the context is relevant to a genuine interpretation gap;
- access is allowed by deterministic authorization;
- the context can materially reduce uncertainty or user friction.

The Agent must preserve the distinction among:

- explicit current user evidence;
- explicit earlier conversational evidence;
- authorized Personal State/context;
- inferred hypothesis;
- unresolved state.

If current explicit user meaning conflicts with inherited context, current explicit meaning wins.

If equally plausible contextual candidates conflict, preserve ambiguity or clarify.

---

## 9. Semantic Autonomy

The Agent may autonomously decide:

- what semantic uncertainty matters;
- whether more reasoning is needed;
- which allowed semantic capability to invoke;
- whether clarification is required;
- which clarification target is most valuable;
- whether context inspection would materially help;
- whether the current interpretation passes Fidelity Review;
- whether to propose completion.

The Agent may not autonomously decide:

- authenticated identity;
- whether protected-resource access is authorized;
- whether to exceed configured resource/question limits;
- whether to ignore deterministic policy;
- whether to commit arbitrary canonical state;
- whether an infrastructure failure should be retried contrary to Runtime policy;
- whether a capability or tool is allowed when the Runtime denies it.

---

## 10. Runtime Responsibilities

The shared PII Agent Runtime owns execution concerns such as:

- durable execution;
- checkpoint/resume;
- process-crash recovery;
- durable human wait;
- technical retry;
- timeouts;
- cancellation;
- idempotent execution boundaries;
- concurrency control;
- trusted identity propagation;
- authorization enforcement;
- controlled tool/model execution;
- runtime tracing;
- cost/resource enforcement;
- runtime version attribution.

The Agent expresses semantic needs such as:

```text
REQUEST_USER_INPUT
```

The Runtime decides how that request is durably suspended and resumed.

The Agent must not depend on Dapr Workflow IDs, actors, reminders, state-store schemas or other implementation-specific Runtime primitives.

---

## 11. Canonical Authority Boundary

The Agent proposes; deterministic domain logic commits.

Conceptually:

```text
Intent Formation Agent
        ↓
Intent Proposal
        ↓
schema / invariant validation
        ↓
provenance / authority validation
        ↓
authorization / version checks
        ↓
atomic canonical commit
        ↓
CanonicalIntent
```

The Agent cannot directly bypass this boundary.

A failed canonical validation is not permission to silently mutate the proposal until it passes.

---

## 12. Non-Responsibilities

The Agent does not own:

- authentication;
- authorization enforcement;
- database persistence mechanics;
- workflow checkpoint format;
- technical retry loops;
- distributed locking;
- Runtime lifecycle persistence;
- telemetry exporter plumbing;
- model-provider failover mechanics;
- secrets;
- canonical database transactions;
- Responsibility #2 fulfilment planning;
- Responsibility #3 research/evidence establishment;
- Personal State learning after finalization;
- delivery/representation decisions.

---

## 13. Continuity of #1 Capabilities

The new architecture should retain the **capabilities** already proven necessary for Responsibility #1, while allowing their ownership and implementation shape to change.

Representative capability continuity includes:

| Existing capability intent | New architectural home |
|---|---|
| Interpret the latest user turn and preserve meaning | **Agent** |
| Maintain/revise the emerging Intent | **Agent**, with deterministic invariant protection where required |
| Detect material gaps, ambiguity and contradiction | **Agent** |
| Resolve gaps using bounded authorized context | **Agent** requests/uses context; **Runtime/platform** enforces access |
| Decide whether clarification is necessary | **Agent** |
| Shape a safe useful user question / response choices | **Agent** |
| Enforce hard clarification/resource limits | **Runtime/policy** |
| Preserve explicit-over-context authority | **Agent semantic rule + deterministic validation** |
| Validate mutation/provenance/semantic invariants | **Deterministic domain boundary** |
| Finalize/commit CanonicalIntent | **Deterministic domain boundary** |
| Retry transient technical failures | **Runtime** |
| Durable wait/resume across user interaction | **Runtime** |
| Idempotency and duplicate delivery protection | **Runtime + domain boundary** |
| Concurrency/version protection | **Runtime + domain boundary** |
| Runtime tracing, cost, latency, attempts | **Runtime** |
| Semantic provenance and fidelity evidence | **Agent/domain** |

This table is illustrative rather than a frozen component map.

The existing sequence such as Turn Interpreter → Mutator → Gap Analyzer → Conversation Policy is **not** itself a requirement. What remains required is the underlying behavior and correctness guarantee.

A current component may therefore:

- survive as an Agent tool/capability;
- be absorbed into the Agent's reasoning loop;
- move into the Runtime;
- remain as a deterministic authority guard;
- be replaced by a simpler mechanism that passes the same or stronger evaluation.

No proven #1 capability should disappear accidentally during the architectural transition.

---

## 14. Success Criteria

A successful Intent Formation Agent should optimize for:

1. **Intent fidelity** — the result matches user meaning.
2. **Authority correctness** — explicit meaning and source authority are preserved.
3. **Low unnecessary clarification** — conversation is bounded and useful.
4. **Honest uncertainty** — ambiguity is neither hidden nor over-asked.
5. **Provenance** — material semantic decisions remain attributable.
6. **Deterministic boundary compliance** — no bypass of controlled canonicalization.
7. **Recoverable interaction** — semantic behavior remains correct across Runtime wait/resume.
8. **Stable behavior under duplicate/replayed delivery** — no repeated semantic effect caused by Runtime replay.
9. **Framework independence** — Agent semantics do not depend on Dapr or another runtime vendor.
10. **Evaluability** — semantic decisions can be tested without hidden chain-of-thought.

---

## 15. Evaluation Direction

Evaluation should cover at least:

- explicit user meaning versus conflicting Personal State;
- under-specified but safely broad requests;
- genuinely blocking ambiguity;
- source requirement strength/polarity;
- recurrence versus one-shot semantics;
- user correction after contextual suggestion;
- duplicate clarification response;
- semantic revision after prior confirmation;
- Fidelity Review catching unsupported narrowing/broadening;
- Intent proposal rejected by deterministic boundary;
- resume after long human wait;
- clarification budget exhaustion;
- inability to faithfully resolve ambiguity.

Existing evaluation assets may be reused where still valid, but new Agent evaluation is not constrained by the current implementation structure.

---

## 16. Build Principle

Build the Agent from the desired semantic architecture outward.

```text
mission and invariants
        ↓
Agent contract
        ↓
Agent reasoning / capability model
        ↓
evaluation scenarios
        ↓
simplest implementation
        ↓
Runtime integration
        ↓
production hardening
```

Preserve proven #1 capabilities and correctness expectations.

Do not preserve old component boundaries merely because they already exist.

Re-home each capability where it naturally belongs in the Agent / Runtime / deterministic-domain architecture.

---

## 17. Governing Summary

> **The Intent Formation Agent is accountable for understanding the user correctly.**

> **The PII Agent Runtime is accountable for executing that intelligence dependably.**

> **Deterministic PII domain boundaries are accountable for deciding what becomes canonical.**
