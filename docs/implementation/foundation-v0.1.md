# Executable foundation v0.1

This change implements build-plan work units A and B. It is not the first complete
semantic/runtime milestone. No predecessor source or implementation topology was
copied, and no architecture, corpus, rubric or result schema was weakened.

## Implemented boundaries

- `pib.core`: closed value envelopes, version attribution, PII error categories and
  deterministic canonical acceptance receipt.
- `pib.agents.intent_formation`: typed trusted input, WorkingIntent, semantic
  actions/decisions, clarification, Fidelity Review, proposal and outcomes, plus
  the one-step semantic execution port.
- `pib.runtime`: domain-neutral lifecycle requests/snapshot, durable human input
  envelopes, resource limits and lifecycle port. Payloads are JSON values because
  Runtime must not depend on Intent-specific types. Agent semantic state itself
  remains typed and must be validated when decoded.
- `pib.model`: one-attempt structured execution port, PII-normalized output and
  usage. An adapter submits the supplied output type's schema, validates against
  that type and translates errors. Runtime owns durable execution and retries.
- `pib.memory`, `pib.persistence`, `pib.identity`, `pib.observability`: bounded
  context, original conversation evidence, trusted principal/authorization and
  observable events. Memory and repositories must authorize before reading;
  these protocols do not themselves enforce authorization.
- `pib.bootstrap`: environment settings and explicit dependency composition. No
  fake adapters are selected implicitly. Durable composition must inject a
  Runtime-controlled model capability into the Agent.
- `pib.evaluation`: validated partition selection and an executable inspection
  CLI. No grader, evaluation score or EvaluationResult is fabricated.

## Contract choices and their limits

`WorkingIntent`, `Requirement`, `Meaning`, `Lifecycle` and related types are
**v0.1 candidate semantic schemas expected to evolve based on real-model evaluation
evidence**. Geography, temporal scope, delivery, source requirements and
lifecycle/cadence fields are not a permanently frozen ontology. Freeze
architectural boundaries early; let semantic schema detail evolve from broad
real-model evidence.

Identity, memory, model, observability and persistence data contracts live in
their respective `models.py` modules; `ports.py` modules define protocol interfaces.
Semantic/domain code imports PII-owned data models directly.

Pydantic is the sole production dependency, already anticipated in the structure
policy. It supplies local validation, JSON round trips and schema export instead
of a custom schema system. It adds no service or operational infrastructure. The
PII contracts remain repository-owned; provider/framework types do not cross them.
Development tools are pytest, Ruff, mypy and the Python build frontend.

Meaning carries authority and evidence references. Requirements carry strength,
polarity and a separately supported condition. Lifecycle and cadence remain
distinct, and unresolved/broad meaning need not be made artificially complete.
Original wording belongs to evidence, not a rewritten summary. A proposal requires
provenance and a passing review of its own revision; a proposal decision must match
the current working state. These are structural guards, not semantic fidelity
proof or full deterministic canonical validation.

`COMPLETE` is a semantic action, with controlled inability to resolve represented
by a stop decision. Successful `Complete` is an integration outcome carrying a
canonical receipt; it is not a model-selected canonical mutation. Runtime
`COMPLETED` independently denotes execution lifecycle, not canonical acceptance.

Frozen envelopes prevent assignment, but JSON-compatible mappings are not deeply
immutable. Revalidate at ingress/checkpoint decode; do not bypass validation using
`model_construct` or unvalidated `model_copy` updates.

Runtime requests include stable idempotency keys, principal, expected revision and
resume version attribution. Atomic deduplication, ownership, compatibility,
interaction matching, cancellation and replay are obligations of the next adapter
implementation, not guarantees delivered by these type definitions. Long human
waits are distinct from operation timeouts. There is no in-memory pseudo-runtime.

Because the canonical corpus is one mixed JSONL file, the reader decodes each row
to select its partition. It materializes/validates only the requested partition,
does not print skipped content, sanitizes malformed-row diagnostics, and refuses
HOLDOUT before opening the file unless milestone opt-in is supplied. Development
checks load all 34 Development rows; Validation/HOLDOUT content is not used for
tuning or type fixtures.

Local schemas are candidates, not provider-proven production schemas. The next
OpenAI adapter must establish acceptance for each exact production schema version
and preserve evidence separately from local schema validation (core invariant 20).
The referenced `docs/architecture/provider-schema-acceptance.md` is absent in the
bootstrap repository; invariant 20 remains authoritative despite that missing link.

## Executable evidence

Install in a virtual environment with `python -m pip install -e ".[dev]"`, then:

```text
python -m pytest
python -m ruff check .
python -m ruff format --check .
python -m mypy
python -m pib.evaluation inspect-corpus --partition development
python -m build
```

Tests exercise validation, contradictory envelopes, local schema export, durable
JSON round trips, composition/model-port plumbing, production dependency rules
and partition discipline. They are deterministic foundation tests. CI repeats
checks on Python 3.11 and 3.14. No real-model, infrastructure integration, Runtime
conformance or semantic Development/Validation evidence is claimed in this PR.

## Deliberately deferred and next coherent change

Implement the real OpenAI adapter immediately next, followed in the same coherent
change by the whole major semantic Agent vocabulary and versioned cross-domain
prompts. Establish provider acceptance before calling the schema production-proven.
No semantic implementation is considered complete from mocked tests.

Dapr durability/controlled activities, PostgreSQL persistence, deterministic
canonical validation/atomic commit, tools and OpenTelemetry exporters follow with
real code in adapter packages. No empty adapter/prompt/tool package is created.
Canonical schema, transaction and idempotency-storage decisions are deferred to
the actual canonical boundary rather than frozen by a speculative repository API.

Build executable grading promptly: preserve raw outputs, validate canonical
EvaluationResult, run all 34 Development cases with the real model, classify
general failure classes, and obtain human calibration on 10–15 cases before tuning.
Meaningful semantic changes require full Development and milestone Validation
(three trials each). Runtime failure injection remains a separate evidence track.
