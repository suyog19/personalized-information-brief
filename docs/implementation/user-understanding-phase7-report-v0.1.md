# Phase 7 — Product and Agent #1 integration

Milestones 7A–7E are implemented on `feat/uup-phase7-product-integration`, PR #41.
Production stays disabled. This is an explicitly composed DEV pilot, not a
deployment/privacy or broad semantic-quality promotion. Do not merge automatically.

## Audit and design (7A)

The existing `AuthorizedKnowledgeCapability` already owns authorization/restore
checks and list, independent controls, semantic correction, deletion, clear and
bounded retrieval. `UserUnderstandingService` and PostgreSQL own transactional
generations, versions, consent checks, evidence admission and deletion cutoffs.
`KnowledgeLearningExecution`, `DurableLearningSemantics` and the ordinary
Runtime operation ledger already own durable one-call learning and recovery.
Agent #1 already consumes advisory personalization with current-intent authority
and snapshot revalidation. None of those boundaries needs a new queue, framework,
profile taxonomy, retrieval model, critic or vendor dependency.

The product API previously exposed only tracking. Tracking stores immutable
admission/response commands, then projects accepted canonical completion; a
separate presentation reconciler makes the saved UI ready. The browser uses
authenticated sessions held only in memory. Production composition left
personalization and learning unconfigured. Platform IAM deployment permissions,
independent privacy policy and restore-epoch infrastructure cannot be inferred
from a synthetic fixture and remain explicit prerequisites.

Two implementation gaps required work: owner controls/deletion lacked a product
CAS/replay envelope, and the existing management capability emitted CORRECTION
while the model-backed semantic adapter only supported IMMEDIATE/REFLECTIVE.
These are general owner-authority and durable-product integration failure
classes, not benchmark-specific exceptions.

## Owner experience (7B)

`/knowledge` lists active original narratives with basis, applicability and
uncertainty in prose, including while learning/use are disabled. React renders
plain text; raw source evidence, credentials and internal provenance are omitted.
Separate learning/use controls are off by default. Corrections describe the
owner's intended meaning and await semantic review; delete/clear are independent
deterministic actions with confirmation. The UI never claims total erasure.

Authenticated API routes:

| Route | Behavior |
| --- | --- |
| GET `/api/v1/knowledge` | AVAILABLE/EMPTY, generation, independent controls, safe narrative projection; UNAVAILABLE for unconfigured pilot |
| POST `/api/v1/knowledge/controls` | Independent booleans, expected_generation, idempotency_key |
| POST `/api/v1/knowledge/corrections` | Explicit statement plus generation/key; 202 durable operation |
| GET `/api/v1/knowledge/corrections/{id}` | Owner-only review status/outcome, no internal exception text |
| POST `/api/v1/knowledge/delete` | Narrative ID plus generation/key; logical-revocation/purge status |
| POST `/api/v1/knowledge/clear` | Generation/key; logical-revocation/purge status |

All writes reject stale generations. Content-free mutation receipts reuse
`user_knowledge_management` beneath the existing owner lock; retries never repeat
a destructive effect on knowledge added later. Corrections use existing owned
conversation evidence, reference-only Runtime checkpoints and the operation
ledger, including ambiguity handling and model/cost reservations. Explicit
management remains possible when automatic learning is off. Correction is
semantically reviewed; RETIRE never pretends to be DELETE. The existing structured
response schema is reused. Its invocation-local `owner-correction` grounding
label is validated and removed before persistence, never promoted into an
admitted learning-source reference. Previous source evidence is not exposed by
the owner UI or silently re-admitted during correction.

## Conversation and Runtime composition (7C)

Per-conversation opt-in is explicit, separate from global learning consent. Its
admission generation is stored on the existing tracking record before dispatch;
edits must opt in anew. Only accepted/completed Agent #1 runs become eligible.
The background reconciler considers the current run's original user expression
and explicit clarification responses, excluding assistant output and old history.
A required independent sanitizer returns minimized, privacy-approved excerpts or
denies them. There is no raw-chat fallback or compulsory sanitizer model call.
Existing IMMEDIATE semantics still reject task-only instructions as durable
personal context.

Migration 0014 adds one content-free conversation dispatch reservation, carrying
the exact bounded StartRequest and outcome. It bridges admission/dispatch crashes
without recreating requests under a new generation. The existing Runtime outbox
and Dapr workflow own delivery/recovery. Owner/source/event identities are stable;
consent/deletion/correction changes fence stale writes before and after semantic
work. A source dispatcher failure does not block or undo primary acceptance;
operational diagnostics contain codes, not source text.

`compose_product_pilot` requires explicit privacy, sanitizer, restore, authority,
prices and resource-limit injections. One Dapr worker routes persisted agent
definitions to the existing separate Runtime services and exact version envelopes.
This is composition-time routing, not semantic policy in Runtime. The existing
retention reconciler is reused. The normal production entrypoint stays disabled.

## Genuine demonstration and semantic evidence (7D)

Fresh approval: **US$0.50 / 12 calls**, `gpt-4.1-mini-2025-04-14`. Phase 6's ledger
and allowance were not used. The [cumulative ledger](../../evals/user-understanding/evidence/phase7-v0.1/ledger.json)
and [review summary](../../evals/user-understanding/evidence/phase7-v0.1/review-summary.json)
record **11 completed calls, US$0.012652 measured/accounted spending**, zero
ambiguous paid attempts. Reservations were persisted before dispatch. No paid
grader, HOLDOUT inspection/tuning, or broad scoring suite was run.

The [Development evidence](../../evals/user-understanding/evidence/phase7-v0.1/development.json)
uses real API → PostgreSQL → Dapr → Agent #1 canonical acceptance/presentation →
sanitized conversation admission → real learning → list → real correction →
personalized Agent #1 consumption → independent opt-outs → delete/clear. The
initial astronomy/concise narrative became astronomy/detailed without losing
the unrelated interest or identity. The next explicit concise requirement retained
CURRENT_USER authority and only current-expression provenance in CanonicalIntent.
Duplicate dispatch/review and owner isolation were also checked without extra
provider calls.

The [independent Validation observations](../../evals/user-understanding/evidence/phase7-v0.1/validation.json)
use learning/correction Runtime boundaries on new synthetic watercolour evidence.
The tentative class stayed prospective; owner correction stopped that plan while
preserving the painting interest. A separate task-only request returned NO_CHANGE.
This validates a second correction context, not a second full Agent #1 journey.

The first Development attempt exposed a correction-input zip mismatch before
correction provider dispatch. After fixing it and adding a deterministic boundary
test, the existing durable correction resumed with the same ledger; the five
completed prefix calls were retained and not repeated. Source hashes identify the
evaluated semantic implementation/prompts. Narrow integrated model review and
manual observation support this pilot; they do not certify general quality.

Reproduction requires a disposable `*_tests` PostgreSQL database, Dapr 1.18.4,
fresh provider authorization/key and migrations. The script's policy accepts
only synthetic principals and pre-reviewed synthetic source excerpts:

```powershell
python scripts/run_product_integration_demo.py --approved-usd 0.50 --approved-calls 12 --approval-ref <fresh-approval> --stage development --output local-dev-private/phase7-evaluation
python scripts/run_product_integration_demo.py --approved-usd 0.50 --approved-calls 12 --approval-ref <same-approval> --stage validation --output local-dev-private/phase7-evaluation
```

An unfinished stage can explicitly resume preserved state with `--resume`;
completed stages cannot repeat. Never reuse this report's approval for new calls.

## Verification and remaining gates (7E)

Local lint, formatting, strict typing, package build and unit checks pass. Full
offline Python run: **641 passed, 104 environment-dependent skips**. Web: **24
tests passed**, production build passed. Browser: **8 tests passed** across
360–1440px, including explicit controls, correction polling, safe text,
confirmation/cancellation and truthful deletion copy. Browser routes use fixed
transport fixtures; semantic evidence comes from the separate real-model journey.

Real PostgreSQL integration covers owner isolation, CAS/idempotency, independent
controls, lost Runtime acknowledgement, failed learning and deletion/consent
changes during both learning and correction. New real Dapr crash tests pass for
conversation learning and explicit correction: the shared worker routes both
agents, restarts after semantic success, and commits without a second model call.
Existing PostgreSQL/Dapr conformance and full CI results are linked in PR #41.

The first full CI attempt exposed a test-harness stall: the PostgreSQL/API
journey advanced Runtime directly but also attempted workflow dispatch to a
live Dapr sidecar before a worker started. Its fixture now defers that dispatch;
the separate real Dapr worker tests retain actual workflow delivery and recovery.
The seven journey/race cases pass with the sidecar present. This changes test
execution only; the evaluated production semantics and paid evidence are unchanged.

Phase 8 still owns deployed knowledge IAM permissions, production privacy and
sanitizer policy, externally managed restore epochs/reconciliation, physical
application/Dapr/source/backup retention verification and broader semantic gates.
The synthetic policy is not suitable for arbitrary user chat. Opt-out preserves
knowledge; logical deletion fences reuse immediately but physical copies/backups
may remain pending. UI review polling is session-local; durable completion
survives navigation/restart and is visible on refreshing active knowledge.
