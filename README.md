# Personalized Information Brief

A clean implementation repository for the next PII architecture, starting with Responsibility #1 — the Intent Formation Agent.

This repository intentionally begins with a minimal architecture baseline rather than copying the existing implementation tree.

## Initial architecture baseline

- Core PII invariants
- PII Agent Runtime capability contract
- Agent Runtime framework ADR
- Intent Formation Agent Charter
- Intent Formation Agent Contract
- Intent Formation Agent Flow

Source architecture: `suyog19/personalized-information-intelligence`.

Additional historical contracts, implementation code, and evaluation assets should be brought over only when a concrete implementation need justifies them.


## Documents

- [Run the local web experience](docs/implementation/local-web-experience-v0.1.md)
- [Local DEV AWS access with temporary credentials](docs/development/aws-dev-access.md)
- [Local Docker DEV environment](docs/architecture/local-docker-dev-environment-v0.1.md)
- [Windows Docker DEV commands and troubleshooting](docs/development/local-docker-dev.md)

- [Core invariants](docs/architecture/core-invariants.md)
- [PII Agent Runtime capability contract](docs/architecture/pii-agent-runtime-capability-contract-v0.1.md)
- [Agent Runtime framework ADR](docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md)
- [Intent Formation Agent Charter](docs/architecture/intent-formation-agent-charter-v0.1.md)
- [Intent Formation Agent Contract](docs/contracts/intent-formation-agent-v0.1.md)
- [Intent Formation Agent Flow](docs/architecture/intent-formation-agent-flow-v0.1.md)

These six documents are the initial architecture authority for implementation work in this repository.


## Product experience

- [User Experience Contract v0.1](docs/product/user-experience-v0.1.md)
- [Product API Contract v0.1](docs/contracts/product-api-v0.1.md)
- [Application Orchestration and Product Boundary v0.1](docs/architecture/application-orchestration-product-boundary-v0.1.md)
- [User-Facing Intent Representation v0.1](docs/architecture/user-facing-intent-representation-v0.1.md)
- [User-Facing Intent Representation Contract v0.1](docs/contracts/user-facing-intent-representation-v0.1.md)

## Development strategy

- [Intent Formation Agent Development & Evaluation Strategy v0.1](docs/strategy/intent-formation-agent-development-evaluation-strategy-v0.1.md)


## Evaluation

- [Responsibility #1 promotion status and fresh Validation evidence](docs/status/responsibility-one-promotion-status-v1.md)
- [Responsibility #1 general semantic corrections and pre-Validation status](docs/status/responsibility-one-semantic-regression-v0.5.md)

- [Intent Formation Agent Evaluation Corpus v0.1](evals/intent-formation/corpus-v0.1/README.md)


- [Intent Formation Evaluation Rubric v0.1](evals/intent-formation/evaluation-v0.1/rubric-v0.1.md)


## Implementation readiness

- [Repository Structure and Dependency Policy v0.1](docs/architecture/repository-structure-v0.1.md)
- [First Implementation Build Plan v0.1](docs/implementation/first-build-plan-v0.1.md)

Codex should follow the repository-level instructions in [AGENTS.md](AGENTS.md).

## Python foundation

Requires Python 3.11 or later. Create and activate a virtual environment, then:

```text
python -m pip install -e ".[dev,openai]"
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pib.evaluation inspect-corpus --partition development
python -m build
```

This foundation provides PII-owned Agent/Runtime/model/memory/persistence/identity/
telemetry contracts, explicit composition and a validated corpus-inspection command.
The first semantic Agent now executes real structured model calls and explicit
Fidelity Review. Durable Runtime execution and semantic graders remain subsequent work.

Set `PIB_MODEL` explicitly for the model adapter; settings have no assumed
production model. Optional bootstrap settings are `PIB_MODEL_PROVIDER` and
`PIB_CORPUS_PATH`. Secrets remain outside printable settings.

See [foundation decisions and limits](docs/implementation/foundation-v0.1.md).

## Real Development observations

Supply `OPENAI_API_KEY` through the environment and set `PIB_MODEL` to an available
OpenAI model. On PowerShell, for the model used in the recorded first observations:

```powershell
$env:PIB_MODEL = 'gpt-6-sol'
python -m pib.evaluation check-schemas --output evals/intent-formation/results/schema-check
python -m pib.evaluation run-agent --scenario IF-DEV-001 --scenario IF-DEV-004 --output evals/intent-formation/results/smoke.jsonl
```

Output paths must be new. `run-agent` accepts 1–10 distinct Development IDs only.
These commands incur real API usage and preserve bounded structured observations;
they do not grade or score semantic quality. Keys are never part of printable settings.

See [semantic implementation and limits](docs/implementation/real-semantic-agent-v0.1.md)
and [first real-model evidence](evals/intent-formation/evidence/semantic-v0.1/README.md).
