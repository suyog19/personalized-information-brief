# Application Orchestration and Product Boundary v0.1

**Status:** Accepted architecture baseline  
**Recorded:** 7 October 2026  
**Scope:** Product-facing facade, application use cases, cross-responsibility orchestration, and separation from the Agent Runtime

## 1. Purpose

Define how the user-facing product boundary relates to the core application as the system grows from Responsibility #1 to Responsibilities #1–#6 and shared capabilities.

This document establishes:

- the user-facing facade boundary;
- Product API versus Application Service responsibilities;
- application orchestration ownership;
- cross-responsibility handoff rules;
- separation between business-flow orchestration and dependable Agent execution;
- lifecycle ownership;
- support for non-linear responsibility flows;
- how the current #1-only implementation fits the future architecture.

The intent is to avoid two failure modes:

1. leaking internal responsibility/runtime concepts into the product surface;
2. creating a second technical runtime that overlaps with the existing Agent Runtime.

## 2. Governing model

Use three conceptual layers:

~~~text
User-facing facade
        |
        v
Application / orchestration
        |
        v
Core responsibilities + shared capabilities
~~~

More concretely:

~~~text
+--------------------------------------------------+
| USER-FACING FACADE                               |
|                                                  |
| Web UI                                           |
| Product API                                      |
| Product-facing request/response models           |
+--------------------------+-----------------------+
                           |
                           v
+--------------------------------------------------+
| APPLICATION / ORCHESTRATION                      |
|                                                  |
| Product use cases                                |
| Application services                             |
| Product lifecycle                                |
| Cross-responsibility sequencing                  |
| Handoff/reassessment routing                     |
| Overall application flow                         |
+--------------------------+-----------------------+
                           |
                           v
+--------------------------------------------------+
| CORE APPLICATION                                 |
|                                                  |
| Responsibility #1                                |
| Responsibility #2                                |
| Responsibility #3                                |
| Responsibility #4                                |
| Responsibility #5                                |
| Responsibility #6                                |
|                                                  |
| Agent Runtime                                    |
| Canonical/domain persistence                     |
| Identity / authorization                         |
| Model / tools / context                          |
| Observability                                    |
+--------------------------------------------------+
~~~

The layers are logical boundaries. They do not require separate deployable services.

A modular monolith remains the default topology.

## 3. User-facing facade boundary

The facade exposes only product concepts and user actions.

Examples:

- create something the user wants to follow;
- list saved items;
- view details;
- change an item;
- remove an item;
- provide requested clarification;
- later, view useful updates.

The facade must not expose:

- Responsibility numbers;
- Agent definitions;
- Runtime runs;
- workflow IDs;
- CanonicalIntent;
- FulfilmentPlan;
- Evidence;
- SignalCandidate;
- revisions;
- handoff envelopes;
- retry policies;
- model/provider details.

The Product API contract remains the authority for browser-facing operations.

## 4. Product API responsibility

The Product API is a transport boundary.

It owns:

- HTTP routing;
- request parsing and shape validation;
- authentication/session extraction;
- conversion to application-command models;
- invocation of Application Services;
- mapping application results to HTTP/product responses;
- bounded user-facing error translation.

It does not own:

- semantic interpretation;
- responsibility sequencing;
- cross-responsibility routing;
- Runtime retry/recovery;
- canonical mutation;
- database-specific logic.

A Product API handler should remain thin.

## 5. Application Service responsibility

Application Services implement product use cases.

Examples:

- create a followed item;
- continue clarification;
- list followed items;
- view one item;
- change an item;
- remove an item.

Application Services are transport-independent.

If HTTP disappeared, the use case should still make sense from a CLI, test, native app or another transport.

Application Services may coordinate:

- the application orchestrator;
- domain/canonical repositories;
- authorization ports;
- product-resource repositories/indexes;
- read models/projections.

They must not absorb responsibility-specific semantic reasoning.

## 6. Application Orchestrator responsibility

The Application Orchestrator owns **business/application flow across responsibilities**.

It decides:

- which responsibility should run next;
- whether an existing canonical artifact can be reused;
- what artifact/reference is handed to the next responsibility;
- whether processing pauses for user input;
- whether a downstream responsibility requests bounded reassessment by an earlier responsibility;
- whether the overall application lifecycle is complete;
- whether an execution path is blocked by missing prerequisite capability/artifact;
- how the overall product lifecycle state advances.

The orchestrator does not decide the semantic content owned by each responsibility.

The orchestrator should work with explicit typed handoff contracts rather than reaching into another responsibility's internal state.

## 7. Agent Runtime responsibility

The Agent Runtime remains responsible for dependable execution.

It owns concerns such as:

- durable start/resume/cancel/status;
- retries for technical failures;
- durable operation results;
- idempotency;
- crash recovery;
- human wait/resume mechanics;
- resource limits;
- version compatibility;
- concurrency control;
- operation/runtime observability.

The Runtime should remain responsibility-domain-neutral.

The orchestrator may ask the Runtime to execute a responsibility, but the Runtime must not choose the business responsibility graph.

Conceptually:

~~~text
Application Orchestrator
        |
        | "execute Responsibility #3 for this handoff"
        v
Agent Runtime
        |
        | dependable execution
        v
Responsibility #3
~~~

## 8. Orchestrator versus Runtime

The distinction is normative.

### Application Orchestrator asks

- What should happen next?
- Which responsibility owns the next decision?
- Is reassessment required?
- Has the product-level lifecycle reached a meaningful completion point?
- Which canonical artifact/reference should be passed onward?

### Agent Runtime asks

- How do I execute this requested responsibility dependably?
- How do I recover after failure?
- Should a technical operation retry?
- How do I resume the same run?
- How do I deduplicate or reject stale commands?
- How do I enforce resource and compatibility limits?

Do not implement application responsibility sequencing inside generic Runtime retry/workflow code.

Do not implement technical retry/recovery policy in the Application Orchestrator.

## 9. Responsibility boundaries

Each responsibility owns its semantic mission and emits a stable result/handoff contract.

Illustratively:

~~~text
#1 Understand information need
    -> CanonicalIntent

#2 Plan fulfilment
    -> FulfilmentPlan

#3 Understand information world
    -> evidence / world-understanding artifacts

#4 Understand meaningful change
    -> change assessment

#5 Decide what matters
    -> relevance/attention decision

#6 Learn & adapt
    -> scoped adaptation / personal-state changes
~~~

The exact future artifact contracts are defined by their respective responsibility documents, not by this orchestration document.

The orchestrator references those artifacts; it does not redefine them.

## 10. The flow is a graph, not a fixed pipeline

The architecture must not assume that every lifecycle is:

~~~text
#1 -> #2 -> #3 -> #4 -> #5 -> #6
~~~

That sequence may occur, but valid paths can differ.

Examples:

### Initial creation

~~~text
#1 -> #2 -> later fulfilment
~~~

### Recurring fulfilment using existing user meaning and plan

~~~text
existing #1 artifact
      +
existing #2 artifact
      |
      v
#3 -> #4 -> #5
~~~

### Reassessment loop

~~~text
#4 -> #3
~~~

when #4 requires targeted additional world evidence.

### Planning ambiguity

~~~text
#2 -> #1
~~~

when planning cannot proceed without a user-authorized clarification or semantic revision.

### Feedback/adaptation path

A later product interaction may route into #6 without replaying the whole chain.

Therefore orchestration should be modeled as an explicit application state machine / transition graph with typed transitions, not as a hard-coded linear function.

## 11. Transition ownership

A transition should be driven by explicit outcomes.

Conceptually:

~~~text
Responsibility result
      |
      v
Application transition policy
      |
      +--> next responsibility
      +--> wait for user
      +--> reassess previous responsibility
      +--> complete product-level stage
      +--> controlled failure/block
~~~

The transition policy should be deterministic where the result contract already provides enough information.

Do not use an LLM merely to decide which numbered responsibility should execute next when explicit outcome types can determine that safely.

## 12. Responsibility-to-responsibility handoff

Cross-responsibility handoff must:

- use PII-owned contracts;
- carry stable artifact references/versions;
- preserve user ownership/information boundary;
- preserve provenance needed downstream;
- avoid exposing producer-internal working state;
- be version-compatible;
- be idempotently reusable where appropriate.

A downstream responsibility consumes the upstream canonical contract; it does not reinterpret or rewrite upstream meaning merely to suit its own capability.

## 13. Bounded reassessment loops

Backward transitions are allowed but must be explicit and bounded.

Examples:

- #2 may request #1 reassessment when planning is semantically blocked;
- #4 may request additional #3 research to resolve a material ambiguity;
- another future responsibility may request a scoped revision from an earlier layer.

A reassessment request must specify:

- why reassessment is required;
- what is unresolved;
- the scope of the request;
- the relevant current artifact/version;
- whether user input is required or system-internal reassessment is sufficient.

The receiving responsibility retains ownership of its semantic decision.

The requester must not mutate the earlier responsibility's canonical artifact directly.

## 14. Product lifecycle versus responsibility lifecycle

A product resource may span multiple responsibility executions.

For example, one followed item may have:

- a current CanonicalIntent;
- a current FulfilmentPlan;
- many research executions;
- many change assessments;
- many relevance decisions;
- future adaptation history.

Therefore:

~~~text
Product lifecycle
!= individual Agent run
!= individual responsibility artifact
!= Runtime workflow state
~~~

The Product API should expose the product lifecycle, not individual Runtime runs.

## 15. Product resource linkage

A stable product-level resource/index may be needed to connect the UX to canonical artifacts.

Conceptual fields may include:

~~~text
product_resource_id
user_id
current_intent_ref/version
current_plan_ref/version
current_application_state
current_execution_ref
created_at
updated_at
removed_at
~~~

This record is an application index/coordinator, not a replacement semantic truth model.

Canonical responsibility artifacts remain authoritative for their respective meaning.

Do not duplicate semantic payloads into the product record merely for convenience.

## 16. Read path versus execution path

Not every Product API operation should invoke the orchestrator or Runtime.

Examples:

### List/view

~~~text
Product API
   -> Application Service
   -> product/domain read model
~~~

### Create/change

~~~text
Product API
   -> Application Service
   -> Application Orchestrator
   -> responsibility execution via Runtime
~~~

### Clarification response

~~~text
Product API
   -> Application Service
   -> resolve current product/application state
   -> Runtime resume for the waiting responsibility
   -> Orchestrator evaluates resulting transition
~~~

Keep read paths simple.

## 17. Current v0.1 with only Responsibility #1

The architecture must not pretend #2–#6 already exist.

For the current implementation, the orchestration graph is intentionally small.

### Create

~~~text
Create product request
   |
   v
Application Service
   |
   v
Application Orchestrator
   |
   v
Responsibility #1 via Agent Runtime
   |
   +--> needs user input -> product NEEDS_INPUT
   |
   +--> canonical Intent accepted -> product SAVED
~~~

### Edit

~~~text
Change product request
   |
   v
Application Orchestrator
   |
   v
Responsibility #1 reassessment/revision via Runtime
   |
   v
new accepted canonical version
   |
   v
product SAVED
~~~

### List/view

Read current user-owned product/canonical state.

### Remove

Remove from the user's active product collection according to application/domain policy.

No product state should imply that ongoing fulfilment is active yet.

## 18. Future extension when #2 is introduced

Adding Responsibility #2 should extend the orchestration graph, not alter the Product API mental model.

For example:

~~~text
#1 canonical result
   |
   v
#2 planning
   |
   +--> plan ready
   +--> request #1 reassessment
   +--> blocked / unsupported capability
~~~

The user's create/edit flow can remain stable while the application gains more internal capability.

## 19. Failure ownership

### Product facade

Owns friendly presentation such as:

> Something went wrong. Please try again.

### Application orchestration

Owns product-level interpretation of controlled outcomes:

- waiting for input;
- blocked prerequisite;
- conflict requiring refresh/retry;
- product operation complete;
- product operation failed.

### Runtime

Owns technical execution failure classification/retry/exhaustion.

### Responsibility

Owns semantic inability outcomes defined by its contract.

Do not collapse all failures into one generic internal exception model.

## 20. Cancellation and removal

Removal of a product item and cancellation of a Runtime execution are related but not identical.

The Application Service/Orchestrator decides whether removing a product resource requires cancellation of currently active execution.

The Runtime performs the cancellation mechanics.

Historical canonical/audit state is not silently deleted merely because the product item is removed.

## 21. Observability

Observability should preserve layer ownership.

### Product/application observability

Examples:

- product item created;
- product item changed;
- lifecycle transition;
- responsibility selected;
- reassessment requested;
- product item removed.

### Runtime observability

Examples:

- run started/resumed;
- retries;
- model/tool operations;
- latency/cost;
- resource exhaustion;
- crash recovery.

### Responsibility semantic observability

Examples are defined by each responsibility contract.

Correlate them with stable references without merging the concepts.

## 22. Suggested source-code direction

When implementation requires it, prefer logical packages such as:

~~~text
src/pib/
  api/
    product_api.py

  application/
    models.py
    services/
      tracking.py
    orchestration/
      models.py
      policy.py
      service.py

  agents/
  runtime/
  persistence/
  identity/
  observability/
  adapters/
~~~

This is a direction, not a requirement to create empty packages.

The application layer may depend on public responsibility/runtime/domain ports.

Core responsibilities and Runtime must not depend on the Product API.

## 23. Dependency direction

Conceptually:

~~~text
Web UI
   |
   v
Product API
   |
   v
Application Services
   |
   v
Application Orchestrator
   |
   +--> responsibility public contracts
   +--> AgentRuntimePort
   +--> canonical/domain repositories
   +--> identity/authorization ports
~~~

Forbidden:

- Responsibility code importing product UI/API models;
- Runtime importing product flow policy;
- Product API directly manipulating canonical database tables;
- Product API building Dapr/workflow objects;
- Orchestrator rewriting responsibility-owned semantic artifacts;
- UI selecting which responsibility/Agent runs.

## 24. Orchestration implementation technology

This document defines an architectural capability, not a framework choice.

Do not automatically introduce another orchestration framework.

The current Agent Runtime already uses Dapr for dependable Agent execution.

Start with explicit PII-owned application transition models/policy/service inside the modular monolith.

Only adopt additional workflow/orchestration technology if demonstrated requirements exceed the existing abstractions, with a separate architectural decision covering operational cost and overlap with the Agent Runtime.

## 25. Testing expectations

### Unit

- transition policy;
- allowed/forbidden responsibility transitions;
- product-state mapping;
- reassessment routing;
- stale artifact/version handling.

### Integration

- Product API -> Application Service;
- Application Service -> orchestrator;
- orchestrator -> Runtime/responsibility port;
- product resource ownership;
- canonical artifact linkage.

### Runtime tests

Continue to prove dependable execution independently of product flow.

### Future cross-responsibility tests

As responsibilities are added, add end-to-end cases for:

- normal forward transitions;
- backward reassessment;
- durable wait inside one responsibility;
- replay after process failure;
- reuse of prior canonical artifacts;
- concurrent edit/fulfilment conflicts.

## 26. Architecture invariants

1. The user-facing facade exposes product concepts, not internal architecture.
2. Application Services own product use cases.
3. The Application Orchestrator owns cross-responsibility business flow.
4. Each responsibility owns its semantic mission.
5. The Agent Runtime owns dependable execution, not business sequencing.
6. Canonical responsibility artifacts remain authoritative.
7. Product lifecycle state is distinct from Runtime and canonical semantic state.
8. The responsibility flow is an explicit graph, not a mandatory linear pipeline.
9. Backward reassessment is explicit, scoped and bounded.
10. The modular monolith remains the default; logical separation does not require network separation.

## 27. Governing summary

The user should experience one coherent product.

Internally, that product may coordinate many responsibilities and many durable executions.

The architecture therefore separates:

> **Facade — what the user can ask and do**

> **Application orchestration — what should happen next**

> **Responsibility — what this semantic capability decides**

> **Agent Runtime — how that responsibility executes dependably**

Keeping these boundaries distinct allows Responsibilities #2–#6 to be added without redesigning the user-facing product or turning the Agent Runtime into a business-process engine.
