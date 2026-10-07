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

The final closure gate at the bottom of issue #29 supersedes the earlier bounded
plan. Reuse the existing six successful supplemental Development cases, three
narration repair probes and clean control. Execute only IF-DEV-101 (sports),
IF-VAL-101 (environment) and the lifecycle-basis narration repair probe against the
unchanged final candidate. Each is one trial. No optional clean control is planned.

[closure-plan.json](../../evals/intent-formation/semantic-cleanliness-v0.1/closure-plan.json)
freezes selection/hashes. The runner has no canonical corpus or regression route,
and no paid graders/baseline/multi-trial/four-probe/ten-field/HOLDOUT execution.
The old 25-unit manifest/report are historical planning artifacts, not executable
requirements. The [closure estimate](issue-29-final-closure.md) specifies the seven
call maximum and USD 2.00 total additional limit.

Each invocation captures one case and pauses for manual review. SDK retries are
disabled. Failed/pending/incomplete review and provider refusal stop the run without
retry or expansion. Validation is last and cannot be used for prompt tuning.
The ledger reserves calls and USD 0.15 each before sending, keeps allowance across
restarts, and pins selection, HEAD and budget under an exclusive execution lock.
Provider requests explicitly select standard pricing; production configuration
defaults stay unchanged. Raw provider usage/cache-write/cache-hit/tier metadata
is retained in adapter-boundary evidence, without changing PII model contracts.

Manual review records reviewer, artifact hash, seven required checks, source refs
and conclusions. No semantic cleaning, blacklist or deterministic narration
acceptance test is added. Initial contaminated candidates are local fixtures;
Fidelity detection, Formation repair and final Fidelity PASS require real calls.

## Final closure result

All three mandatory fresh checks passed manual structured-output review:
IF-DEV-101 (cricket confirmation), lifecycle-basis narration detection/repair,
and IF-VAL-101 (native-bee confirmation). Each used one trial on the unchanged
Formation/Fidelity v0.6 candidate; Validation was not tuned against or repeated.

[Final captured evidence and manual reviews](../../evals/intent-formation/evidence/semantic-cleanliness-v0.1/final-closure/summary.json)
records exactly seven additional provider calls: two initial Formation, one
Formation repair and four Fidelity. Exact token-priced additional cost is
**USD 0.0431991**, calculated with Decimal from provider usage, including cache
write premiums/hit discounts at verified standard rates. This excludes any
unexposed provider invoice/tax adjustment; it is not a claim of invoice access.
The USD 2.00 allowance was respected; seven USD 0.15 reservations totaled USD 1.05.
No optional clean control, new graders, baseline, regression sample, broad run,
retry or HOLDOUT access occurred. Existing clean-control evidence was reused.

The lifecycle probe's initial Fidelity returned REVISE with
SEMANTIC_VALUE_NARRATION at working_intent.lifecycle_basis.text. Formation produced
'Monitor recalls through December.' and final Fidelity passed revision 2.
BOUNDED lifecycle, December end, weekly email, Utrecht, required official sources,
conditional allowed battery recalls, CURRENT_USER and turn:current refs remained
intact. No user clarification was requested; legitimate confirmed-safety-recall
meaning remained present.

Local deterministic verification: 526 passed, 54 PostgreSQL/Dapr infrastructure
tests skipped for absent local configuration; repository Ruff lint/format and strict
mypy passed. The subsequent no-rerun guard adds one local deterministic test.
Final-head CI is tracked on PR #31; acceptance requires it green. The runner
refuses fresh paid execution once the committed final evidence exists and rejects
alternative output directories that would reset the approved budget.

Under the latest issue's final closure policy, existing paid evidence plus these
three fresh PASS results establishes the required semantic evidence; no material
regression was observed in the permitted checks. Semantic coverage remains small
and manual review is not statistical quality estimation. Historical broader issues
are not claimed fixed. Architecture, canonicalization and schemas remain unchanged.
The PR must remain unmerged and issue #29 open for user review.

## Historical evidence (reused, not rerun)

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

The interrupted broad runs remain historical diagnostics only. The final closure
policy does not require completing them or attaining their broad whole-intent pass
rate. Their already-paid evidence is reused with the final checks above; no further
paid execution is permitted without new authorization.
