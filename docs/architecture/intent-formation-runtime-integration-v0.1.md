# Intent Formation Agent — Full Runtime Integration v0.1

**Status:** Target architecture contract  
**Responsibility:** #1 — Conversational Intent Formation  
**Recorded:** 6 October 2026  
**Runtime capability contract:** [PII Agent Runtime Capability Contract v0.1](pii-agent-runtime-capability-contract-v0.1.md)  
**Runtime framework ADR:** [Dapr Agents Runtime Framework Selection](adr-pii-agent-runtime-framework-selection-v1.md)  
**Agent contract:** [Intent Formation Agent Contract v0.1](../contracts/intent-formation-agent-v0.1.md)  
**Canonical boundary:** [Canonical Intent Canonicalization Boundary v0.1](canonical-intent-canonicalization-boundary-v0.1.md)
**Current DEV deployment:** [Local Docker DEV Environment v0.1](local-docker-dev-environment-v0.1.md)

## 1. Purpose

This document defines the complete production-oriented Runtime integration required to run Responsibility #1 dependably.

It is intentionally **not** a “smallest useful slice” or demo-only runtime.

The implementation target is:

> **Responsibility #1 runs end to end on the real PII Agent Runtime, with durable execution, durable human wait/resume, operation-aware retry, idempotency, concurrency control, cancellation, resource governance, version compatibility, production persistence, canonicalization handoff, observability and recovery behavior implemented coherently.**

The conformance scenarios in the Runtime ADR are acceptance tests for this implementation. They do not define or limit its scope.

Future PII Agents may reuse the resulting runtime capabilities, but this document does not generalize beyond requirements demonstrated by Responsibility #1.

## 2. Governing principles

### 2.1 Ownership

> **The Agent owns semantic reasoning.**  
> **The Runtime owns dependable execution, control and operational trust.**  
> **The Canonicalization Boundary owns deterministic acceptance of canonical Intent.**

No layer may silently take ownership of another layer's responsibility.

### 2.2 State separation

~~~text
Agent Working State
!= Runtime Execution State
!= Canonical PII Domain State
~~~

Dapr workflow state is Runtime state, not CanonicalIntent.

### 2.3 Framework containment

PII depends on PII-owned Runtime contracts.

Dapr-specific types, workflow IDs, retry objects, actor IDs and state-store schemas MUST remain inside the Runtime adapter/bootstrap/infrastructure layers.

### 2.4 Durable execution is not exactly-once side effects

Dapr's durable workflow engine provides replay/recovery, but external model/tool/domain calls still require explicit idempotency or operation records where duplicate execution could cost money, create side effects or corrupt state.

## 3. Current baseline

The repository already contains:

- a framework-independent AgentRuntimePort;
- runtime lifecycle models for start/status/resume/cancel;
- explicit resource limits and usage;
- the semantic IntentFormationAgent;
- model, memory, authorization and telemetry ports;
- a deterministic IntentProposal → CanonicalIntent boundary;
- optimistic concurrency and idempotent canonical commit semantics;
- an accepted ADR selecting Dapr Agents as the initial Runtime framework.

These are foundations, not yet a complete durable runtime.

In particular, the current Intent Formation Agent directly invokes ModelPort and MemoryPort from inside step().

Therefore:

> Merely placing IntentFormationAgent.step() inside a durable workflow is insufficient.

If a process fails after a paid model invocation succeeds but before the outer Agent step is durably recorded, replaying the whole step could repeat the paid call.

The Runtime integration MUST therefore establish durable/idempotent operation boundaries around model and consequential capability execution as well as around the outer Agent run.

## 4. Target end-to-end flow

~~~text
Authenticated user request
        |
        v
PII Runtime API
  start / resume / cancel / status
        |
        v
Authorization + idempotent command admission
        |
        v
PII Runtime Run Record
        |
        v
Dapr-backed durable execution
        |
        +--> Agent semantic step
        |       |
        |       +--> durable model operation
        |       +--> durable context/tool operation
        |       +--> semantic events
        |
        +--> REQUEST_USER_INPUT
        |       |
        |       v
        |   durable checkpoint
        |       |
        |   WAITING_FOR_USER
        |       |
        |   external resume event
        |       |
        |       v
        |   same logical Agent run
        |
        +--> IntentProposal
                |
                v
        CanonicalizationService
                |
                v
        atomic CanonicalIntent commit
                |
                v
        Runtime COMPLETED
        result_ref -> canonical_ref/version
~~~

The Runtime may restart at any point without silently restarting semantic work from the beginning.

## 5. Runtime-owned durable records

Responsibility #1 requires durable Runtime records independent of Dapr's internal workflow history.

### 5.1 AgentRunRecord

PII owns a durable run record containing at least:

- agent_run_id;
- trusted principal/user/tenant reference;
- conversation_id;
- agent definition;
- status: CREATED, RUNNING, WAITING_FOR_USER, COMPLETED, FAILED or CANCELLED;
- monotonic run revision;
- VersionEnvelope;
- ResourceLimits and persisted ResourceUsage;
- working-state reference;
- pending-interaction reference;
- result reference;
- bounded ControlError where failed;
- audit timestamps.

The public RunSnapshot remains the stable PII-facing projection.

### 5.2 RuntimeCommandRecord

Start, resume and cancel are idempotent commands.

A durable command record retains agent run, command type, idempotency key, request fingerprint, outcome and resulting run revision/reference.

Same key + same logical command replays the recorded outcome. Same key + materially different command fails deterministically.

### 5.3 RuntimeOperationRecord

Consequential execution operations require durable operation identity.

Each record captures:

- agent_run_id;
- operation_ref;
- operation type: MODEL, CONTEXT, TOOL or CANONICALIZE;
- request fingerprint;
- status: STARTED, SUCCEEDED or FAILED;
- attempt count;
- result reference and/or bounded durable result payload;
- provider/tool attribution;
- usage, cost and latency where available;
- bounded error.

The invariant is:

> A completed consequential operation can be recognized and safely replayed after process failure without blindly repeating the external call.

### 5.4 PendingInteractionRecord

A durable user wait is first-class state containing interaction_ref, agent_run_id, run revision, input schema version, request payload, OPEN/ANSWERED/CANCELLED status, accepted response evidence reference and resume idempotency identity.

Only one logical response may transition an OPEN interaction.

## 6. Persistence architecture

### 6.1 PostgreSQL is the production durability substrate

Responsibility #1 must not remain dependent on process-local in-memory repositories for production-oriented completion.

Use PostgreSQL for PII-owned durable records including:

- Agent runs;
- runtime command/idempotency records;
- runtime operation records;
- pending interactions;
- conversation evidence;
- evidence metadata;
- CanonicalIntent history and canonicalization idempotency records.

The implementation may use one PostgreSQL server/database for the current monolith while preserving logical table ownership.

### 6.2 Dapr workflow state

Dapr Workflows/Durable Agents require an actor/workflow-compatible state store.

Use a separate Dapr state-store component backed by PostgreSQL v2 with actorStateStore=true, unless implementation evidence reveals a concrete incompatibility.

Dapr's PostgreSQL v2 state store currently supports Actors and Workflow. The Dapr-managed workflow tables/state are Runtime infrastructure state and MUST NOT be treated as authoritative PII domain tables.

### 6.3 Why both Dapr workflow state and PII Runtime records exist

Dapr history answers: **Where should durable execution resume?**

PII Runtime records answer: **What logical run/operation/command happened, under which user/version/idempotency boundary, and what stable outcome may safely be reused?**

Do not reverse-engineer Dapr workflow internals as PII domain state.

## 7. Dapr execution model

Dapr Agents v1.0 provides workflow-backed DurableAgent execution, while Dapr Workflows provide durable external-event waits.

PII will use these capabilities behind its Runtime adapter while retaining PII-owned lifecycle contracts.

### 7.1 Stable identifier mapping

PII agent_run_id remains the stable public/runtime identity. Any Dapr workflow instance ID is an internal mapping and must not become a domain identifier.

### 7.2 Replay-safe orchestration

Workflow/orchestration code must remain deterministic according to Dapr Workflow constraints. External I/O occurs through activities/runtime operations, not directly from replay logic.

## 8. Agent execution integration

### 8.1 Preserve the PII-owned semantic Agent

Do not replace the existing IntentFormationAgent with a generic Dapr autonomous Agent whose internal semantics differ.

The existing PII Agent remains authoritative for WorkingIntent, uncertainty classification, context decisions, clarification decisions, Fidelity Review and IntentProposal formation.

Dapr implements reliable execution around and beneath it.

### 8.2 Runtime-aware capability execution

Current direct ModelPort and MemoryPort calls must be routed through Runtime-aware adapters/gateways that provide durable operation identity.

PII semantic code should continue to depend on ModelPort and MemoryPort, not Dapr types.

### 8.3 Model operation durability

For every model operation:

1. use the stable operation_ref supplied by the Agent;
2. compute a deterministic fingerprint from model, prompt/schema version and input;
3. atomically inspect/create the RuntimeOperationRecord;
4. replay an identical SUCCEEDED operation instead of paying again;
5. reject conflicting reuse of the same operation identity;
6. invoke the provider only when no completed identical operation exists;
7. validate structured output;
8. durably record result, usage and attribution before reporting success;
9. on lost acknowledgement/replay, return the recorded result.

This closes the paid-call crash window.

### 8.4 Context/tool operations

Read-only context retrieval remains authorized, bounded, timed and attributable. Side-effecting tools require equal or stronger idempotency discipline.

Responsibility #1 currently needs bounded context lookup and canonicalization; a generic side-effecting tool platform is outside this completion scope.

## 9. Start semantics

AgentRuntimePort.start() is the normal entry for a new Runtime-managed run.

Start must:

1. receive trusted Principal;
2. authorize conversation/run use;
3. revalidate StartRequest;
4. enforce idempotency;
5. reject incompatible versions before execution;
6. create run/command records atomically;
7. establish Dapr workflow mapping;
8. schedule durable execution;
9. return RunSnapshot without requiring the client connection to remain open.

A duplicate identical start returns the same logical run; conflicting key reuse fails.

## 10. Run progression

The run advances until one of these occurs:

- semantic continuation;
- WAITING_FOR_USER;
- controlled CannotFaithfullyResolve semantic outcome;
- IntentProposal followed by canonicalization;
- FAILED control/infrastructure outcome;
- CANCELLED.

A passing IntentProposal enters canonicalization as a consequential operation. On success, the canonical receipt is durable, result_ref identifies the canonical Intent/version, and the run becomes COMPLETED.

Canonicalization rejection never authorizes Runtime code to alter semantic meaning.

## 11. Durable human wait and resume

### 11.1 Wait

Before reporting WAITING_FOR_USER, persist current WorkingIntent, run revision, clarification count, exact pending interaction, VersionEnvelope, ResourceUsage and other semantic state required to resume.

Then wait using Dapr Workflow external-event semantics or an equivalent Dapr Agents primitive hidden behind the PII Runtime adapter.

Human wait duration does not consume ordinary operation timeout.

### 11.2 Resume

AgentRuntimePort.resume() atomically validates:

- trusted principal/ownership;
- run is WAITING_FOR_USER;
- expected run revision;
- expected versions;
- interaction_ref matches OPEN interaction;
- input schema version;
- idempotency key;
- response evidence can be persisted exactly once.

Then persist the response as conversation evidence, mark the interaction answered, advance run state, deliver one logical external event and continue the same run.

### 11.3 Duplicate response

Same key + same response produces one logical effect and replays the prior result. A materially different second response for an already answered interaction is rejected.

### 11.4 Restart during wait

Correctness must not depend on an in-memory waiter. App, sidecar or host may restart and the same run must still accept the valid response.

## 12. Retry and failure policy

Retry policy is operation-aware.

### 12.1 Model transient failures

Retry only known transient provider/network categories with bounded attempts, backoff, timeout and resource/cost ceilings.

### 12.2 Permanent/control failures

Do not automatically retry authorization denial, unsupported version, invalid operation, stale state, idempotency conflict or other permanent control failures.

### 12.3 Ambiguous/persistence failures

Never blindly repeat a consequential external operation when its prior outcome is ambiguous. Consult the operation/idempotency record first.

### 12.4 Exhaustion

Retry exhaustion surfaces the existing controlled failure envelope. Infrastructure failure must not be converted into invented semantic meaning.

## 13. Cancellation

AgentRuntimePort.cancel() is durable and idempotent.

Cancellation authorizes caller, validates expected revision, records terminal cancellation, terminates active Dapr execution where possible, closes pending interaction, prevents stale resume and never canonicalizes WorkingIntent.

If CanonicalIntent committed before cancellation was observed, that canonical commit remains authoritative.

Resume/cancel races require deterministic persisted ordering.

## 14. Concurrency

Protect at least:

- duplicate start;
- simultaneous resume;
- resume vs cancel;
- duplicate external-event delivery;
- competing canonicalization;
- two workers advancing the same Runtime revision.

Production correctness uses database transaction/CAS/ETag boundaries rather than process-local locks.

Dapr workflow actor serialization may assist execution ordering, but PII-owned revision/idempotency checks remain required.

## 15. Version compatibility

Every run records the complete VersionEnvelope.

Suspended runs must not silently resume under incompatible Agent definition, contract, prompt, schema, semantic policy, runtime configuration or capability versions.

Classify changes as compatible, explicitly migratable, or incompatible. v0.1 does not require a generic migration framework, but it requires explicit compatibility decisions.

## 16. Resource and cost governance

Runtime owns hard enforcement of ResourceLimits and persists ResourceUsage across restart.

Track at minimum semantic steps, model calls/attempts, capability calls, clarification count, token usage, available cost and operation latency.

Check limits before new consequential operations.

Replaying a previously recorded successful model operation is not a new paid model call.

Limit exhaustion produces a controlled Runtime outcome.

## 17. Authorization and protected context

Every Runtime command and protected capability access uses trusted Principal.

Agent never authenticates the user from text. Runtime propagates principal through controlled ports. Memory/context remains authorized outside model reasoning. Canonicalization retains its independent authorization check.

Production integration should reuse platform IAM behind PII-owned AuthorizationPort; no allow-all production default.

## 18. Canonicalization integration

Canonicalization is a Runtime consequential operation, not Dapr semantic logic.

Runtime constructs the trusted CanonicalizationRequest, including the exact Fidelity-reviewed payload snapshot, and invokes the existing CanonicalizationService.

Use a PostgreSQL CanonicalIntentRepository for the production-oriented path.

Lost acknowledgement reuses the existing canonical idempotency/replay design.

## 19. Production adapters required for Responsibility #1 completion

Responsibility #1 Runtime integration is not complete while production correctness depends on process-local adapters.

Implement:

1. PostgreSQL CanonicalIntentRepository with immutable versions, CAS, idempotency and atomic transaction;
2. PostgreSQL ConversationRepository;
3. PostgreSQL EvidenceMetadataPort;
4. Runtime repository for runs, commands, operations, interactions, usage and versions;
5. production AuthorizationPort adapter reusing platform IAM;
6. Runtime-aware ModelPort with durable replay, structured-output validation and usage/cost capture;
7. Runtime-aware MemoryPort with bounded authorized lookup and controlled timeout/failure behavior;
8. Telemetry adapter correlating runtime and semantic events.

In-memory adapters remain unit-test tools, not the completion criterion.

## 20. Dapr component topology

For the current monolith/dev-production path, prefer:

~~~text
PII Python application
       |
       +-- Dapr sidecar
       |
       +-- PostgreSQL
             |
             +-- PII-owned domain/runtime tables
             |
             +-- Dapr workflow state-store namespace/tables
~~~

Sharing one PostgreSQL instance is acceptable while keeping Dapr-managed state logically separate from PII-owned tables.

A separate queue/pub-sub system is not required merely because execution is asynchronous. Use durable workflow external events for direct human resume unless a concrete integration requirement later justifies pub/sub.

## 21. Observability and audit

Capture bounded events for run lifecycle, model/capability requested/succeeded/failed/replayed/retried, interaction wait/resume, duplicate resume, canonicalization, cancellation, completion, failure, resource limits and version incompatibility.

Correlate trace_ref, agent_run_id, conversation_id, operation_ref, interaction_ref and canonical_ref/version.

Persist no hidden chain-of-thought.

Retain enough facts to answer who initiated/resumed/cancelled, which versions ran, which protected capabilities were accessed, what external operations occurred/replayed, what user interaction was accepted, what canonical Intent committed, why the run stopped and what resources were consumed.

## 22. Responsibility #1 completion criteria

The Runtime integration is complete only when all are true.

### Functional

- clear one-shot Intent reaches CanonicalIntent;
- recurring/broad Intent reaches CanonicalIntent;
- clarification enters durable WAITING_FOR_USER;
- response resumes the same logical run;
- optional skip behaves correctly;
- controlled semantic inability terminates coherently;
- canonical result is exposed by stable result_ref.

### Durability

- restart during reasoning resumes safely;
- restart while waiting preserves wait;
- completed paid model operation is reused after crash;
- completed canonical commit is reused after lost acknowledgement;
- resource usage survives restart.

### Reliability

- transient provider failure uses bounded retry;
- retry exhaustion yields controlled failure;
- duplicate start has one logical effect;
- duplicate resume has one logical effect;
- concurrent resume cannot double-transition;
- resume/cancel race is deterministic;
- incompatible/stale versions cannot silently resume.

### Security

- foreign user/tenant cannot inspect or advance a run;
- unauthorized context never reaches Agent;
- canonicalization rechecks authorization;
- secrets do not enter semantic durable state.

### Persistence

- no production correctness path relies on in-memory state;
- PostgreSQL transaction/concurrency tests pass;
- Dapr restart tests use persistent workflow state;
- application restart does not lose run/interaction state.

### Observability

- conformance scenarios are reconstructable from bounded telemetry/audit records;
- replay is distinguishable from fresh external execution;
- usage/cost attribution remains coherent after retry/recovery.

## 23. Mandatory acceptance scenarios

The ADR scenarios are acceptance tests, not scope limits:

### A1 — Paid model call followed by process failure
Model succeeds, process dies before next semantic step. Recorded result survives; no unnecessary second paid call; same run continues.

### A2 — Capability/tool succeeds but acknowledgement is lost
Safe replay; no unsafe duplicate; same logical result reused.

### A3 — Durable human wait
Clarification waits across process shutdown/restart and resumes same run later.

### A4 — Duplicate resume
Same response delivered twice produces one logical effect.

### A5 — Lost acknowledgement after canonical commit
Existing receipt reused; no duplicate canonical version.

### A6 — Concurrent resume
One logical transition; other request receives replay/conflict; no lost update.

### A7 — Temporary model-provider failure
Bounded retry and controlled exhaustion without semantic corruption.

### A8 — Authorization failure
Protected access denied outside Agent reasoning; data never reaches Agent; auditable reason.

## 24. Additional required scenarios

### A9 — Cancellation while waiting
WAITING_FOR_USER -> CANCELLED; stale later response cannot revive run.

### A10 — Resume after incompatible deployment
No silent resume; controlled VERSION_INCOMPATIBLE path.

### A11 — Resource limit across restart
Persisted usage prevents restart from resetting budget.

### A12 — Database outage during transition
No partial run/interaction transition; safe recovery.

### A13 — Workflow state-store outage/restart
Run recovers and reconciles PII run record with Dapr execution without semantic duplication.

### A14 — Canonical version conflict
Stale proposal cannot overwrite newer canonical state; controlled reassessment/failure path.

## 25. Test layers

Use:

1. pure deterministic tests for state transitions, fingerprints, compatibility, idempotency, accounting and error classification;
2. real PostgreSQL integration tests for transaction, uniqueness, CAS, concurrency and rollback;
3. real local Dapr integration tests for start/status, durable restart, external-event wait/resume and cancellation;
4. failure-injection tests that actually kill/restart app/sidecar at controlled points;
5. a tiny frozen real-model smoke only after deterministic/runtime integration is stable.

Do not rerun broad semantic DEV/VAL merely because Runtime transport changed.

## 26. Implementation sequence

This is one coherent capability completion, though implementation may use multiple PRs for reviewability:

1. runtime/domain persistence contracts and PostgreSQL adapters;
2. durable operation ledger and Runtime-aware model/capability adapters;
3. Dapr workflow adapter plus run lifecycle;
4. durable WAITING_FOR_USER/resume/cancel;
5. canonicalization integration using PostgreSQL adapter;
6. resource/version/authorization/observability closure;
7. A1–A14 failure-injection and conformance suite;
8. small end-to-end semantic smoke;
9. Responsibility #1 Runtime completion review.

Do not stop after an intermediate PR and call Responsibility #1 Runtime done.

## 27. Explicitly deferred beyond Responsibility #1

These are genuinely outside scope:

- generalized multi-Agent orchestration;
- Agent-to-Agent messaging;
- multi-Agent consensus;
- generic pub/sub topology;
- generic tool marketplace;
- Kubernetes production deployment;
- autoscaling policy;
- cross-region disaster recovery;
- future-Agent schema migration framework beyond explicit v0.1 compatibility.

## 28. Architecture decisions

### D1 — Full #1 Runtime, not a conformance-only prototype
The implementation completes all Runtime capabilities Responsibility #1 genuinely depends on. A1–A14 prove it.

### D2 — Preserve PII Agent semantics
Do not rewrite the semantic Agent around Dapr-native autonomous reasoning just to fit the framework.

### D3 — Durable operation boundaries below the Agent
Outer workflow durability alone is insufficient to prevent repeated paid/consequential external work.

### D4 — PostgreSQL for production-oriented persistence
Process-local repositories are test tools only. PII-owned durable records and CanonicalIntent use application-owned PostgreSQL tables; Dapr workflow durability uses a logically separate Dapr PostgreSQL state-store component.

### D5 — Durable external events for human resume
Use Dapr workflow wait/external-event semantics behind the PII Runtime adapter.

### D6 — No mandatory queue for #1
Asynchronous durability does not imply an extra queue. Add pub/sub only for a concrete need.

### D7 — PII owns logical idempotency
Dapr workflow history complements but does not replace PII command/operation idempotency, security and audit contracts.

## 29. Governing summary

The target is not simply Agent.step() wrapped in Dapr.

The target is the existing Intent Formation Agent semantics running inside a complete PII Runtime lifecycle with trusted identity, durable run state, durable/idempotent operation execution, Dapr workflow recovery, durable human interaction, retry/cancellation/concurrency, resource/version governance, PostgreSQL persistence, deterministic canonicalization and observability/audit.

Responsibility #1 is Runtime-complete only after the complete end-to-end path and mandatory recovery/failure scenarios pass.
