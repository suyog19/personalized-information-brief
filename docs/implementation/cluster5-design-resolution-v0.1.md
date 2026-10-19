# Cluster 5 checkpoint 1 design resolution v0.1

17 October 2026. Proposed corrections to the original design; original independent
findings remain in `cluster5-review-checkpoint1-v0.1.md`. No production behavior
has yet changed. This is an implementation-level extension of existing controls.

## B1-01 / B1-04: origin lifecycle and concurrency

Use one immutable association keyed `(owner_scope, feedback_ref)` containing the
trusted tracking/edit/canonical/brief/run association, server capture timestamp,
capture eligibility boolean and knowledge deletion/correction cutoff at capture.
Capture under the existing owner retention lock then tracking row then knowledge
generation lock; duplicate payload checks precede eligibility creation, so retry
never changes originally OFF to ON. Old records without association are ineligible.
Capture generation is attribution, not the generation used for all later attempts.

`feedback_origin_live(owner, feedback)` is a DB predicate joining the existing
feedback, final brief, final revocation barrier, tracking, research permits and
learning evidence source revocations. It checks exact original associations,
unchanged tracking edit token/canonical version, non-removal, original deadlines,
non-revocation and unexpired permits. No optional missing join succeeds. Application
admission and dispatch additionally call existing brief read/current source-rights,
IAM and restore ports: SQL cannot independently consult external platform policies.
PostgreSQL origin locks and current predicate are repeated in the learning commit
transaction, not just before model work. Time predicates use `clock_timestamp()`.
External rights are checked immediately before/after model work and before commit;
persisted local revocation fences serialize with commit. Do not claim atomicity
against an unannounced remote policy change; existing source-rights limits remain.

New evidence is kind FEEDBACK, tied to that association and sanitized original
expression; it is never model-authored memory. Insert deadline is `least` of the
existing evidence horizon and original source/brief/feedback deadlines. No retention
duration is changed. The same origin predicate is reused by evidence resolve,
reflective batch assembly, raw model request/retry, replay, and knowledge batch
commit for all referenced admitted feedback evidence, including inherited refs.
Commit validates all signal refs even for RETIRE/NO_CHANGE, not only proposed refs.

Original eligibility persists independently of ordinary narrative generation.
An attempt freezes *current* generation/narratives only after verifying capture
eligibility, unchanged deletion/correction cutoff, original controls revision and
all source dependencies. Any intervening control change is conservative conflict;
no automatic refresh over revocation. Concurrent ordinary learning can report
STALE; a separately admitted bounded semantic reconsideration may freeze a fresh
generation only when source/cutoff/control fences remain equal. No uncertain paid
operation is automatically repeated. Stable event/attempt IDs keep these distinct.

Logical dependency revocation is immediate on reads/writes; the existing privileged
retention sweep purges invalid admitted excerpts and private Runtime results,
retaining opaque origin/deletion and financial barriers. Source-dependent learned
content is withheld when its dependency is invalid; do not silently erase valid
unrelated understanding. Explicit narrative deletion/correction continues the
existing conservative owner cutoff and revokes old evidence, so a fresh atf/learning
ID cannot bypass retained-feedback relearning prevention. Original factual brief
history and original feedback retain their own policy. No universal erasure claim.

## B1-02: personal research surface inventory

New research opt-in carries exact advisory version and approval reference in the
immutable research programme. No existing programme changes in place. Persist a
content-free per-research dependency binding (owner/task, generation, snapshot,
origin refs, context fingerprint, deadline) before personalized model operations.
Runtime checkpoints contain opaque binding refs, never narrative text.

| Surface | Handling |
| --- | --- |
| Retrieved narrative input | Transient bounded PersonalizationPort context; per-dispatch revalidation; never an Evidence ref |
| Raw decision/synthesis/research-review request/results | Private operation dependencies; exact fingerprints/versions; current-access gate on replay; null stale request/result on late writes; existing lifecycle role purges bodies |
| Action summaries, queries, reasoning/history, evaluator objections | Private derivatives, not ordinary public diagnostic event data; bind to dependency; withhold stale reads and purge via existing privileged mechanism |
| Checkpoint | Opaque private-state refs, inspected observation refs, action counters and operation identities only; private history separately guarded |
| Inspected source material | Existing research observation/rights lifecycle; not personal memory and not erased solely because a preference changes |
| Research proposal / independent review | Private proposal/review until admitted; review receives the exact advisory context separately and challenges omissions and personal prose leakage; references are not factual support |
| World updates | Existing factual proposal/review gates; no personal rationale, global preference or source-reputation promotion. Independent review must reject such leakage |
| Composer / final snapshot | Factual evaluated output only; independent research and final fidelity reject personal prose/inferences. Composer receives no personal context. Already-published factual history remains C1 history |
| Prior research/history consumer | Project only authorized factual historical outcome/brief and existing limitations; exclude private strategy/reasons, including under consent OFF |
| Logs / Workbench / financial receipts | Content-free statuses, versions, operation IDs and cost; never private model text, queries derived from narratives or narrative provenance content |

Use dependency-aware reads and a DB operation-write fence analogous to Attention
0027, narrowly extended to personalized research operations/events/private history.
Extend the existing privileged sweep under the same role and owner authorization;
no new public purge authority or retention horizon. Preserve accounting when private
request/results are removed. Ordinary source-grounded brief history stays immutable.

An investigation freezes advisory binding A. An ordinary preference update may be
deferred to the next investigation; C5 does not silently splice B into A. Changed
generation invalidates the old binding; a safe explicitly authorized reassessment
discards private reasoning/history A, retains inspected observations and counters,
uses new binding/operation identity and performs a fresh independent review. No
automatic paid restart. Deletion, consent OFF, cancellation or source loss reject
in-flight stale results and prohibit publication from A. The publication transaction
checks exact binding generation/current consent/liveness against the reviewed
completion; crash recovery cannot publish an earlier private proposal. No publication
means no exposure/obligation fulfilment. Prior factual published history is separate.

## B1-03: durable execution, effects and independent review

Trusted product composition registers a bounded feedback execution capability with
the existing Runtime/Dapr execution registry, not an autonomous agent or new worker.
Existing feedback capture remains unpaid; an opt-in application dispatcher admits
references only after explicit programme budget/approval and policy availability.
Default composition cannot start paid feedback work. Identity is deterministic from
trusted owner, feedback ref and explicit attempt; payload fingerprint pins origin,
versions, privacy/minimization, generation and context. Admission is persisted before
Runtime start; a lost acknowledgment reuses the same StartRequest/outbox identity.

One Runtime feedback execution invokes interpreter and separate interpretation
review through DurableModelGateway with distinct operation refs and reservations.
Review is over original permitted input plus complete proposed effect set; citations
must name the feedback/known targets. ACCEPT with a material objection still vetoes.
Store private interpretations separately from content-free effect receipts.

Each effect has stable application-assigned `(event, position)` identity after
accepted whole-set review, typed owner, dependency IDs and a durable transition
history: PROPOSED -> DENIED/UNSUPPORTED/CLARIFICATION_REQUIRED/BLOCKED_DEPENDENCY
or LEARNING_RESERVED -> DISPATCHED -> COMMITTED/NO_CHANGE/REJECTED/STALE/FAILED.
No client/model operation ID grants authority. Owners other than learning retain
truthful proposal-only status unless an existing separately authorized command is
explicitly admitted. No global success acknowledgment for a mixed outcome.

Learner Runtime/event IDs derive from the stable effect ID, evidence refs and
attempt; the exact StartRequest is stored before dispatch. Recover terminal learning
from existing knowledge batch/outcome receipts and Runtime status before any retry.
A crash after knowledge commit but before receipt projection returns COMMITTED from
that receipt; deletion/current-access fences can make later readback unavailable
without rewriting historical financial/terminal accounting.

Feedback learning uses an opt-in independent learning-review version in the existing
KnowledgeLearningExecution. Existing ordinary learning versions stay unchanged.
The extra bounded DurableModelGateway operation reviews the *actual complete*
LearningResponse, original admitted evidence and affected narratives, not merely
interpreter intent or the learner's self-review. It independently vetoes unsupported
scope, authority, certainty, sensitive inference, loss, incorrect NO_CHANGE and
unjustified changes. Only an independently accepted whole proposal can reach the
existing coordinator/atomic commit. Review errors/malformed refs/dependency change
produce truthful no-commit outcomes; schema compatibility and semantic reliability
still require separately budgeted real-provider calibration. No model calls run
until both approval and the additional reservation fit explicit limits.

Mandatory tests include capture-OFF/retry-ON; foreign/wrong-kind/expired origins;
direct commit race; reflection after deletion; two originally eligible events
with ordinary generation changes; partial outcome/crash-after-commit; late private
operation write; consent/source loss during research; no personal World/final
leak; on/off future research; and quarantine refusal without fallback. These are
planned assertions, not reported test results or semantic acceptance.
