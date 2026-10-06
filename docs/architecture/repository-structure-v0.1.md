# Repository Structure and Dependency Policy v0.1

**Status:** Accepted implementation policy candidate  
**Recorded:** 6 October 2026  
**Repository:** `suyog19/personalized-information-brief`

## 1. Purpose

This document defines the initial source-code structure and dependency direction for the new Personalized Information Brief implementation.

The repository is building three primary components:

1. **PII Agent Runtime**
2. **Intent Formation Agent**
3. **Evaluator Harness**

They are logically separate units and must remain separable in code.

The design also preserves replaceable boundaries around model providers, Agent frameworks, persistence, memory/context, tools, observability and identity/authorization.

---

## 2. Governing Principle

> **Separate by responsibility, depend on PII-owned contracts, and isolate technology adapters at the edges.**

Do not organize production code around vendor names or around the current implementation technology.

Examples:

Good:

```text
pib/runtime/
pib/model/
pib/memory/
pib/persistence/
```

Bad:

```text
pib/dapr_everything/
pib/openai_logic/
pib/postgres_domain/
```

Vendor-specific code belongs under adapters.

---

## 3. Initial Repository Layout

Use a standard Python `src` layout.

```text
personalized-information-brief/
│
├── pyproject.toml
├── README.md
├── AGENTS.md
│
├── docs/
│   ├── architecture/
│   ├── contracts/
│   └── strategy/
│
├── evals/
│   └── intent-formation/
│       ├── corpus-v0.1/
│       ├── evaluation-v0.1/
│       └── results/                 # generated evidence, normally ignored or selectively retained
│
├── src/
│   └── pib/
│       ├── core/
│       │   ├── models/
│       │   ├── errors/
│       │   └── types/
│       │
│       ├── agents/
│       │   └── intent_formation/
│       │       ├── models/
│       │       ├── prompts/
│       │       ├── policies/
│       │       ├── capabilities/
│       │       └── agent.py
│       │
│       ├── runtime/
│       │   ├── models/
│       │   ├── ports/
│       │   ├── policies/
│       │   └── service.py
│       │
│       ├── model/
│       │   ├── ports/
│       │   └── models/
│       │
│       ├── memory/
│       │   ├── ports/
│       │   └── models/
│       │
│       ├── persistence/
│       │   ├── ports/
│       │   └── models/
│       │
│       ├── tools/
│       │   ├── ports/
│       │   └── models/
│       │
│       ├── identity/
│       │   ├── ports/
│       │   └── models/
│       │
│       ├── observability/
│       │   ├── ports/
│       │   └── models/
│       │
│       ├── adapters/
│       │   ├── dapr/
│       │   ├── openai/
│       │   ├── postgres/
│       │   └── opentelemetry/
│       │
│       ├── evaluation/
│       │   ├── harness/
│       │   ├── graders/
│       │   ├── metrics/
│       │   └── models/
│       │
│       └── bootstrap/
│           ├── composition.py
│           └── settings.py
│
└── tests/
    ├── unit/
    ├── integration/
    ├── runtime/
    └── evaluation/
```

This is a target shape, not a requirement to create empty directories immediately. Create packages when the first real code belongs there.

---

## 4. Primary Component Boundaries

### 4.1 `pib.agents.intent_formation`

Owns semantic intelligence for Responsibility #1.

It may contain:

- `WorkingIntent`;
- `AgentDecision`;
- `ClarificationRequest`;
- `FidelityReview`;
- `IntentProposal`;
- prompt/instruction assets;
- semantic policies;
- Agent-native capabilities;
- Intent Formation control logic.

It must not contain:

- Dapr APIs;
- OpenAI SDK objects;
- SQL;
- HTTP transport;
- database transaction logic;
- OpenTelemetry SDK calls;
- Runtime retry/checkpoint implementation.

### 4.2 `pib.runtime`

Owns PII's framework-independent Agent Runtime abstraction.

It may contain:

- Agent-run lifecycle types;
- start/resume/cancel/status ports;
- model/tool execution coordination contracts;
- durable wait abstraction;
- retry/cancellation/resource policies;
- runtime-level idempotency/concurrency contracts.

It must not contain Intent Formation semantics.

Dapr implements this package through an adapter.

### 4.3 `pib.evaluation`

Owns the Evaluator Harness.

It may contain:

- corpus loading;
- Agent invocation;
- deterministic graders;
- semantic grader orchestration;
- `EvaluationResult` production;
- repeated-trial execution;
- metrics aggregation;
- failure taxonomy reporting;
- human-adjudication support.

Production Agent/Runtime code must never import from `pib.evaluation`.

The Evaluator may depend on public Agent/Runtime interfaces.

---

## 5. Port and Adapter Boundaries

The following boundaries should exist from the beginning, but remain deliberately small.

### Model

PII-owned interface:

```text
ModelPort
```

Initial adapter:

```text
OpenAIModelAdapter
```

Agent code must not import the OpenAI SDK.

### Agent Runtime

PII-owned interface:

```text
AgentRuntimePort
```

Initial adapter:

```text
DaprAgentRuntimeAdapter
```

Agent/domain code must not expose Dapr Workflow IDs or Dapr state types.

### Persistence

PII-owned repositories/ports define required persistence semantics.

Initial adapter:

```text
PostgreSQL
```

Domain code must not depend on SQL/ORM row types.

### Memory / Context

PII-owned interface:

```text
MemoryPort
```

Initial implementation may use PostgreSQL-backed PII data.

Memory is an authorized context capability, not a generic untyped memory blob.

### Observability

PII-owned semantic/runtime telemetry interface.

Initial adapter:

```text
OpenTelemetry
```

Business/Agent code emits PII-owned events rather than importing OpenTelemetry SDK primitives.

### Identity / Authorization

PII-owned principal and authorization request/result models.

Concrete IAM integration remains outside semantic Agent reasoning.

---

## 6. Dependency Direction

The dependency direction must remain acyclic and inward-facing.

Conceptually:

```text
                      bootstrap/composition
                         /      |       \
                        v       v        v
                    adapters  runtime  evaluation
                       |        |         |
                       v        v         v
                      ports <- agents <- evaluation uses public APIs
                         \      /
                          v    v
                           core
```

More practically:

### Allowed

- `agents` -> `core`, PII-owned ports/models
- `runtime` -> `core`, Runtime-owned ports/models
- `adapters` -> ports/contracts they implement
- `evaluation` -> public Agent/Runtime interfaces and evaluation models
- `bootstrap` -> everything necessary for composition

### Forbidden

- `core` -> adapters
- `agents` -> Dapr/OpenAI/PostgreSQL/OpenTelemetry SDKs
- `runtime` -> Intent Formation-specific semantic policy
- production packages -> `evaluation`
- adapter A -> adapter B merely for convenience
- domain types -> ORM/provider/framework types

---

## 7. Composition Root

Concrete technology selection occurs only in the composition root.

Example:

```text
bootstrap/composition.py

ModelPort          -> OpenAIModelAdapter
AgentRuntimePort   -> DaprAgentRuntimeAdapter
PersistencePort    -> PostgreSQLAdapter
MemoryPort         -> PostgreSQLMemoryAdapter
TelemetryPort      -> OpenTelemetryAdapter
```

Tests and evaluation runs may compose alternate adapters.

No Agent constructor should create its own OpenAI/Dapr/PostgreSQL client.

---

## 8. Dapr Boundary

Dapr is the selected initial Runtime implementation, not PII's semantic architecture.

Dapr-specific code belongs under:

```text
pib/adapters/dapr/
```

It may implement:

- workflow orchestration;
- durable activity execution;
- external-event wait/resume;
- retry/timeouts;
- runtime persistence integration;
- cancellation;
- Dapr-specific telemetry integration.

Dapr types must be translated to PII-owned Runtime types at the adapter boundary.

---

## 9. PostgreSQL Boundary

PostgreSQL remains the initial persistence technology.

Use one PostgreSQL instance where practical, with **logical separation** between:

1. PII authoritative/domain persistence;
2. Dapr Runtime/workflow state.

Do not access Dapr-managed tables from PII domain repositories.

Do not treat Dapr state as CanonicalIntent/Personal State.

---

## 10. Memory Boundary

Initial memory strategy:

- `WorkingIntent` -> Agent working state persisted durably by Runtime;
- conversation evidence -> PII-owned persistence;
- Personal State -> PII-owned authorized persistence;
- prior CanonicalIntent -> PII-owned persistence;
- generic vector RAG -> not initially required.

Do not create one generic `memory: dict` that mixes these concepts.

RAG/vector retrieval may be introduced later behind `MemoryPort` only when a concrete retrieval problem justifies it.

---

## 11. Prompt Assets

Prompts are production code.

Store Intent Formation prompt/instruction assets under:

```text
pib/agents/intent_formation/prompts/
```

Requirements:

- version prompt assets;
- cross-domain semantics;
- no benchmark scenario IDs;
- no single-domain prompt shaping;
- real-LLM regression required for meaningful prompt changes.

The evaluator's grader prompts belong under:

```text
pib/evaluation/graders/
```

Do not mix Agent prompts and grader prompts.

---

## 12. Tests versus Evaluations

Keep ordinary tests and semantic evaluations conceptually separate.

### `tests/unit`

Pure deterministic behavior:

- schema validation;
- policy counters;
- helper functions;
- mapping/translation;
- failure classification.

Mocks are appropriate.

### `tests/integration`

Adapter/component integration:

- PostgreSQL repositories;
- Dapr adapter boundaries;
- model adapter contract;
- authorization plumbing.

### `tests/runtime`

Reliability/conformance:

- crash recovery;
- duplicate resume;
- cancellation;
- idempotency;
- concurrency;
- lost acknowledgement.

### `evals/` + `pib.evaluation`

Real-model semantic/conversational evaluation.

Do not claim semantic quality from mocked unit tests.

---

## 13. Public Types versus Adapter Types

PII-owned boundary types should use:

- dataclasses or Pydantic models as appropriate;
- explicit enums;
- bounded structured errors;
- stable references rather than opaque vendor objects.

Adapter types must remain internal to adapters.

If a provider type is needed by multiple core packages, define the PII concept first rather than promoting the vendor object.

---

## 14. Error Boundary

Use PII-owned error/result categories at architectural boundaries.

Examples:

```text
ModelUnavailable
AuthorizationDenied
PersistenceUnavailable
ResourceLimitReached
RunCancelled
InvalidStructuredOutput
```

Provider-specific exceptions are translated inside adapters.

Semantic outcomes such as `NEEDS_USER_INPUT` are not infrastructure exceptions.

---

## 15. Configuration

Configuration belongs outside semantic Agent code.

Use typed settings at the composition/application boundary for:

- provider/model;
- Dapr endpoints/components;
- PostgreSQL connection;
- retry limits;
- resource/cost limits;
- prompt versions;
- grader model configuration.

Do not read environment variables throughout domain/Agent code.

---

## 16. Initial Technology Direction

The initial implementation is expected to use:

- Python;
- Pydantic;
- Dapr Workflow / Dapr Agents primitives behind the Runtime adapter;
- OpenAI behind `ModelPort`;
- PostgreSQL;
- OpenTelemetry;
- real-model evaluation from the first meaningful semantic implementation.

These are implementation choices behind PII-owned boundaries.

---

## 17. Avoid Premature Infrastructure

Do not add without demonstrated need:

- Redis;
- vector database;
- generic RAG;
- Kafka;
- multiple services;
- Kubernetes;
- additional Agent frameworks;
- generic plugin systems;
- elaborate DI frameworks.

A modular monolith is the default application topology.

Logical separation is mandatory; network separation is not.

---

## 18. PR Policy for New Dependencies

Any new major framework/service dependency should state:

1. what PII capability requires it;
2. why the current abstractions cannot satisfy the need;
3. what new operational burden it introduces;
4. how replaceability is preserved;
5. what evaluation/test evidence justifies it.

Do not add technology because it is conventional in Agent systems.

---

## 19. Codex Implementation Rule

Codex should implement against the architecture and contracts in this repository.

When implementation convenience conflicts with:

1. `docs/architecture/core-invariants.md`;
2. Intent Formation Agent Charter/Contract/Flow;
3. Agent Runtime capability contract;
4. Development & Evaluation Strategy;
5. this repository structure policy;

the higher-level architecture wins.

Do not weaken contracts or evaluation expectations to make implementation easier.

---

## 20. Governing Summary

> **Three primary components: Runtime, Agent, Evaluator.**

> **Separate packages, explicit ports, adapters at the edge.**

> **Capability continuity; implementation replaceability.**

> **Prompt-native semantics; deterministic authority.**

> **Real LLM evaluation early.**

> **Modular monolith first; infrastructure only when earned.**
