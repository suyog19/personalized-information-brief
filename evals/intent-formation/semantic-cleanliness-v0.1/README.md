# Final semantic value narration closure gate

The final closure gate in issue #29 supersedes the earlier 25-unit plan.
[closure-plan.json](closure-plan.json) freezes IF-DEV-101, IF-VAL-101 (different
domains), and one lifecycle_basis narration probe. One trial each; seven provider
calls maximum. Reuse existing paid evidence; no other fresh checks or graders.
The optional clean control is skipped. HOLDOUT is never materialized or executed.

Run .venv/Scripts/python.exe -m scripts.run_semantic_cleanliness for an offline
plan. Paid execution requires --execute --max-provider-calls 7 --output DIRECTORY.
The model stays gpt-6-sol. Standard pricing is explicitly selected, output capped
at 4096 tokens, full request body capped at 32768 bytes, and each attempted call
reserves USD 0.15 before sending (total allowance USD 1.05, hard budget USD 2.00).
See the [estimate](../../../docs/implementation/issue-29-final-closure.md).

One invocation captures one case and pauses. Complete CASE.review-template.json
as CASE.review.json with reviewer, artifact digest, seven checks, conclusion and
source-referenced notes. Only PASS advances. FAIL/REVIEW_REQUIRED/incomplete
evidence stops execution. Validation is last; do not tune or rerun against it.
The persistent ledger and exclusive lock prevent restarts/concurrency from
resetting budget. SDK retries are disabled. No provider refusal is retried.
Historical broad-run evidence and bounded-plan.json are preserved, not executed.
