# User Understanding — Minimal Interface Contracts v0.1

**Status:** Phase 2 design candidate; documentation only  
**Date:** 8 October 2026  
**Parent architecture:** [User Understanding & Personalization](../architecture/user-understanding-and-personalization-v0.1.md)

## 1. Contract design philosophy

Define four logical interfaces—**Learn, Manage, Retrieve, Learning Events**—rather than a cascade of semantic microservices. These are conceptual payloads and outcomes, not finalized API routes, DB schema or required one-call-per-step model choreography.

- Semantic judgment belongs to the Knowledge Learning Agent: what matters, how narratives relate, operations CREATE/REFINE/MERGE/SPLIT/RETIRE/NO_CHANGE, and fidelity.
- A single invocation may perform multiple related judgments and propose multiple mutually consistent changes. It can also return NO_CHANGE.
- Platform boundaries enforce principal and consent, provenance reference authorization, privacy policy, revision fencing, idempotency, and atomic commit. No deterministic novelty or relevance rules.
- User-requested **CORRECT** and **DELETE** are distinct management operations; do not translate deletion into semantic RETIRE.
- No raw sensitive content is required in persisted knowledge or telemetry. Contract inputs use authorized references to minimally retained and sanitized evidence.
- Error outcomes should fit the existing PIB service/runtime failure approach; do not invent a separate omnipotent error framework.

## 2. Shared concepts

```yaml
TrustedExecutionContext: # injected by platform; never model- or client-authored
  principal: authenticated owner
  authorization_scope: scoped permissions
  request_or_run_ref: stable ID
  policy_version: version

NarrativeRef:
  id: opaque ID
  version: positive integer

Narrative:
  ref: NarrativeRef
  prose: concise natural-language understanding
  subject_hint: short flexible descriptor # optional, not taxonomy
  basis: EXPLICIT | OBSERVED | INFERRED | MIXED
  applicability: bounded scope/qualification # prose or lightweight annotations
  lifecycle: ACTIVE | RETIRED
  evidence_refs: [opaque authorized references]
  updated_at: timestamp

EvidenceRef: opaque source reference with owner, admissibility and retention policy
```

These example annotations are *operational distinctions*, not a rigid user-profile schema. Uncertainty and tentative nature must remain expressible in prose even if `basis` is set. Attributions need not expose raw evidence to consuming agents. Exact types can be adjusted to preserve existing repository conventions.

## 3. Contract A — Learn

### Request

```yaml
LearningRequest:
  mode: IMMEDIATE | REFLECTIVE
  evidence_refs: [EvidenceRef]
  affected_narratives: [Narrative] # authorized, bounded current versions
  reflection_checkpoint_ref: optional
  idempotency_key: stable source operation key
```

Context/owner supplied through `TrustedExecutionContext`; the learner does not gain authority to fetch arbitrary evidence or other users' narratives. The service can prepare bounded relevant inputs; it must not pre-judge semantic significance through brittle rules.

### Proposal and review

```yaml
LearningProposal:
  changes:
    - operation: CREATE | REFINE | MERGE | SPLIT | RETIRE
      affected_refs: [NarrativeRef]
      proposed_narratives: [natural-language narratives]
      supporting_evidence_refs: [EvidenceRef]
      rationale: concise reviewer-facing explanation
  semantic_review:
    outcome: PASS | REVISE | REJECT
    findings: [concise findings]
  # zero changes => NO_CHANGE
```

Model-generated draft narratives carry prose, basis, applicability and authorized
evidence refs, **never output IDs**. `affected_refs` retain exact authorized IDs
and versions. The application preserves the sole affected ID for REFINE and
allocates stable new IDs for CREATE, MERGE and each SPLIT output using the trusted
principal, event and batch/output positions. RETIRE and NO_CHANGE allocate none.
This wire contract does not change persisted Narrative identities or versions.

CREATE has no affected refs; REFINE/RETIRE normally reference one; MERGE/SPLIT may reference several. The *whole batch* is semantically reviewed to preserve meaning across affected narratives. Model-side self-review may be integrated; independent review calls are an evaluation choice. Protected commit validates referenced owner/version, admissible evidence, privacy, current consent and atomicity. A failing review or exhausted bounded attempts leaves knowledge unchanged.

### Service outcome

```yaml
LearningOutcome:
  state: COMMITTED | NO_CHANGE | REJECTED | DEFERRED | FAILED
  revised_refs: [NarrativeRef]
  operation_ref: opaque ID
  reason_code: safe machine-readable code
```

Do not acknowledge a user-requested remember operation as saved until COMMITTED. A regular interaction proceeds if optional learning fails. Replays must not recommit a previously completed operation.

## 4. Contract B — Manage

A single owner-scoped boundary for explicit user authority; UI and conversational commands share it.

```yaml
KnowledgeManageRequest:
  action: LIST | ADD | CORRECT | DELETE | CLEAR_ALL | SET_CONTROLS
  target_refs: [NarrativeRef] # where applicable
  statement: optional natural-language user instruction
  controls: optional
    learning_enabled: boolean
    personalization_enabled: boolean
  idempotency_key: stable operation key

KnowledgeManageResult:
  outcome: APPLIED | NOT_FOUND | CONFLICT | DENIED | FAILED
  active_narratives: optional [Narrative]
  changed_refs: [NarrativeRef]
  operation_ref: opaque ID
```

- **LIST** is owner-scoped. **ADD/CORRECT** use semantic interpretation plus protected commit; explicit user authority outranks inferred evidence. Correction should not silently alter unrelated narratives.
- **DELETE/CLEAR_ALL** initiate true deletion, not a model-mediated paraphrase/retirement. User-facing completion must distinguish immediate logical revocation from eventual applicable physical purge across supporting evidence/caches/backups. No fabricated “everything deleted” claim.
- **SET_CONTROLS** independently manages learning enabled and personalization enabled. Turning learning off blocks new learning and scheduled reflection; turning personalization off blocks context consumption, without necessarily deleting existing narratives. Default learning requires clear onboarding consent.
- A deletion/correction barrier must invalidate stale queued jobs, retrieved snapshots and permitted residual evidence from silently reasserting revoked knowledge.
- Do not expose cross-user record existence via errors. Use trusted context and version-aware writes. Operational account data remains separate.

## 5. Contract C — Retrieve

```yaml
KnowledgeContextRequest:
  task_ref: opaque authenticated task reference
  agent_purpose: intent_formation | fulfilment_planning | research | change | relevance | adaptation | presentation
  task_description: bounded task meaning
  max_context_budget: bounded allowance

KnowledgeContextResult:
  outcome: AVAILABLE | EMPTY | DISABLED | UNAVAILABLE
  narratives:
    - ref: NarrativeRef
      prose: original relevant narrative
      basis: EXPLICIT | OBSERVED | INFERRED | MIXED
      applicability: bounded scope/qualification
  knowledge_snapshot_ref: optional opaque versioned reference
```

- Platform checks user authorization, active lifecycle, controls, privacy and current versions **before** exposure. Agents never directly query knowledge tables.
- Default: send a bounded subset of original narratives with applicability and inference distinctions; optionally synthesize task-specific prose only if evaluation supports its benefit.
- Explicit current user meaning has higher authority than background personal knowledge; tentative interpretation is weaker still. Do not infer motivation, silently narrow intent, or suppress conflicting external evidence.
- For normal tasks, EMPTY/DISABLED/UNAVAILABLE allow non-personalized execution. Explicit memory-management questions must not fabricate knowledge when unavailable.
- Snapshot reuse across agents is permitted only with revalidation on change, correction, deletion or permission revocation. Never let cached snapshots revive deleted knowledge.
- No mandatory vector database, dedicated retrieval LLM call, relation graph or stored synthesized context in v1.

## 6. Contract D — Learning events and reflection

```yaml
LearningEvent:
  event_ref: opaque stable ID
  kind: INTERACTION_ELIGIBLE | FEEDBACK_RECEIVED | USER_CORRECTION | USER_DELETION | REFLECTION_DUE
  evidence_refs: [EvidenceRef]
  source_task_ref: optional
  occurred_at: timestamp
  idempotency_key: stable key

ReflectionCheckpoint:
  owner_ref: internal trusted reference
  last_considered_evidence_cursor: opaque cursor
  prior_completed_reflection_ref: optional
```

- Durable events convey references, not unnecessary raw text. Safe registration before optional asynchronous work prevents silent loss; budgeted retries and recovery use shared Runtime/platform semantics.
- Immediate learning follows meaningful explicit interactions where beneficial; avoid a compulsory per-message LLM call. If no new eligible observations, reflection is a no-op without model use.
- Daily reflection opportunity is a provisional starting point; evidence-triggered early runs are optional. Both strategies consume only new eligible observations and affected narratives.
- The reflection checkpoint advances only once its considered evidence batch reaches a durable terminal outcome. Reject stale revisions and re-evaluate semantically after concurrent changes when permitted.
- Explicit correction/deletion outranks older queued background work and must be acknowledged truthfully; deletion enforcement must not depend solely on learning-agent cooperation.

Phase 5 implementation mapping: bounded reflection supplies admitted evidence's
source reference and known occurrence timestamp (unknown remains null), plus a
frozen processing timestamp. These are context fields, not additions to the
model-generated knowledge-change schema. A reference-only durable dispatch
reservation bridges admission crashes into the existing Runtime. The cursor maps
to owner-serialized admission order, not transaction-start time; unsupported legacy
cursors fail closed. Empty batches make no model call. A failed batch requires
review instead of automatically repeating paid evaluation. Generation and cursor
checks fence checkpoint advancement as well as knowledge publication. Host scheduling
is opt-in and subject to the separate privacy/deployment controls.

## 7. Failure and privacy semantics across all contracts

| Condition | Behavior |
| --- | --- |
| No useful new evidence | NO_CHANGE without unnecessary rewrite |
| Semantic fidelity failure | bounded revision; existing narratives retained if unresolved |
| Stale narrative revision | CONFLICT; reload latest versions and reconsider semantically if allowed |
| Duplicate event | return/restore prior terminal outcome; do not duplicate paid work or commits |
| Consent revoked / personalization disabled | prohibit corresponding learning / context retrieval, invalidate relevant contexts |
| Knowledge retrieval unavailable | ordinary task continues without personalized context |
| Explicit manage request fails | communicate failure or partial completion honestly |
| Prohibited sensitive evidence detected | exclude from learned knowledge and minimize persistence across surfaces; no promise of universal non-retention |
| Deleted evidence referenced by old job | block write and prevent restoration |
| Crash after provider call | use existing Runtime recovery and conservative cost accounting |

Logs and traces capture safe operation IDs, state changes, versions, elapsed time, token/cost counters and privacy outcomes; not raw personal narratives, sensitive evidence, prompts or credentials.

## 8. Evaluation-first contract acceptance

Minimum scenario groups before implementation:
1. Explicit fact/preference vs one-off task instruction.
2. Tentative goal vs established fact.
3. CREATE/REFINE/MERGE/SPLIT/RETIRE/NO_CHANGE with grounded narrative fidelity.
4. Revisions over multiple turns; avoid accidental narrowing and narrative loss.
5. Genuine correction, scoped preference and behavioral inference conflicts.
6. Sensitive disclosure, indirect inference and source/context privacy.
7. Pause/disable/clear all/deletion and late background job races.
8. Context selection: useful vs irrelevant narratives; explicit intent outranks personal background.
9. Missing service and replay/concurrency faults.
10. Cost/latency: compare integrated semantic call vs extra review calls.

Target corpus: roughly 40–60 cases split between development, validation and untouched holdout. No paid evaluation is authorized by this document; set actual model-call budget and acceptance thresholds after scenario design and baseline inspection.

## 9. Open items requiring explicit follow-up

1. Exact sensitive data taxonomy and retention/backup/provider guarantees; legal review as appropriate.
2. Conversation/evidence storage policy, redaction mechanism, retention period and deletion implementation.
3. Concrete type names and adapter mapping against existing PIB code contracts.
4. Whether evidence screening occurs synchronously at ingress vs at first durable boundary for each data class.
5. Quantitative evaluation thresholds and paid call ceiling.
6. Whether consent defaults, scope and regulatory posture vary by jurisdiction.

**Not proposed:** deterministic semantic classifiers, independent service deployments, retrieval vector DB, per-operation agent types, or mandatory several-call semantic pipelines.
