# PII Intent Formation Agent — Flow v0.1

**Status:** Target architecture candidate  
**Responsibility:** #1 — Conversational Intent Formation  
**Recorded:** 6 October 2026  
**Charter:** `docs/architecture/intent-formation-agent-charter-v0.1.md`  
**Contract:** `docs/contracts/intent-formation-agent-v0.1.md`  
**Runtime capability dependency:** `docs/architecture/pii-agent-runtime-capability-contract-v0.1.md`  
**Runtime implementation ADR:** `docs/architecture/adr-pii-agent-runtime-framework-selection-v1.md`
**Full Runtime integration:** [Intent Formation Agent — Full Runtime Integration v0.1](intent-formation-runtime-integration-v0.1.md)

Shared definitions for production, canonicalization and downstream consumption:
[Canonical Intent Semantic Contract v0.1](../contracts/canonical-intent-semantics-v0.1.md).
Formation and Fidelity v0.2 use the same packaged projection of this semantic contract.

---

## 1. Purpose

This document describes the **conceptual semantic flow** of the Intent Formation Agent.

It answers:

> How does the Agent progress from user expression to a faithful Intent proposal?

It deliberately does **not** define:

- Dapr Workflow topology;
- Activities;
- persistence/checkpoint schemas;
- deployment topology;
- current #1 component sequence;
- a fixed LLM prompt chain.

The flow preserves Responsibility #1 capabilities while distributing them across:

- the **Intent Formation Agent**;
- the **PII Agent Runtime**;
- deterministic **PII domain authority boundaries**.

---

## 2. Top-Level Flow

```text
┌──────────────────────────┐
│ User expression / reply  │
└─────────────┬────────────┘
              │
              ▼
┌──────────────────────────┐
│ Runtime admits/resumes   │
│ trusted Agent run        │
└─────────────┬────────────┘
              │
              ▼
┌──────────────────────────┐
│ Agent understands input  │
│ + current WorkingIntent  │
└─────────────┬────────────┘
              │
              ▼
┌──────────────────────────┐
│ Update / refine semantic │
│ WorkingIntent            │
└─────────────┬────────────┘
              │
              ▼
┌──────────────────────────┐
│ Assess uncertainty,      │
│ contradiction, gaps      │
└─────────────┬────────────┘
              │
       ┌──────┴───────────┐
       │                  │
       │ useful context?  │
       │                  │
       └── yes ───────────┘
              │
              ▼
┌──────────────────────────┐
│ Request bounded context  │
│ Runtime/platform authZ   │
└─────────────┬────────────┘
              │
              └───────────────┐
                              │
                              ▼
                    reassess WorkingIntent
                              │
                              ▼
                 ┌──────────────────────┐
                 │ Need user input?     │
                 └──────┬────────┬──────┘
                        │ yes    │ no
                        ▼        │
              ┌────────────────┐ │
              │ Agent creates  │ │
              │ clarification  │ │
              └───────┬────────┘ │
                      │          │
                      ▼          │
              ┌────────────────┐ │
              │ Runtime enters │ │
              │ WAITING_FOR_   │ │
              │ USER durably   │ │
              └───────┬────────┘ │
                      │          │
              user responds     │
                      │          │
                      └──────────┘
                        │
                        ▼
              ┌──────────────────────┐
              │ Fidelity Review      │
              └──────┬───────┬──────┘
                     │       │
                 REVISE   CLARIFY
                     │       │
                     └──┐ ┌──┘
                        │ │
                        ▼ ▼
                     continue
                        │
                        │ PASS
                        ▼
              ┌──────────────────────┐
              │ Emit IntentProposal  │
              └──────────┬───────────┘
                         │
                         ▼
              ┌──────────────────────┐
              │ Deterministic domain │
              │ authority boundary   │
              └──────┬────────┬──────┘
                     │        │
                  accept    reject
                     │        │
                     ▼        ▼
              CanonicalIntent classify rejection
                              │
                    ┌─────────┴─────────┐
                    │                   │
                 revisable          terminal/control
                    │                   │
                    ▼                   ▼
                 Agent loop         controlled outcome
```

This is a semantic lifecycle, not a framework state machine.

---

## 3. Responsibility Lanes

A useful way to read the flow is by ownership.

```text
USER
  │
  │ expression / clarification response
  ▼
────────────────────────────────────────────────────
PII AGENT RUNTIME
  admit trusted run
  propagate identity
  authorize protected access
  execute model/tool calls
  checkpoint
  durable WAITING_FOR_USER
  resume
  retries/timeouts/cancellation
  idempotency/concurrency
  telemetry/cost/resource limits
────────────────────────────────────────────────────
INTENT FORMATION AGENT
  understand meaning
  maintain WorkingIntent
  assess uncertainty
  decide semantic relevance of gaps
  request/use authorized context
  decide whether to clarify
  formulate clarification
  preserve user authority/provenance
  Fidelity Review / Critic
  produce IntentProposal
────────────────────────────────────────────────────
PII DOMAIN AUTHORITY
  validate schema
  validate semantic invariants
  validate provenance/authority
  ownership/version/concurrency checks
  atomic canonical commit
────────────────────────────────────────────────────
CANONICAL PII
  CanonicalIntent
```

No lane may silently take ownership of another lane's responsibility.

---

## 4. Run Start

A new logical formation run begins when the Runtime admits a trusted request.

The Runtime establishes:

- `agent_run_id`;
- authenticated principal;
- conversation identity;
- allowed tools/capabilities;
- resource limits;
- version/configuration envelope.

The Agent receives semantic evidence and trusted references.

The Agent does **not** authenticate the user from their message.

---

## 5. Understand Input

The Agent interprets the latest expression in relation to the current semantic state.

Its goal is not to regenerate Intent from scratch every turn.

It identifies whether the input represents:

- new goal/subject information;
- refinement;
- correction;
- reversal;
- exclusion;
- preference;
- source requirement;
- timeframe/geography;
- monitoring/recurrence semantics;
- clarification response;
- confirmation;
- free-form revision.

The Agent preserves evidence references for material changes.

### Capability continuity

This preserves the capability historically associated with **Turn Interpretation**, but the target architecture does not require a separately named Turn Interpreter component.

---

## 6. Update WorkingIntent

The Agent updates its semantic working representation.

Rules include:

- new explicit user evidence may supersede weaker prior context;
- unaffected supported meaning remains stable;
- contradictions are represented, not silently resolved;
- polarity and strength are preserved;
- unresolved meaning remains explicit;
- provenance travels with material interpretation.

A deterministic helper may still be used to protect mutation invariants if valuable, but the architecture does not require the current DraftIntent Mutator shape.

### Capability continuity

This preserves the capability historically associated with **DraftIntent mutation/state formation**.

---

## 7. Assess Uncertainty and Gaps

The Agent asks:

> What do I still not understand, and does it matter?

Possible classifications:

### BLOCKING

Responsible fulfilment cannot proceed without resolution.

Example:
- "notify me when the Authority changes the threshold" when the Authority cannot be identified.

### MATERIAL_BUT_OPTIONAL

Resolution could materially improve usefulness or reduce wasted fulfilment, but proceeding is still responsible.

### SAFE_TO_PRESERVE

The request is intentionally broad or missing detail does not matter.

Example:
- global research request with no geography requirement.

Missing schema values are not automatically gaps.

### Capability continuity

This preserves the capabilities historically associated with **Gap Analysis** and part of **Conversation Policy**, but gap detection and user-question choice remain conceptually separate judgments.

---

## 8. Seek Authorized Context

Before interrupting the user, the Agent may determine that bounded context could resolve or narrow a genuine uncertainty.

Conceptually:

```text
Agent:
  "I need context relevant to geography."

        ↓

Runtime / platform:
  authorize request
  return only allowed bounded context

        ↓

Agent:
  treat result as evidence with explicit authority
```

Context may:

- resolve a gap when authority is sufficient;
- produce candidates for clarification;
- expose conflicting candidates;
- fail to help.

Context must never silently outrank current explicit user meaning.

### Capability continuity

This preserves the capabilities historically associated with **Resolution Hint building** and staged context access.

The target architecture may implement them as tools/capabilities rather than fixed pipeline stages.

---

## 9. Decide Whether to Clarify

The Agent decides whether user input is semantically required or worthwhile.

The decision considers:

- importance of the unresolved item;
- whether fulfilment can proceed safely;
- whether bounded context already resolved it;
- expected value of asking;
- question budget;
- whether the same target was already asked;
- consequence/confirmation policy.

The Runtime/policy enforces hard limits.

The Agent owns the semantic judgment.

### Capability continuity

This preserves the useful intent of **Conversation Policy** while splitting it properly:

```text
Should I ask?              -> Agent semantic judgment
May I ask another question? -> Runtime/policy constraint
Is confirmation mandatory?  -> deterministic policy where applicable
```

---

## 10. Form Clarification

If clarification is justified, the Agent forms one bounded interaction.

Preferred behavior:

- ask about one consequential target;
- use candidates when reliable;
- provide `Other` when candidates may be incomplete;
- provide `Skip` only when proceeding is safe;
- avoid language that presents context-derived candidates as already chosen.

Example:

```text
Agent semantic decision:
"Need geography; Pune and Mumbai are plausible authorized candidates."

        ↓

Clarification:
"Which location do you mean?"
  - Pune
  - Mumbai
  - Other
```

### Capability continuity

This preserves the capability historically represented by **QuestionSpec**.

A structured UI-neutral clarification contract remains useful even if its implementation changes.

---

## 11. Durable Human Wait

Once the Agent emits `REQUEST_USER_INPUT`, ownership moves temporarily to the Runtime.

```text
Agent: REQUEST_USER_INPUT
        ↓
Runtime checkpoint
        ↓
WAITING_FOR_USER
        ↓
process may stop/redeploy
        ↓
user responds later
        ↓
Runtime deduplicates/validates resume
        ↓
same logical Agent run resumes
```

The Agent does not implement:

- polling;
- HTTP continuation;
- retry loops;
- persistence;
- wake-up mechanics.

The resumed response is new explicit user evidence.

---

## 12. Apply Clarification Response

After resume, the Agent interprets the response using the same authority rules as any other current explicit input.

Important rule:

> A user response to a context-suggested candidate is explicit user evidence; the suggestion itself was not.

Examples:

- context suggested Pune, user selects Mumbai -> Mumbai wins;
- user chooses Other and types Nashik -> Nashik becomes explicit;
- user skips an optional clarification -> uncertainty remains explicit.

The Agent reassesses the WorkingIntent after every response.

---

## 13. Fidelity Review / Critic

Before final proposal, the Agent performs a deliberate self-challenge.

```text
Current WorkingIntent
       ↓
Fidelity Review
       ├── PASS
       ├── REVISE
       └── CLARIFY
```

### PASS

No material fidelity defect remains.

Proceed to proposal.

### REVISE

The Agent detects a correctable semantic defect that does not require user input.

Examples:

- accidental narrowing;
- lost exclusion;
- incorrect source-strength interpretation.

Return to semantic reasoning.

### CLARIFY

A material issue cannot safely be resolved without the user.

Return to clarification if policy permits.

If the clarification budget is exhausted, produce a controlled semantic outcome rather than looping.

### Critic ownership

The Critic is part of the same Agent because fidelity is part of the Agent's mission.

A separate Critic Agent is not required by this architecture.

---

## 14. Produce IntentProposal

After Fidelity Review passes, the Agent emits a proposal containing:

- semantic Intent payload;
- material provenance references;
- explicitly unresolved items;
- bounded formation metadata.

The proposal means:

> "This is my best faithful representation of the user's information need."

It does **not** mean:

> "This is now canonical PII state."

---

## 15. Deterministic Canonical Boundary

The proposal enters deterministic PII authority.

Checks may include:

- schema validity;
- domain invariants;
- provenance requirements;
- source authority;
- ownership;
- authorization;
- version/concurrency;
- atomic commit preconditions.

### Accepted

```text
IntentProposal
     ↓
accepted
     ↓
CanonicalIntent
```

### Rejected — semantically revisable

A rejection may expose a bounded structured reason that the Agent can correct.

Example:
- missing required provenance reference.

The Agent may revise if the correction does not invent user meaning.

### Rejected — requires user authority

The Agent may clarify if policy allows.

### Rejected — terminal/control

Examples:

- authorization denied;
- incompatible version;
- unsupported operation;
- invalid control state.

These remain controlled failures, not semantic guesses.

### Capability continuity

This preserves the proven capability behind **deterministic finalization and canonical commit**.

That boundary remains intentionally non-agentic.

---

## 16. Capability Continuity Map

The transition should preserve every proven Responsibility #1 capability while allowing architectural re-homing.

| Proven #1 capability | Agent | Runtime | Deterministic domain |
|---|:---:|:---:|:---:|
| Interpret current user expression | ✓ |  |  |
| Maintain semantic WorkingIntent | ✓ | persists safely | optional invariant guard |
| Detect gaps / ambiguity / contradiction | ✓ |  |  |
| Determine semantic importance of a gap | ✓ |  |  |
| Retrieve bounded context | requests/uses | auth + controlled execution | policy as required |
| Generate resolution candidates | ✓ | executes tools/models |  |
| Decide whether to ask | ✓ | hard budget | consequence rules |
| Build question / response controls | ✓ | durable wait/resume | structural validation |
| Preserve explicit-over-context authority | ✓ |  | validate |
| Preserve provenance | ✓ | stable runtime refs | validate/commit |
| Question-count/resource enforcement | semantic awareness | ✓ | policy if required |
| Technical retries/timeouts |  | ✓ |  |
| Durable human wait/resume |  | ✓ |  |
| Duplicate submission/response handling | semantic replay-safe | ✓ | ✓ |
| Concurrency/version protection |  | ✓ | ✓ |
| Model/tool execution | chooses allowed capability | ✓ |  |
| Runtime trace/cost/latency | emits semantic events | ✓ | audit facts where required |
| Fidelity review / Critic | ✓ |  |  |
| Canonical Intent finalization | proposes | reliable execution | ✓ |

This table defines ownership direction, not implementation classes.

---

## 17. Runtime Failure Branches

The semantic flow may be interrupted by Runtime/control outcomes.

Examples:

```text
model provider 503
  -> Runtime retry policy
  -> Agent need not reason about retry mechanics

tool authorization denied
  -> Runtime/control outcome
  -> Agent never receives protected data

run cancelled
  -> Runtime terminal CANCELLED

resource limit reached
  -> controlled Runtime outcome
  -> no uncontrolled additional Agent loop
```

Technical failure must not be converted into invented semantic meaning.

---

## 18. Replay and Duplicate Delivery

The flow assumes at-least-once realities.

Examples:

### Duplicate initial turn

Runtime/domain idempotency ensures one logical turn effect.

### Duplicate clarification response

Only one logical semantic transition applies.

### Model call completed then process crashes

Runtime should recover/replay the durable result rather than unnecessarily repaying/repeating the operation.

### Canonical commit succeeds but acknowledgement is lost

Retry returns the committed result without duplicate canonical state.

The Agent's semantic design must remain correct under these conditions.

---

## 19. Cancellation

Cancellation may occur while:

- reasoning;
- waiting for a model/tool;
- waiting for the user.

The Runtime owns safe cancellation.

If a run is durably cancelled:

- later stale user response must not revive it;
- WorkingIntent does not silently become canonical;
- canonical state remains unchanged unless a prior commit already succeeded.

---

## 20. Version Evolution

A suspended Agent may resume after deployment.

The Runtime must detect incompatible version changes.

The Agent contract assumes:

- Agent definition version is recorded;
- semantic policy version is recorded;
- tool/schema versions are attributable;
- incompatible suspended runs are not silently resumed under changed semantics.

Migration/restart policy is a Runtime/operations concern.

---

## 21. Observability Flow

Two complementary evidence streams exist.

### Runtime execution lineage

Answers:

> What happened?

Examples:

- run started;
- model call;
- tool call;
- retry;
- wait;
- resume;
- cancellation;
- cost;
- latency.

### Agent/domain semantic provenance

Answers:

> Why does this Intent mean what it means?

Examples:

- user turn supported geography;
- clarification response changed source requirement;
- contextual evidence was considered but rejected;
- Fidelity Review detected narrowing;
- final proposal preserved unresolved authority identity.

Neither stream replaces the other.

---

## 22. Example — Clear One-Shot Intent

User:

```text
Find me a good explanation of why coding agents hallucinate package names.
I only need this once.
```

Flow:

```text
UNDERSTAND_INPUT
  ↓
WorkingIntent:
  goal = explain why
  subject = coding-agent package hallucinations
  mode = one_shot
  ↓
ASSESS_UNCERTAINTY
  -> no material blocking uncertainty
  ↓
FIDELITY_REVIEW
  -> PASS
  ↓
PROPOSE_INTENT
  ↓
deterministic validation
  ↓
CanonicalIntent
```

No geography question is invented merely because geography exists in a schema.

---

## 23. Example — Context-Assisted Clarification

User:

```text
Track Marathi theatre near me next month.
```

Assume authorized context contains two plausible locations.

```text
UNDERSTAND_INPUT
  ↓
geography materially unresolved
  ↓
SEEK_AUTHORIZED_CONTEXT
  ↓
candidate locations = Pune, Mumbai
  ↓
Agent decides clarification materially matters
  ↓
REQUEST_USER_INPUT
  "Which location do you mean?"
  [Pune] [Mumbai] [Other]
  ↓
Runtime WAITING_FOR_USER
  ↓
user chooses Pune
  ↓
resume same Agent run
  ↓
Pune becomes explicit current evidence
  ↓
FIDELITY_REVIEW
  ↓
PROPOSE_INTENT
```

The context candidate does not become Intent until the user chooses it, unless an explicit policy allows contextual resolution without confirmation.

---

## 24. Example — Intentionally Broad Intent

User:

```text
Keep me informed about major developments in deep learning.
```

The Agent must not mechanically ask for:

- geography;
- source;
- subfield;
- company;
- delivery format;

unless a genuinely material reason exists.

```text
UNDERSTAND_INPUT
  ↓
broad recurring information need
  ↓
ASSESS_UNCERTAINTY
  -> breadth appears intentional / safe
  ↓
FIDELITY_REVIEW
  -> ensure no silent narrowing
  ↓
PROPOSE_INTENT
```

Broadness is not automatically incompleteness.

---

## 25. Example — Fidelity Review Corrects the Agent

User:

```text
Follow agent reliability research.
Do not exclude negative results, but skip pure launch announcements.
```

Suppose initial reasoning accidentally interprets "negative results" as excluded.

```text
WorkingIntent
  ↓
FIDELITY_REVIEW
  -> FAIL / REVISE
  finding = polarity mismatch
  ↓
Agent corrects:
  negative results = allowed
  pure launch announcements = excluded
  ↓
FIDELITY_REVIEW
  -> PASS
  ↓
PROPOSE_INTENT
```

No user interruption is required because the defect can be corrected from explicit evidence.

---

## 26. Example — Cannot Faithfully Resolve

User:

```text
Notify me when the Authority changes the reporting threshold.
```

No conversation/context identifies "the Authority."

```text
UNDERSTAND_INPUT
  ↓
BLOCKING ambiguity = authority identity
  ↓
bounded context lookup -> no resolution
  ↓
REQUEST_USER_INPUT
  ↓
user skips / clarification budget exhausted
  ↓
Agent cannot invent regulator
  ↓
CANNOT_FAITHFULLY_RESOLVE
```

Failure to identify the Authority is preferable to manufacturing one.

---

## 27. Build Guidance

The implementation should start from this semantic flow, then map each capability onto the Runtime and concrete Agent framework.

Recommended implementation order:

1. freeze Agent input/output and WorkingIntent candidate schemas;
2. freeze semantic action/outcome vocabulary;
3. build evaluation scenarios for meaning, clarification and Fidelity Review;
4. implement the simplest Agent reasoning loop;
5. add deterministic canonicalization boundary;
6. integrate durable Runtime wait/resume and controlled model/tool execution;
7. add replay/idempotency/concurrency tests;
8. compare against existing #1 evaluation assets for capability regressions;
9. promote only after semantic and Runtime evidence is strong.

Do not begin by mechanically translating the current component pipeline into Dapr steps.

---

## 28. Governing Flow Principle

> **Preserve the capabilities. Re-home the responsibilities. Simplify the topology.**

The Agent should look like an Agent.

The Runtime should look like a Runtime.

Canonical PII state should remain protected by deterministic domain authority.
