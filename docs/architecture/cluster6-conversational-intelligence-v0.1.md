# Cluster 6: minimum Conversational Intelligence architecture v0.1

Implementation supplement, 19 October: the [integrated engineering report](../implementation/cluster6-engineering-report-v0.2.md)
maps this accepted architecture to actual components, append-only migrations,
independent review and executed evidence. The original design below remains
unchanged; its prospective wording records Gate A, not current implementation state.

19 October 2026. Documentation-only design; source baseline `sj-integrated`
`50c993b770118c5124ed220497e159438381cc56`. Owner accepts Option 2, Shared
Conversational Intelligence. [Contracts](../contracts/conversational-intelligence-v0.1.md),
[critical matrix](../implementation/cluster6-gate-a-scenarios-v0.1.md),
[review/verdict](../implementation/cluster6-gate-a-v0.1.md).

## Scope and component interaction

UX-04 conversation about a selected published brief and UX-05 focused child
investigation are primary. RES-05/07/08 improve only as needed for sufficiency,
contradictions and authorized reuse. No unrestricted cross-brief retrieval, full
Research closure, new supervisory agent, framework or infrastructure. Future
need-centric conversation is supported by separate thread/need bindings, not built now.

```mermaid
flowchart TD
  UI[Brief Inbox conversation] --> APP[Conversation Application Service]
  APP --> CTX[Selective authorized context]
  CTX --> CI[Conversational Intelligence on existing Runtime]
  CI --> P[Outcome and handoff proposals]
  P --> ADM[Application admission and reconciliation]
  ADM --> OWN[Existing specialized capability owners]
  OWN --> RECEIPT[Durable actual results]
  P --> REVIEW[Independent material-answer review]
  RECEIPT --> REVIEW
  REVIEW --> RELEASE[Rights, dependency and version release fence]
  RECEIPT --> STATUS[Deterministic acknowledgment and status]
  RELEASE --> UI
  STATUS --> UI
```

Arrows identify responsibilities, not a rigid interpretation pipeline. CI reasons
semantically and may answer, clarify, propose zero/multiple handoffs or withhold.
The application authorizes, orders genuine dependencies, persists and projects.
Runtime remains domain-neutral. Separate factual-answer review is conditional;
fixed safe acknowledgments/status need no extra semantic model invocation.

## Repository changes expected after separate implementation approval

| Treatment | Existing paths / proposed extension |
| --- | --- |
| REUSE | `src/pib/agents/intent_formation/`, `src/pib/application/services/tracking.py`: original interpretation/Fidelity/revision/commit authority; no retuning. |
| REUSE | `src/pib/agents/knowledge_learning/feedback.py`, `src/pib/bootstrap/feedback_execution.py`, `src/pib/bootstrap/feedback_learning.py`, `src/pib/application/feedback.py`: original feedback, independent review, learning/generation/restore fences. Historical feedback may remain stale/ineligible. |
| REUSE | `src/pib/application/services/briefs.py`, `src/pib/adapters/postgres/final_briefs.py`: immutable parent publications and current rights checks. No conversation writes to final brief history. |
| EXTEND | `src/pib/agents/research/models.py`, `src/pib/core/research.py`, `src/pib/core/research_review.py`, `src/pib/persistence/research.py`, `src/pib/persistence/research_execution.py`: distinct child admission/input/scope/review/completion; old canonical-linked contracts stay compatible. |
| EXTEND | `src/pib/application/services/research.py`, `src/pib/bootstrap/research_execution.py`, `src/pib/adapters/postgres/research*.py`: historical/current binding checks and child result path. Existing start/purpose cannot serve as an authorization escape. Preserve `ResearchProgram.execution_supported` C4 veto. |
| REUSE/EXTEND | `src/pib/application/research_history.py`, `src/pib/application/world.py`: bounded authorized context/lineage; exclude children from default parent latest/history and recurring fulfilment. No automatic child World commit. |
| REUSE/EXTEND | `src/pib/runtime/`, `src/pib/application/orchestration/service.py`, bootstrap registration: per-turn runs, child runs, stable operations/checkpoints and explicit degraded recovery. Semantic routing stays outside Runtime. |
| NEW | Proposed `src/pib/core/conversation.py`, `src/pib/agents/conversation/`, `src/pib/application/services/conversations.py`, `src/pib/bootstrap/conversation_execution.py`: contracts, versioned prompts, selective assembly, handoff/release and material-answer reviewer composition. |
| NEW | Proposed `src/pib/persistence/conversations.py`, `src/pib/adapters/postgres/conversations.py`, next append-only migration under `migrations/`: owner-scoped threads/turns/context dependency refs/reviews/handoffs/children and reconciliation state. Reuse existing access-control and lifecycle patterns; no migration authored now. |
| EXTEND | `src/pib/api/product_api.py`, `web/src/BriefInbox.tsx`, `web/src/api.ts`: brief-scoped conversation, submit/read/poll child/status. Product opaque tokens and safe states only; no Runtime IDs, model names, canonical payloads or internal handoff graph exposed. |
| REUSE/EXTEND | `src/pib/bootstrap/personalization_budget.py`, `src/pib/adapters/model/local_acceptance_budget.py`, existing ResearchBudgetOperations: one inclusive approved model allowance, subordinate caps and operation reconciliation. No paid discovery in minimum composition. |

Logical records are not a prescription for a table per concept. Immutable original
turns/reviews and content-free control states remain separate from mutable lifecycle
availability. Existing privileged lifecycle must cover all new content copies;
ordinary application roles gain no purge privilege. Policy mapping is fail-closed,
not an invented universal retention duration. No IAM grant change is proposed.

## Historical investigations and assurance

A retained older brief may anchor an explicitly authorized child while the current
need differs. Pin the old canonical/brief scope AND current tracking authorization
fence. The child question has its own time/sufficiency scope; neither historical
research nor current facts about an old question modifies CanonicalIntent. Later
edits or invalidated rights stop child operations/release, preserving safe receipts.
Researcher/evaluator scope extensions are mandatory; normal parent research and
immutable final brief publication are unchanged.

Independent research review establishes child findings; independent actual-answer
review establishes generated conversation fidelity. Exact unchanged eligible result
projection may reuse its bound review. Both remain subject to deterministic authority,
provenance, source/privacy lifetime and publication/release vetoes. Material omissions
and counterevidence cannot disappear from context fingerprints. Historical text,
AI answers and feedback are not new facts.

## Small delivery sequence (not implementation authorization)

1. Close Gate A records and independent cross-lane findings. No implementation
   while Critical/Major architecture findings remain unresolved.
2. Add minimal private state/lifecycle, admission/reconciliation and brief-scoped
   API/UI using fixtures. Establish duplicate/concurrency/revocation controls first.
3. Add selective contextual reasoning and independently reviewed material answers;
   fixed status responses remain deterministic. Add version/provider-schema checks
   before governed real execution, not a new test framework.
4. Add separately scoped child path, historical admission, research reuse/review and
   result release. Verify no parent schedule/history/World/fulfilment transitions.
5. Connect existing C5 feedback/learning and shared financial composition; verify
   capture/consent negatives and partial success. Prepare separately funded semantic
   calibration and integrated DEV-IAM demonstration.

Critical path: lifecycle/dependency coverage, child scope binding at every research
boundary, final-answer reviewer calibration and inclusive cost composition. Use
existing pytest/Vitest/TypeScript and isolated PostgreSQL/Dapr/browser tooling.
No effort precision is claimed. Minimum demonstration: one authorized published
brief, multi-turn explanation/challenge, explicit child (including historical mode),
attributable qualified result, scoped C5 preference, unavailable-evidence/consent
negative control. Controlled replay must be labelled and is not live discovery.

Defer unrestricted cross-brief conversation, paid discovery integration, automatic
World updates, broad Research closure, advanced preference evolution, scheduling
expansion and C4-dependent attention. Single-worker restart may fail closed;
demonstration must not claim universal automatic continuation or semantic quality.


## Local study continuation amendment v0.1 (19 October 2026)

The optional `conversation-continuation-v0.1` amendment renews an explicitly
owner-approved local study without replenishing its ledger. The exact prior binding,
original byte hash, call prefix and active admission are verified under the existing
single-writer lease. Original bytes and receipts remain retained; the old admission
is frozen, including all unused slots. The retained gross is an inclusive floor,
not a release or a second allowance. New calls and whole-activity reservations
share the unchanged cumulative ceiling. The amendment must match exactly on restart.

Any new ambiguous provider failure, privacy veto, execution failure or material
semantic veto stops the amended campaign durably. Required privacy and independent
reviews remain funded and enforced; no paid retry is introduced. Active gross
barriers remain retained after a stop. Raw cost totals alone do not describe total
exposure while a whole-activity admission remains active. This is a local acceptance
study amendment, not a general workflow or production budget service.

A separately attributed `conversation-continuation-v0.2` permits one explicitly
reviewed recovery from a v0.1 execution failure only when the ledger proves zero
new provider reservations. It validates the exact preceding amendment and binding,
archives the entire stopped ledger, and preserves every admitted gross hold and
frozen activity identity. The old stop remains in the exact archived receipt; the
failed Runtime execution is never revived. Privacy, semantic, provider and unknown
charge failures are ineligible, and v0.2 cannot recover recursively. The campaign
configuration allows one new combined activity, at most28 calls, with both old
holds included in the unchanged USD5 ceiling.

Structured evidence/context payloads use a distinct bounded type. Original
narrative limits remain8000 characters; the whole context remains128000 UTF8bytes,
and funded48KB/privacy64K bounds still apply independently. This corrects a
representation defect where legitimate source passages plus required rights and
assessment metadata exceeded the narrative type before any model dispatch.


## Explicit terminal disposition v0.3 (19 October 2026)

Owner-authorized stopped-study disposition is separate from automatic recovery.
`conversation-continuation-v0.3` requires the exact original ledger/binding, a fresh
factory-issued authority proof for the predecessor owner/programme, exclusive writer
lease and current Task Privacy v0.2 prompt/schema fingerprint. Existing FAILED
application/Runtime states are durable terminal fences. This bounded mechanism denies
any Runtime operations, child/feedback work or programme research liabilities; it
cannot reconcile arbitrary partially executed studies or ambiguous provider work.
The original component STOPPED receipt must match the original study and call prefix.

Every historical call must have known bounded usage and an issued raw reservation.
The entire old ledger, STOP, original operation identities and all ADMITTED records
are preserved unchanged in the new event. Unused whole-activity capacity is explicitly
dispositioned; a conservative floor of historical call count times the full approved
per-call ceiling is retained for issued-call liability, exceeding recorded actual
usage and original raw reservations. Delayed adjustments cannot silently replace
frozen receipts; changed prefixes fail closed. This is not invoice-final settlement.
All old activities/operations/bindings remain fenced at admission and raw dispatch.
A failed/ambiguous new attempt retains exposure and stops; v0.3 cannot recurse.

The same cumulative USD5 approval and authoritative ledger continue, with historical
count4 plus at most36 new calls (explicit technical maximum40). At the approved
USD0.11648 raw bound, historical floor USD0.46592 plus USD4.19328 new capacity yields
USD4.65920 maximum. No new funding or separate component allowance is created.
A successor immutable research programme may renew only reference and expiry, verified
against the authoritative predecessor body; rights, tariffs, limits, optional scopes
and approval remain exact. Both programme identities/fingerprints are bound in the
amendment and audit event; the old programme is never overwritten. Existing source,
IAM, provider and release checks still apply independently. Exact restart is idempotent;
stale versions and new attempts to dispose the same study are denied.
