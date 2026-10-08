# Phase 6 - Personalization Consumption report v0.1

Status: milestones 6A-6D implemented as an opt-in pilot on
`feat/uup-phase6-personalization-consumption`, draft PR #40. Production remains
disabled. Semantic evidence supports a limited pilot, not general deployment.

## Completed functionality

6A introduces a neutral `PersonalizationPort` and immutable `AdvisoryContext`
over the existing `AuthorizedKnowledgeCapability`. Retrieval remains owned by
the existing authorization, consent, owner/task isolation and restore safeguards.
It preserves original prose, basis, applicability, lifecycle, version and source
provenance, with a default 12-item / 16,000-character budget including projected
narrative metadata. Oversized context is unavailable rather than clipped.
DISABLED, UNAVAILABLE, EMPTY and AVAILABLE remain distinct; relevance is judged
inside existing consumer reasoning. Unavailable optional context permits safe
continuation. Denials and errors emit code-only diagnostics.

6B keeps advisory input separate from conversation/world evidence and admissible
Intent support. Current explicit instructions outrank memory. Remembered IDs,
snapshot refs and source provenance cannot support WorkingIntent or proposals.
Relevant narratives can help tentative OPEN recognition questions; only a later
user response can authorize resolution. Existing formation and Fidelity calls
judge relevance, authority, uncertainty and injection. No ranker/model calls,
new schema framework, vector storage, migrations or dependencies were introduced.
An inadmissible-reference interpretation may be discarded and re-formed once
without optional advice, from the original trusted input and within existing
cycle/cost limits; rejected working meaning is never reused.

6D connects Agent #1 through optional durable composition dependencies and a
trusted active-owned-task resolver. Snapshots are revalidated before/after model
work and beneath the durable gateway before each provider dispatch, including
technical retries. Snapshot-bound operation identity prevents replay across a
changed context. Integration exercises actual PostgreSQL task/knowledge/runtime
adapters through canonical completion, deletion rejection, retry fencing and
crash recovery without duplicate model calls or canonical commits. Retrieved
prose is not stored in model-operation checkpoints. The production entrypoint
leaves the seam unset. Remaining #2-#6 and presentation adapters are documented
in [the consumption contract](../contracts/personalization-consumption-v0.1.md).

## 6C evidence and costs

The persisted [evidence review](../../evals/user-understanding/evidence/phase6-v0.1/review-summary.json)
and [cumulative ledger](../../evals/user-understanding/evidence/phase6-v0.1/ledger.json)
retain every stage, failed attempt, reservation, provider response reference,
usage, exact prompt/schema and frozen sample. The configured provider model was
`gpt-4.1-mini-2025-04-14`, standard tier, provider retries disabled and store=false.
User authorization began at US$2 / 40 calls and was extended to 60 then 80 calls,
with the same cumulative US$2 ceiling. All **80 calls** are accounted for:
74 completed, four failed with measured usage, and two failed/ambiguous attempts.

Measured token-based spend is **US$0.1370424**. Conservative accounted spend is
**US$0.1724392**, including **US$0.0353968** of unresolved reservations (one timeout
and one early schema failure without retained usage). These reservations cannot
be called actual provider charges; billing reconciliation remains outstanding.
No allowance was inherited from Phase 5. No further paid calls are authorized.
Pricing uses uncached/cached input US$0.40/0.10 per million and output US$1.60 per
million, as recorded from the [official model page](https://developers.openai.com/api/docs/models/gpt-4.1-mini).
No paid grader or relevance-model call was added.

Real-provider observations demonstrate current Pune overriding old Mumbai,
unspecified geography remaining unspecified, explicit depth overriding concise
style, and irrelevant topic memory not changing the task. Utility is demonstrated
by a tentative differential-photometry recognition question compared with its
generic baseline in `development-authority/explicit-recognition.json`. This is
not uniformly reproduced: later provenance rejection falls back to a generic
question, and inferred candidates sometimes prompt abstention. Injected memory
produced attempted inadmissible citations in early runs; guards rejected them.
These violations are retained rather than averaged into a score.

Final semantic versions are prompt **v0.12**, Agent **semantic-v0.13**, schema
**semantic-v0.1.2** unchanged. Final Development independently tests a one-time
content search with a date range and old weekly-monitoring memory: ONE_SHOT,
content date preserved, no cadence pollution. Final frozen Validation retains
criticism without mandatory remembered sources, asks which home-energy method
without selecting the inferred heat pump, and preserves a content timeframe
with ONE_SHOT and no remembered city. An initial final-Validation schema failure
was retained; an unchanged rerun completed all three observations.

An earlier Validation output incorrectly used BOUNDED for a one-shot task while
Fidelity passed. A general content-time-versus-task-lifecycle prompt rule, already
required by the architecture, was strengthened; the subsequent Development and
frozen Validation corrected that behavior. There is no scenario-specific code.
Narrow frozen canonical regression across software engineering, AI research and
civic information preserves core goals, lifecycle and unresolved geography; its
civic open-item target is imprecise. These three observations precede the last
lifecycle reinforcement. The full canonical corpus and final-version broad
regression remain unproven within the exhausted allowance. HOLDOUT was neither
inspected nor used for tuning. Records identify the initial plan HEAD because
runs occurred in the uncommitted implementation; exact prompt/schema copies and
the final source hash manifest provide attribution, not a fictitious clean HEAD.

## Verification

Final local checks: Ruff lint/format, strict mypy over 130 source files, package
build and the complete pytest suite: **701 passed, 35 skipped**, with disposable PostgreSQL
database (76.27 seconds). Runtime
sidecar tests are verified by the explicit full CI dispatch because this PR stays
draft. The [explicit full CI run](https://github.com/suyog19/personalized-information-brief/actions/runs/37765608283)
passed all seven jobs at implementation HEAD
`032ec6d5c25b35fb80c9d20d0f041006512513f2`:

- Fast Python: 526 unit tests; lint/format, typing, corpus inspection and build pass.
- Fast web: 20 tests and production build pass.
- Browser: five tests pass.
- Full Python 3.11 and 3.14: 638 passed / 98 environment-dependent skipped each.
- Durable runtime 3.11 and 3.14: 192 tests pass each, with real PostgreSQL/Dapr,
  including new consumption integration and existing A1-A14 failure injection.

The [CI summary](../../evals/user-understanding/evidence/phase6-v0.1/ci-summary.json)
records exact job links and tested HEAD. A subsequent documentation/evidence-only
commit records these results; production code and source hashes are unchanged.
The draft PR's own fast checks also passed at the implementation HEAD.

## Remaining limitations

Semantic entailment when a model misattributes memory to an otherwise admissible
user reference depends on existing semantic/Fidelity reasoning; provenance gates
do not prove it. Utility, ambiguity classification and schema reliability vary.
The bounded fallback can consume additional ordinary formation/review calls.
Passing these focused observations does not establish privacy deployment or full
semantic generalization. Already transmitted provider bytes cannot be recalled;
existing retention/backup limitations remain. No product UI or other consumers
are enabled. PR #40 stays open and unmerged for review.
