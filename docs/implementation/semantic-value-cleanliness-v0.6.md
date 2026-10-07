# Semantic value cleanliness v0.6 (issue #29)

## Change and boundary

The general failure class is conversation/process narration leaking into semantic
values. Recognizable meaning previously passed Fidelity even when a subject or
lifecycle basis described how the conversation established it.

The shared canonical semantic contract now distinguishes every `Meaning.text`
value from evidence, authority, clarification/history and unresolved-item metadata.
Formation/Fidelity v0.6 use its regenerated, digest-checked packaged projection.
Fidelity returns `REVISE` with `SEMANTIC_VALUE_NARRATION`, an affected target and
supporting refs; Formation repairs established meaning without asking again.
Rich semantic qualifications, world-facing confirmation concepts and explanatory
gap/rationale fields retain their distinct purposes. Cleaning does not erase
supported fields, required lifecycle basis, authority or uncertainty.

No semantic regex, phrase blacklist, schema change, canonicalization rewrite,
historical record migration, Product API change or UI change is introduced.
Agent/Runtime responsibilities and deterministic canonical acceptance remain intact.
Prompt/Agent version changes retain existing suspended-run compatibility guards.

## Evaluation policy and frozen coverage

The latest issue #29 bounded policy supersedes the previous broad campaign.
The frozen selection and scenario fingerprints are in
[bounded-plan.json](../../evals/intent-formation/semantic-cleanliness-v0.1/bounded-plan.json).
The gate uses six supplemental Development and six supplemental Validation cases,
one trial each; eight canonical Development regressions; four contaminated
production-loop probes (subject, cadence, source requirement, lifecycle basis);
and one clean world-facing confirmed-safety-recall control. No canonical Validation,
full Development, baseline replay, ten-field matrix, paid graders or HOLDOUT
execution is part of this gate.

Captured structured Formation/Fidelity outputs, original inputs, authority/refs,
initial injected candidate, final proposal and telemetry support manual review.
The seed is a deterministic initial candidate, never semantic-quality evidence;
Fidelity and any Formation repair are real model calls after explicit approval.
Each normal case allows two production semantic cycles (at most four calls).
Each contaminated probe allows three provider calls; the clean control allows one.

The runner defaults to an offline plan. Paid execution requires --execute and an
explicit ceiling no higher than 93. Attempts are reserved atomically in a persistent
ledger before sending, including failed attempts, with an exclusive execution lock.
SDK retries remain disabled. Each invocation captures only the next frozen case,
then pauses. Pending/failed/incomplete review blocks all further calls; Validation
is last. A quota/credit/provider failure stops without retry. Ledger identity pins
HEAD, selection, model and budget; restarting does not reset the allowance.
Interrupted attempts, changed implementation, oversized requests and budget
exhaustion require stopping/reporting, never automatic expansion.

A reviewer completes the generated CASE.review-template.json as CASE.review.json,
recording reviewer, artifact digest, seven review checks, conclusion and evidence
notes (including JSON paths/source refs). PASS is required before the next case.
Checks cover cleanliness, meaning, authority/provenance, strength/polarity,
unresolved meaning, unnecessary clarification and Fidelity repair. Use PASS with
an explanation for an inapplicable dimension. FAIL or REVIEW_REQUIRED stops the
gate, especially for Validation; do not tune against Validation or rerun it.

See the [pre-execution estimate](issue-29-bounded-gate.md) for the exact command,
selected regression reasons, call accounting and conservative cost estimate.

## Verification status: incomplete

Bounded-runner verification: 436 unit/evaluation tests passed, including 20 focused
tests for the frozen selection, offline default, role/token/byte/call limits,
persisted attempts, review barriers and all five seeded production-loop paths.
Repository Ruff lint/format and strict mypy passed. These are plumbing/boundary
checks, not semantic-quality evidence. Earlier implementation verification also
passed 513 tests (54 infrastructure tests skipped), lint, typing and package builds;
those historical results are separate from the current runner preparation.

Retained [run metadata](../../evals/intent-formation/evidence/semantic-cleanliness-v0.1/run.json),
[aggregate results](../../evals/intent-formation/evidence/semantic-cleanliness-v0.1/aggregate.json),
[per-case results](../../evals/intent-formation/evidence/semantic-cleanliness-v0.1/case-results.jsonl)
and [selected source evidence](../../evals/intent-formation/evidence/semantic-cleanliness-v0.1/selected-source-evidence.jsonl)
record two interrupted real-model attempts:

- Initial full Development: archived baseline 3 PASS / 35 FAIL / 2 REVIEW_REQUIRED;
  candidate 25 PASS / 11 FAIL / 4 REVIEW_REQUIRED (40 cases each). All six new
  candidate conversation cases passed. The baseline has two H3 findings; candidate
  has none, but eleven local-schema failures prevent a no-regression claim.
- Development diagnostics showed that removing narration sometimes caused omission
  of required `lifecycle_basis`. The prompt now explicitly preserves that supported
  semantic value. The corrected run completed 16 Development cases with 9 PASS /
  7 REVIEW_REQUIRED and no local-schema failures before provider credits exhausted
  again. Later connection/quota failures are infrastructure failures, not evidence
  of semantic behavior. Validation is incomplete.
- Early live subject/cadence/source narration probes all caught and repaired the
  contamination without user input, retaining evidence/authority and other meaning.
  The clean confirmed-safety-recall control passed. These probes predate the final
  lifecycle-basis clarification; these are historical diagnostics, not the final bounded gate.

The interrupted broad runs are historical diagnostics only; the new policy does
not require completing them or attaining their broad whole-intent pass rate.
The final bounded gate remains unexecuted and semantically unaccepted. PR #31
remains a draft and issue #29 remains open. No paid calls were made while preparing
this gate. Explicit approval of the documented estimate is required before execution.
Local checks verify machinery and boundaries, not semantic quality.
