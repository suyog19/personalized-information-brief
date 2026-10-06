# ADR — PII Agent Runtime Framework Selection: Dapr Agents

**Status:** Accepted  
**Recorded:** 6 October 2026  
**Scope:** Shared PII Agent Runtime implementation framework  
**Decision owner:** PII architecture  
**Governing capability contract:** `docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`
**Responsibility #1 full integration contract:** [Intent Formation Agent — Full Runtime Integration v0.1](intent-formation-runtime-integration-v0.1.md)

---

## 1. Decision

PII will use **Dapr Agents as the initial implementation framework for the PII Agent Runtime**.

The architectural dependency remains the framework-independent **PII Agent Runtime capability contract**, not Dapr-specific APIs or primitives.

Dapr Agents is therefore an implementation choice, not a semantic or domain boundary.

The decision can be summarized as:

> **PII owns the Agent Runtime contract. Dapr Agents implements it.**

This decision is subject to a runtime-conformance acceptance gate before production migration of an existing PII responsibility such as Responsibility #1.

---

## 2. Context

PII contains responsibilities that may benefit from agent-style execution: multi-step reasoning, model calls, tool use, clarification, pause/resume, and eventual production of a semantic proposal.

As the system matured, it became clear that reliable Agent execution requires a substantial set of cross-cutting capabilities that should not be reimplemented independently by every Agent:

- durable execution;
- persistence and checkpoint/resume;
- crash recovery;
- durable human waits;
- retries and operation-aware failure policy;
- timeouts and cancellation;
- idempotency;
- concurrency control;
- trusted identity propagation;
- authorization boundaries;
- controlled model and tool execution;
- observability and traceability;
- auditability;
- resource and cost governance;
- configuration and version attribution.

These requirements are captured in:

`docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`

The governing architectural principle is:

> **The Agent owns semantic reasoning. The Runtime owns execution reliability, control and operational trust.**

The Runtime must not become a semantic decision-maker and must not silently turn runtime state into canonical PII domain state.

---

## 3. Alternatives Evaluated

Three primary candidates were evaluated independently against the PII Agent Runtime capability contract:

1. **Dapr Agents**
2. **OpenAI Agents SDK + Temporal**
3. **LangGraph**

The decision is based on architectural fit, not feature count alone.

The central question was:

> Which option best implements the Runtime capabilities PII requires while preserving PII's semantic boundaries, replaceability and small operational footprint?

---

## 3.1 Preserved Independent Evaluation References

The three independent framework evaluations used as evidence for this ADR are preserved separately so that the decision can be revisited without reconstructing the original analysis:

1. [Dapr Agents evaluation](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/architecture/reference/pii-agent-runtime-evaluation-dapr-agents-2026-10-06.md)
2. [OpenAI Agents SDK + Temporal evaluation](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/architecture/reference/pii-agent-runtime-evaluation-openai-agents-sdk-temporal-2026-10-06.md)
3. [LangGraph evaluation](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/architecture/reference/pii-agent-runtime-evaluation-langgraph-2026-10-06.md)

These documents are reference material only. The capability contract remains authoritative for requirements, and this ADR remains authoritative for the framework decision.

---

## 4. Evaluation Summary

| Criterion | Dapr Agents | OpenAI Agents SDK + Temporal | LangGraph |
|---|---|---|---|
| Fit to PII Runtime contract | Excellent | Excellent | Good |
| Durable execution | Strong | Excellent / reference-grade | Strong |
| Human wait/resume | Strong | Excellent | Excellent |
| Retry/failure handling | Strong | Excellent | Good |
| Distributed concurrency | Strong | Excellent | Moderate to strong |
| Runtime/platform capabilities | Excellent | Strong, but split across two systems | Moderate |
| Provider neutrality | Strong | Moderate to strong | Strong |
| Framework leakage risk | Low to medium | Medium | Higher |
| Operational complexity | Medium | High | Low to medium |
| Shared runtime for multiple PII Agents | Excellent | Excellent | Good |
| Overall PII architectural fit | **Best** | Very strong | Good |

The table is an architectural synthesis, not a vendor benchmark.

---

## 5. Why Dapr Agents Was Selected

### 5.1 It most closely matches the architecture PII designed independently

PII did not begin with Dapr and then design an architecture around it.

The Runtime capability contract was created first.

Dapr's separation between durable Agent execution and supporting platform capabilities maps naturally onto the contract:

```text
PII Agent
   |
   v
PII Agent Runtime API
   |
   v
PII Dapr Runtime Adapter
   |
   v
Dapr Agents
   |
   +-- durable workflow execution
   +-- state/persistence
   +-- resiliency
   +-- service invocation
   +-- pub/sub where required
   +-- observability
   +-- infrastructure integration
```

This is desirable because the selected framework fits the intended boundary rather than redefining it.

### 5.2 The hard PII problems are distributed-systems problems

The Runtime was introduced primarily because production Agents need to survive and recover correctly from conditions such as:

- process crash after a paid model call;
- host restart;
- infrastructure outage;
- lost acknowledgements;
- duplicate delivery;
- long human waits;
- simultaneous resume attempts;
- application redeployment;
- temporary provider failure;
- cancellation during execution.

These are execution-reliability and distributed-systems concerns.

Dapr is fundamentally a distributed application runtime, with Agent capabilities layered on top of durable workflow and platform primitives.

That makes it a better conceptual fit for PII than choosing an Agent library first and then assembling the required execution platform around it.

### 5.3 It gives PII one coherent runtime rather than two cooperating runtimes

OpenAI Agents SDK + Temporal is technically very strong, but it combines:

- an Agent framework/runtime; and
- a separate durable workflow runtime.

That creates permanent integration questions such as:

- Which system is authoritative for Agent state?
- Which system owns human-interaction state?
- Which layer retries model calls?
- Which layer retries tools?
- Which layer owns cancellation?
- How are Agent runs mapped to workflow executions?
- Which trace is authoritative?
- How do session concepts relate to workflow history?
- How are version upgrades coordinated across both systems?

These are solvable questions, but PII would own the answers and their integration indefinitely.

For PII's current scale and stated preference for a small, understandable footprint, that additional complexity is not justified.

### 5.4 Dapr provides a shared platform for future PII Agents

The Runtime is intended to be shared.

Possible consumers include:

- Intent Formation Agent;
- future Meaningful Change Agent;
- future Relevance Agent;
- other specialized Agents only where agentic behavior is justified.

Dapr provides a natural common runtime substrate rather than encouraging each Agent to independently own execution, recovery, messaging, telemetry or infrastructure concerns.

### 5.5 It preserves future implementation freedom

Selecting Dapr Agents does **not** mean that PII's semantic architecture becomes Dapr-specific.

PII must continue expressing requirements in framework-independent language such as:

```text
pause Agent until user responds
```

rather than:

```text
create Dapr-specific workflow operation X
```

Likewise:

```text
durably execute model operation
```

rather than exposing a framework-specific primitive in a Core Responsibility contract.

This keeps replacement feasible if future evidence justifies another runtime.

---

## 6. Why OpenAI Agents SDK + Temporal Was Not Selected

OpenAI Agents SDK + Temporal remains the strongest alternative and, for pure durable-execution semantics, Temporal is the reference point against which PII should compare behavior.

Strengths include:

- extremely mature durable workflow execution;
- excellent replay/recovery semantics;
- long-lived waits;
- strong timer/retry primitives;
- excellent concurrency and distributed execution support;
- lightweight Agent semantics from the Agents SDK.

It was not selected because PII would need to operate and integrate two major runtime abstractions to implement one PII runtime boundary.

The resulting system would be powerful but operationally and conceptually heavier.

### Important lesson retained from Temporal

PII should adopt Temporal-style discipline around:

- idempotent external operations;
- explicit operation boundaries;
- deterministic durable execution;
- replay-safe behavior;
- durable timers and waits;
- clear workflow/activity separation.

Temporal also makes an important distributed-systems reality explicit:

> Durable workflow execution does not make external side effects exactly-once.

An external operation may succeed while acknowledgement of that success is lost.

Therefore PII still requires explicit idempotency and operation records for expensive or externally visible work regardless of the selected framework.

---

## 7. Why LangGraph Was Not Selected

LangGraph is a strong Agent workflow framework with good checkpointing, interrupts and human-in-the-loop support.

It is especially attractive for rapidly building a sophisticated single Agent.

The concern for PII is architectural gravity.

LangGraph naturally encourages concepts such as:

```text
Agent = graph
execution = nodes
state = graph state
continuation = thread/checkpoint
pause = interrupt
```

PII intentionally distinguishes:

```text
Agent semantic state
!=
Runtime execution state
!=
Canonical PII domain state
```

Using a graph-centric framework as the architectural center would increase the risk that framework state gradually becomes domain state or that Core Responsibility contracts begin to depend on graph concepts.

LangGraph therefore remains suitable for experiments or specialist implementations behind the PII Runtime boundary, but it will not define the PII Agent Runtime architecture.

---

## 8. Architectural Boundary

The target structure is:

```text
                 PII Core Intelligence
                         |
                     PII Agent
                         |
                         v
                PII Agent Runtime API
                ---------------------
                start
                resume
                cancel
                status
                execute model
                execute tool
                request human input
                commit proposal
                         |
                         v
                Dapr Runtime Adapter
                         |
                         v
                    Dapr Agents
                         |
             +-----------+-----------+
             |           |           |
          Workflow      State     Resiliency
             |           |           |
             +-----------+-----------+
                         |
                         v
                 PII Platform / Infra
             IAM / storage / secrets /
             telemetry / model gateways
```

The exact public Runtime API will be designed separately. The diagram defines responsibility, not a required method signature.

---

## 9. Capabilities That Remain Owned by PII

Dapr must not become the semantic architecture.

The following remain PII-owned:

- PII Agent Runtime capability contract;
- Agent mission and domain semantics;
- AgentRun identity exposed to PII;
- authenticated PII user identity;
- authorization semantics;
- Agent Working State contracts;
- canonical PII state;
- canonical commit boundary;
- semantic provenance;
- audit policy;
- model/tool authorization policy;
- cost and budget policy;
- Agent/tool/model version envelope;
- idempotency policy for consequential operations.

### 9.1 Identity

Infrastructure or Agent identity must not be confused with user identity.

```text
Dapr/workload identity
        !=
authenticated PII user
```

PII IAM remains authoritative for user and protected-resource authorization.

### 9.2 Canonical state

Runtime or workflow state must never silently become canonical PII domain state.

Required flow:

```text
Runtime working state
        |
        v
Agent proposal
        |
        v
PII domain validation
        |
        v
Authorization / policy
        |
        v
Atomic canonical commit
```

Examples of canonical state include CanonicalIntent, FulfilmentPlan, Evidence and Signal.

### 9.3 Idempotency

PII will retain explicit idempotency mechanisms for expensive and externally visible operations.

A conceptual operation record may contain:

```text
agent_run_id
operation_id
operation_type
idempotency_key
status
result_reference
started_at
completed_at
```

The exact contract and persistence model will be designed based on concrete implementation needs.

---

## 10. Framework Leakage Rules

Core PII contracts must not expose Dapr-specific implementation concepts unless they are strictly contained inside the Runtime adapter.

Examples of concepts that should not become Core Responsibility contracts:

- DurableAgent types;
- Dapr Workflow IDs as domain identifiers;
- actor/reminder IDs;
- Dapr state-store schemas;
- Dapr retry primitives;
- Dapr-specific interrupt/wait representations.

Stable PII identifiers and contracts must be translated at the adapter boundary.

This rule is what preserves the replaceability requirement in the Runtime capability contract.

---

## 11. Acceptance Gate Before Migration

The decision to adopt Dapr Agents does not authorize a broad rewrite.

Before migrating an existing PII responsibility, the Dapr-backed Runtime must demonstrate conformance against representative failure scenarios.

At minimum:

### A1 — Paid model call followed by process failure

```text
model operation completes
process is killed before next Agent step
runtime restarts
```

Expected:

- completed result is recoverable;
- no unnecessary repeated paid call;
- same logical Agent run continues safely.

### A2 — Tool succeeds but acknowledgement is lost

Expected:

- retry does not create an unsafe duplicate side effect;
- previously recorded outcome can be reused where appropriate.

### A3 — Durable human wait

```text
Agent requests clarification
application shuts down
application restarts later
user replies
```

Expected:

- same logical Agent run resumes;
- wait duration is not treated as an ordinary execution timeout.

### A4 — Duplicate resume

The same user response is delivered twice.

Expected:

- one logical effect;
- no duplicated semantic transition.

### A5 — Lost acknowledgement after canonical commit

```text
canonical commit succeeds
caller does not receive acknowledgement
caller retries
```

Expected:

- committed result is returned;
- no duplicate canonical commit.

### A6 — Concurrent resume

Two clients attempt to advance the same Agent run concurrently.

Expected:

- deterministic conflict handling;
- no lost update;
- no double transition.

### A7 — Temporary model-provider failure

Expected:

- operation-aware retry policy;
- no corruption of semantic state;
- controlled terminal result when retry policy is exhausted.

### A8 — Authorization failure

Agent requests protected Personal State without required permission.

Expected:

- access denied outside Agent semantic reasoning;
- protected data is not supplied;
- failure is auditable.

### A9 — Cancellation while waiting

Expected:

- run reaches durable CANCELLED state;
- later stale response cannot unexpectedly revive the run.

### A10 — Deployment/version change during suspension

Expected:

- explicit, defined compatibility behavior;
- no silent execution under incompatible Agent/runtime definitions.

The acceptance gate should produce reproducible evidence rather than relying on a successful happy-path demonstration.

---

## 12. Implementation Guidance

Implementation should proceed incrementally.

Recommended sequence:

1. define the smallest PII-facing Runtime interface needed by one real Agent;
2. build the Dapr adapter behind that interface;
3. implement the acceptance scenarios above;
4. exercise a representative Agent without changing canonical domain contracts;
5. measure failure/recovery behavior, latency, complexity and operational burden;
6. only then decide whether to migrate Responsibility #1 or another production path.

Do not build a generalized internal platform beyond demonstrated requirements.

---

## 13. Consequences

### Positive

- common reliability substrate for multiple PII Agents;
- less custom retry/checkpoint/recovery infrastructure;
- architecture remains capability-led;
- strong fit for long-running and asynchronous execution;
- distributed-systems concerns move out of Agent semantic code;
- one primary runtime instead of a permanent Agents-SDK/Temporal integration layer;
- future provider and framework replacement remains possible through the adapter boundary.

### Negative / Cost

- Dapr Agents is newer than Temporal as an Agent execution technology;
- Dapr introduces runtime infrastructure and operational concepts PII must learn and operate;
- framework abstraction is not free: PII must maintain the adapter boundary;
- idempotency, canonical commit correctness, IAM and semantic provenance remain PII responsibilities;
- version compatibility for suspended Agent runs requires explicit design.

### Risk

The largest technical risk is assuming Dapr Agents provides stronger exactly-once semantics than it actually does for external operations.

Mitigation:

- explicit idempotency;
- durable operation records where warranted;
- conformance testing using crash and lost-acknowledgement scenarios;
- retain canonical commit protections in PII.

The largest architectural risk is framework leakage into Core Responsibility contracts.

Mitigation:

- enforce the PII Agent Runtime boundary;
- retain framework-independent domain contracts;
- reject Dapr primitives from canonical PII semantics.

---

## 14. Decision Reversal Triggers

This ADR should be revisited if evidence shows one or more of the following:

- Dapr Agents cannot satisfy the required crash/recovery scenarios without substantial custom machinery;
- long-lived human waits are operationally unreliable;
- safe version evolution of suspended Agent runs is impractical;
- Dapr operational complexity materially exceeds expectations for PII;
- required concurrency/idempotency behavior needs custom infrastructure comparable to adopting Temporal;
- framework limitations begin leaking into Core Intelligence contracts;
- a future candidate provides materially better conformance with a smaller operational footprint.

A change of implementation framework should not require changes to Intent semantics, canonical PII state, Core Responsibility contracts, Agent goals or domain provenance.

---

## 15. Relationship to Existing Architecture

This ADR implements, but does not supersede:

`docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`

If this ADR and the capability contract appear to conflict, the capability contract governs the architectural requirement and this implementation decision must be revisited.

This follows the repository's capability-led architecture principle:

> The architecture defines what PII requires. Frameworks are replaceable implementations of those requirements.

---

## 16. Final Decision Statement

> **PII will use Dapr Agents as the initial implementation of its framework-independent Agent Runtime because it provides the best overall match for PII's combination of durable Agent execution, shared runtime infrastructure, operational trust, provider neutrality and multi-Agent hosting, without requiring the permanent integration and operational complexity of a separate Agent framework plus durable workflow engine.**

Temporal remains the reference model for durable-execution discipline.

LangGraph remains a valid specialist Agent/workflow option behind the PII Runtime boundary where justified.

Neither alternative defines PII's architectural contracts.
