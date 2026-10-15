# Cluster 2 real-IAM demonstration ? stopped on lifecycle defect

15 October 2026, IST. **Not accepted. No investigation or brief was fabricated.**

## Baseline and authorized envelope

Integrated source: `3e3e16b6a55a38b03bd7cf4905f4dee796f0bd45` (PR #84).
Normal Docker app includes local readiness correction `864b5b9` and opt-in
single-attempt funding safeguard `6e3bd78`; both are unpushed. Python 3.11.17,
PostgreSQL 17, Dapr 1.18.4, existing Research Runtime and evaluator v0.2.

Owner approved USD 2.50 total exposure, including the older USD 0.105736
uncertainty; at most USD 2.25 new authority and 64 model calls. One new immutable
programme was admitted with USD 1.50 aggregate / USD 0.50 per execution, twelve
model calls per execution, one attempt and zero protected reserve. A separate
USD 0.75 formation allowance permits at most sixteen calls. Its conservative
tariff ceilings are USD 5/M input and USD 20/M output; the research programme uses
the existing standard USD 2/M input and USD 10/M output tariff.

Signed DEV IAM, exact admitted programme fingerprint and existing RFC 9309
original-source rights passed preflight. Discovery was disabled. No search or
paid source-provider work was authorized or dispatched. The two personal monitors
were snapshotted and paused through the normal UI before programme selection.

## Normal user journey completed

| Area | Observed result |
| --- | --- |
| Recurrence capture | Normal authenticated UI submission produced CanonicalIntent v1 with an exact UTC start, 60-minute cadence and explicit end, in-app briefs even if unchanged, exclusive RFC 9309 source and historical-context requirement for the later investigation |
| Feasibility | Existing Research Runtime completed one adaptive planning call; FEASIBLE plan preserved all timing and source constraints |
| Schedule | ACTIVE, exact due times 13:00 and 14:00 IST; expiry 14:30 IST. Deterministic enumeration confirmed exactly two eligible instants before the first due time |
| Pause | Disposable monitor paused through normal UI; scheduler polls produced no occurrence or investigation |
| Resume | Same schedule identity, cadence, expiry and plan fingerprint retained; schedule became ACTIVE without another plan/model call |
| Material defect | Completed plan had been revoked and its detailed evidence purged on pause; resume left an active schedule referring to unavailable plan detail |
| Stop | Disposable monitor paused again at approximately 12:54 IST, before 13:00; original programme restored |
| Automatic investigations | **0 executed, 0 occurrences**. Both planned investigations remained unrun because execution stopped on the defect |
| History/evaluation/publication | No paired investigation, historical-context delivery, independent research review, composition/fidelity or new final brief was run in this segment |
| Administration | Actual plan and schedule were inspected before pause; snapshots retain the FEASIBLE plan, canonical lineage, verified due instants and pause/resume lifecycle. Missing post-pause plan details are reported as failure |

An additional check at 13:00:52 IST, after the first planned due time, confirmed
zero occurrences, no active schedules and unchanged financial accounting.

No Research Now, internal manual dispatch API, synthetic publication injection,
clock manipulation, extra investigation or automatic paid retry was used.

## Root cause and evidence integrity

`pii.fence_fulfilment_schedule` in migration 20 revokes associated research runs
with no `published_at` when the schedule becomes PAUSED. Completed fulfilment
planning runs never publish briefs, so this predicate also revokes the completed
plan. The existing retention worker correctly treats a revoked terminal run as
eligible for cleanup. Its established purge functions delete research events,
model-operation payloads and working context. The schedule still retains its
plan reference/fingerprint; resume activates it without another assessment.

The observed plan run was COMPLETED with one model call, no retries, 3,367 input /
688 output tokens, USD 0.013614 settled, and a revocation timestamp matching the
first pause. Its events and operation payloads then disappeared. The schedule
retained the original plan reference after resume, but the UI explanation vanished.
This is a cross-boundary lifecycle/retention integration defect, not a failed
semantic plan or a provider failure.

A pre-pause private snapshot preserves the full accepted plan, canonical snapshot,
schedule and exact enumerated due times. Financial reservations/settlement and
Runtime aggregate usage survived cleanup. The model-operation payload and its
provider response identity were not separately archived before the application
purged them; they cannot be claimed as retained or reconstructed. No retention
function was disabled, no row was inserted to restore lost evidence, and no
migration was edited or bypassed to make the demonstration pass.

The next correction must distinguish retained completed fulfilment plans from
pending/unpublished investigation work while preserving pause/removal/publication
fences and authorized retention. Reproduce locally with the actual retention
worker, add pause/resume plan-history regression coverage, and review the boundary
before any further paid demonstration. No such correction or new paid retry was
performed during this stopped run.

## Cost reconciliation

| Item | Recorded value |
| --- | ---: |
| Actual model calls | **6**: five formation/presentation/privacy, one planning |
| Total input / output tokens | 20,771 / 3,311 |
| Formation conservative accounting | USD 0.139480 |
| Planning settled usage-priced cost | USD 0.013614 |
| New conservative accounted cost | **USD 0.153094** |
| New token cost at configured base tariff | USD 0.074652 |
| New unresolved operations / outstanding reservations | **0 / USD 0** |
| Older separately retained unresolved reservation | **USD 0.105736** |
| Conservative exposure including old uncertainty | **USD 0.258830 / USD 2.50** |
| Investigations / source calls / new publications / paid retries | **0 / 0 / 0 / 0** |

Formation used the existing auto-tier provider path. Its ledger conservatively
accounts for the approved tariff ceilings, not an independently verified provider
invoice; USD 0.074652 is only the configured base-tariff token calculation, not a
claim of final invoiced charges. No remaining authority was transferred, released,
replenished or used for another attempt. Earlier Development evidence remains
53 calls / USD 0.482796 / zero unresolved and is a separate study.

## Restoration and owner review

Original programme selection, source configuration, formation-ledger selection,
model and Workbench owner configuration were restored. Both personal tracking
records exactly match their snapshots. Their lifecycle status, reason, canonical
version, edit token, cadence/recurrence, next-due value and configuration reference
match their prior BLOCKED state; no original personal need was edited or removed.
Immutable schedule version IDs, generation counters and audit timestamps advanced
as designed, rather than overwriting history. Original ledger-file hashes,
programme fingerprints and every pre-existing financial row remain unchanged.
The older USD 0.105736 reservation remains separate and unresolved.

The normal app remains healthy at http://127.0.0.1:5173. The disposable need is
paused and retained for review. Open it ? View research details ? Finalized intent
and Monitoring to inspect actual intent, versions and lifecycle history. Its empty
brief inbox is expected: no investigation was launched. Private evidence, financial
and restoration proofs are in ignored
`local-dev-private/cluster2-owner-acceptance-20261015/`.

Local safeguard verification: 24 focused tests, Ruff lint/format and mypy (185
source files) passed. No FULL/hosted CI, push, merge, main change, capability
workbook update or owner acceptance occurred. **Final acceptance remains blocked
by the completed-plan lifecycle defect and the unrun two-occurrence journey.**
