# User Understanding & Personalization — Architecture v0.1

**Status:** Architectural direction agreed; implementation design pending  
**Recorded:** 8 October 2026  
**Repository:** `suyog19/personalized-information-brief`  
**Scope:** Cross-cutting capability supporting Responsibilities #1–#6  
**Related:** `docs/architecture/intent-formation-agent-charter-v0.1.md`; `docs/contracts/user-facing-intent-representation-v0.1.md`; shared Agent Runtime capability contract

## 1. Purpose and product intent

PIB should progressively develop a useful, accurate, evolving understanding of each user, starting with near-zero knowledge. Understanding should improve intent formation, research planning, search, meaningful-change analysis, relevance decisions, briefing and adaptation without requiring the user to complete a profile questionnaire.

**User understanding is not the same as user intent.** Current explicit user meaning always outranks inherited personal context. Learned knowledge must never silently become a requirement, exclusion, location, source constraint or other canonical-intent content.

This document captures agreed architectural principles and areas requiring further design. It does not prescribe an implementation framework, persistence schema, embedding technology or inference schedule.

## 2. Governing principles

1. **Natural learning first.** Learn mainly from ordinary conversations, feedback and usage; optional explicit personalization through predefined attributes and free text is complementary, not the main path.
2. **Selective, not exhaustive, memory.** A task request is not automatically a durable personal interest. Notice whether an interaction expresses a user fact, preference, goal, tentative plan, recurring behavior or only a transient requirement.
3. **Concise narrative representation.** Prefer small, independently evolving natural-language paragraphs rather than a large structured profile, fixed attribute taxonomy or giant continuously growing summary.
4. **Semantic-first decisions.** An agent decides what matters, whether to learn, how evidence changes the current understanding, and how to phrase/reconcile knowledge. Deterministic infrastructure handles authentication, authorization, isolation, persistence concurrency and enforceable policy checks—not the core meaning judgments.
5. **Evidence and honest uncertainty.** Distinguish explicit statement, observed action, inference and hypothesis. Preserve tentative wording and scope; never upgrade possibility into fact.
6. **Contextual application.** Build a bounded task-specific personalization context from only the relevant and authorized narratives; do not transmit all knowledge to every agent.
7. **Lifecycle and correction.** Knowledge may be strengthened, refined, merged, superseded, retired or deleted. Users should be able to inspect, correct and delete learned knowledge.
8. **Privacy by design.** Prohibited personal information, payment-card information, credentials and sensitive details must not become durable user knowledge. Treat raw input, logs, working checkpoints, caches, evidence and backups as additional distinct privacy surfaces.
9. **Measurable benefit.** Success is improved quality of research, relevance and briefing—not the number of facts remembered.
10. **No unnecessary questioning.** Recognizing a gap does not create an obligation to ask the user. Avoid turning personalization into an interview.

## 3. Illustrative semantics

| Interaction | Interpretation | Learning response |
| --- | --- | --- |
| “Monitor space research.” | Information task | Do not automatically store a permanent interest |
| “I'm a space technology enthusiast; monitor space research.” | Explicit interest plus task | Consider immediate narrative update |
| Repeatedly requests space-related briefings | Behavioral evidence | Reflect later; potentially infer a scoped interest |
| “Explain this particular result more simply.” | Local feedback; scope uncertain | Do not automatically generalize |
| “I prefer peer-reviewed research to news.” | Explicit preference | Consider immediate update with applicable scope |
| “I'm considering relocating to Bengaluru.” | Tentative personal goal | If permissible, retain **considering**, not **has moved** |
| “I no longer follow astrophysics.” | Explicit change | Reassess or retire related knowledge |
| “My colleague has cancer.” | Third-party sensitive content | Do not form personal knowledge about user or colleague |

A brief narrative might say: “The user follows AI-assisted software engineering and values evidence of production reliability. They generally prefer concise conclusions with technical depth when needed.” It is a revisable understanding, **not** a verified identity record.

## 4. Logical capability boundaries

```text
Conversations / feedback / usage / optional profile input
                         |
                         v
             User Understanding Capability
             +---------------------------+
             | Semantic Knowledge Learner|
             | - immediate evaluation    |
             | - periodic reflection     |
             | - reconcile and review    |
             +-------------+-------------+
                           |
                 protected commit boundary
                           |
             Versioned narrative knowledge
             + authorized supporting basis
                           |
                Context retrieval/assembly
                           |
          task-scoped Personalization Context
                           |
    Agents #1 #2 #3 #4 #5 #6 and presentation
```

This is a **logical** capability; it does not require a seventh numbered responsibility agent or one service per box. Knowledge learning and context application are distinct responsibilities. Shared Agent Runtime owns dependable execution, durable workflow mechanics, retries, cost limits and observability. Domain/platform boundaries own trusted identity, authorization, valid references, atomic updates, version fencing and enforceable data controls.

### Semantic learner and critic

The learning agent may: detect no-op, propose narrative creation/revision/merge/retirement, recognize contradictory or stale evidence, and distinguish explicit facts from inference. Its own semantic fidelity review challenges unsupported additions, lost scope, certainty inflation, accidental omission and privacy concerns. This is model-based judgment; a deterministic validator alone cannot establish narrative semantic equivalence.

The agent proposes changes. A protected write boundary checks ownership, current version, authorization, supported reference format, enforceable privacy rules and atomicity before persistence. Neither policy checks nor semantic review are assumed infallible.

## 5. Two complementary learning modes

### Immediate, interaction-driven learning

Process meaningful explicit disclosures, stable preferences, corrections and relevant changes promptly. “Explicit” does **not** mean automatically durable; the learner still considers future utility, scope, retention and privacy. The primary user task should not be blocked on a nonessential memory update. Make duplicate delivery safe.

### Periodic reflective learning

Review accumulated permissible observations and current narratives to discover patterns, connect evidence across interactions, refine knowledge, detect drift/conflicts, and retire stale understanding. Reflection should work incrementally on changed evidence and affected narratives rather than rewriting everything by default. **No change** is a valid outcome. Frequency, trigger thresholds and cost budgets remain open.

Both modes should use the same semantic principles and guarded persistence interface, not two competing user models.

## 6. Narrative content, evidence and retrieval

- Store concise prose narratives partitioned adaptively by subject/scope, not a fixed schema of personality attributes.
- Keep lightweight *operational metadata* distinct from prose: owner, narrative ID, revision, lifecycle status, scope/relevance hints, timestamps, source/evidence references, and privacy/retention controls.
- Evidence may include explicit utterances, feedback or observable actions, subject to minimization, redaction, authorization and retention. Evidence references are not permission to retain raw sensitive transcripts indefinitely.
- Do not confuse **observed activity** with **established personal fact**; repeated requests may imply interest, not identity or motive.
- Retrieval/assembly should take the current task, agent purpose, applicable scope, authority and token budget into account. An agent receives only a bounded authorized context and the distinctions needed to avoid converting inference into fact.
- Provisional or inferred understandings should retain qualification; context consumers must not turn them into hard constraints.
- Do not permanently store every unanswered knowledge gap. Identify gaps only when they could materially improve outcomes; observe naturally or clarify only when needed for the task.
- A connected information source can provide task context without turning its contents into lasting user knowledge.

## 7. Cross-responsibility usage

| Responsibility | Example permitted influence | Critical boundary |
| --- | --- | --- |
| #1 Understand Information Need | Resolve references; avoid unnecessary questions | Explicit request and its uncertainty remain authoritative |
| #2 Plan Fulfilment | Adapt research depth, coverage and delivery plan | Preferences cannot silently become mandatory source/scope restrictions |
| #3 Understand Information World | Use relevant background in research strategy | Do not suppress disconfirming evidence or conflate user belief with world fact |
| #4 Understand Meaningful Change | Compare developments to user-specific interests and history | Source-grounded changes remain distinguishable from personalized interpretation |
| #5 Decide What Matters | Prioritize consequential signals for the user | Avoid over-filtering, feedback loops and narrow filter bubbles |
| #6 Learn & Adapt | Interpret feedback and identify evolving interests | Outcomes are evidence, not automatic user truths |
| Presentation | Adjust permitted language, style and detail | Must not reinterpret CanonicalIntent or fabricate fulfilment |

The existing Intent Formation charter already treats Personal State as authorized advisory evidence. The User-Facing Intent Representation contract provides an optional `PresentationContext` extensibility point, but does not yet implement persisted personalization. This architecture should integrate with those contracts, not silently change them.

## 8. Privacy invariant and user communication

**Agreed direction:** PIB must not intentionally retain prohibited PII, PCI/payment card information, credentials or sensitive personal information in learned User Understanding. Examples include government identifiers, names/contact details when treated as prohibited personal identifiers, precise personal addresses, card numbers/CVV, passwords/API tokens, health details, financial account details and inferred sensitive traits.

Because the term *PII* can cover even ordinary names and locations, the exact prohibited-data taxonomy and its treatment under applicable law require a separate enforceable policy. Broad interests and generalized professional context may be permissible only when privacy policy permits. Operational account details needed for authentication or delivery must live in separate, tightly controlled systems, not learned narratives.

The Conversation Agent should:
- avoid soliciting prohibited details;
- warn appropriately against disclosure;
- if disclosed, explain that it **will not be added to personalization memory**;
- continue legitimate tasks using safe content.

**Do not promise blanket non-retention** merely because User Understanding rejects a fact. Raw conversational traffic, request traces, agent checkpoints, backups, model-provider processing and operational logs are separate paths. Privacy design must minimize/avoid these captures, redact before persistence where feasible, control access and retention, and precisely communicate actual guarantees. Reflection must never reintroduce a sensitive detail previously excluded.

Relevant deterministic controls should include owner-scoped storage, authorization, version fencing, permitted retention/deletion handling, redaction and secret/card pattern protections. Semantic screening handles contextual and indirect sensitivity, including inference. Neither is sufficient alone.

## 9. User control and transparency

Provide a user-friendly view of current learned narratives and a way to correct, delete or explicitly opt out of learning. An explicit deletion must propagate through applicable derived memories and evidence in accordance with a documented retention/deletion policy; it must not be undone by later reflection on historical evidence. Users may optionally supply structured attributes or free text without being required to complete onboarding.

When useful, the product should be able to explain the broad basis for a personalized outcome without exposing sensitive raw conversation or internal chain-of-thought.

## 10. Failure, cost and quality

- Knowledge learning failure should not invalidate an otherwise valid user task; controlled fallback is no change.
- Idempotent processing, safe replay, bounded work, recovery and concurrency guards should use shared runtime/platform capabilities.
- Avoid model calls for routine reads; reuse stored narratives and assemble small contexts.
- Evaluate semantic accuracy, inference caution, retention compliance, drift over repeated revisions, useful retrieval, user correction handling, personalization benefit, cost and latency.
- Test adversarial disclosures, privacy leakage in logs/checkpoints, duplicate events, competing revisions, contradictory claims, staleness, mistaken attribution, implicit geographic narrowing and intent fidelity.

## 11. Decisions recorded vs open questions

### Agreed architectural direction

- Narrative-first and semantic-first, not rigid profile schema.
- Both immediate learning and periodic reflection.
- Learning can preserve uncertainty, with source/evidence distinction.
- Shared cross-cutting capability across all six responsibilities.
- Explicit user intent outranks learned context.
- Strong exclusion of prohibited personal/payment/sensitive information from user knowledge.
- User inspect/correct/delete controls.
- Protected persistence and privacy boundaries remain necessary even in a semantic-first design.

### Open for follow-up design

1. Exact prohibited-data policy, sensitivity tiers, user consent and compliant retention/deletion across *all* persistence surfaces.
2. Evidence minimization, time horizon and whether redacted source snippets or references are retained.
3. Narrative splitting/merging strategy, size limits, retrieval mechanism and confidence/uncertainty signaling without imposing a rigid content schema.
4. Immediate learning trigger, reflection cadence, costs, and interaction with active tasks.
5. Whether/how to expose personalization influence and uncertainty to the user.
6. Correction propagation, provenance, history and defenses against relearning deleted knowledge.
7. Quality evaluation corpus and thresholds demonstrating actual benefit for Responsibilities #1–#6.
8. Specific integration contracts with service layer, Agent Runtime, #1 and user-facing presentation.

## 12. Out of scope for v0.1

No database schema, embeddings/vector database selection, agent framework selection, provider-specific memory API choice, UI wireframes or implementation ticket decomposition. These follow architecture/privacy contract decisions and measured prototype evidence.


---

## 13. Phase 1 approved decisions — 8 October 2026

**Status:** Phase 1 architecture decisions approved. Detailed contracts, evaluation thresholds and implementation remain Phase 2+ work. This section clarifies and supersedes earlier candidate language where it differs (especially the prohibition of *all* PII: limited personal context is permitted).

### 13.1 Narrative representation and evolution (Phase 1A)

- The unit of knowledge is a concise, self-contained natural-language narrative covering one coherent subject. No mandatory taxonomy, fixed narrative count, arbitrary paragraph length or knowledge graph.
- The semantic learner owns **CREATE, REFINE, MERGE, SPLIT, RETIRE, NO CHANGE** decisions. Explicit **DELETE** and **CORRECT** are separate user-authorized lifecycle actions, not synonyms for RETIRE and REFINE.
- Relationships between narratives are inferred semantically at use time, not automatically written as facts. Related subjects alone do not justify merging them.
- For every knowledge-changing proposal, semantic fidelity review must consider **the complete affected narrative set** plus admissible evidence, checking retention of material meaning, grounding, uncertainty, scope, contradiction and privacy. Revision is bounded; failed review leaves knowledge unchanged. The implementation should test integrated self-review vs an independent review model call before adopting costly multiple-call pipelines.
- Avoid brittle deterministic algorithms for semantic decisions; an Agent invocation may identify relevance, choose an operation, reconcile evidence and generate prose together.

### 13.2 Privacy and user agency (Phase 1B)

- **Permitted with purpose limitation:** useful general personal context such as name, city-level location, occupation, languages, general interests, preferences and goals. These are still personal data and require access controls.
- **Excluded from learned User Knowledge by default:** high-risk/sensitive personal information (e.g. health details, intimate personal traits, private financial circumstances, government identifiers, precise residence), personal/payment credentials, card numbers/CVV, passwords, API secrets, tokens, and sensitive inferences.
- Two separate protection boundaries: **conversational privacy** (ingress, raw messages, checkpoints, logs, evidence, backups, providers) and **knowledge privacy** (what becomes durable personalization knowledge). Temporary task processing is not license to create durable knowledge.
- Privacy-aware ingress, semantic screening and technical safeguards are complementary. Explain when prohibited content will not become learned memory; do not falsely promise that a submitted message was never processed or retained elsewhere. Establish storage-specific minimization, access and retention controls.
- **Correction**, **retirement**, **deletion** are distinct. Explicit user correction has higher authority than prior inference. Deleted knowledge must not be recreated by queued operations, reflection or surviving evidence. Deletion propagation includes eligible derived contexts, caches and retained evidence; handling of backups must have an explicit bounded policy.
- Obtain clear onboarding consent for natural learning, and allow users to view, edit/correct, delete individually or all, pause learning and independently disable personalization. Optional direct profile input can include predefined attributes and free text. Knowledge UI should distinguish explicit statements from inferred understanding without requiring spurious confidence scores.
- Bounded conversation history under user control is preferred; precise retention period and policy for sensitive processing remain Phase 2 decisions.

### 13.3 Immediate and reflective learning (Phase 1C)

- Every permissible interaction can contribute eligible evidence, but every interaction **must not** trigger an expensive model invocation.
- Promptly assess explicit durable facts, preferences, corrections, tentative goals and forget requests; do not generalize one-off task instructions. Reuse existing semantic interpretation where possible. Ordinary learning is normally asynchronous and must not delay the main task. Explicit remember/correct/delete needs truthful confirmation of success/failure.
- Periodic reflection examines new eligible observations, feedback and relevant narratives incrementally to identify patterns, evolving interests, conflicts and staleness. Use hybrid scheduling: a configurable daily opportunity as initial candidate plus evidence-triggered earlier execution; no new evidence means no model work. Maintain reflection checkpoints.
- Contradictions require semantic reasoning over **scope, authority, recency, evidence quality and uncertainty**; newer is not always truer. Do not overwrite valid general preferences with narrow task instructions.
- Reuse the shared runtime for bounded retries, recovery, cancellation, resource controls, idempotency and observability. Use optimistic version fencing and semantic reconsideration on conflicting concurrent updates. Queued jobs must not reintroduce deleted or corrected knowledge. A failed ordinary learning attempt does not invalidate its initiating task.
- Prefer doing several related semantic judgments in one agent/model invocation rather than growing chains of deterministic classifiers and LLM calls. Measurements, not arbitrary guesses, should decide model budgets.

### 13.4 Retrieval and application (Phase 1D)

- Semantic relevance governs selection. For small eligible knowledge sets, pass bounded original narratives to the consuming agent; do not mandate vector search, graph storage, separate retrieval agent or independent selection model call.
- Default task-specific context assembly returns relevant **original narratives** with their supported scope/uncertainty and minimal attribution; semantic synthesis is optional only when measured benefit justifies extra complexity/cost.
- Authority order within user context: **explicit current user meaning > relevant established knowledge > tentative/inferred knowledge**. This does not override higher-priority security/privacy controls. Personalization may prioritize or present differently but must not silently narrow canonical intent, invent motivations, or suppress counterevidence.
- Each agent receives only its authorized, task-relevant subset, optionally reused across a task with source versions. Invalidate on deletion, correction, permissions or other relevant changes; resumed workflows must revalidate stale context.
- For ordinary tasks, personalization unavailability degrades gracefully to non-personalized behavior. Explicit memory-management tasks must report inability rather than invent success.
- Evaluate relevance, safe omission, intent fidelity, measurable downstream benefit vs nonpersonalized baseline, latency and cost.

### 13.5 Runtime, service and product integration (Phase 1E)

- Reuse the existing **PIB Agent Runtime** and model infrastructure; do not introduce another agent framework or a fleet of microservices.
- Introduce one logical **User Understanding Service** in the application layer exposing **Learn, Manage, Retrieve**. Service orchestrates; semantic learning agent reasons; protected storage boundary commits; other agents do not query tables directly.
- Persistent user knowledge is independent from conversation history and its retention lifecycle.
- Product offers **What PIB Knows About Me**, optional knowledge addition, narrative browsing/correction/deletion/clear-all and independent switches for learning and using knowledge. Conversational “remember,” “correct,” “forget,” and “what do you know” controls are equally important.
- Three execution patterns: async event-driven ordinary learning, scheduled/evidence-triggered reflection, and synchronous authorized retrieval. Explicit correction/deletion is prioritized and result-confirmed.
- Observe operation statuses, IDs/versions, latency, model calls/tokens/cost, fidelity and privacy outcome codes, and retrieval quality **without leaking narrative contents or secrets into telemetry**.
- Protected storage enforces ownership, permitted accesses, privacy restrictions, atomic writes, concurrency fencing and deletion invariants; do not build handcrafted deterministic semantic decision engines.

## 14. Phase 2 handoff and validation plan

1. **Contracts:** Define minimal versioned interfaces for learning input/evidence, semantic change proposal and fidelity outcome, narrative records/revisions, owner-scoped Manage operations, retrieval request/context response, consent controls, deletion propagation and background-job checkpoints. Keep prose content open-ended and metadata lightweight.
2. **Privacy policy:** Specify the actual permissible/prohibited data taxonomy, handling of name/city, treatment of incidental sensitive data across all storage surfaces, consent semantics, evidence retention and backup/provider limitations. Threat-model exposure through working state, model tools, logs and caches.
3. **Evaluation corpus:** Assemble approximately 40–60 representative scenarios (DEV/VAL/HOLDOUT split) covering six learning operations, drift through multiple revisions, task-only vs enduring preference, explicit vs inferred, uncertainty, correction/deletion, redaction/retention, concurrency, retrieval relevance and downstream intent fidelity. Favor controlled paid sampling; establish quality thresholds from baseline.
4. **Implementation sequence:** Knowledge foundation and privacy controls → immediate learner → incremental reflection → context retrieval/assembly → Agent #1 and product UI integration → production resilience/security/quality gates. Agents #2–#6 consume a stable interface when implemented, not speculative new implementations now.
5. **Completion:** Passing unit/integration/runtime tests is necessary but not sufficient. Demonstrate safe natural learning and user controls, then prove *measurable* Agent #1 personalization benefit without compromising explicit intent or privacy.

**Explicitly unresolved for Phase 2:** numerical budgets/limits, reflection thresholds, provider retention guarantees, precise privacy/deletion policy (especially backups and source transcripts), contract payloads, model-review call strategy and quality acceptance thresholds.
