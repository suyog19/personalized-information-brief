# Bounded semantic value narration gate

Issue #29 freezes IF-DEV-101..106 and IF-VAL-101..106, one trial each.
[bounded-plan.json](bounded-plan.json) freezes eight canonical Development
regressions and four probes: subject, cadence, source requirement, lifecycle basis.
One clean confirmed-safety-recall control gives 25 total units. No HOLDOUT is
materialized, executed or used for tuning. Canonical corpus/contracts are unchanged.

Run .venv/Scripts/python.exe -m scripts.run_semantic_cleanliness for the offline
plan (zero provider calls). Only --execute --max-provider-calls N --output DIRECTORY
permits paid execution. N must be 1..93. Model is pinned to gpt-6-sol, output is
capped at 4096 tokens, and each explicit request body is capped at 32768 UTF-8 bytes.
The [estimate](../../../docs/implementation/issue-29-bounded-gate.md) must be approved
before any paid calls. No paid semantic graders are invoked.

One invocation captures one case and pauses for manual review. Copy its generated
CASE.review-template.json to CASE.review.json and record the reviewer, artifact
digest, PASS/FAIL/REVIEW_REQUIRED conclusion, all seven checks and evidence notes.
Only complete PASS advances using the same command/output directory. Inapplicable
checks receive PASS with an explanation. Review semantic values, meaning,
authority/provenance, strength/polarity, unresolved meaning, unnecessary new
clarification and real-model Fidelity/repair. Automatic structural observations
are not semantic acceptance.

The persistent ledger counts attempted calls before sending; restart never grants
a new budget. No automatic retry, parallel execution, baseline replay, paid
grading, full canonical Development, broad Validation or ten-field matrix exists
in this runner. Failed/pending reviews, provider refusal, incomplete evidence,
changed HEAD/plan/budget and oversized requests stop execution. Validation is last;
stop/report any material regression and do not tune or rerun against it.
Existing broad-run artifacts are historical diagnostics only.
