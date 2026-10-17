# Cluster 5 minimum engineering design v0.1

Status: proposed for independent Gate B checkpoint 1; production changes await
resolution of Critical/Major findings. Governing scope and expectations are the
unchanged accepted v0.2 specification and subsequent owner decision.

## Baseline and reuse

Existing `AttentionFeedback` and `BriefApplicationService.feedback` capture exact
owner-authorized published-brief feedback; the HTTP receipt only says recorded.
Existing learning evidence, KnowledgeLearningExecution, LearningCoordinator,
UserUnderstandingService, reflection and management own durable learning and its
correction/deletion barriers. ResearchExecution owns adaptive investigations on
the shared durable Runtime. PersonalizationPort already supplies bounded advisory
context with snapshot revalidation. None of these is replaced.

## Proposed integration

1. Add append-only migration 0032 for content-free feedback origin eligibility
   (owner, feedback, captured generation or null, trusted capture timestamp,
   original brief/run/tracking/canonical binding and deadline), effect receipts
   and learning-evidence origin associations. Capture eligibility in the *same*
   transaction as existing feedback. Pre-migration feedback is never backfilled.
   OFF/null capture never becomes eligible simply by switching learning ON.
2. Add a bounded semantic feedback interpretation skill (ModelPort, explicit
   prompt/schema versions), not a new autonomous agent. Input is authorized,
   privacy-minimized feedback plus exact scope and relevant permitted context.
   Output is zero/multiple proposals with uncertainty, owner, scope, dependencies,
   and rationale. A separate semantic review validates fidelity/authority. No
   proposed effect has executable arbitrary commands, IDs or tool names.
3. Application effect handling records independent outcomes. Durable-learning
   proposals hand *original sanitized observation*, not interpreter-invented
   preference prose, to existing evidence admission/learner. Unsupported
   presentation, factual recheck and canonical/schedule/communication changes
   remain explicitly proposed/unsupported/clarification-required with owner
   routing metadata, never fabricated execution. Existing supported lifecycle
   APIs retain sole mutation authority. Dependency failures do not erase sibling
   successful effects. Terminal outcomes survive duplicate/crash recovery.
4. Feedback evidence remains kind FEEDBACK with opaque admitted learning ref.
   No atf ref becomes a narrative ref or World evidence. Existing evidence
   resolution and knowledge commits gain source-origin revalidation: owner/task,
   actual brief, capture/current consent, generation, source deadline, revocation,
   retention, restore and current rights. Source text is minimized by the existing
   required sanitizer/privacy policy, with no raw fallback. Evidence deadline is
   the earliest existing evidence/brief/source deadline, never a new extension.
   Source expiry/removal/revocation invalidates dependent learning/personalization
   through the existing generation/deletion lifecycle; surviving original feedback
   cannot re-create deleted understanding. Lock order must match existing owner
   retention/generation locks. All mutation paths (including reflection) use the
   same origin checks, including commit and per-provider dispatch/retry.
5. Add opt-in research advisory consumption behind explicit version attribution.
   Only trusted principal/task/purpose can retrieve PersonalizationPort context.
   Research decision/synthesis and separate research review see authorized context
   labelled ADVISORY_ONLY, excluded from factual/intent evidence inventories.
   Required topics, important unexpected contrary findings and evidence remain
   mandatory. No Composer personal context or World personalization is added.
   Model dispatch and replay check snapshots; operation identity binds context.
   At a safe action boundary, changed context requires explicit reassessment with
   a new operation identity without restarting the whole investigation. Mid-call
   revocation rejects stale results. Publication is fenced against the context
   version actually evaluated, including crash recovery. Private derived content
   uses existing controlled purge, not public diagnostics/checkpoints.
6. QLT-04 uses existing evaluation conventions: versioned paired-study input and
   review contracts, separate BM and BE verdicts, positive/tie/harm fixtures,
   evaluator false-acceptance/rejection calibration and L01–L04 protocols.
   Deterministic tests establish control enforcement only. No learning-count proxy,
   numeric relevance engine or acceptance from mocks. Paid plan must freeze
   exact provider/model/prices, bounds and stop rules before any dispatch.

## Safety and verification

No CanonicalIntent, accepted C1–3 semantics, C4 quarantine, source-rights policy,
IAM grants, retention durations, independent publication or generic Runtime
responsibilities change. New schemas require later provider-compatibility evidence.
Production composition remains opt-in and disabled without governed model/cost
configuration and independent privacy/restore policies.

Increment mapping: capture/effects S01–S13/S20/S24/S33–S35; learning S01/S11–S13/
S19–S27/S34; research S14–S18/S26/S28–S31/S34; measurement S29–S31 and L01–L04.
One living matrix will hold exact executed test names, revisions, failures and
unrun semantic/integration/browser evidence. The accepted artifact stays immutable.
Run FAST on Python 3.11 (`.venv-ci` is 3.11.9; default Python and `.venv` are 3.14.4),
then fresh isolated PostgreSQL/Dapr and applicable browser/privacy/regression suites.
Docker is available; shared DEV data and credentials must not be touched.

## Questions for independent engineering review

Challenge whether trusted eligibility/origin associations and existing deletion
barriers can safely express feedback learning without a new memory system;
whether current purge and derived-output dependencies suffice for research;
where static generation checks alone fail concurrent source/rights revocation;
whether proposed-only owner routing truthfully meets S35; and whether separate
learning review requires a new opt-in version while preserving historical learner
behavior. Do not infer completion from this design.
