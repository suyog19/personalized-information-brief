# Prepared PR: RES-05 sufficiency reasoning and bounded model execution

Base: `sj-integrated@bd3eae09e728b10832b80cca9685f48920c3571e`.
Head branch: `feat/platform-model-capacity-diagnostics`.
**Engineering integration only. RES-05 remains Partial.**
No PR has been opened: opening even a draft triggers unapproved hosted jobs.

## Summary

Research Agent v0.10 and independent sufficiency reviewer supplement v0.5 improve
requirement coverage, exact claim/citation support, missing versus absent/measured-zero
information, useful continuation and justified stopping, contradictions and source
independence. Structured independent judgments veto materially incomplete or unsupported
proposals despite ACCEPT labels. Reviews bind actual investigation context/history
and exact parent versus admitted child scope. Qualification and citation guards remain.
The approved 12 behaviors and 24 cases retain traceability and explicit semantic gaps.

Platform capacity v0.1 gives schema-owned operations appropriate hard output/input
ceilings while requesting concise, complete answers. Run-wide financial/token/call
limits remain independent. Whole-activity admission conservatively prices enforced
role maxima, including privacy/review/handoff/recovery, in the existing sole ledger.
Incomplete responses retain safe completion/usage/identity/timing diagnostics across
scoped-client closure, Runtime persistence, telemetry and financial receipts; they
remain unusable, with uncertain reservations held and no ambiguous retries.

Lock acquisition now has one configurable monotonic deadline across in-process and
OS contention (default 300 s). `PIB_MODEL_LOCK_TIMEOUT_SECONDS` configures the funded
Runtime entry point; constructor overrides support existing compositions. Timeout
and permanent lock failures are explicit, non-retryable resource errors, before any
local financial reservation/provider dispatch. Cancellation closes only owned handles;
long-running holders are not expired or unlocked by waiters.

## Verification on the combined branch

- `.venv-ci/Scripts/python.exe -m pytest tests/unit tests/evaluation -q`:
  **2,167 passed, 5 skipped**, 91.74 s. Windows skips are native Linux ACL/lifecycle,
  POSIX descriptor ownership/rename/FIFO checks. Two existing fixture serializer warnings.
- Lock-specific Windows checks: `python -m pytest tests/unit/test_local_model_lock.py -q`:
  **13 passed**, 3.29 s (includes two interruption tests added after broad collection).
- Linux/real PostgreSQL: `python -m pytest tests/integration/test_model_capacity_runtime.py tests/integration/test_postgres_runtime.py tests/unit/test_local_model_lock.py -q -p no:cacheprovider`:
  **38 passed**, 21.70 s, including the initial 11 native lock tests. The complete final
  lock file additionally passed **13/13 on Linux**, 3.28 s, with the lock-only command.
- PostgreSQL/native Dapr: `python -m pytest tests/runtime/test_integrated_research_workflow.py -q -p no:cacheprovider`:
  **4 passed**, 87.07 s. Actual plumbing, scripted semantic decisions, not DEV acceptance.
- Focused-child PostgreSQL: `python -m pytest tests/integration/test_focused_investigations.py -q -p no:cacheprovider`:
  **7 passed**, 120.01 s. Scope, inherited constraints, independent review, permitted
  delivery and parent-authority fences; synthetic semantics and no real model calls.
- `npm test -- --run`: **134 passed / 10 files**, 26.02 s;
  `npm run build`: TypeScript and Vite PASS (Vite 2.63 s).
- Whole-repository `python -m ruff check .`, `ruff format --check .` (1,243 files),
  `python -m mypy` (232 source files): PASS.
- `python scripts/quality/traceability.py --format json`,
  `python scripts/check_onboarding_readiness.py`, Development corpus structural
  inspection (34 scenarios), CI scope inspection and Git diff checks: PASS.

The first broad Python run (2,161 passed, 5 failed, 5 skipped; 92.32 s) had five
stale current-source drift assertions in C5
historical-study checks. Their explicit drift lists now include the four capacity
files. Frozen manifests, semantic expectations, hashes and actual paid-entry drift
refusals remain unchanged; 106 focused checks passed before the broad rerun.
All 34 retained private evidence/closed-campaign hashes match the published acceptance
receipt. Unrelated Atlas edits and the local owner-review ZIP remain excluded.

## Preserved boundaries and remaining limitations

Canonical intent/owner/version authority, source rights, original evidence, IAM,
Task Privacy v0.2, independent publication vetoes, World Knowledge, Cluster 4
quarantine and Cluster 6 child boundaries remain in force. No new migrations,
dependencies, orchestration framework or provider integration. No workbook change.
Legacy snapshots/ledger proofs retain their original serialized behavior. Profiles
are opt-in for fresh authorized configuration; profile-aware continuation fails
closed because existing frozen continuation proofs use uniform gross prices.

Prior real-model evidence is retained as history, including failures and the
legitimate contradiction objection; it is not regraded by these engineering passes.
[Final Validation](res05-final-validation.md) records eight fresh component controls;
this is no general reliability estimate or complete product acceptance.
[Actual product attempt](res05-product-acceptance.md) stopped at an incomplete parent
review, with no published brief and no executed child investigation. Its stopped
campaign retains USD 0.089866 unknown reviewer exposure (USD 0.141880 aggregate
conservative exposure). These are historical estimates, not a new authorization or
settlement. No retry, release or historical financial record was changed.
Actual successful parent/child publication and owner browser acceptance remain
unverified. No paid model run, full hosted suite or browser acceptance was repeated.

## Hosted checks and review before merge

`ci_scope.py` selects FAST Python, FAST web and INTEGRATION, not FULL. A ready PR
starts Foundation scope, both FAST jobs, durable-runtime/browser, eight-user TEST
cohort/browser, Foundation gate, plus onboarding repository integrity. The onboarding
job also runs for drafts, and Foundation scope/gate run for drafts; opening a draft
is not a cost-avoidance path. No workflow modification or dispatch is proposed.

Planning estimate for one ready revision: **20-30 rounded Linux runner-minutes,
USD 0.12-0.18** at the published standard Linux USD 0.006/minute rate. Existing job
timeouts total 55 minutes; a **60 runner-minute / USD 0.36** planning allowance adds
rounding/startup margin, excluding storage, retries and account-specific included
minutes. This is an estimate, not an approved budget or billing guarantee.
[GitHub pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing).
Separate owner hosted-execution/cost authorization is required before PR creation.

Require latest-head Foundation and onboarding success and independent cross-boundary
review across the five existing lanes: Research Intelligence; Evidence/Independent
Evaluation; Ongoing Fulfilment; Relevance/Personalization; Product/Platform. No merge
or change to main is authorized. Roll back via a reviewed revert, preserving immutable
campaign history; existing durable runs must retain exact version compatibility.

## Disposition

**READY FOR INTEGRATION PR**, subject to hosted-CI cost authorization before opening,
latest-head required checks and independent review before any merge. No unresolved
Critical/Major engineering issue was found in this verification. Functional readiness
remains Partial for the explicit real-model/product gaps above.
The final corrective commit and remote branch identity are reported with delivery;
this description intentionally does not embed its own commit SHA.
