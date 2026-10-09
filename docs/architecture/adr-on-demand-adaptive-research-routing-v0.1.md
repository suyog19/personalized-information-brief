# ADR — on-demand adaptive research routing

**Status:** Accepted as a bounded first-slice implementation direction; does not supersede existing canonical invariants or authorize live external calls  
**Date:** 2026-10-09  
**Scope:** First evidence-backed briefing vertical slice, not all future PII responsibilities

## Context

The existing [Application Orchestration and Product Boundary](../architecture/application-orchestration-product-boundary-v0.1.md) establishes a thin Product API, transport-independent Application Service, business-flow Application Orchestrator, domain-neutral Agent Runtime, and logical responsibility boundaries. It explicitly says that the flow is a graph, not a mandatory #1→#2→#3→#4→#5→#6 pipeline. Some illustrations nonetheless show fulfilment planning as a separate handoff.

The first slice needs a user-triggered, one-shot investigation of an **already accepted exact CanonicalIntent**, with evidence-backed briefing output. The original six responsibilities are semantic concerns, not one-to-one agent assignments.

## Scoped decision

1. The Product API accepts **Research now** on an authenticated saved tracking item. It does not select agents or handle Runtime details.
2. A Research Application Service authorizes admission, binds exact tracking owner and canonical ref/version, persists a start command, and manages product read/publication fences.
3. The Application Orchestrator selects the **research execution** for this product use case and invokes the shared AgentRuntimePort. It does not dictate search plans or evaluate evidence.
4. A single bounded adaptive Research Agent initially owns research strategy and evidence investigation. It may plan, search, evaluate, revise and stop within its defined limits. This is a **first-slice experimental topology**, not a permanent declaration that all subsequent concerns belong to one agent.
5. Independent controlled services own authorization, budgets, persistence, provenance validation, canonical commits, retention, result publication and technical recovery.
6. The accepted CanonicalIntent remains authoritative, and partial/failed research never silently weakens it. ResearchRun, outcome and briefing are distinct from Intent presentation and are exact-version attributable.
7. The same system may later introduce a separate planning capability, event/change reasoning or delegated researchers if real evaluation shows value. No cross-responsibility fixed sequence is mandated by this decision.

## Boundaries and counterexamples

- Do **not** add a Planning Agent merely because Responsibility #2 exists.
- Do **not** allow the research LLM to rewrite CanonicalIntent to fit its chosen search provider.
- Do **not** use a successful Runtime terminal state as proof of reliable factual fulfilment.
- Do **not** present the results of a one-shot research run as ongoing monitoring.
- Do **not** let a late result publish into a deleted or revised tracking item.
- Do **not** introduce a second technical retry/workflow engine into the Application Orchestrator.

## Alternative approaches considered

| Candidate | Why not chosen for first slice |
| --- | --- |
| Strict #1→#2→#3→#4→#5 pipeline | Prematurely couples semantic responsibilities to fixed execution stages and extra contracts |
| Dedicated Planning Agent | Planning may happen within bounded research reasoning; specialization not yet justified by measurement |
| Multi-agent research supervisor | Adds coordination, context and cost before parallel/specialist benefits are demonstrated |
| Unbounded single “God Agent” | Fails bounded authority, provenance and operating-control requirements |

## Acceptance tests / reversibility

- Confirm saved Intent remains unchanged after research success, insufficiency and failure.
- Confirm application orchestration invokes only the authorized research execution and preserves independent Runtime policy.
- Inject request loss, late tool completion, edit/delete races and recover with no stale publication.
- Assess quality and cost on fixed simple, complex and contradictory research cases.
- Retain PII-owned typed interfaces so subsequent splitting/delegation does not require leaking vendor/framework types into domain contracts.

## Decision consequence

This ADR clarifies **how the first use case is routed**, not whether the former six semantic concerns are obsolete. World Knowledge accumulation, recurring fulfilment, personalized attention and specialization remain separate future design decisions.

**Pending implementation gates:** actual research IAM grant, retention design verification, provider tool-call replay testing, semantic evidence fidelity, and a separately approved live-call budget. This scoped decision is based on user agreement to a prompt-first, tool/skill-oriented adaptive researcher, narrative-first content with minimal control metadata, and failure-resistant handling of imperfect external sources. See [the design principles](research-agent-prompt-first-resilience-principles-v0.1.md). It is not approval of a fixed pipeline or final future agent topology.
