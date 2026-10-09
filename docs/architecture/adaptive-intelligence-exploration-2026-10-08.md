# PII adaptive intelligence — architectural exploration and working hypotheses

**Recorded:** 2026-10-08  
**Status:** Exploration; not an approved implementation architecture  
**Scope:** Future intelligence capabilities downstream of Intent Formation, including research, persistent World Knowledge, meaningful change, user relevance, exposure, and specialization  
**Repository:** `suyog19/personalized-information-brief`

## 1. Why this document exists

After implementing Intent Formation Agent (#1), the shared Agent Runtime, application/service layer, demo UI, and user knowledge learning/consumption, we reconsidered what should come next. The conversation began with the suggestion to implement a Planning Agent aligned to Responsibility #2, then challenged whether our previous six-responsibility sequential architecture should dictate agent topology.

This document **preserves the discussion**, separating aligned principles, promising hypotheses, alternatives and unresolved decisions. It does not supersede canonical invariants, current contracts or decisions; any future change requires its own architecture review. No code or migration is prescribed.

Relevant existing references:

- [Core invariants](../architecture/core-invariants.md)
- [PII Agent Runtime capability contract](../architecture/pii-agent-runtime-capability-contract-v0.1.md)
- [Existing User Understanding architecture](../architecture/user-understanding-personalization-v0.1.md) (verify exact path when incorporating)
- Predecessor: [Responsibility #2 plan fulfilment](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/architecture/plan-fulfilment.md)
- Predecessor: [Fulfilment execution handoff](https://github.com/suyog19/personalized-information-intelligence/blob/main/docs/contracts/fulfilment-execution-handoff-v1.md)
- Predecessor: [Intent fulfilment orchestrator](https://github.com/suyog19/personalized-information-intelligence/blob/main/src/core/intent_fulfilment_orchestrator.py)

## 2. Principles broadly aligned in discussion

1. **LLM-first, not LLM-only.** Use LLMs for semantic reasoning, investigation, assessment, strategy and adaptation. Keep authorization, budgets, permission enforcement, controlled canonical mutations, recovery and integrity in dependable software boundaries.
2. **Responsibilities do not map one-to-one to agents.** The six original PII responsibilities describe concerns and invariants, not a required six-agent pipeline.
3. **Accumulating intelligence over repeated retrieval.** PII should progressively maintain evidence-backed understanding of the world. A later investigation should consult useful, appropriately fresh and authorized prior knowledge before repeating work.
4. **Adaptive interaction among activities.** Planning, discovery, evidence assessment, change interpretation and relevance can inform each other during investigation rather than running solely in a fixed one-way order. Preliminary judgments should not be mistaken for verified outcomes.
5. **Explicit Intent stays authoritative.** No research strategy, specialization or inherited user context may silently change the user's accepted CanonicalIntent or hard constraints.
6. **Knowledge, personal state and exposure are distinct.** World Knowledge records evidenced factual understanding; User Knowledge records authorized personal context; Exposure History records what PII communicated (not proof of reading or comprehension).
7. **Evidence lineage and temporal meaning matter.** Distinguish a change in the world from a change in PII's understanding; preserve claim/source provenance, contradictions, uncertainty, temporal validity and revisions.
8. **Privacy-bounded reuse.** Investigations may improve shared World Knowledge only when underlying information is permitted to cross that boundary. User-private and organization-private information must not silently enter globally shared state.
9. **Specialization must be supported conceptually.** Domain expertise can deepen PII investigation and interpretation without removing the generic core or fragmenting canonical factual truth.
10. **Humans may contribute specializations.** Authorized admins/operators and domain experts (e.g. doctors or lawyers) should be able to propose, evaluate, approve, version, publish, revise and retire expert-contributed specialization packages; AI may assist preparation. Human approval does not establish infallibility.

These are **principles and requirements directions**, not approval for a particular implementation.

## 3. Working hybrid intelligence hypothesis

The discussion identified complementary perspectives, not a formal industry taxonomy or necessarily separate software modules:

| Perspective | Governing question | Potential contribution |
| --- | --- | --- |
| Knowledge-centric | What is known, on what evidence, with which uncertainty? | Accumulation, provenance, contradictions, reuse |
| Goal-centric | What must be understood or established next to satisfy the Intent? | Adaptive investigation and stopping decisions |
| Event/change-centric | What actually happened or changed, and when? | Entity/event continuity, corrections, revalidation |
| User-centric | Why does this matter to this person, and what have we communicated? | Relevance, exposure-aware prioritization, feedback |
| Specialization (cross-cutting) | What additional domain methods, sources, tools and evaluation expertise help? | Depth and domain-appropriate judgment |

The working hypothesis is **hybrid and composable**. No consensus has been reached on one agent, multiple agents, supervisor hierarchy, graph, service decomposition or persistence topology.

### Crucial boundaries

- Shared factual truth is not a function of personal preference or popularity.
- A claim newly learned by PII is not necessarily a newly occurring world event.
- Exposure to a briefing does not prove the user understood or remembers it.
- Relevance may guide what to investigate early; final claims and communications still require sufficient evidence and proper authority.
- Domain skills guide investigation and methods; they cannot independently override user intent, governance, or evidence requirements.
- Knowledge reuse requires consideration of validity, freshness, provenance and information boundary, not merely finding a matching stored record.

## 4. Illustration: evolving understanding

An illustrative user asks for weekly updates on research demonstrating reliability improvements in AI-assisted software engineering:

1. PII finds a hypothetical study reporting a productivity improvement. It captures the assertion, methodology, provenance and uncertainty; it does **not** infer a reliability gain without evidence.
2. Another study reports increased maintenance costs. PII links related claims and examines comparability before treating the findings as contradictory.
3. A study about verification practices arrives. Authorized user interests make it particularly relevant; relevance directs additional investigation.
4. A later article repeats the original claim without substantial new evidence. Exposure history may reduce redundant communication.
5. An authoritative correction modifies the original estimate. PII records the correction against the earlier claim and may prioritize notifying a user who received the superseded figure.

The numerical estimates used in conversation (30%, revised to 12%) were **hypothetical**, not research facts.

The benefit is not only deduplication of URLs: PII can ask targeted follow-up research questions about gaps and changes in an evolving body of evidence.

## 5. Collective intelligence hypothesis

Subject to access controls, an investigation for one user could enrich shared World Knowledge and reduce duplicated research for another. For example, evidence about vulnerabilities in AI-generated code may serve software engineering, cybersecurity and governance interests.

Potential benefits:
- **Economies of scale:** reuse evidence and avoid repeated acquisition/analysis.
- **Intelligence network effects:** new justified relationships or corrections may improve future research and relevance for other users.

Neither is automatic. Additional users also introduce noise, duplication, conflicting evidence, privacy and operating costs. The model should be evaluated against these costs, and no claim of proven network effects is made.

## 6. Specialization: extended requirements and hypotheses

A specialization may contribute:

- **Domain knowledge references/views:** relevant concepts and curated entry points into authorized, evidenced World Knowledge;
- **Domain expertise:** investigation methods, terminology, evidence hierarchies, evaluation rubrics and limitations;
- **Domain capabilities:** tools, connectors, source guidance, specialized checks, policy constraints and evaluation cases.

**Do not assume each specialization owns an isolated factual knowledge store.** Cross-domain findings should remain linkable to shared evidence under correct information boundaries.

Specializations may be **composable and dynamically relevant**: investigation of AI-generated code reliability could benefit from software engineering expertise, then cybersecurity expertise, and later financial-services compliance expertise. This is a hypothesis, not yet proven behavior.

### Human contribution and governance

An authorized PII administrator/operator should be able to collaborate with an external domain expert to author or supply a specialization without necessarily writing code. AI can help transform source material into candidate instructions, tools and tests. Approval and publication remain controlled.

Proposed minimum lifecycle: **draft → evaluate → approve → publish → revise/version → retire**. Preserve contributor, scope, applicable jurisdiction/population, references, currency/review date, version and decision provenance. For regulated/high-stakes specializations such as medicine and law, domain review, jurisdiction, safety boundaries, and ongoing updates matter especially.

Potential ownership scopes, not committed: PII-managed, organization-managed and user-managed. Their sharing and trust policies must be explicit.

**World Knowledge evolution, specialization methodology updates and user-personalization learning are different processes.** New evidence need not automatically rewrite an approved domain skill; observations may propose evaluated changes instead.

Open implementation options: structured metadata/instructions, skills, packages, plugins/tools, domain-specific agents, retrieval-linked knowledge views or combinations.

## 7. Architecture alternatives remain open

| Option | Description | Promise | Key risk |
| --- | --- | --- | --- |
| A. Previous sequential responsibilities | Separate deterministic specification, assessment, planning, execution and downstream judgments | Strongly bounded semantics and explainable artifacts | Large purpose-built machinery and limited adaptive feedback |
| B. Integrated intelligence/research agent | A goal-directed LLM plans, investigates, evaluates and replans within bounded execution | Cohesive adaptive reasoning; fewer boundaries | God-agent scope, long contexts, inconsistent evidence handling |
| C. Lead agent with delegated specialists | Adaptive coordinator delegates independent research/evaluation work when justified | Parallel breadth and specialist depth | Coordination, duplicated reasoning, expense and divergence |
| D. Hybrid workflows with agentic loops | Durable services coordinate tasks while LLM reasoning loops run where value is demonstrated | Possible balance of control and adaptivity | Accidental re-creation of an inflexible pipeline |

**Do not choose by elegance alone.** Assess same tasks, data and constraints using comparable evaluations.

### Initial external reference points (not endorsements)

- [Anthropic: How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) — supervisor and parallel research, including token/cost tradeoffs.
- [LangChain Open Deep Research](https://github.com/langchain-ai/open_deep_research) — inspectable open-source research implementation.
- [Microsoft: Agentic retrieval-augmented generation](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-agentic) — fixed versus agent-directed retrieval.
- [Gemini Deep Research](https://gemini.google/overview/deep-research/) — product-level example of adaptive research.
- [Feedly](https://feedly.com/) — continuous monitoring/filtering category; public product capabilities are not proof of its internal agent topology.
- [DeepResearch Bench](https://arxiv.org/abs/2506.06287) — research evaluation reference.

Published claims and benchmark results should be separately verified before being used as evidence for framework/architecture selection.

## 8. Questions deliberately left open

1. What is the smallest useful, durable **World Knowledge** model—claims, entities, events, evidence, temporal validity, contradiction, identity and uncertainty—without over-engineering a universal ontology?
2. Which parts of early relevance, significance and confidence estimation can guide research, and which decisions need independent validation before canonical publication or notification?
3. When and how should existing knowledge short-circuit search versus trigger revalidation?
4. How is source independence/corroboration established across reused evidence?
5. How are research goals, bounded runs and recurring monitoring represented without making planning an inflexible mandatory gateway?
6. When is a dedicated Planning Agent beneficial versus research-internal planning?
7. When do specialists or parallel delegation justify their orchestration/token costs?
8. What survives a crash as durable reasoning checkpoints versus canonical world facts?
9. How do corrections and claim retractions trigger exposure-aware follow-up without spamming users?
10. How should administrators author, test and govern human-contributed specializations, especially high-stakes medical/legal ones?
11. How do specialization versions and knowledge histories interact with past conclusions?
12. How are private-user/tenant findings prevented from contaminating public/shared knowledge?
13. What is the evaluation method for longitudinal intelligence improvement, including negative outcomes and silence?

## 9. Suggested next investigation (not authorized implementation)

1. Define representative evaluation scenarios: simple factual answer; complex multi-source investigation; conflicting studies; known claim correction; previously communicated correction; no-new-information recurrence; cross-domain specialization; user-private versus shared information; cost-limited operation.
2. Establish independent correctness and governance criteria: false claims, missed important developments, false change, relevance, avoidable repetition, source/provenance gaps, privacy leakage, cost/latency and recovery.
3. Use prior PII #2 and orchestrator as an **architectural baseline**, not a presumed implementation to port.
4. Prototype or trace two or more alternatives with the existing Agent Runtime; promote boundaries only on evaluation evidence.
5. Explicitly review and approve any changes to canonical architecture/contracts before implementation.

## 10. Decision record

**Aligned in conversation:** LLM-first reasoning, cumulative evidence-backed world understanding, adaptive investigation, distinction between world/user/exposure knowledge, privacy-respecting cross-user reuse, optional composable specialization, and administrator/expert contribution of specializations.

**Working hypotheses:** hybrid knowledge/goal/event/user-centric intelligence; adaptive feedback rather than exclusively sequential processing; possible integrated Research Agent and selective specialization/delegation; network effects from reusable trustworthy knowledge.

**Not decided:** final agent topology; dedicated Planning Agent; specific orchestration framework; canonical World Knowledge schema; specialist execution architecture; specialization packaging, marketplace, governance machinery and storage design.

**Explicitly out of scope for this document:** productionization, migrations, new agents, approval of model spending, and changes to existing canonical contracts.
