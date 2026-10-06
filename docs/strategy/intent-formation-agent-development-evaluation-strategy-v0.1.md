# Intent Formation Agent — Development & Evaluation Strategy v0.1

**Status:** Proposed engineering strategy  
**Recorded:** 6 October 2026  
**Repository:** `suyog19/personalized-information-brief`  
**Applies to:** Responsibility #1 — Intent Formation Agent  
**Architecture references:**
- `docs/architecture/core-invariants.md`
- `docs/architecture/intent-formation-agent-charter-v0.1.md`
- `docs/contracts/intent-formation-agent-v0.1.md`
- `docs/architecture/intent-formation-agent-flow-v0.1.md`
- `docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`
- `docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md`

---

## 1. Purpose

This document defines how the first PII Agent will be developed and evaluated.

The strategy is deliberately designed to avoid two failure modes experienced in earlier work:

1. **happy-path false confidence** — a narrow implementation appeared complete, but failed when exposed to real intents and real model behaviour;
2. **scenario/domain overfitting** — implementation improved around a specific use case and worked well for that domain while generalizing poorly elsewhere.

The engineering process must therefore optimize for **breadth, real model exposure, generality, and evidence** from the beginning.

---

## 2. Governing Development Principle

> **Build for the space of Intent Formation problems, not for one representative intent.**

The first implementation must be exposed early to:

- diverse domains;
- diverse linguistic styles;
- real LLM responses;
- ambiguous and contradictory inputs;
- multi-turn clarification;
- context interaction;
- replay/recovery behaviour.

A passing narrow demo is not evidence that the Agent is ready.

---

## 3. Development Model

The default development loop is:

```text
Broad scenario corpus
        ↓
Expected semantic behaviour
        ↓
Complete Agent skeleton
        ↓
Real-LLM evaluation
        ↓
Failure taxonomy
        ↓
Improve one general failure class
        ↓
Full regression
        ↓
Validation
        ↓
Periodic holdout
```

This replaces a narrow happy-path-first strategy.

---

## 4. Real LLM Calls from the Beginning

Semantic behaviour must be tested against the real configured LLM from the first meaningful Agent implementation.

Mocks remain appropriate for:

- deterministic schema validation;
- persistence adapters;
- authorization boundaries;
- idempotency mechanics;
- retry-policy unit tests;
- pure utility functions;
- narrow infrastructure failure injection.

Mocks must **not** be treated as sufficient evidence for:

- Intent interpretation;
- ambiguity detection;
- clarification decisions;
- context use;
- Fidelity Review;
- semantic proposal quality;
- conversational behaviour.

### Rule

> A semantic capability is not considered implemented until it has been exercised against the real model.

---

## 5. Prompt-Native Semantic Intelligence

The Agent should be **prompt-native, not prompt-only**.

### Prompt/instruction-owned behaviour

Prompts and model reasoning should primarily own:

- understanding user meaning;
- preserving semantic relationships;
- deciding what ambiguity matters;
- deciding whether clarification is needed;
- selecting relevant context/tool use;
- resolving semantic contradictions where evidence permits;
- Fidelity Review / Critic behaviour;
- determining whether an Intent is semantically ready to propose.

### Deterministic code-owned behaviour

Deterministic code should own:

- schemas;
- trusted identity;
- authorization;
- resource/question limits;
- operation control;
- idempotency;
- persistence mechanics;
- canonicalization authority;
- version/concurrency checks;
- runtime retry/cancellation;
- structural validation.

### Principle

> Semantic intelligence should remain flexible; authority and control should remain deterministic.

---

## 6. Provider and Technology Independence

PII code must depend on PII-owned capability interfaces rather than vendor SDK objects.

From the beginning, introduce **small, capability-specific ports** for at least:

- model execution;
- Agent semantic execution;
- Agent Runtime;
- persistence;
- memory/context access;
- tool execution;
- observability;
- identity/authorization.

Conceptually:

```text
Intent Formation Agent
        │
        ├── ModelPort
        ├── AgentRuntimePort
        ├── MemoryPort
        ├── PersistencePort
        ├── ToolExecutionPort
        ├── TelemetryPort
        └── IdentityAuthorizationPort

Adapters
        │
        ├── OpenAI / model provider
        ├── Dapr
        ├── PostgreSQL
        ├── PII memory/context store
        └── OpenTelemetry
```

### Anti-coupling rules

Core Agent/domain code must not expose:

- OpenAI response/request classes;
- Dapr Workflow IDs or internal state types;
- PostgreSQL row/ORM types;
- OpenTelemetry SDK types;
- provider-specific exceptions;
- framework-specific tool objects.

PII-owned types should cross architecture boundaries.

### Constraint

Do not create large generic framework abstractions merely for theoretical replaceability.

Ports should remain as small as possible while protecting a real architectural boundary.

---

## 7. Capability Continuity, Topology Freedom

Existing Responsibility #1 work has established valid capabilities and semantic rules.

Those should be retained, but may be re-homed into:

- the Agent;
- the Runtime;
- deterministic domain authority.

The new system is **not** required to preserve the existing component sequence or names.

The evaluation corpus should test the **capabilities and outcomes**, not the old implementation topology.

---

## 8. Broad Evaluation Before Deep Implementation

Before substantial tuning, create a broad Intent Formation corpus.

Initial target:

```text
50–60 scenarios
```

The corpus should deliberately span unrelated domains and behaviour classes.

Example domains:

- software engineering;
- AI/research;
- finance/regulation;
- travel;
- local events;
- health-information requests;
- education;
- science;
- public policy;
- hobbies/interests;
- personal recurring monitoring;
- consumer/product information.

No domain should dominate the corpus.

---

## 9. Corpus Partitions

The corpus must be divided before model/prompt tuning.

### DEVELOPMENT

Approximate initial size:

```text
30–35 scenarios
```

Used for:

- failure diagnosis;
- prompt development;
- schema evolution;
- Agent logic improvement.

Direct tuning is permitted.

### VALIDATION

Approximate initial size:

```text
12–15 scenarios
```

Used regularly to detect whether improvements generalize.

Do not directly patch implementation around individual Validation scenarios.

### HOLDOUT

Approximate initial size:

```text
~10 scenarios
```

Used only at meaningful milestones.

Holdout domains and phrasing should differ materially from Development examples.

Repeated inspection of Holdout defeats its purpose.

---

## 10. Real-World Intent Requirement

At least **20–25% of the initial corpus** should contain genuinely realistic, messy user expressions.

These should not be cleaned into benchmark-friendly language.

Examples of useful realism:

- incomplete phrasing;
- multiple clauses;
- informal wording;
- corrections;
- implied references;
- conflicting preferences;
- broad monitoring requests;
- ambiguous entities;
- mid-turn changes of mind.

Synthetic scenarios remain useful for targeted semantic risks, but they must not dominate.

---

## 11. Scenario Specification

A scenario should specify **behavioural expectations**, not internal implementation steps.

Each scenario should capture enough of the following:

```yaml
scenario_id:
partition:
domain:
interaction_type:
input:
prior_conversation:
authorized_context:
must_preserve:
must_not_infer:
expected_clarification:
acceptable_uncertainty:
material_authority_rules:
expected_terminal_class:
severity_if_violated:
```

The scenario should not prescribe a prompt chain or fixed internal reasoning sequence.

---

## 12. Coverage Dimensions

The initial corpus should cover at least:

### Intent shape
- one-shot;
- bounded;
- recurring;
- intentionally broad;
- highly constrained.

### Semantic difficulty
- clear;
- ambiguous;
- contradictory;
- under-specified;
- overloaded/multi-clause.

### Constraint semantics
- required;
- preferred;
- allowed;
- excluded;
- conditional exception;
- exclusive source.

### Context behaviour
- no context needed;
- context resolves gap;
- context offers multiple candidates;
- context conflicts with current user statement;
- unauthorized context;
- context is irrelevant.

### Conversation behaviour
- no clarification;
- blocking clarification;
- high-value optional clarification;
- user selects candidate;
- user chooses Other;
- user skips;
- user corrects prior meaning;
- user changes mind after confirmation.

### Fidelity risks
- unsupported narrowing;
- unsupported broadening;
- polarity reversal;
- lost exclusion;
- source-strength distortion;
- manufactured geography/entity/timeframe;
- recurrence distortion;
- provenance loss.

### Runtime interaction
- long wait;
- duplicate response;
- replay;
- cancellation;
- resource limit;
- model transient failure.

---

## 13. No Scenario-Specific Fixes

A change must not be justified only by:

> "Scenario X fails."

Every semantic change must identify the **general failure class**.

Examples:

Bad:

> Fix RBI scenario where geography is missing.

Good:

> Fix failure to distinguish missing geography from materially blocking geography.

Bad:

> Special-case "negative results."

Good:

> Correct handling of negation and disposition polarity.

### PR requirement

Every semantic-improvement PR should answer:

1. What general failure class is being addressed?
2. What root cause was identified?
3. Which Development scenarios demonstrate the defect?
4. Which unrelated scenarios demonstrate generalization?
5. What Validation regression evidence exists?

---

## 14. Domain-Generalization Rule

Prompt text, code and tool policy should avoid:

- domain-specific entity lists;
- hard-coded regulators/companies;
- scenario identifiers;
- benchmark phrases;
- hidden keyword routing that only works for Development examples.

Domain-specific logic is acceptable only when the architecture explicitly introduces a domain capability and that capability remains optional and bounded.

Generic Intent Formation must work without domain-specific patches.

---

## 15. Complete Skeleton Early

The first meaningful implementation should contain the full major semantic lifecycle, even if some steps are initially weak:

```text
UNDERSTAND
ASSESS
SEEK_CONTEXT
CLARIFY
RESUME
REVIEW_FIDELITY
PROPOSE
CANONICALIZE
```

Do not postpone important branches merely to obtain an early green happy path.

The goal is to expose the complete architecture to broad evaluation early.

---

## 16. Failure Taxonomy Before Fixing

After each broad evaluation run, classify failures before modifying implementation.

Initial failure classes may include:

- meaning loss;
- unsupported inference;
- unsupported narrowing;
- unsupported broadening;
- polarity/strength corruption;
- context-authority violation;
- missed blocking ambiguity;
- unnecessary clarification;
- poor clarification target;
- recurrence/lifecycle error;
- provenance failure;
- Fidelity Review miss;
- schema/structured-output failure;
- tool/context-selection failure;
- runtime/control failure.

New categories may be added when genuinely needed.

Do not create categories merely to make metrics appear better.

---

## 17. Improvement Priority

Prioritize failure classes using:

1. correctness/severity;
2. frequency;
3. user impact;
4. systemic scope;
5. regression risk.

Hard authority/correctness violations outrank stylistic quality improvements.

Examples of high-severity defects:

- explicit user meaning overridden by context;
- required becomes preferred;
- excluded becomes allowed;
- unsupported entity is invented;
- canonical proposal loses provenance;
- unauthorized context reaches the Agent.

---

## 18. Full Regression After Semantic Changes

After each meaningful semantic change:

1. rerun affected focused scenarios;
2. rerun the entire Development set;
3. rerun Validation;
4. compare failure distribution, not only aggregate score.

A fix is not successful if it merely moves failures elsewhere.

---

## 19. Holdout Discipline

Use Holdout only after meaningful milestones such as:

- first complete Agent loop;
- first acceptable Validation plateau;
- major prompt redesign;
- major model change;
- pre-promotion candidate.

If Holdout is repeatedly inspected during tuning, create a new untouched Holdout set before claiming generalization.

---

## 20. Evaluation Tracks

Maintain three separate evidence tracks.

### A. Semantic Quality

Questions:

- Did the Agent understand the information need?
- Did it preserve constraints and authority?
- Did it avoid unsupported inference?
- Did Fidelity Review catch defects?

Primary mechanism:

- broad real-LLM corpus.

### B. Conversational Quality

Questions:

- Did it ask only when useful?
- Was the clarification target correct?
- Did user correction override context?
- Did multi-turn meaning remain stable?

Primary mechanism:

- multi-turn real-LLM scenarios.

### C. Runtime Reliability

Questions:

- Does the logical run survive process failure?
- Are completed paid operations unnecessarily repeated?
- Are duplicate responses idempotent?
- Does cancellation work?
- Does canonical commit remain safe?

Primary mechanism:

- failure injection / Runtime conformance tests.

A production candidate must have credible evidence across all three tracks.

---

## 21. Evaluation Metrics

Avoid relying on one aggregate score.

Track at least:

- Intent fidelity pass rate;
- hard semantic violation count;
- authority violation count;
- clarification correctness;
- unnecessary clarification rate;
- missed blocking clarification rate;
- Fidelity Review catch rate;
- structured-output failure rate;
- context misuse rate;
- regression count by failure class.

Runtime metrics should separately include:

- model calls per completed formation;
- token usage/cost;
- latency;
- retry rate;
- wait/resume success;
- duplicate delivery handling;
- crash-recovery success.

---

## 22. Model and Prompt Changes

Changing any of the following requires semantic regression:

- model;
- provider;
- system instructions;
- few-shot examples;
- output schema;
- tool description;
- tool availability;
- temperature/reasoning settings where configurable.

A prompt is production behaviour and must be versioned.

### Few-shot rule

If few-shot examples are used:

- use cross-domain examples;
- avoid one-domain concentration;
- avoid copying benchmark scenarios verbatim;
- keep examples focused on general semantic principles.

---

## 23. Model Diversity

The architecture must permit provider/model replacement.

However, initial implementation should use **one primary production candidate model** so that evaluation signals remain interpretable.

After the Agent reaches a stable baseline, alternate models may be compared using the same frozen corpus.

Do not tune separate semantic rules for each model unless evidence clearly requires model-specific adapters.

---

## 24. Persistence and Memory Strategy

Initial persistence direction:

- PostgreSQL remains the authoritative PII persistence technology;
- Dapr Runtime state is logically separated from PII domain state;
- WorkingIntent is typed PII Agent state carried durably by Runtime;
- conversation history remains PII-owned;
- Personal State/context remains PII-owned and authorization-controlled;
- no generic vector RAG is required initially.

Memory/context access should be exposed through a small PII-owned `MemoryPort` / context capability.

RAG/vector retrieval may be added only when a concrete retrieval problem demonstrates need.

---

## 25. Runtime and Framework Strategy

Current Runtime implementation decision:

- Dapr Agents / Dapr Runtime.

For Responsibility #1, preferred implementation direction is:

> **PII-owned semantic Agent loop + Dapr Workflow durable control plane + Dapr Agents model/tool primitives.**

Do not expose Dapr-specific types inside Agent/domain contracts.

Do not introduce LangGraph, Temporal or another Agent/orchestration framework unless a concrete capability gap is demonstrated.

---

## 26. Initial Implementation Boundary

The first meaningful implementation should include:

- typed WorkingIntent;
- typed AgentDecision;
- typed ClarificationRequest;
- typed FidelityReview;
- typed IntentProposal;
- real model execution through `ModelPort`;
- complete semantic action loop;
- deterministic canonicalization boundary;
- real-LLM Development corpus execution.

Runtime hardening can deepen after semantic breadth is visible, but the architecture should already support the full lifecycle.

---

## 27. Definition of Progress

Do not measure progress primarily by:

- number of components implemented;
- unit-test count;
- percentage of old code ported;
- successful happy-path demos.

Measure progress by:

- breadth of scenario coverage;
- reduction in general failure classes;
- Validation generalization;
- absence of hard semantic violations;
- runtime reliability evidence.

---

## 28. Promotion Philosophy

Promotion requires evidence that the system is:

- semantically general;
- conversationally responsible;
- operationally dependable;
- provider/framework-decoupled at architecture boundaries.

A beautiful demo is useful, but insufficient.

A large mocked unit-test suite is useful, but insufficient.

A high Development score with poor Validation/Holdout is insufficient.

---

## 29. Immediate Next Step

After this strategy is accepted:

1. create **Intent Formation Agent Evaluation Corpus v0.1**;
2. define Development / Validation / Holdout partitions before implementation tuning;
3. include cross-domain and real-world messy intents;
4. specify behavioural expectations;
5. only then begin the first real-LLM Agent implementation.

---

## 30. Governing Summary

> **Use real models early.**

> **Test breadth before polishing depth.**

> **Improve general failure classes, not individual benchmark cases.**

> **Keep semantic intelligence prompt-native and authority deterministic.**

> **Depend on capabilities, not vendors.**

> **Generalization evidence is part of correctness.**
