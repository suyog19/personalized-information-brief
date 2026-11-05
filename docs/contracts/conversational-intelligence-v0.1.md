The owner-approved [private cloud-dev candidate](../implementation/private-cloud-dev-live.md) is a narrowly scoped deployment exception: its model allowance remains model-only, and a separately pinned research allocation (the two allocations total at most $10) conservatively bounds Exa plus research model exposure. All ordinary compositions retain the zero-paid-discovery restriction below. This candidate is not deployed or live accepted.

# Conversational Intelligence contracts v0.1

Implementation attribution, 19 October: context/outcome/review and focused scope
remain v0.1. Understanding prompt is v0.2; private persisted completion is v0.2 to
carry the distinct ANSWER_REVIEW manifest with identical cumulative dependencies.
No released completion existed in the dormant foundation. The accepted authority
and lifecycle semantics below remain unchanged. See [implementation and evidence](../implementation/cluster6-engineering-report-v0.2.md).

19 October 2026. Documentation-only Cluster 6 design on `sj-integrated` baseline
`50c993b770118c5124ed220497e159438381cc56`. Owner accepts Shared Conversational
Intelligence and the three conceptual contracts; this record formalizes them with
the owner's older-brief and proportionate-review refinements. Gate disposition and
review evidence live in the [Gate A record](../implementation/cluster6-gate-a-v0.1.md).
No implementation, executable schema, prompt, permission, retention duration or
spending authorization is created here.

Governing authorities: [invariants](../architecture/core-invariants.md),
[canonical semantics](canonical-intent-semantics-v0.1.md),
[Agent #1](intent-formation-agent-v0.1.md),
[Runtime](../architecture/pii-agent-runtime-capability-contract-v0.1.md),
[application boundary](../architecture/application-orchestration-product-boundary-v0.1.md).
The [architecture](../architecture/cluster6-conversational-intelligence-v0.1.md)
maps these contracts to existing components. MUST/MUST NOT express design requirements;
they do not claim current implementation compliance.

## 1. Common envelope and authority

All new contracts are provider-neutral, closed to unknown fields, explicitly
versioned and bounded. Their executable schemas and provider compatibility remain
Gate B/D work. Required field semantics are below; optional fields are marked `?`.
Lists/text use finite configured caps within existing request/ResourceLimits and
owner-capability limits; admission rejects missing caps, oversize or incomplete
packages rather than silently dropping material instructions or counterevidence.
Operational IDs and authorization inputs are server-owned, never supplied by model text.

Every persisted command/result binds `contract_version`, `owner_scope`, `thread_ref`,
`turn_ref`, `request_fingerprint`, exact relevant versions and timestamps. Trusted
principal comes from the existing identity boundary. Browser-supplied idempotency
keys are scoped by authenticated owner and thread; changed payload reuse conflicts.
Models may propose capability kinds, never arbitrary executable tool names,
credentials, owner identities, grants or canonical writes.

Semantic conversation processing is not consent to learning. Existing capability
owners retain interpretation, review and mutation authority. No proposal or Runtime
COMPLETED state proves learning, successful research, publication or fulfilment.

## 2. Contract 1: ConversationalOutcome (`conversation-outcome-v0.1`)

Input: original admitted user expression, authorized ContextManifest and available
capabilities/operation receipts. Output: an ordered collection of zero or more
independently identifiable outcomes; zero is a valid no-response/no-effect result.

| Field | Required meaning |
| --- | --- |
| `outcome_ref`, `kind` | ANSWER, CLARIFICATION, CAPABILITY_REQUEST, ACKNOWLEDGMENT or WITHHOLDING. Several kinds may coexist in one turn. |
| `origin_refs` | Original user turn and relevant authorized context/owner proposal refs; transformations retain provenance. |
| `text?`, `claim_support?` | Generated text and claim-to-evidence/qualification mappings for an answer; absent for content-free operation receipts. |
| `context_fingerprint` | Exact cumulative ContextManifest actually consulted. |
| `handoff_refs`, `depends_on` | Related proposals and genuine outcome dependencies; acyclic, no self-reference. Independent outcomes survive sibling failure. |
| `limitations`, `unresolved` | Material uncertainty, missing evidence, contradictory instructions and temporal limits; may require clarification or withholding. |
| `review_ref?`, `release_state` | Bound review where required; PROPOSED, RELEASED, WITHHELD or UNAVAILABLE. Only the application changes release state. |

A clarification may ask only what materially blocks responsible handling. It cannot
silently revise the accepted need. Qualified refusal/withholding and acknowledgment
without state change are first-class outcomes. Status text is constructed from owner
receipts, not guessed from a capability request.

### Material factual answer assurance

Generated substantive factual explanations, comparisons, paraphrases, challenges,
investigation findings and factual premises in clarifications MUST have independent
semantic review before display. The reviewer sees the actual final rendered content
and citation mapping, original question/instructions, exact authorized cumulative
context, supporting and competing evidence, gaps, time scope and actual owner receipts.
It checks entailment, sufficiency for the question, contradiction handling, omitted
qualifications, authority, temporal claims and truthful operation reporting.

`conversation-answer-review-v0.1` records review identity/version, input fingerprint
(question + final text + manifest + scope + receipts), verdict ACCEPT/QUALIFY/REJECT,
cited objections and required qualifications. ACCEPT/QUALIFY with a material or
critical unresolved objection cannot release. QUALIFY may release unchanged text
only if every required qualification is already present; any text change needs a
new bound review. Missing/incompatible/failed review withholds; no weaker fallback.
An independent invocation does not execute mutations and is not author self-review.

No additional semantic model review is required for fixed acknowledgment,
clarification-without-factual-premise, refusal or status templates using only
allowlisted authoritative receipt fields. Exact unchanged projection of a previously
released artifact can reuse its bound review plus fresh rights checks only as an
explicit archival/result projection preserving the original question, time scope,
qualifications and review binding. It cannot claim to answer a materially different
question. Reuse as a new answer requires an exact matching question/scope binding
or new independent review. These are
application-enforced forms, not a generator's `review_not_needed` flag. Any free
generated factual addition or uncertainty about materiality enters review or is
withheld. No unreviewed factual streaming. Privacy/authorization checks still apply
to every form. No conversational answer becomes independent evidence.

## 3. Contract 2: ConversationalContext (`conversation-context-v0.1`)

`ContextManifest` binds thread/turn, selected briefing, parent canonical ref/version,
current tracking authorization fence, purpose, question time scope, assembly time,
policy refs, completeness/omissions, finite bounds and a cumulative fingerprint.
Every consulted entry is recorded; the agent cannot shorten the manifest to its
final citations. Newly retrieved entries extend the manifest and invalidate earlier
answer-review fingerprints. A large package is narrowed explicitly or refused.

Each `ContextEntry` contains `entry_ref`, `information_class`, exact source
identity/version, `origin_refs`, authority/use restriction, effective/as-of time
where known, observed/retrieved time, rights/license and attribution refs,
authorization resource, retention policy/deadline, revocation dependencies and
consent generation/snapshot where applicable. Unknown time/completeness is explicit.

| Information class | Permitted use and boundary |
| --- | --- |
| USER_EXPRESSION / CONVERSATION | Preserve original wording and chronology for meaning. User assertions and AI answers are not independent factual evidence. |
| CANONICAL_INTENT | Exact accepted version; CI cannot manufacture WorkingIntent, strengthen constraints or commit a revision. |
| PUBLISHED_BRIEF | Historical communication with exact publication, evidence cutoff, review and source lineage; not proof of current truth. |
| RESEARCH_EVIDENCE | Authorized inspected observations/assessments, provenance, competing evidence, rights and qualification scope. Search candidates are not evidence. |
| WORLD_KNOWLEDGE | Versioned reusable understanding with supporting lineage and existing rights checks; not an unrestricted cross-brief retrieval grant. |
| USER_KNOWLEDGE | Lower-trust advisory context under existing personalization consent/version controls; never factual or canonical evidence. |
| FEEDBACK / OWNER_RECEIPT | Original authorized feedback or actual capability outcome; feedback is not automatically a preference, receipt is not world evidence. |

Initial retrieval stays within the selected briefing/need and explicitly admitted
child lineage. World/history retrieval must be purpose-relevant and pass existing
owner/rights fences. No unrestricted cross-brief conversation. Existing evidence
can answer a historical question without new research; a current-truth claim also
needs adequate temporal support or explicit qualification/clarification. Fresh
processing time never makes historical evidence current.

### Lifecycle and privacy rules

These rules map new private artifacts to existing policies; they introduce no new
duration, consent toggle, IAM grant or deletion SLA. Before persistence, trusted
admission requires an applicable existing finite policy/deadline for each content
surface, bounded by the selected briefing's remaining display lifetime. If that
mapping is unavailable, the capability is unavailable before storing new content
or dispatching paid work. Configuration is not authority to invent a policy.

| Surface | Minimum rule |
| --- | --- |
| Thread/turn and original expression | Owner-private, separate from #1 history and learned memory. Owner close denies new turns/handoffs; previously admitted bounded work may finish/reconcile under all existing fences. Close is not cancellation or deletion. Explicit cancellation fences remaining work; removal/revocation/expiry denies protected content. Preserve original expression under its applicable policy, not by rewriting evidence. Prohibited secrets rejected/minimized before persistence using existing safeguards; never claim perfect detection. |
| Answers, summaries, child results and known copied derivatives | Expiry is no later than the minimum of thread policy, selected brief, every consumed source/context and private dependency deadline. Store cumulative/transitive dependency refs, including material counterevidence. A changed consent generation invalidates affected private derivatives. |
| Runtime/checkpoints/model and tool receipts | Prefer refs/minimized state. Every necessary content-bearing copy receives the same dependency and retention fence, including pending/failed operations. No hidden transcript in diagnostic payloads or durable workflow arguments. |
| Logs/traces/financial receipts | Content-free IDs, safe codes, versions, fingerprints, usage and exposure only; no original prompts, answers, sensitive text or source excerpts. Existing operational/accounting retention applies; do not erase financial history with conversational content. |
| Browser/in-memory contexts | No localStorage, service-worker, URL, analytics or durable content cache. Private HTTP responses use no-store. Finite display validity no later than server lease/dependencies; poll before expiry and on focus/reopen, clear on failure/expiry/denial, owner/thread change or rights invalidation. |
| Purge/backups | Existing privileged lifecycle only: logical deny/fence first, cancel/reconcile late work, then policy-authorized purge of eligible copies. Keep only permitted non-content barriers/audit afterward. Backup erasure remains UNVERIFIED unless separately evidenced; restoration must reapply barriers before reads or execution. |

The server revalidates authorization, retention, source rights and private
dependencies at context assembly, each paid/action boundary, final release and
every history/replay/result read, including idempotent responses. Read failure
cannot return a cached body. Release/write fences serialize with local lifecycle
changes using the established owner retention/generation lock order; external rights
are checked immediately before release and unavailable rights fail closed.

On invalid dependency, hide the whole affected answer and its known derivatives;
do not generate redaction or cite a revoked passage. A content-free unavailable
marker may retain permitted IDs. The selected briefing becoming unavailable also
denies that thread's protected context and child execution. Original user text is
not universally erased on source revocation; its own policy still applies, but known
system-generated/quoted copies cannot become a display/replay escape. Arbitrary
user-typed repetitions are untrusted assertions, never renewed evidence. No promise
to detect all such repetitions or retract bytes already delivered to the user.

Thread state is ACTIVE, CLOSED or UNAVAILABLE; reopening a closed thread requires
fresh admission checks and does not revive unavailable content or old operations.
Turn control state is ADMITTED, RUNNING, WAITING_FOR_USER, COMPLETED, FAILED,
CANCELLED or STALE, separately from outcome visibility and effect/financial states.
Completed turns remain immutable even when a later lifecycle event hides content.
Reopening a historical thread grants neither new execution nor new learning.
Learning OFF and personalization OFF remain independent existing controls. Deleted
knowledge cannot be relearned from surviving conversation; preserve C5 capture,
generation, cutoff, origin and restore checks. No automatic paid refresh of stale
personalization or replay of a discarded privacy decision.

## 4. Contract 3: CapabilityHandoff (`conversation-handoff-v0.1`)

| Record | Required fields/meaning |
| --- | --- |
| Proposal | Proposal ref, originating turn/expression refs, owner capability kind, bounded request/scope, uncertainty, prior reviewed owner-effect ref if any, dependency refs and success conditions. No executable authority. |
| Admission | Application-owned admission ref, accepted proposal fingerprint, principal/resource authorization, exact parent/current version fences, approved programme/allowance and limits, policy/dependency refs, stable owner command/run identity. Rejected proposals dispatch nothing. |
| Result | Admission/owner-operation ref, actual owner receipt/version, effect status, safe reason, result artifact refs and financial reconciliation state. Only owner's receipt establishes COMMITTED or completed result. |

Effect statuses are PROPOSED, DENIED, UNSUPPORTED, CLARIFICATION_REQUIRED, ADMITTED,
DISPATCHED, PENDING, COMMITTED, NO_CHANGE, REJECTED, FAILED, CANCELLED, STALE and
BLOCKED_DEPENDENCY. Status mapping preserves the owner's more specific states;
technical completion, content release and financial reconciliation remain separate.
Dependencies name acceptable owner-result conditions, not just Runtime COMPLETED.
Use only earlier graph nodes in a bounded topological order; reject cycles and
contradictory dependencies. No whole-message transaction or rollback promise.

Admission and pending dispatch are recorded atomically before external execution;
reconciliation dispatches/replays that exact identity, never a new retry identity.
One semantic turn per thread uses compare-and-swap; duplicate identical submissions
return revalidated receipts, changed reuse conflicts. Delayed child events bind the
initiating turn and a fresh thread revision; they do not overwrite later turns.
Cancellation fences undispatched work and future operations; already committed
sibling effects remain and are reported honestly. Unknown external outcome stays
PENDING/FAILED with unresolved exposure, never success or automatic recharge.

Intent changes delegate original expression to the existing #1 service with its
normal clarification/Fidelity/commit gates. C5 feedback delegates original expression
and authorized brief context to the existing feedback interpretation/review path;
CI consumes its effects without reinterpreting preference meaning. Existing C5
USER_LEARNING is executable; unsupported owner effects stay unsupported unless
separately admitted through an already supported owner interface. A reviewed C5
factual challenge can support a child proposal, not itself authorize research.
Explicit research and feedback-origin research share one turn/effect mapping so
one request is not dispatched twice. Rejected owner proposals cannot be bypassed
by regenerating a superficially different conversational handoff.

Historical-brief research permission does not make historical feedback learnable.
Preserve existing C5 original brief/canonical/edit-token and capture eligibility;
report STALE/ineligible where applicable. Do not mint new feedback origins to evade
OFF capture, deletion cutoff or prior rejection. Scheduling/communication requests
retain existing owning capability support and C4 restrictions.

## 5. Focused child investigation (`focused-investigation-v0.1`)

Required: child ref, original question/turn refs, selected parent briefing identity,
historical parent canonical ref/version, explicit focused objective and evaluation
scope, relevant inherited constraints, question time scope (historical as-of or
current question), scope interpretation/provenance, authorization mode,
current tracking ref/edit-token/version fence, admitted programme/allowance,
policy/dependency deadlines, run/review/result refs and state.

Authorization modes: CURRENT_BRIEF or EXPLICIT_HISTORICAL_BRIEF. Historical mode
requires current access to the retained briefing and original need, current research
execution permission, and the user's explicit instruction to investigate this
question linked to that older briefing. Record the original expression and the
historical association; if unclear, clarify. Opening the brief is insufficient.
Do not copy the old canonical payload into a new accepted CanonicalIntent, silently
rebase to today's need, or relax existing research/current-version repository fences.

The question is a bounded research task, not a second full intent-formation output.
Research retains interpretation of investigation/evidence scope; ambiguous changes
to the parent need go to #1. Preserve applicable hard constraints and acquisition
obligations; narrower scope does not silently waive relevant source requirements.
Evaluate question coverage independently of parent fulfilment. Both researcher and
reviewer receive the identical admitted question, temporal scope and context.

Before child admission, application verifies both historical parent binding and
current authorization fence. Subsequent tracking edits/removal, rights/consent
changes or expiry fence further paid operations and release; a completed but stale
result remains unavailable, with a safe receipt. A new explicit user request may
admit a new child against new fences; never reset the old operation or its charges.
Existing safe historical answers remain displayable only while currently authorized.

Child state: ADMITTED -> RUNNING -> COMPLETED, FAILED, CANCELLED or STALE; a
pre-execution ambiguous question returns clarification without an admitted child.
COMPLETED requires an actual persisted child research outcome and scope-bound review;
SUFFICIENT/PARTIAL/INCONCLUSIVE is a separate semantic assessment. Answer release
and financial reconciliation are also separate. Child findings must pass research
review; generated conversational presentation additionally passes section 2 review,
unless it is an exact unchanged already reviewed/released projection under section 2.

No parent CanonicalIntent mutation, parent briefing replacement/publication,
monitoring, fulfilment, exposure/continuity transition or automatic World commit.
Exclude children from default parent latest/history/schedule selections. Reuse
parent observations only through explicit authorized observation/permit lineage
admission, never by promoting historical summary text into fresh inspected evidence.
Preserve all C4 start/resume quarantine checks and old programme versions.

## 6. Aggregate authorization/accounting (`conversation-financial-binding-v0.1`)

An operator-approved binding MUST identify approval ref, owner/task/programme scope,
allowed capabilities/models/providers/tools, exact prices/tariff versions, opening
ledger identity/fingerprint, expiry/stage, total currency ceiling, total attempt/call
limits, conservative token/output/action bounds and stop conditions. An explicit
historical investigation request is semantic authorization, not a paid allowance.
No C5/C4/old unused reserve is transferred. This design authorizes zero calls.

Minimum supported composition reuses one existing persistent LocalAcceptanceBudget
and funded ModelPort instance across conversational reasoning, answer evaluation,
all privacy/minimization/context/output checks, C5 interpretation/learning/reviews,
child research/review and generated rendering. Existing Runtime and research
reservations remain subordinate limits/receipts, not additional spend allowances.
An owner handoff unable to use this approved composition is unavailable before
dispatch. Same allowance does not grant cross-owner or unrelated-task access.

For approval ceiling C, retain settled cost S and all pending/unknown reservations U.
Admit bounded new work W only if `S + U + W <= C`, within the inclusive attempt limit
and all stage/per-run limits. Plan W for the full bounded admitted chain, including
privacy and terminal review/communication headroom, before research starts. In the
minimum single-worker composition, serialize admission/execution against the same
allowance: no sibling work may spend that headroom. Each actual provider dispatch
still persists its conservative reservation first through existing controls.
Model-chosen extra actions cannot consume reserved terminal assurance headroom.
Insufficient capacity yields a truthful limited/unavailable outcome, not an unreviewed
answer. No assumption that an old fixed research call envelope is sufficient.

The minimum path permits only verified zero-incremental-fee source inspection/replay
under an approved licensed programme; zero fee is not permission or evidence quality.
Keep paid discovery/extraction and other charge-bearing non-model tools disabled:
LocalAcceptanceBudget does not aggregate their fees. Enabling them later requires
separately reviewed aggregate tool/model composition and explicit funding, not a
second independent ceiling claimed as an inclusive cap. No new budget engine here.

Existing one-worker/process-local limits are explicit: unsupported multiprocess or
concurrent ledger writers deny paid execution. Completed durable Runtime receipts
may be reused only when dependencies remain valid; LocalAcceptanceBudget is not
a result cache and forbids re-dispatch of settled operation identities. If a privacy
cache was lost on restart and no authorized durable receipt exists, fail closed as
unavailable/reconciliation-required. Do not promise automatic continuation or use
new operation IDs to repeat the same charged request.

The shared LocalAcceptanceBudget is the authoritative monetary charge owner for
each model operation in this minimum composition. Runtime/research counters and
reservations link to that operation as subordinate receipts and cannot be added
again as distinct external spend. There are no paid non-model operations here.
Reconcile operation IDs, provider usage/tariffs, actual cost, pending/unknown exposure
and conservative encumbrance without double-counting parent and subordinate ledgers.
Keep model/tool attempts and control-stage receipts traceable; report unavailable
usage as unknown. Failure/timeout/missing usage retains the reservation and stops
further paid work under the binding. No automatic reserve release, refill, ledger
reset or transfer. Existing separately explicit continuation/reconciliation authority
is not granted by this document. Financial receipts survive content purge without
retaining prose. Later live acceptance requires a separately approved freeze and
ceiling; fixture controls never establish semantic quality.


## Typed task-privacy implementation boundary (19 October 2026)

`typed-task-privacy-v0.1` is an internal application-built purpose projection,
not a resource authorization or external JSON ingress contract. Owning services
attest exact structural paths only from authoritative issued/admitted records.
Schema/shape/key names are insufficient. User/source/model narrative, including
nested text and URLs, retains full technical and independent semantic screening.
A valid authorized reference never exempts associated content. Fresh model IDs
remain narrative until admission; citations must match the admitted allowed set.

`SelectedContext` attestations are transient and excluded from persistence/wire
schemas. Restart rehydrates and compares all stable authoritative context before
attesting saved content. Whole-document decision binds original/projection/policy
versions; current IAM, rights, retention and release fences remain independent.
`typed-task-privacy-decision-v0.1` adds fixed reason categories and optional strictly
bounded application-part ordinals, never excerpts/free-text rationale. DENY,
uncertain, malformed or unavailable review remains a veto. Logging contains safe
classifications and package-level attribution digests under existing controls.
No protected payload store, retention period, privacy-category exception or
financial authority is introduced. Existing conservative raw narrative policies
remain compatible. [Implementation and exact limits](../implementation/cluster6-typed-privacy-readiness-v0.1.md).
