# Phase 5 — Periodic Reflective Learning implementation report

## Implementation

The existing KnowledgeLearningAgent and ModelPort now handle both immediate and
reflective learning. Immediate prompt v0.7 and response schema v0.2 are unchanged.
Reflection uses a separate versioned prompt, authorized source attribution, known
source occurrence dates (nullable for legacy evidence), and a frozen processing
time. The same mapper, integrated review and platform ID allocation enforce
CREATE, REFINE, MERGE, SPLIT, RETIRE and NO_CHANGE. No critic, privacy model,
framework, operation-specific schema or deterministic semantic classifier was added.

PostgresReflection reserves reference-only StartRequests before Runtime admission.
An interrupted admission reuses the exact reservation. One owner reservation and
a per-owner semantic lock prevent overlapping reflective work. The existing
Runtime executes and recovers it; failed batches require review rather than an
automatic paid retry. Dispatcher authorization and restore reconciliation run
before reservation/admission. Existing commit-time controls, ownership, evidence
admission, narrative versions and generation fencing remain authoritative.

Selection is incremental, oldest admitted evidence first, bounded to 20 excerpts
and 32,000 excerpt bytes by default. Owner-serialized admission sequence numbers
avoid skipping evidence from a transaction that started earlier but committed
later. Checkpoints use opaque `reflection-v1:<sequence>` references; unknown legacy
cursors fail closed and require explicit migration. Checkpoint advancement checks
the deletion generation, including rejected and NO_CHANGE results. No new eligible
evidence means zero LLM calls; repeated eligible content may need one semantic call
to establish NO_CHANGE. Daily opportunities are provisional, with an optional
evidence-triggered early opportunity.

ReflectionDispatcher.sweep is an opt-in callback for an existing host reconciler;
it pages at most 100 owners per invocation. This change creates no timer or service
and does not enable production reflection. The deploying host must invoke the
callback and route requests to the existing learning Runtime under approved
privacy/deployment controls. Per-run resource limits do not authorize deployment
spend. Runtime versions include both prompt versions to prevent silent replay
under a changed prompt.

## Real-model evidence and limitations

The frozen eight-case synthetic DEV sample is
`evals/user-understanding/phase5-dev-v0.1.json`. Results, exact prompt/schema/sample
snapshots and token/cost ledgers are under `evidence/phase5-dev-v0.*`.
Seven calls consumed 14,085 input and 1,011 output tokens, calculated at
USD 0.0072516 using standard USD 0.40/M input and USD 1.60/M output pricing
without cache discounts. The fresh USD 0.10 ceiling and eleven-call limit remain
enforced. No automatic retries, grader calls or ambiguous billable calls occurred.
Calls use gpt-4.1-mini-2025-04-14, no automatic retries or graders, one invocation
per attempted case, and manual Codex output review. Human adjudication is pending.

Initial stable-pattern output overstated a usual practice as a preference and
dropped qualifiers; review stopped the run. Prompt v0.2 preserved practice,
frequency and unfamiliar-topic scope, and task-only repetition returned NO_CHANGE.
The contradiction case twice returned PASS with meaning_preserved=false; the agent
rejected it without persisting model prose. Prompt v0.4 clarified that supported
updates to obsolete certainty preserve meaning; the targeted contradiction retest
faithfully refined the old general preference into contextual uncertainty.

The next case returned NO_CHANGE for an explicitly ended temporary goal. The run
stopped. Reflective prompt v0.5 clarifies lifecycle applicability independently of
whether the old prose already included the endpoint. This revision is currently
unverified against the provider. Remaining stale/unchanged/privacy and immediate
regression cases are pending. Phase 5 semantic acceptance is therefore not yet met.
Earlier passes span prompt versions and are not proof that all cases pass under
the final prompt. Rejected prose was deliberately not retained and must not be
reconstructed from categorical review failures.

## Verification

Local checks: Ruff lint/format and mypy pass. Full offline suite: 624 passed,
94 skipped (real PostgreSQL/Dapr require explicit enablement). Combined unit and
new real PostgreSQL reflection checks: 520 passed, including admission replay,
owner isolation, concurrent reservations, empty-batch zero calls, consent/deletion
during evaluation, stale checkpoint rejection and late-commit cursor selection.
Fixed ModelPort results in these tests verify infrastructure, not semantic quality.
Two existing Dapr crash/recovery cases now also exercise reflective model mode;
full CI passed all seven jobs on implementation HEAD
`156616a310a5b90261aad1adb69442bd652c13d9`:
[run 37757824172](https://github.com/suyog19/personalized-information-brief/actions/runs/37757824172).
Both Python 3.11/3.14 full suites had 624 passed / 94 skipped; both real
PostgreSQL/Dapr suites had 187 passed; unit checks had 513 passed and browser
checks had 5 passed. Python lint, formatting, typing, corpus inspection, package
build, web tests and web build passed. Subsequent evidence/documentation-only
commits do not change the tested implementation.

## Remaining gates

Complete targeted semantic evidence within explicit call/spending authorization;
obtain human output adjudication; review migration
and host composition before production enablement. No HOLDOUT inspection or broad
semantic evaluation was performed. The PR remains open and draft, unmerged.
