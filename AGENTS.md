# AGENTS.md

## Repository mission

Build the new Personalized Information Brief architecture, beginning with three logically separate components:

1. PII Agent Runtime;
2. Intent Formation Agent;
3. Evaluator Harness.

The repository intentionally does not inherit predecessor implementation topology.

## Read before implementation

Use this precedence when decisions conflict:

1. `docs/architecture/core-invariants.md`
2. `docs/contracts/intent-formation-agent-v0.1.md`
3. `docs/architecture/intent-formation-agent-charter-v0.1.md`
4. `docs/architecture/intent-formation-agent-flow-v0.1.md`
5. `docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`
6. `docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md`
7. `docs/strategy/intent-formation-agent-development-evaluation-strategy-v0.1.md`
8. `docs/architecture/repository-structure-v0.1.md`
9. evaluation rubric/corpus
10. implementation

Do not weaken higher-precedence contracts because implementation is inconvenient.

## Development philosophy

- Build for general Intent Formation, not one example/domain.
- Use real LLM calls from the first meaningful semantic implementation.
- Mocks are for deterministic/unit plumbing, not semantic-quality evidence.
- Semantic behavior is prompt-native but not prompt-only.
- Improve general failure classes, never scenario-specific benchmark cases.
- Rerun broad evaluation after meaningful semantic changes.
- Preserve DEV / VALIDATION / HOLDOUT discipline.

## Package policy

Keep Runtime, Agent and Evaluator logically separate.

Production semantic code must not import vendor SDKs.

Concrete technologies belong behind adapters:

- OpenAI -> ModelPort adapter
- Dapr -> AgentRuntimePort adapter
- PostgreSQL -> persistence/memory adapters
- OpenTelemetry -> telemetry adapter

Do not leak Dapr/OpenAI/PostgreSQL/OpenTelemetry types into PII contracts.

Production packages must not depend on evaluator code.

## Initial source structure

Follow `docs/architecture/repository-structure-v0.1.md`.

Use a Python `src/pib` layout and create packages only when real code belongs there.

Major areas:

- `pib.core`
- `pib.agents.intent_formation`
- `pib.runtime`
- `pib.model`
- `pib.memory`
- `pib.persistence`
- `pib.tools`
- `pib.identity`
- `pib.observability`
- `pib.adapters`
- `pib.evaluation`
- `pib.bootstrap`

## Agent semantics

The Intent Formation Agent owns:

- understanding user meaning;
- WorkingIntent;
- ambiguity/gap assessment;
- semantic context use;
- clarification decisions;
- clarification formulation;
- Fidelity Review;
- IntentProposal.

It does not own:

- authentication/authorization enforcement;
- durable execution;
- technical retries;
- persistence mechanics;
- runtime idempotency/concurrency;
- canonical database commit.

## Runtime semantics

The Runtime owns dependable execution and must remain Intent-domain-neutral.

Dapr is the initial implementation, not the PII contract.

Prefer a PII-owned semantic Agent loop with Dapr Workflow durable control rather than leaking Dapr primitives into the Agent.

## Persistence and memory

PostgreSQL is the initial persistence direction.

Keep PII domain state logically separate from Dapr Runtime state.

Do not introduce Redis, vector storage or generic RAG without a demonstrated requirement.

WorkingIntent, conversation evidence, Personal State and canonical Intent are different concepts; do not collapse them into a generic memory blob.

## Evaluation

Canonical corpus:

`evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl`

Canonical rubric:

`evals/intent-formation/evaluation-v0.1/rubric-v0.1.md`

Canonical result schema:

`evals/intent-formation/evaluation-v0.1/evaluation-result.schema.json`

Hard semantic violations cannot be averaged away.

Do not inspect/tune against HOLDOUT during normal development.

## Testing

- unit tests: deterministic behavior, mocks allowed;
- integration tests: adapters/boundaries;
- runtime tests: failure/recovery/idempotency/concurrency;
- semantic evals: real model calls.

A large mocked suite is not semantic-quality evidence.

## Workflow

For non-trivial work:

1. create a focused branch;
2. make one coherent change;
3. run relevant unit/integration tests;
4. run relevant real-model Development evaluation when semantic behavior changes;
5. run Validation for meaningful semantic changes;
6. describe the general failure class addressed;
7. open a PR with evidence;
8. do not merge automatically unless explicitly asked.

Keep PRs understandable and reversible.

## Dependency discipline

Do not add major libraries/services casually.

Any new major dependency must state:

- capability need;
- why current design is insufficient;
- operational cost;
- replaceability impact;
- evidence justifying adoption.

Avoid architecture-by-fashion.

## Stop conditions

Do not silently make architectural decisions when they would materially change:

- Agent/Runtime responsibility boundary;
- canonical state semantics;
- authorization/security boundary;
- evaluation expectations;
- major infrastructure/cost.

Document the decision or raise it explicitly.

Otherwise proceed autonomously and prefer larger coherent implementation steps over tiny PR churn.
