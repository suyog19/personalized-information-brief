# Issue #165 engineering validation follow-up

Recorded 11 November 2026 for [PR #166](https://github.com/suyog19/personalized-information-brief/pull/166).
The [implementation report](issue-165-implementation.md) retains the original adverse
results. This follow-up classifies them; it does not erase or retrospectively turn
failed runs into passes. Raw synthetic test records, diagnostic logs and databases
remain outside Git. No private Phase 1 report or real application evidence was changed.

## Reviewed correction

The [implementation review](https://github.com/suyog19/personalized-information-brief/pull/166#pullrequestreview-5845799523)
identified one material contract mismatch: ACTIVATE implicitly staged its target.
Commit `65cba17bebbf73fe3ae7727e0801f2a215a34ad4` corrects it:

- Read the exact already-staged policy identity/revision and validate its stored
  body/digest. Missing or different targets fail before any durable PREPARED write.
- Check the matching staged manifest again inside the existing SQL commit transaction.
  Staging archives remain immutable, so concurrent staging cannot replace the target.
- Preserve ENROLL's explicit exact-baseline import. REVOKE does not stage a new policy.
- Preserve prior-receipt lookup before new-command epoch checks, exact retry behavior,
  changed-key rejection, tenant/Admin authorization, restriction checks and original
  programme/funding identity.

This adds one repository read operation and two indexed reads per activation; it
adds no table, service, dependency, runtime abstraction or model call. No ordinary
source inspection or model-request hot path changed in this correction.
`8bb10d779f1a311b736f1d862f12298fa6b058fa` includes assertion formatting only.
Subsequent commits extend deterministic boundary coverage and documentation;
the exact final head and its Foundation result are recorded on the PR.

## Failure reconciliation

Comparable local runs used unchanged baseline
`14698431a3d81fec86c6d4aba76a15c85039f92f` and candidate `8bb10d7`, separate native
worktrees/databases, Python 3.11.18, PostgreSQL 16.15 and the same Dapr 1.18.4 binaries.
No production source, test assertion, privacy check or financial guard was relaxed.

A diagnostic measured local WSL wall time moving **2.097393029 seconds backwards**
while monotonic time advanced 0.001197414 seconds. Thus a monotonic sleep cannot
prove a wall-clock expiry, and a newly persisted DB timestamp can appear future-dated
after a backwards clock step. No host clock setting was changed to hide this.

| Original failure | Reproduction / comparison | Classification and disposition |
| --- | --- | --- |
| U01: serialized gap recovery, `v0.2-finish-0` | Instrumented original test reproduced `independent review predates proposal` on baseline (diagnostic admission 99) and candidate. Candidate's actual review timestamp preceded its proposal by about 2 seconds. Fresh candidate broad run passed 4,072 tests. | Environmental wall-clock ordering failure on an unchanged review guard, not a verified candidate regression. Guard remains strict. Diagnostic repetitions stopped upon obtaining the underlying exception; pass-only retries were not used to waive it. |
| P01: source-deadline trace purge | Same case passed on both revisions in fresh comparable DBs. Original failure was an assertion after a short monotonic sleep. | Not currently reproducible; environmental timing classification is supported by measured backwards clock steps. Original trace failure retained; authoritative expiry/purge assertions unchanged. |
| P02: background learning-consent | Same case passed on both revisions. Original exception rejected a DB source timestamp as outside the retention window. | Environmental timing, consistent with DB source time becoming later than Python's clock. No consent or source-age check changed. |
| P03: bootstrap serving-role privileges | Both revisions failed the same PostgreSQL 16 SQL probe with `unrecognized privilege type: MAINTAIN`. | Environment/version mismatch. Actual PostgreSQL 17 hosted execution is required; a PostgreSQL 16 pass is not substituted. |
| P04: persisted consent `[True-True]` | Same case passed on both revisions; same original source-age exception as P02. | Environmental timing; original evidence retained, learning/privacy semantics unchanged. |
| P05: World descendant expiry | Both revisions reproduced. A diagnostic baseline failure occurred at wall time **1.902315 seconds before** the actual expiry despite the monotonic sleep. | Confirmed local clock/expiry-fixture environment failure: the source was still within its authoritative deadline. No World or retention implementation was changed. |
| D01: attention-world | Current isolated candidate and baseline both passed. Original durable record reports `MODEL_EXECUTION_INTERRUPTED` during dispatch, with no known receipt and the original token/cost reservation retained. | One-off interrupted synthetic dispatch; original cause remains unreconstructed. No candidate-only reproduction. It is not declared a successful run or a zero-cost/non-dispatched operation. Original unknown exposure remains untouched; current full hosted Runtime evidence is assessed separately. |
| D02: correction-attention-world | Baseline passed the current run and had failed a prior comparison; candidate completed the first run but failed its rerun. Durable records show review time earlier than the actual retained proposal time. | Same environmental timestamp-order failure, rather than attribution to a changed review result. Existing review veto preserved. |
| D03: partial-gap-v2 | Original retained proposal time was later than its actual evaluation-start time. Baseline standalone reproduced the same timestamp ordering; candidate standalone passed. | Environmental timestamp-order failure on the same unchanged review guard. Distinct launch-503 manifestation is classified below, not conflated with this failure. |
| Additional launch-503 in selected Dapr sequence | Both revisions failed admission with `admitted continuity capability unavailable`. Earlier selected World cases left the shared synthetic Admin World flag ON; this fixture has no World service. Candidate passed when run alone with fresh default settings. | Pre-existing test-order/configuration contamination. The unavailable-capability veto is correct and remains enforced. No runtime or live flag changed to force admission. |
| CI01: actual serving-UID test in Foundation #854 | Broad PostgreSQL 17 passed 636 cases; the subsequent protected source-policy partition passed 30 and failed one child import with `ModuleNotFoundError: pib`. Reproduced the old test from a private root-owned checkout. | Confirmed PR test-harness defect, corrected using the existing handoff-test pattern: copy public application source to the owned test directory and give the child that explicit import path/cwd. The real UID/GID, protected journal modes, raw write denial and application write denial remain unchanged. All 12 witness tests pass from the same inaccessible private checkout after the correction. |

The five-case PostgreSQL comparison was **3 passed / 2 failed** on each revision
(39.92 s candidate; 42.06 s baseline). The three-case Dapr comparison was **1 passed /
2 failed** on candidate and **2 passed / 1 failed** on baseline; the preceding table
explains the distinct underlying paths. These comparisons are diagnostic evidence,
not claims that the broad integration suites passed. The original D01 interruption
remains a bounded unknown even if a subsequent complete suite passes.

## Passing verification checkpoints

- At `8bb10d7`, a clean native clone passed Ruff check/format, mypy (315 source
  files) and `pytest -q tests/unit tests/evaluation tests/cloud`: **4,072 passed,
  3 Windows-only skips, 22 warnings, 31 subtests passed**, 93.63 s.
- After the final coverage additions, focused lifecycle/context/brief/API tests:
  **63 passed**, 1.94 s.
- Actual POSIX operator plus PostgreSQL dump/restore/source-policy, witness/cloud
  and unchanged funding partition: **46 passed**, 54.88 s. This includes 17 SQL
  cases, 12 protected-witness cases, two cloud preparation cases and 15 original
  funding cases. The real serving-role and UID checks were not replaced with mocks.
- Final local Ruff check/format, mypy and diff whitespace checks pass. Hosted
  results on the exact final head are recorded in the PR; earlier draft-state
  skipped required jobs are retained separately and cannot satisfy Foundation.

Actual ready-state Foundation #854 at `170b21a` passed Python (4,052 plus 10 root
permission cases), Web/Consumer (194/30), broad PostgreSQL 17 (636), Runtime (174),
recurring fulfilment (5), cohort (8 journeys/64 sessions/restart/2 browser tests),
and browser regressions (99 passed/7 prerequisite skips). It failed the separate
source-policy partition only on CI01 (30 passed/1 failed), so its gate is not green.
The corrected import fixture requires a fresh latest-head Foundation run; the PR
records that final result. No passing job or protected authority assertion was
removed to resolve the test harness failure.

## Contract coverage disposition

Source-specific tests use synthetic permissions/providers, actual isolated SQL and
protected POSIX control files where required. Fixtures establish deterministic
control paths, not real-model semantic quality. Existing frozen corpora were not edited.

| Scenario | Concrete coverage / disposition |
| --- | --- |
| SP01 | Exact enrollment without a separate stage; exact retry; wrong tenant/Admin and immutable version collisions; real original programme matching. |
| SP02 | Separate staging leaves the active head unchanged. Unstaged, policy-colliding and grant-colliding ACTIVATE commands fail without an external pending transition. |
| SP03 | Actual inspector permissions for staged addition/update, including old rights remaining valid and new version attribution after activation. |
| SP04 | Actual brief-service retirement boundary preserves old eligibility without permanent revocation. |
| SP05 | Retired membership preserves negative bits; undeclared restriction removal is rejected; future-only reduced bits do not become positive rights. |
| SP06 | Exact revocation denies retained use; real SQL rollback to an old manifest preserves tombstones and funding. |
| SP07 | Original expiry and retention deadlines remain authoritative; existing source-adapter expiry/restriction/replacement tests remain part of regression. |
| SP08 | Empty active manifest; eight fetch/inspect/store combinations at operation admission and exact model-context boundaries. |
| SP09 | All flag combinations crossed with independent discovery availability; unchanged provider/control/budget tests. |
| SP10 | Real concurrent SQL writers, serving-role privileges after repeat bootstrap, stale epochs and changed idempotency content. |
| SP11 | New restriction during async settings lookup; fresh source commit rechecks policy; exact original admitted metadata after epoch/flag changes. |
| SP12 | Real durable model known/ambiguous receipts and tool reserved/received/succeeded crash boundaries; retired in-flight content denied. |
| SP13 | Retired archive/brief eligibility and cross-epoch exact receipt replay. No incomplete operation is given a replacement ID or auto-dispatched. |
| SP14 | Original programme, launch, capacity, known spend and uncertain holds remain unchanged through activation, revocation, rollback and SQL restore. |
| SP15 | Missing/corrupt/unavailable witness and original archive deny release as unavailable; temporary outage does not create a brief revocation. |
| SP16a-c | Literal dump/restore into a separate DB before enrollment/retirement/revocation, with protected configuration lacking the optional policy field. Added actual application refresh, model-context, tool dispatch, retained-evidence, brief and World preflight denials against that restored SQL/witness pair; no content I/O or permanent revoke. Exact forward reconciliation reopens coherent context admission. |
| SP16d | Failure before durable PREPARED leaves the prior verified explicit legacy genesis operative; no transition/binding was committed. |
| SP16e-f | Real file pending state persists before SQL, after SQL and after external head write; explicit reconciliation only. |
| SP16g | Actual external commit completes and clears pending, then acknowledgement is lost. Exact retry returns the original receipt without a second epoch/history entry. |
| SP16h | Protected ancestry/UID permissions, missing/corrupt/wrong-store/symlink states and temporary-outage recovery. |
| SP16i | External authority remains outside actual DB restore; missing live catalogue cannot imply legacy. Actual cloud backup/host-loss continuity is a deployment acceptance gate, not claimed from local fixtures. |
| SP17 | All-ON omits routine locators; bounded partial metadata; a 100-rule active policy still authorizes its last rule beyond the 50-hint bound. |
| SP18 | Ordinary/focused/correction/gap contexts, software review bindings, unchanged legacy bytes, persisted action metadata and exact interrupted request reconstruction. |
| SP19 | Tenant/Admin negatives, UID read/no-write, serving DML denials, privacy/hash negatives and existing URL/DNS/robots/display vetoes. |
| SP20 | Actual SQL content fence versus external activation lock contention is bounded; no network call under the activation lock. |
| SP21 | Explicit combined case: original ADMIN_PUBLIC retention survives later flags OFF and unrelated grant retirement, grants no passage display, and does not authorize new storage. |
| SP22 | Real durable tool receipt recovery at three crash points, model known/ambiguous records and fresh content admission; original operation fingerprints/accounting unchanged. |

The restored-entrypoint tests use real restored authority with unreachable content
fixtures; they are not a claimed full cloud-host restore or every transport/crash
cross-product. Existing actual persisted source/Runtime tests cover the content and
receipt boundaries. The additional coverage closes specific gaps without adding
production mechanisms or changing settled design.

## Review, cost and readiness boundaries

Cross-boundary inspection retained the existing research/evaluator separation,
immutable evidence/rights, privacy/retention controls, owner/Admin scope, financial
operation identities and Runtime recovery rules. The independent implementation
review above covered these boundaries and its staged-activation objection is now
addressed with positive and negative tests. This author's inspection is not a new
independent approval. Final owner review and the actual latest-head required
Foundation jobs remain authoritative for merge readiness.

The original measured performance/request-size assessment still applies. The small
activation correction adds indexed operator-command reads, not a new model stage.
It does not claim lower billed tokens. There are zero extra capability-determination
model calls, and no paid evaluation, reserve release or live operator action ran.

Engineering merge readiness requires the latest ready-state Foundation gate and no
material candidate defect; draft-event skipped jobs are not implementation failures
or passing substitutes. The exact result and remaining limitations belong in the PR.
Actual cloud backup isolation, latest independent control-store recovery, IAM and
operational activation must be accepted before live enrollment. Those remain
deployment gates for the inactive, fail-closed capability, not automatic reasons to
block a safe code merge. Merging and closing the issue still require owner action;
this work performs neither.

Issue #165 also explicitly requires a bounded semantic comparison of the motivating
case and unrelated intents/configurations, including action justification/evidence
opportunity and observed quality/regressions. Those criteria are not established by
deterministic fixtures and no paid comparison is authorized here. Formal closure
therefore needs that separately authorized evidence, or an explicit owner decision
to revise/defer those criteria with a tracked acceptance handoff. A green engineering
gate alone must not silently tick them. Actual NOAA retirement remains a separate
configuration operation, not a special-case requirement of the generic code fix.
