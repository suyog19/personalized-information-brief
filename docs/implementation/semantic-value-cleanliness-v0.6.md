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

The frozen canonical corpus/rubric/result schema and HOLDOUT remain untouched.
The additive supplement freezes six Development and six Validation cases spanning
tentative confirmation, correction, geography, cadence, rejection and replacement
across unrelated domains. Validation requires all cases with three trials.
Grader v0.5 and an additive rubric policy assign representation failure to whole
fidelity and actual review catch opportunities, independently of meaning coverage,
authority and provenance. Representation-only defects do not manufacture hard
meaning violations. Human calibration is not claimed.

The evaluator compares archived v0.5 instructions against the candidate, uses the
unchanged production schemas and semantic loop, and injects initial contaminated
candidates only to exercise real-model review/repair. Ten field categories and a
clean world-status control are planned. A shared quota guard cancels pending work
on provider refusal; evidence reuse requires unchanged relevant semantics, model,
grading expectations and baseline instructions. Reusing an archived baseline is
allowed after current-role-only changes, since those prompts never enter baseline
calls. Provider-failed observations are repeated only in a new evaluation attempt;
their original artifacts remain available.

## Verification status: incomplete

Deterministic verification: 513 tests passed, 54 infrastructure tests skipped for
absent PostgreSQL/Dapr test configuration; lint, formatting, strict typing and
wheel/sdist build passed. Local tests verify quota refusal and an explicit call cap stop subsequent
provider calls, and that the evaluator defaults to offline planning. These checks are plumbing/boundary evidence, not semantic quality.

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
  lifecycle-basis clarification; the final full ten-field run remains pending.

The provider reported `credit_balance_exhausted` twice, including after credit
replenishment. The PR must remain a draft and issue #29 must remain open until
complete corrected Development, three-trial Validation, and all review probes
establish acceptance without material regressions. Do not tune to Validation.

The user instructed that no further model calls be made. The remaining work in this
task is completed through local verification and a reviewable draft PR; semantic
acceptance criterion #7 remains unproven rather than waived or reported as passing.
The evaluation runner now defaults to an offline plan (zero provider calls).
Future paid execution, outside this authorization, requires an explicit execution
flag and a hard provider-call cap. No additional paid runs were made after this
instruction. Original interrupted evidence remains distinguishable from the corrected
candidate; duplicate reused baseline results are referenced instead of repeated.
