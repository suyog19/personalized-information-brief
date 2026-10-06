# First Implementation Build Plan v0.1

**Status:** Ready for implementation  
**Recorded:** 6 October 2026  
**Repository:** `suyog19/personalized-information-brief`

## 1. Goal

Build the first usable, evaluable implementation of three cooperating components:

1. **PII Agent Runtime**
2. **Intent Formation Agent**
3. **Evaluator Harness**

The first build is not a narrow domain-specific vertical slice.

It should establish the full architectural skeleton early, use the real configured LLM for semantic behavior, and run the existing broad Development corpus as soon as the Agent can produce structured outcomes.

---

## 2. Build Principle

> **Build the whole skeleton early; deepen quality through broad evaluation.**

Do not fully polish one path before the rest of the architecture exists.

The first implementation should support the major semantic/runtime lifecycle:

```text
start
  ↓
understand / assess
  ↓
seek context when needed
  ↓
clarify when needed
  ↓
durable wait/resume
  ↓
Fidelity Review
  ↓
IntentProposal
  ↓
deterministic canonicalization boundary
  ↓
complete
```

---

## 3. Work Unit A — Python Project Foundation

Create:

- `pyproject.toml`;
- `src/pib/` package;
- formatting/lint/test configuration;
- typed settings/composition root;
- minimal dependency set;
- test package layout.

Initial dependencies should be only those required for the first implementation.

Expected likely dependencies:

- Pydantic;
- Dapr/Dapr Agents SDK packages needed by the Runtime adapter;
- OpenAI SDK only inside the OpenAI adapter;
- PostgreSQL driver;
- OpenTelemetry packages as actually needed;
- pytest.

Do not add Redis/vector/RAG/multi-agent frameworks.

---

## 4. Work Unit B — PII-Owned Core Types and Ports

Implement the smallest stable PII-owned contracts needed for the three components.

### Intent Formation types

At minimum:

- `WorkingIntent`;
- `AgentDecision`;
- `ClarificationRequest`;
- `FidelityReview`;
- `IntentProposal`;
- semantic terminal outcomes.

### Runtime types

At minimum:

- `AgentRunId`;
- run lifecycle/status;
- start/resume/cancel/status request/result types;
- durable user-input request/result;
- controlled execution error categories.

### Ports

Start with small interfaces for:

- `ModelPort`;
- `AgentRuntimePort`;
- `MemoryPort`;
- persistence repositories needed by the first run;
- `TelemetryPort`;
- identity/authorization boundary as required.

Do not invent methods for hypothetical future capabilities.

---

## 5. Work Unit C — Real Model Adapter Early

Implement the real model adapter immediately after the port exists.

Requirements:

- real configured model call;
- structured output;
- provider errors translated to PII-owned errors;
- token/cost/latency metadata captured where available;
- no OpenAI SDK object leaks outside the adapter.

A semantic capability is not considered implemented based only on a fake model.

---

## 6. Work Unit D — Intent Formation Semantic Agent Skeleton

Implement the complete major semantic action vocabulary early:

- `UNDERSTAND_INPUT`;
- `UPDATE_WORKING_INTENT`;
- `ASSESS_UNCERTAINTY`;
- `SEEK_AUTHORIZED_CONTEXT`;
- `REQUEST_USER_INPUT`;
- `REVIEW_FIDELITY`;
- `PROPOSE_INTENT`.

The implementation may initially use a small number of real model calls rather than one model call per conceptual action.

The contract defines semantic behavior, not mandatory call count.

Prompts should be:

- versioned;
- cross-domain;
- free of scenario identifiers;
- free of RBI/domain-specific hacks;
- structured-output oriented.

---

## 7. Work Unit E — Runtime Skeleton

Implement the PII Runtime abstraction and Dapr adapter.

For the first build, support:

- start Agent run;
- durable workflow execution;
- model activity execution;
- durable WorkingIntent/state;
- external-event wait for user clarification;
- resume same logical run;
- bounded retry;
- cancellation;
- run status;
- resource/clarification counters;
- basic tracing.

Do not expose Dapr types through `AgentRuntimePort`.

---

## 8. Work Unit F — Memory / Context

Implement a deliberately small `MemoryPort`.

Initial needs:

- conversation evidence lookup;
- bounded authorized Personal State/context lookup;
- prior CanonicalIntent lookup only when the Agent requests it and the use case requires it.

Initial persistence may use PostgreSQL.

No generic embedding/vector retrieval is required.

Memory queries should express semantic need, not "give me all memory."

---

## 9. Work Unit G — Deterministic Canonicalization Boundary

Implement a minimal deterministic boundary that:

- validates IntentProposal shape;
- checks required semantic invariants;
- checks provenance/authority requirements that are mechanically enforceable;
- performs version/ownership checks;
- persists CanonicalIntent atomically/idempotently.

The Agent cannot call database commit directly.

The canonicalization boundary must remain independently testable.

---

## 10. Work Unit H — Evaluator Harness

Implement the harness early enough that the first semantic Agent output can be evaluated automatically.

Required initial capabilities:

- load corpus JSONL;
- select partition/scenario;
- invoke real Agent;
- capture observable output/semantic events;
- run deterministic graders;
- run model semantic graders;
- validate/write `EvaluationResult`;
- aggregate failure classes and basic metrics.

Suggested command shape:

```text
python -m pib.evaluation run --partition development
```

The exact CLI may differ.

Provider/framework-specific grader implementations must sit behind PII-owned evaluation interfaces.

---

## 11. First Broad Evaluation Gate

As soon as the whole skeleton can execute scenarios:

1. run all 34 Development scenarios against the real model;
2. do not immediately patch individual failures;
3. classify failure classes;
4. manually inspect representative outputs;
5. human-grade approximately 10–15 cases;
6. calibrate the semantic grader;
7. prioritize the highest-severity/general failure classes.

This is the first meaningful product evidence.

A low score is acceptable at this stage.

A narrow green demo is not the goal.

---

## 12. Validation Gate

After the first general improvement cycles:

- run all Development;
- run Validation;
- use 3 trials per Validation scenario at meaningful milestones;
- inspect failure distribution across domains/tags;
- reject changes that improve Development while materially degrading Validation.

Do not inspect Holdout during ordinary tuning.

---

## 13. Runtime Conformance Gate

In parallel with semantic stabilization, implement failure-injection tests for:

- crash after model completion;
- duplicate clarification response;
- long WAITING_FOR_USER restart/resume;
- provider transient failure;
- cancellation while waiting;
- concurrent resume;
- lost acknowledgement after canonical commit;
- stale response after cancellation.

These should validate the Runtime independently of semantic model quality.

---

## 14. Initial Definition of Done

The first implementation milestone is complete when:

### Runtime
- can durably start/wait/resume/complete one Agent run;
- handles duplicate/cancel/retry basics;
- passes initial Runtime conformance scenarios.

### Agent
- supports the complete major semantic lifecycle;
- uses the real LLM;
- produces typed outputs;
- performs explicit Fidelity Review;
- can clarify and resume;
- produces IntentProposal through the deterministic boundary.

### Evaluator
- can run the Development corpus automatically;
- produces schema-valid EvaluationResults;
- reports general failure classes;
- semantic grader has initial human calibration.

### Architecture
- vendor types remain inside adapters;
- PostgreSQL domain state and Dapr state remain logically separated;
- no domain-specific hacks;
- no generic RAG/vector system without evidence.

---

## 15. PR Strategy

Prefer **larger coherent PRs** rather than one PR per tiny class.

Suggested initial PR sequence:

1. project foundation + core types/ports;
2. real model adapter + first semantic Agent skeleton;
3. Dapr Runtime skeleton + wait/resume;
4. persistence/memory + canonicalization boundary;
5. evaluator harness + first broad Development run;
6. improvements by general failure class.

The exact grouping may change if a different coherent cut is clearer.

Do not create a long chain of tiny scaffolding PRs with no executable evidence.

---

## 16. Decision Escalation

Codex may proceed autonomously on ordinary implementation details.

Pause for architectural review only when a decision materially changes:

- Agent vs Runtime ownership;
- canonical state semantics;
- authorization/security boundary;
- major dependency/service;
- persistence architecture;
- evaluation expectations;
- meaningful cost/operational footprint.

Otherwise implement the simplest design consistent with the contracts.

---

## 17. Governing Summary

> **Runtime, Agent and Evaluator are all first-class deliverables.**

> **Real LLM early.**

> **Whole skeleton before deep polishing.**

> **Broad evaluation before confidence.**

> **Ports at architectural boundaries; adapters at the edge.**

> **No domain-specific shortcut gets to define the Agent.**
