# Cluster 4 Attention Intelligence: proposed architecture and readiness decision

16 October 2026. **Gate A: NOT READY. Design proposal only; no production behavior
or accepted contract is changed.** Baseline `93e1dccb66772be5122b151e8422c211e39e8514`,
fetched from `origin/sj-integrated`; feature branch `feat/cluster4-attention-intelligence`.
PR #88 merge is `45bf09d`; `93e1dcc` synchronizes accepted WLD-01–WLD-08 workbook rows.
The owner's current instruction establishes Cluster 3 closure. Older candidate/pending
prose remains historical evidence and must not be silently rewritten as acceptance.

Governing sources: [core invariants](core-invariants.md),
[CanonicalIntent semantics](../contracts/canonical-intent-semantics-v0.1.md),
[current system](current-working-system.md),
[orchestration boundary](application-orchestration-product-boundary-v0.1.md),
[Runtime contract](pii-agent-runtime-capability-contract-v0.1.md),
[Runtime ADR](adr-pii-agent-runtime-framework-selection-v1.md),
[personalization](../contracts/personalization-consumption-v0.1.md),
[User Understanding](user-understanding-and-personalization-v0.1.md),
[recurrence](../contracts/recurring-fulfilment-v0.1.md),
[World Knowledge](../contracts/world-knowledge-v0.1.md), and
[final briefing](../contracts/final-briefing-v0.1.md).
The [scenario/matrix record](../implementation/cluster4-readiness-v0.1.md)
applies the [QA standard](../development/capability-development-qa-standard.md).

## Scope reconciliation

Authoritative register: [capability workbook](../product/pii-functional-capability-baseline.xlsx),
`Capability Register` cells A:D/E at the following rows. Definitions/statuses are
read, not edited; the mapping below limits this change rather than redefines them.

| Capability / row | Cluster 4 acceptance boundary | Workbook status at baseline |
| --- | --- | --- |
| USR-07 / 43 | Narrative personal importance judgments independent of factual truth | Not Started |
| BRF-06 / 52 | Governed send/defer/bundle/suppress decisions, justified silence and obligations | Not Started |
| BRF-07 / 53 | Exact published-state associations, never inferred reading | Not Started |
| USR-05 / 41 | Existing authorized task-context port consumed for relevance | Partial |
| USR-08 / 44 | Scoped relevance/usefulness/correctness feedback and reassessment request | Not Started |
| UX-07 / 62 | Owner-visible explanation of influence, including no personalization/unavailable context | Partial |
| USR-10 / 46 | Only attention history, continuity and reconsideration; broader personalized adaptation deferred | Not Started |
| QLT-03 / 77 | Longitudinal missed-change/false-novelty/repeated-alert measurement | Not Started |
| QLT-04 / 78 | Paired permitted-context versus nonpersonalized benefit measurement | Not Started |
| USR-06 / 42 | Bounded research-request interface only; no claim of personalized research completion | Not Started |
| BRF-08 / 54 | Previously communicated revision/correction target interface only; no full retraction-delivery claim | Not Started |

External channels, alternative presentations, event-triggered research infrastructure
and full feedback-driven learning remain deferred. This work does not change Agent #1,
CanonicalIntent, source truth, independent publication authority or accepted schedules.

## Minimum effective architecture

Add one application-level Attention capability with a bounded semantic skill and
separate independent attention review, both on the existing ModelPort/durable Runtime.
Use one holistic proposal call and one review call per admitted attention operation,
without one call per dimension and without autonomous agents or technical retries.
A rejected/invalid result withholds the attention path; no unreviewed fallback or
automatic paid refresh. Research/composition failures retain their existing semantics.
Future evidence for a bounded semantic repair can justify a separately versioned limit.

The application assembles authorized context, gates semantic proposals, commits
decisions/commitments and coordinates the existing Research, Composer, fidelity,
publication and Inbox paths. PostgreSQL supplies durable transaction boundaries and
replay/concurrency fences. Existing recurrence/lifecycle sweeps reconsider due work;
there is no additional timer, workflow engine, service or global user-scoring system.

Importance, urgency and priority are concise narrative judgments, with cited reasons
and unknowns. World novelty, knowledge novelty and user novelty are separate qualified
judgments; unknown exposure is not proof of novelty or prior comprehension. Candidates
may be grouped into information needs; each constituent still has explicit coverage.
Preference affects judgment/presentation only, never evidence, certainty or constraints.

### Logical contracts (proposed v0.1, not accepted wire schemas)

| Contract | Minimum contents and authority |
| --- | --- |
| Authorized attention context | Application-bound operation/run/occurrence; exact canonical versions/edit tokens; evaluated candidate refs and review fingerprints; committed World revision refs separately from proposed updates; authorized per-intent personal-context snapshots; publication associations; open commitments; scoped feedback; completeness/unknowns; authority/rights deadlines and context fingerprint |
| Semantic attention proposal | Holistic information-need assessment; per-candidate importance, urgency, three novelties and rationale/basis; SEND/DEFER/BUNDLE/SUPPRESS/NEEDS_RESEARCH recommendations; complete candidate/obligation coverage; bounded reconsideration times/conditions; proposed grouping and correction associations; explicit uncertainty and personal influence refs |
| Validated attention decision | Application-issued identity/version; exact context/proposal/review fingerprints and attribution; deterministic permission/obligation result; accepted dispositions; committed coverage and commitment transitions; deadline; no publication-success claim |
| Outstanding commitment | Opaque identity; original obligation/candidate/intent/version refs; current decision/version; state; earliest reconsideration and expiry; disposition reason ref; fulfilment publication refs or explicit resolution; immutable transitions; no full brief/World/personal narrative copy |
| Communication/exposure association | Authoritative final brief/publication ID, exact included finding/World revision refs, per-intent/occurrence/decision/coverage refs and publication time; delivery acknowledgement only if a real delivery record exists; no read/comprehension flag |

Private proposal/review narratives require the D1 lifecycle decision below. Do not put
personal prose into permanent identities, telemetry, financial ledgers or replay barriers.
No new storage table is mandated for each logical contract. Persist control-only
commitment/association records separately from content-bearing semantic artifacts.

### Context admission and boundedness

Use existing authenticated Principal/task bindings and source-specific IAM/rights.
Retrieve advisory context through `PersonalizationPort` with purpose `relevance`;
learning controls do not substitute for personalization controls. Retrieve separately
for each participating task, and only coordinate information explicitly authorized
for the common attention/communication boundary. Same owner alone is insufficient.
No platform IAM permission is added by this proposal.

Initial limits: at most 3 intents, 30 evaluated findings total, 12 committed World
revisions, 20 outstanding commitments and 20 feedback entries per operation, 192 KB
total serialized semantic input. Reuse tighter existing per-source limits (including
12 narratives/16,000 characters by default). Bounds are implementation proposals,
not user-need limits. Never silently discard overflow obligations/candidates. Return
explicit incomplete-context/blocked assessment, retaining due commitments; application
may reconsider a bounded subset only when excluded obligations cannot be affected.

Before/after model work and at commit revalidate all participating canonical versions,
task access, consent/generations, World versions, research eligibility, source rights,
deadlines and publication state. Bind the exact context to operation identities and
independent review; stale context rejects the batch, never silently rebases it.
PostgreSQL commit must lock/fence the same generations and lifecycle rows as mutation,
not rely on a non-atomic preceding `revalidate()` call.

Disabled/unavailable advisory context permits an explicitly nonpersonalized decision
when all binding factual/obligation context is complete. Missing binding context
cannot become no-change or justified silence. A stale personalized response cannot
be relabelled nonpersonalized; a new request requires a separately admitted operation.

### Deterministic controls and obligation coverage

Application-owned controls distinguish importance, obligation and permission.
Semantically interpreting a canonical communication requirement belongs in bounded
reasoning with independent review, not keyword rules. The application validates
the resulting requirement/occurrence coverage against the exact accepted need.
An ambiguous obligation blocks filtering; it does not authorize suppression.
An explicit every-occurrence obligation survives low importance, repetition,
personal preferences and cross-intent grouping. Inconclusive research can require
honest qualified communication; it never proves no change.

No decision overrides denied communication permission. Where obligation and permission
conflict, retain an explicitly blocked outstanding obligation and reason; do not publish
or mark it fulfilled. NEEDS_RESEARCH requests the existing orchestration interface with
scope/unknowns/budget references; it is not evidence or permission to start paid research.

### Versioned selection/coverage extension

Preserve `FinalBriefContent`/`validate_content` v0.1 all-findings behavior and all
historical fingerprints. Add a separate opt-in coverage envelope for a new selection
path, not a relaxed interpretation of v0.1. It binds the full evaluated outcome,
all accepted requirements and every candidate to exact dispositions and reviewed
reasons. Selected findings, grouped representation, outstanding deferrals and justified
omissions form a disjoint exhaustive coverage map. Grouping retains constituent
references/qualifications; it cannot manufacture support or merge World identities.

The independent attention reviewer sees the complete admitted candidates, obligations,
context limitations and proposed coverage, including omitted items. Material/critical
objections veto regardless of verdict. Missing/foreign citations or coverage and
stale/wrong-version fingerprints invalidate review. The Composer and independent
fidelity reviewer receive full outcome plus selection coverage and must preserve all
qualifications and binding requirements. They cannot approve their own omissions.
Database publication admission rechecks the exact coverage and independent gates.

Cross-intent coordination initially uses a common grouping association with **separate
per-intent publications and coverage**, reusing existing owner/tracking/occurrence
lineage. This deliberately avoids inventing a multi-owner or multi-tracking final
brief. It supports coordinated decisions without a new output format; semantic
consolidation is not permission to drop an individual occurrence's communication.

### Continuity, publication and recovery

Commitments use OPEN, BLOCKED, FULFILLED, CANCELLED, SUPERSEDED and EXPIRED states with
versioned append-only transitions. Deferral retains importance and an explicit due
time/condition. Existing sweeps select due commitments before starting new attention
work. Aging can trigger reconsideration but never invent urgency or expire an unmet
binding obligation as fulfilled. Expiry records unresolved outcome/reason. Corrections,
feedback, changed context and resumed monitoring can trigger reconsideration through
existing orchestration, without authorizing new paid work.

Intent edits supersede old-version execution authority, with an explicit disposition
for unresolved commitments; pause blocks dispatch without pretending resolution.
Removal/withdrawal immediately denies affected access. Rights/retention can invalidate
a commitment's supporting content; retaining an opaque unresolved identity does not
authorize retaining its prose or publishing stale facts.

Decision commit does not produce exposure. Publication associations and fulfilment
transitions commit with authoritative final publication, keyed by stable publication
and coverage IDs. Transaction failure rolls back all three. Replayed publication
reuses the same associations; changed payload conflicts. Crash after commit is
recovered from publication records without another model call. Legacy published
briefs may be read as authoritative history under existing rights, without rewriting
them or inventing attention decisions. Unpublished research creates no exposure.

Feedback preserves the owner's original expression, target publication/decision,
scope, timestamp and correction/relevance/usefulness distinction. Duplicate capture
is idempotent. Reassessment is narrow by default; durable learning still requires
the existing User Understanding authorization and learner. Feedback cannot mutate
facts, canonical requirements, source evidence or old published snapshots.

## Critical unresolved decision D1: personal derivation lifecycle

**Evidence of the gap:** `AuthorizedPersonalization` revalidates a task/generation,
and `AuthorizedKnowledgeCapability.revalidate` checks current permissions and snapshot.
`PostgresUserKnowledgeRepository.delete`/`clear_all` remove knowledge history/batches,
revoke learning evidence and advance generation. They do not identify future attention
proposal/review/explanation copies. The existing final snapshot has no personal
dependency field; its immutable update/delete trigger and source-rights purge apply
to a different artifact family. Phase 6 expressly keeps retrieved prose out of
checkpoints and leaves other private-output retention limitations in place.

The accepted User Understanding architecture requires deletion to propagate through
eligible derived contexts/caches/evidence. The final-brief contract preserves immutable
published history subject to its approved source/lifecycle controls. Neither specifies
the retention/deletion treatment of a new durable, personally derived attention
explanation or review. Merely omitting the input narrative does not ensure the output
does not reveal it. A pre-commit generation check does not solve post-commit deletion.

**Proposed resolution, requiring owner and relevant security review:** keep personalized
reasoning/explanations/reviews out of immutable final content; store them as separate
private derived artifacts with exact knowledge-generation/task/source dependencies.
Logically deny these artifacts immediately on knowledge deletion/clear, task removal,
restore failure, rights loss or expiry; use the existing privileged lifecycle/purge
mechanism for physical removal of their bodies, including associated Runtime copies.
Retain only opaque decision/version/publication/transition IDs and non-content outcome
codes for replay/accounting/continuity. On deletion, reconsider affected open commitments
without deleted context under current authorization and an approved budget; do not
resurrect old personalized responses. Existing immutable factual final briefs remain
under their accepted lifecycle and are neither edited nor newly exempted from purge.

Personalization OFF prevents further personalized decisions/explanation access; it
does not automatically assert knowledge deletion or erase historical financial records.
Re-enablement never resurrects deleted artifacts. Published factual prose must remain
based only on evaluated findings; a model leaking personal context into it is a material
fidelity/privacy failure, not an authorized historical retention exception.

This adds a new derived-artifact deletion propagation path, so it cannot be quietly
declared an already-approved retention contract. Confirm this specific amendment and
obtain the relevant security review under AGENTS.md before production implementation.
No blanket permission to amend existing history, IAM, retention periods or backups is
requested. Backup/provider erasure guarantees remain unestablished.

## Challenge and gate result

Author adversarial inspection used scenarios C4-S01–C4-S32 in the readiness record.
It found D1; additional hazards (atomic consent fencing, obligation overflow, incomplete
context, occurrence coverage, commit-versus-exposure, nonpersonalized stale fallback)
are addressed in the proposed design above but remain unimplemented/unverified.
This is **author self-challenge, not independent review**. A separate architecture
challenge across Relevance/Personalization, Evidence/Evaluation and Platform is pending.

Gate A is **NOT READY** because D1 has no approved lifecycle resolution and independent
challenge has not been completed. Scenario coverage alone cannot turn that into PASS.
After the decision/review, update the gate record and proceed with one cohesive
implementation and tests; do not start charge-bearing evaluation or CI under this record.
