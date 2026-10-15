# Cluster 2 accepted-plan lifecycle correction

Status: locally verified correction; not deployed to normal DEV, pushed, or functionally accepted.
Base: integrated PR #84 (`3e3e16b6a55a38b03bd7cf4905f4dee796f0bd45`) plus the
preserved local acceptance-preparation commits through `4550692`. The unrelated
provider-atlas working-tree change is excluded. The migration-health correction
`864b5b9` remains in local history.

## Root cause and correction

Migration 0020's monitoring pause fence correctly revokes unpublished scheduled
Runtime runs, including a completed feasibility/planning execution. Research
retention then correctly removes the revoked run's events, model operations and
working state. The schedule previously kept only a reference/fingerprint into
those events and resume did not require a usable plan. This conflated execution
history with accepted application authority.

`AcceptedFulfilmentPlan` now persists immutable, owner-scoped execution controls:
canonical/edit/schedule identity, recurrence, approved capability identifiers,
programme and researcher-version fingerprints, proposal digest, basis references,
planning run identity and bounded validity. It stores no strategy, explanations,
limitations, source passages, observations or brief prose. CanonicalIntent remains
the source of user meaning. The Research Agent, planner prompts, independent
evaluation and Cluster 1 publication authority are unchanged.

The repository atomically adopts this metadata from a live, completed, feasible
planning execution of the matching schedule generation. Pause may still revoke
and purge planning execution history; the independently accepted metadata remains
usable within its own authority. Resume and dispatch validate the metadata,
digest, canonical lineage, current programme, versions, permissions and expiry.
Missing, revoked, expired or corrupt authority fails closed. No paid reassessment
is initiated to repair a missing accepted plan.

Append-only migration 0021 adds immutable plan storage and activation, dispatch
and publication guards. Intent edits/removal and schedule expiry/supersession
revoke accepted authority; existing unfinished-work cancellation and Runtime
fences remain intact. The application role cannot update/delete accepted plans.
Legacy active schedules without accepted metadata become blocked via the existing
pause fence. Previously paused schedules retain their lifecycle state, but cannot
resume without valid accepted authority. No purged proposal is reconstructed.

The Workbench distinguishes accepted execution metadata from retained planning
history. A fixture exposed a separate generic privacy false positive: plural
`review_refs` contained typed operation identities but was scanned as narrative
card data. It now receives the same identity treatment as singular `review_ref`;
literal card/credential prose remains rejected. No scenario identifier or model
answer is special-cased.

## Unpaid verification

- Python FAST: 1,048 tests passed; Ruff, format and mypy passed; Development corpus
  inspection only (34 scenarios). Two existing Pydantic serialization warnings.
- Web FAST: 120 tests, TypeScript and production build passed.
- Browser: five mocked-IAM/API monitoring/Workbench layout journeys passed.
- Real PostgreSQL/Dapr focused lifecycle suite: 21 tests passed; final local receipt
  `.git/cluster2-plan-lifecycle-final.log`. Covers pause, actual retention purge,
  resume, another scheduler-triggered occurrence, historical review and Cluster 1
  publication; removal, intent edit and expiry; invalid resume, owner isolation,
  immutable storage, trigger attachment restrictions and additive upgrade.
- Compatibility: 40 tests passed across on-demand research storage/workflow,
  historical context, final briefs and security-definer trigger restrictions.
- Onboarding readiness and whitespace checks passed. Earlier failed local test
  receipts remain preserved; fixture/API/expectation corrections are reflected in
  the final receipts. No FULL, hosted CI, fresh-clone or paid semantic run occurred.

Commands: `.venv-ci/Scripts/python.exe scripts/verify.py fast --part python` and
`--part web`; Playwright `monitoring.spec.ts workbench.spec.ts`; container Python
3.11 `pytest tests/integration/test_recurring_fulfilment.py
tests/integration/test_accepted_fulfilment_plans.py
tests/runtime/test_recurring_fulfilment_workflow.py -q -p no:cacheprovider`;
compatibility `pytest` on `test_integrated_research_storage.py`,
`test_research_history_context.py`, `test_final_briefs.py`,
`test_integrated_research_workflow.py` and the security-definer attachment test.

PostgreSQL/Dapr tests used disposable databases, real retention code and synthetic
model/IAM adapters. They prove lifecycle/control behavior, not corrected real-model
or real-IAM acceptance. The migration/security/shared-contract change still needs
independent cross-boundary review across the existing five review lanes.

## Preservation and current DEV state

All 233 indexed original study/acceptance evidence files and both original local
ledger hashes remain unchanged. Read-only comparison confirms unchanged original
tracking records, 109 financial operation rows, three programme declarations and
zero occurrences. The two original needs remain BLOCKED, with unchanged cadence,
plan pointers and lifecycle state. The old running DEV reconciler changed only
their reason text from the specific budget message to its generic safe-failure
message, plus update timestamps. This was observed, not overwritten or represented
as exact byte-for-byte schedule equality.

No new model/provider calls, budget admissions/releases, normal DEV migrations,
image restarts, investigation starts, pushes, hosted CI or merges occurred.
Existing accounting remains separate: six earlier demonstration calls,
US$0.153094 conservatively accounted; US$0.105736 original unresolved reservation;
US$0.258830 combined exposure. The earlier 53-call Development study remains
US$0.482796 and is not additional acceptance authority.

## Minimum safe continuation

1. Review the correction and append-only migration; obtain approval for the
   corrected normal-DEV continuation and any hosted verification separately.
2. Snapshot current needs/configuration/programmes/financial state again, then
   deploy matching code and migration 0021. Do not reset ledgers or undo revocation.
3. The interrupted need has no accepted projection and its original two due times
   and end time must not be backdated or silently extended. Through normal real-IAM
   workflows, explicitly accept a future recurrence/new disposable version and
   obtain a new valid plan within an authorized call envelope.
4. Recheck the original immutable programme's fingerprint, permissions and expiry
   (`2026-10-15T10:18:13.906936Z`), and whether two hourly occurrences fit. If expired
   or inadequate, stop for a separately bounded admission decision. No new programme
   or reserve release is authorized by this correction request.
5. Reconcile the old US$0.105736 uncertainty separately. Previous maximum new
   authority less conservative use leaves US$2.096906 and 58 calls as arithmetic
   bounds, not permission to execute now. Retain the stricter per-programme and
   per-run limits, two automatic occurrences, no retries, and no paid search.
6. With explicit continuation approval, isolate and later restore the original
   monitors as agreed; test pause/retention/resume on the disposable need, observe
   actual scheduler execution, and inspect history/evaluator/publication lineage.
   Stop on a material defect. Owner acceptance and capability-status changes remain
   pending.
