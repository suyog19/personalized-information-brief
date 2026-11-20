# PII Agent Runtime — Capability Contract v0.1

**Status:** Discussion Draft  
**Purpose:** Define the runtime capabilities that any PII Agent may rely on, independently of implementation framework or vendor.

---

## 1. Mission

The PII Agent Runtime provides the common execution environment required for reliable, secure, observable, long-running PII Agents.

It allows an Agent to focus on its semantic responsibility without implementing infrastructure concerns such as persistence, recovery, retries, authorization, tracing, or human wait/resume mechanics.

The runtime is a **shared platform capability**, not a Core Intelligence responsibility.

---

## 2. Fundamental Principle

> **The Agent owns semantic reasoning.  
> The Runtime owns execution reliability, control and operational trust.**

The Runtime must not become a semantic decision-maker.

It may control whether an action is permitted or executable, but it must not reinterpret the user's Intent or replace an Agent's domain reasoning.

---

# 3. Runtime Scope

The Runtime may support multiple PII Agents.

For example:

```text
Intent Formation Agent (#1)

Future Change Understanding Agent (#4?)

Future Relevance Agent (#5?)

Other specialized Agents where justified
```

Not every PII responsibility is required to become an Agent.

---

# 4. Agent Execution

The Runtime must support one logical Agent execution spanning multiple reasoning steps.

Conceptually:

```text
Start Agent Run
      ↓
Agent reasoning
      ↓
tool / model / state interaction
      ↓
Agent reasoning
      ↓
pause / continue / complete
      ↓
End Agent Run
```

A process restart must not automatically imply restarting the logical Agent run from the beginning.

---

# 5. Durable Execution

The Runtime must support durable execution.

Completed significant operations must be recoverable after:

- process crash;
- host restart;
- temporary infrastructure failure;
- application redeployment;
- long user wait.

For example:

```text
Agent model call completed
        ↓
result durably recorded
        ↓
process crashes
        ↓
restart
        ↓
continue after completed call
```

The system should avoid unnecessarily repeating completed paid or externally visible work.

---

# 6. Checkpoint and Resume

The Runtime must persist sufficient Agent state to resume execution safely.

Checkpointed state may include:

```text
agent_run_id
agent version
working state
pending action
completed step results
pending human interaction
tool results
execution metadata
```

Checkpoint state is runtime state, not automatically canonical PII domain state.

---

# 7. Human-in-the-Loop

The Runtime must support durable human interaction.

An Agent must be able to:

```text
REQUEST_USER_INPUT
        ↓
runtime checkpoints execution
        ↓
Agent Run becomes WAITING_FOR_USER
        ↓
user responds later
        ↓
runtime resumes same logical run
```

The user may respond seconds, hours, or days later.

The Agent should not need to know whether the underlying interaction occurred through HTTP, CLI, mobile application, or another channel.

---

# 8. Idempotency

The Runtime must support idempotent execution boundaries.

Repeated delivery of the same logical request must not inadvertently create repeated semantic actions or external side effects.

Examples:

- duplicate user-turn submission;
- client retry after timeout;
- repeated callback;
- replay after lost acknowledgement.

Where an operation has already completed, the Runtime should prefer replaying the recorded outcome over repeating the operation.

---

# 9. Retry and Failure Policy

The Runtime must distinguish technical failures from semantic outcomes.

Examples:

### Technical transient failures

```text
model provider 503
network timeout
temporary database failure
tool temporarily unavailable
```

May be retried according to configured policy.

### Permanent/control failures

```text
authorization denied
invalid request
unsupported operation
policy violation
```

Should normally fail without pointless retries.

### Semantic outcomes

```text
Agent needs clarification
Agent cannot resolve ambiguity
Agent proposes final output
```

These are not infrastructure failures.

Retry policy must therefore be operation-aware.

---

# 10. Timeouts and Cancellation

The Runtime must support:

- per-operation timeouts;
- Agent-run limits;
- explicit user cancellation;
- administrative cancellation where authorized;
- safe termination without corrupting canonical state.

Long-running waits for human input should not be treated as ordinary execution timeouts.

---

# 11. Concurrency Control

The Runtime must prevent unsafe concurrent modification of the same Agent execution or owned state.

Examples:

- two responses to the same pending clarification;
- duplicate turn execution;
- simultaneous resume attempts;
- competing canonical commit attempts.

Concurrency controls should be appropriately scoped rather than globally serializing unrelated users or Agent runs.

---

# 12. Identity

Every Agent execution must operate with a trusted principal.

Runtime context should carry identity such as:

```text
authenticated_user_id
agent_run_id
conversation_id where applicable
tenant / organization identity where applicable
```

The Agent must never infer trusted identity from natural-language content.

---

# 13. Authorization

All access to protected resources must pass through deterministic authorization boundaries.

Examples:

- Personal State;
- private information;
- previous Intents;
- connectors;
- tools;
- organization-private resources.

An Agent may request access.

The Runtime or underlying platform decides whether access is allowed.

```text
Agent requests resource
        ↓
authorization boundary
        ↓
allowed subset returned
```

---

# 14. Tool Execution

The Runtime must provide controlled Agent tool execution.

Each tool should define:

```text
identity
capability
input contract
output contract
authorization requirements
timeout policy
retry policy
side-effect classification
audit behaviour
```

The Runtime should record tool invocation and outcome.

Tools with side effects require stronger idempotency and authorization controls than read-only tools.

---

# 15. Model Execution

Model invocation should be managed as a runtime capability.

The Runtime should capture:

```text
provider
model
operation
prompt/instruction version
structured-output contract where relevant
token usage
cost
latency
retry attempts
outcome
```

The Runtime should permit model/provider replacement without changing Agent domain semantics.

---

# 16. State Categories

The Runtime must distinguish at least three state classes.

## Agent Working State

Temporary semantic/execution state used while the Agent performs its task.

Example:

```text
WorkingIntent
current hypothesis
pending clarification
intermediate candidate
```

## Runtime Execution State

Operational state such as:

```text
checkpoint
retry information
pending interrupt
completed calls
execution status
```

## Canonical PII Domain State

Authoritative PII records such as:

```text
IntentRecord
Personal State
FulfilmentPlan
Evidence
Signal
```

Agent/runtime state must not silently become canonical domain state.

Canonical mutation occurs through explicit domain boundaries.

---

# 17. Canonical Commit Boundary

The Runtime must support a controlled transition from Agent proposal to canonical domain state.

Conceptually:

```text
Agent Proposal
      ↓
domain validation / policy
      ↓
authorization
      ↓
atomic commit
      ↓
Canonical Record
```

An Agent cannot directly bypass this boundary.

---

# 18. Observability

Every Agent run must be observable without accessing hidden chain-of-thought.

At minimum, capture:

```text
trace_id
agent_run_id
agent identity/version
start/end time
major execution steps
model calls
tool calls
human interrupts
resume events
retries
failures
latencies
token usage
cost
final run outcome
```

Metrics should support both individual-run diagnosis and aggregate analysis.

Examples:

```text
Agent success rate
clarification rate
average turns
model-call count
latency
cost per completed outcome
retry rate
failure distribution
```

---

# 19. Traceability and Decision Lineage

Runtime tracing answers:

> What happened?

PII domain traceability must additionally support:

> What evidence caused this semantic outcome?

The Runtime should provide stable references that domain records can cite.

Example:

```text
IntentRecord v3
   ↓
agent_run_id
   ↓
user_turn_7
   ↓
clarification response
```

The Runtime provides execution lineage.

The Agent/domain layer provides semantic provenance.

---

# 20. Auditability

The system must retain sufficient evidence for consequential operations.

Possible audit facts include:

```text
who initiated execution
which Agent/version ran
which protected resources were accessed
which tools were invoked
which user interactions occurred
which canonical record was committed
when it occurred
which policy/model/config versions applied
```

Audit requirements may vary depending on sensitivity and retention policy.

---

# 21. Security and Privacy

The Runtime must support:

- least-privilege tool access;
- secret isolation;
- user/tenant isolation;
- encrypted transport;
- appropriate encrypted storage;
- sensitive-data handling;
- information-boundary enforcement;
- auditable authorization decisions.

The Agent must not receive more sensitive context than required for its task.

---

# 22. Cost and Resource Governance

The Runtime must support configurable resource limits such as:

```text
maximum model calls
token limits
cost limits
tool-call limits
maximum Agent steps
maximum automatic clarification count
execution deadlines where applicable
```

Approaching a resource limit should produce an explicit controlled outcome rather than unpredictable partial behaviour.

---

# 23. Configuration and Versioning

Every Agent execution should be attributable to relevant versions:

```text
Agent definition version
model
prompt/instruction version
tool contract versions
guardrail/policy version
schema version where applicable
runtime version/configuration
```

This is required for reproducibility and regression analysis.

---

# 24. Agent Lifecycle

The Runtime should expose a small generic lifecycle.

Conceptually:

```text
CREATED
  ↓
RUNNING
  ↓
├── WAITING_FOR_USER
│       ↓
│     RUNNING
│
├── COMPLETED
│
├── FAILED
│
└── CANCELLED
```

Additional internal execution states may exist but should not unnecessarily leak into Agent/domain contracts.

---

# 25. Agent Interface

A PII Agent should ideally need to provide only domain-specific information such as:

```text
Agent mission
instructions
working-state definition
allowed tools
allowed runtime actions
semantic output contract
domain guardrails
evaluation criteria
```

It should not have to implement its own:

```text
database recovery
retry loops
HTTP continuation logic
telemetry plumbing
identity propagation
checkpoint persistence
```

---

# 26. Framework Independence

PII architecture must depend on this capability contract rather than vendor-specific primitives.

For example, the architecture may require:

```text
pause Agent until user responds
```

not:

```text
create LangGraph interrupt
```

It may require:

```text
durably execute model operation
```

not:

```text
create Temporal Activity
```

A selected runtime/framework is an implementation of the capability contract.

---

# 27. Replaceability

Replacing the underlying Agent Runtime should ideally not require changes to:

```text
Intent semantics
Canonical PII state
Core responsibility contracts
domain provenance
Agent goals
```

Adapter/integration code may change.

Semantic architecture should not.

---

# 28. Evaluation Requirements

Any candidate Runtime should be evaluated against scenarios such as:

### Crash recovery

Process dies after an LLM result but before the next Agent step.

Expected:

```text
no unnecessary repeat of completed paid work
safe resume
```

### Lost acknowledgement

Canonical commit succeeds but caller times out.

Expected:

```text
retry returns committed result
no duplicate commit
```

### Human wait

Agent asks user a question and user replies a day later.

Expected:

```text
same logical Agent run resumes correctly
```

### Duplicate resume

The same user response is delivered twice.

Expected:

```text
one logical effect
```

### Authorization failure

Agent attempts unauthorized Personal State access.

Expected:

```text
access blocked outside Agent reasoning
auditable failure
```

### Provider outage

Model provider temporarily fails.

Expected:

```text
policy-controlled retry/recovery
no semantic state corruption
```

### Concurrent execution

Two requests attempt to advance the same Agent state.

Expected:

```text
safe conflict handling
no lost update
```

---

# 29. Initial Candidate Capability Groups

For framework evaluation, group requirements into:

### A. Agent execution
- stateful Agent loop
- structured actions
- tool invocation

### B. Durability
- persistence
- checkpoint/resume
- crash recovery
- durable human waits

### C. Reliability
- retries
- timeouts
- idempotency
- concurrency

### D. Trust
- identity
- authorization
- security
- information boundaries

### E. Engineering assurance
- tracing
- metrics
- logs
- audit
- lineage
- reproducibility

### F. Governance
- cost limits
- resource limits
- policy enforcement
- cancellation

---

# 30. Explicit Non-Goals

The PII Agent Runtime does not own:

- interpretation of information need;
- fulfilment planning;
- Evidence creation;
- Signal interpretation;
- relevance decisions;
- domain-specific semantic correctness;
- canonical PII domain semantics.

Those remain with Agents/Core responsibilities and their domain contracts.

---

# 31. Architectural Summary

```text
                    PII AGENTS
        ┌──────────────┬──────────────┐
        │              │              │
 Intent Agent      Future Agent   Future Agent
        │              │              │
        └──────────────┴──────────────┘
                       │
                       ▼
          ┌─────────────────────────┐
          │    PII AGENT RUNTIME    │
          │                         │
          │ durable execution       │
          │ checkpoint/resume       │
          │ HITL                    │
          │ retry/idempotency       │
          │ identity/auth           │
          │ tool execution          │
          │ observability           │
          │ audit/lineage           │
          │ resource governance     │
          └────────────┬────────────┘
                       │
                       ▼
          ┌─────────────────────────┐
          │ PII PLATFORM / INFRA    │
          │                         │
          │ storage                 │
          │ IAM                     │
          │ secrets                 │
          │ telemetry backend       │
          │ compute/network         │
          └─────────────────────────┘
```

## Governing Principle

> **Agents should implement intelligence.  
> The Runtime should make that intelligence dependable in production.**

### Guarded model receipt integrity (additive local correction, 21 October 2026)

Policy permission to consume output and provider financial outcome are independent.
An operation-bound `model-execution-v0.1` error envelope may retain provider/model,
response reference and usage, never rejected model text. A proven pre-dispatch
rejection records no provider dispatch and zero fee. Dispatch without authoritative
usage remains unresolved. A returned response followed by IAM/privacy/source-rights
failure records a FAILED operation with its known fee, without authorizing
continuation or publication. Native deadlines remain ambiguous when no receipt exists.

Runtime records the attempt before external I/O. Process/persistence loss before a
receipt commit retains ambiguity and must not trigger redispatch. Replaying an
identical failed receipt may reconcile its known fee/event in an active authorized
context, then rethrows the original error; no rejected output is released. Unknown
failed outcomes retain Runtime and programme reservations and cannot be bypassed
by another operation identity. Historical receipts and rerun/publication gates
are unchanged. See the [verification report](../implementation/iam-model-receipt-integrity-v0.1.json).


### Local implementation extension: bounded authority wait (3 November 2026)

New admissions opting into platform-iam v0.3 may use the existing RECOVER timer
for positively classified temporary authority-service failures. Runtime retains
its checkpoint, a monotonic run-wide wait allowance (three), an absolute five-minute
deadline and the condition for continuation. This is an active technical wait,
not accepted semantic output or a new workflow engine. Fresh authorization and
all current owner/version/source/consent/publication gates remain required.

DEFERRED is permitted only for a typed exact-operation BEFORE_DISPATCH model
receipt. It holds its original financial/token reservation and attempt identity;
it cannot settle money or publish output. Reclaim requires the exact fingerprint,
due bounded wait and current authority fences. Ambiguous STARTED, historical FAILED,
paid DISPATCH/AFTER_RESPONSE and explicit denials are not reopened. Deferral proof
and wait allowance persist atomically; cancellation/exhaustion remain terminal
and never silently release holds. See the linked implementation evidence above
for diagnostic and generic-429 limitations.
## Optional post-response child accounting v0.1

The domain-neutral `model-post-response-child:v0.1` capability binds one child
operation to an exact STARTED model parent after its response is received. The
parent reservation remains inclusive; it is not a retryable or successful output
receipt. An atomically registered child identity/request/response binding permits
only that child to coexist with that parent. Other unresolved work, stale owner,
version, budget and idempotency fences remain binding. No semantic verdict or
publication authority moves into Runtime. The Research consumer's
[bounded use and verification](../contracts/research-correction-privacy-v0.1.md)
adds no workflow stage or financial ledger.
