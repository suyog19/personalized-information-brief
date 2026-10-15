# Cluster 2 ? owner acceptance preparation, 15 October 2026

Status: **NOT FUNCTIONALLY ACCEPTED**. The normal application is available for
unpaid owner inspection. A funded recurring demonstration still requires approval.

## Revision and application

- Fetched `sj-integrated`: `3e3e16b6a55a38b03bd7cf4905f4dee796f0bd45`, merged PR #84.
  Its source/tests/web match verified candidate `650b9ac` (squash merge).
- Local correction: `864b5b9b15155423455043377edc17c50efeafa6`, branch
  `fix/cluster2-local-readiness`, based on that merge. Not pushed or reviewed.
- Normal Compose project `pii-local-dev`; Python 3.11.17; PostgreSQL 17;
  Dapr 1.18.4; UI http://127.0.0.1:5173; API http://127.0.0.1:8123.
- Running image: `sha256:76621d5a3161f6b9e2223875558425d5434aebc5ff5b2c9a3ad6d5944b098895`.
  Installed `local_dev.py` digest matches the committed correction.
- Evaluator `independent-research-review-v0.2`; capability catalogue
  `fulfilment-capabilities-v0.1`; migration 20 applied normally, no reset.
- Existing selected programme `cluster1-functional-20261015-one-brief`,
  `gpt-6-sol`, composition approved, recurring approval absent, discovery DISABLED.
  Ten existing source grants remain unchanged, expiring 27 October 2026.
- Existing formation ledger and programme identities are unchanged. Workbench
  remains restricted to the configured DEV owner. Workload credentials refreshed
  through the normal approved role; authentication uses platform DEV OTP.

## Defect and focused verification

The old running image lacked Cluster 2. Rebuilding the merged source correctly
applied migration 20, but `/healthz` returned 503 because the diagnostic required
exactly versions 1?19. The local correction compares the nonempty, ordered packaged
migration set with the actual registry; missing and unexpected migrations remain
unhealthy. The migrator message no longer prints a stale fixed version range.
No canonical, agent, authorization, publication or financial contract changed.

Six readiness regression cases plus the existing planning/history units: **28
passed**. Ruff lint/format, mypy (185 source files), diff whitespace passed.
Normal Docker restart and real health checks now pass PostgreSQL, migrations,
Dapr sidecar and workflow worker. No broad regression, hosted CI or paid evaluation
was repeated. Existing 212 indexed Development artifacts remain digest-identical.

## Functional evidence matrix

| Area | Normal real-IAM evidence this session | Remaining acceptance evidence |
| --- | --- | --- |
| Recurrence capture | Existing accepted need v3 retains monthly cadence, displayed in the normal saved-item UI and retained Workbench conversation | A new explicit hourly need through Intent Formation needs funded calls; monthly is outside implemented cadence support |
| Feasibility | Scheduler persists BLOCKED with ?Recurring research has no approved operating budget?; no false feasible plan or silent monthly conversion | Paid feasibility and executable plan not run |
| Automatic execution | Normal lifespan reconciler automatically persisted two version-bound blocked schedules; zero occurrences or paid dispatches | A due, paid occurrence and duplicate-poll behavior only have prior isolated synthetic PG/Dapr evidence |
| Historical awareness | v0.2 is deployed; prior Development continuation verifies identical authorized researcher/reviewer history, fingerprints and fresh-evidence separation | No two real recurring DEV occurrences exist; do not import study rows into DEV |
| Publication | Existing legitimate RFC 9309 final brief appears in normal Inbox after full navigation and owner OTP reauthentication, with citations, licence, observation times and limitations | No new scheduled final brief; existing brief is Cluster 1 evidence, not a Cluster 2 occurrence |
| Lifecycle | Existing personal records untouched; blocked status and available controls visible | Pause/resume/edit/expiry/completion/removal remain covered by prior synthetic tests; need a disposable funded record for normal UI actions |
| History | Existing final brief is durable and readable after reauthentication; no fictional recurring history displayed | Paired recurring occurrence/brief chronology not yet demonstrated in DEV |
| Administration | Owner Workbench displays actual schedule identity, accepted need version, ASSESSING?BLOCKED transitions; publication review also inspectable for existing brief | Populated recurring plans, execution/history/accounting views await a real run |
| Security | Real DEV OTP sign-in twice; signed IAM allows context/research/runtime start/resume; no bearer copied, IAM grants changed or synthetic publication rows inserted | No new real-tenant isolation stress claim; prior deterministic isolation evidence remains applicable |
| Costs | This preparation: zero model/search/provider calls and USD 0 new expenditure; no admission or reserve release | Old unrelated reservation remains unresolved; see accounting below |

## Accounting and preservation

- Cluster 2 Development study stays **53 calls / USD 0.482796 / zero unresolved**.
- Separate normal DEV research ledger is unchanged before/after startup and UI
  inspection: 108 operation rows; USD 1.182278 settled; one older
  `integrated-iteration0-20261013` reservation of **USD 0.105736** has no settlement.
  This is retained uncertainty, not a new charge or permission to retry/release.
- Selected older formation ledger: 45 completed calls, USD 0.934775 charged; no
  outstanding formation entry. No unused allowance is repurposed.
- No database/volume reset, source-policy change, personal-need edit/removal,
  historical evidence deletion, capability workbook change or main modification.
  Unrelated atlas working change is preserved. Only normal schedule metadata was
  created by the reconciler; no execution/publication was fabricated.
- Private diagnostics/proposal: ignored
  `local-dev-private/cluster2-owner-verification-20261015/`; startup and verification
  logs under `.git/cluster2-owner-*`. Raw owner records are not committed.

## Smallest live proposal ? requires explicit approval

1. Temporarily pause the two existing recurring personal needs through normal UI
   before changing programme configuration; restore their previous blocked state
   after reverting the original configuration. This needs explicit scope approval:
   the reconciler otherwise considers every recurring need, not just the test.
2. Create one disposable need about RFC 9309: immediate start, every 60 minutes,
   UTC, exact accepted expiry 90 minutes after activation. Two actual clock-based
   occurrences, no Research Now or internal dispatch API, no due-time SQL edits.
3. Use one NEW immutable programme with explicit recurring/composition approval,
   existing exact-path RFC 9309 rights/attribution, discovery DISABLED, no paid
   search or provider calls. Reuse the old real brief only for access checks;
   historical context must come from the new need's actual first occurrence.
4. Proposed **USD 2.50 overall ceiling including the USD 0.105736 old exposure**:
   at most USD 0.75 in a new formation/presentation ledger and USD 1.50 aggregate
   new research authority; USD 0.144264 remains unused contingency. No old budget
   reset, reserve release or programme mutation. Tariffs proposed at the existing
   recorded USD 2/M input and USD 10/M output; validate final wire configuration
   and worst-case reservations before any dispatch.
5. Upper call envelope: 16 formation/presentation calls, plus at most four Runtime
   executions ? 12 model calls = **64 model calls maximum**, with monetary ceilings
   taking precedence. Runtime envelope is initial assessment, two investigations
   including evaluator/composer/fidelity, and at most one post-edit assessment.
   Per-execution cap USD 0.50; all four still share the USD 1.50 programme cap.
6. Inspect pause/resume between occurrences and the resulting Inbox/Workbench.
   After occurrence two, use only the disposable record for edit/completion/removal
   within the same ceilings; no third investigation. Stop on a material defect,
   uncertain charge, exhausted limit or expiry; do not retry to manufacture a pass.

No proposal has been admitted or funded. The readiness fix is local; opening its
PR would trigger hosted checks, so push/PR/CI remain pending authorization. No
hosted budget is included in the live proposal.

## Owner walkthrough and decision

Open the normal app and sign in if needed. Inspect the existing monthly need:
Monitoring ? blocked reason; View research details ? Finalized intent and
Monitoring for accepted version, schedule identity and persisted lifecycle.
Open ?Robots.txt and access authorization? ? Your briefs for the legitimate prior
publication, citations and limitations; View research details ? Evaluation/Final
result for persisted controls. Do not press Research again or submit an edit yet.

The local app is ready for this limited review. **It is not yet ready for final
Cluster 2 acceptance of the funded recurring journey.** Approval of the bounded
proposal (including personal-monitor pause/restore scope) is the next decision.
No capability is marked Complete and no owner acceptance is inferred.
