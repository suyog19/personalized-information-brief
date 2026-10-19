# PostgreSQL connection performance - Experiment 1

18 October 2026. **Completed once after owner-started Docker Desktop.** Frequent
connection creation reproduces, but not the historical 10.83 sessions/second:
PostgreSQL recorded approximately **3.40/s quiescent and 5.05/s active**. Directly
instrumented async application connections dominate. Reconciliation explains all
437 instrumented quiescent application connections. Connect-call timings and CPU
usage are measurable; the latency or CPU savings from pooling remain unproven.

Recommendation: authorize a bounded Experiment 2 comparison, with explicit event-loop
ownership and improved timing attribution. No pooling implementation was made.

## Environment, isolation and retained evidence

- Integration/source revision: `842cde681eed70083e7d86cfc00ac1cb5d3f6eb7`.
- Branch: `docs/postgres-connection-experiment1`; only this report and the adjacent
  [bounded summary](postgres-connection-experiment1-summary-2026-10-18.json) are intended for the local documentation commit.
- Pre-existing `research-poc/search-provider-atlas/microsoft/integrity.json` modification preserved and excluded from the commit/context.
- Run: `69722a0cc18248418510afc1ad6b7cb2`; project `pii-test-pg-exp1-69722a0cc18248418510afc1ad6b7cb2`.
- Docker context `desktop-linux`; Desktop 4.43.2; client/server Engine 28.3.2,
  API 1.51; Linux/amd64, kernel `6.6.87.2-microsoft-standard-WSL2`; 16 engine CPUs,
  31.21 GiB memory. Engine ID `ce586408-244d-4be1-bfec-797a86f55e1d`.
- Host Python 3.11.9; TEST Python **3.11.17**, PostgreSQL **17.6** (Alpine, x86_64),
  sidecar executable **1.18.4**. Installed `psycopg`/binary **3.3.6**,
  `dapr`/`dapr-ext-workflow` **1.18.3**, `uvicorn` **0.54.0**.
- Python base: `python:3.11-slim-bookworm@sha256:8a00ecb83ed9d0864dfd102a1bdb2067fda907ceb30bb86d09da9ee558b19590`.
- Frozen consumed-context SHA-256: `aa1ed13fe2c0b4201dc6eef372cc8eb50727743a7223fe9d43133ff764418af4`.
  Dirty patch SHA-256: `95acc9defd3c22754b18cb9e9043583f6ef811ad2548bc375eef446cdbb260ac`.
  Dirty state includes temporary TEST diagnostics and the unrelated existing edit;
  the latter is outside the launcher's allowlisted consumed context.
- All **198** installed production Python files matched the frozen context;
  source-map SHA-256 `3b078931f4d3a3984d9a094c4a7a6eb520bd2379e397cac8bd3f6b5d527a40cd`.
  No production file was modified. Temporary TEST-bootstrap diagnostics were
  restored after execution; their exact consumed source/patch remain outside Git.
- The summary JSON records exact immutable local image IDs and lock hashes.
  Runtime inventory, full consumed-file hashes and applied migration versions
  remain in `runtime.json`, `manifest.json`, `installed-source.json`, `schema.json`.

Raw evidence directory (outside Git):
`C:\Users\ADMIN\AppData\Local\Temp\pii-test-v1\pii-test-pg-exp1-69722a0cc18248418510afc1ad6b7cb2\evidence`.
Its parent retains the manifest and frozen build context. Evidence includes
`measurement.json`, `pg-experiment.jsonl`, `cpu.json`, `analysis.json`,
`measurement-source.py`, `bootstrap-diagnostics.patch`, `docker-readiness.json`,
`isolation.json`, `final-check.json`, `retained.json` and `disposal-receipt.json`.
The host driver/analyzer are also retained under
`C:\Users\ADMIN\AppData\Local\Temp\pii-pg-exp1-20261018`.
No automatic evidence deletion; OS temporary-directory expiration is a retention limitation.

`docker context show`, `docker version` and `docker info` succeeded on resume.
The official Issue #91 launcher created/booted exactly one manifest and validated
ownership before/after measurements and before cleanup. Runtime inspection found
six owned containers on the run's **internal** network, only its gateway on its
separate ingress network, independent PostgreSQL and scheduler volumes, and
per-run Dapr worker identity/component scope. Only loopback gateway ingress was
published; PostgreSQL was not exposed to the host. Mount, label, image, network,
volume and engine receipts passed launcher checks. No DEV resource was selected
or modified, no real credentials forwarded and no isolation checks bypassed.
These controls protect accidental cross-environment access, not a hostile Docker
administrator. Other host workloads were running: CPU/scheduling noise is not isolated.

The launcher completed `retain` then manifest-owned `cleanup --discard-state`;
final state **disposed**. No other containers, volumes, images or build caches were
cleaned. No model/search service, real IAM, hosted CI, push, PR or merge was used.
Fixed `TestModel`/`TestAuthorization` and synthetic owners only. Four fixture model
records carry synthetic usage accounting, not actual provider spend.

## Method and observation windows

One continuous run: **150s quiescent + 240s active = 390s** nominal observation,
with no repeated trial. Local times (Asia/Calcutta): **14:24:01-14:26:31** and
**14:26:31-14:30:31**. Wall timestamps show a 12ms boundary discrepancy; no claim
of sub-millisecond phase alignment is made. Setup/migrations are excluded.

A persistent, separately labelled PostgreSQL observer sampled statistics every
2s, clearing its statistics snapshot each time. Database `sessions` deltas cover
148.19s and 238.19s between first/last samples; `stats_reset` stayed NULL. These
are approximate counters with PostgreSQL reporting lag, not exact handshake logs.
`pg_stat_activity` snapshots capture occupancy/waits but miss short-lived sessions.
PostgreSQL-container cgroup CPU usage was sampled every 10s; intervals wholly
inside each window are reported, rather than attributing boundary intervals to a phase.

Temporary diagnostics in `scripts/test_stack_probe.py` wrapped async connects,
`Database.transaction()` and synchronous telemetry connects, tagged
`application_name` separately and wrote bounded records (2 MB cap, not reached).
No pool, SQL, PostgreSQL setting, reconciliation cadence or production module was
changed. Recorded connect failures were zero. Async connect timing includes stack
classification overhead; transaction-context timing includes connection acquisition,
SQL, application awaits, commit/rollback/close and observer overhead. Neither is
exclusive server SQL time. Instrumentation cost has no independent calibration.

The workload used the existing normal fixture journey: one tracking POST (`direct`),
one foreign-owner GET denial, owner polling to `saved`, then one detail and one list
GET every 10s (23 scheduled pairs). It used the runner HTTP endpoint directly,
not browser/gateway/UI timings. **53 requests**: one 202, one expected 404 and 51
200s; no workload errors. One durable run ended **COMPLETED**, canonical journey
reached saved in **3.778s**, and 21 audit rows corroborate 21 telemetry connects.
This is deterministic control-path evidence, not semantic-quality evidence.

## Measurements and attribution

| Metric | A: quiescent | B: controlled workload |
| --- | ---: | ---: |
| PostgreSQL new sessions / counter interval | 504 / 148.19s | 1,203 / 238.19s |
| Aggregate sessions per second | **3.401** | **5.050** |
| Instrumented async application connects / full window | 437 (2.913/s) | 1,091 (4.546/s) |
| Instrumented synchronous telemetry connects | 0 | 21 (0.088/s) |
| Async connect call mean / p50 / p95 | 15.31 / 11.44 / 28.40 ms | 12.60 / 11.00 / 20.33 ms |
| Synchronous connect mean / p50 / p95 | N/A | 10.49 / 10.16 / 12.48 ms |
| Async transaction-context mean / p50 / p95 | 24.67 / 19.07 / 45.66 ms | 21.12 / 17.67 / 33.87 ms |
| Async transaction-context maximum | 348.87 ms | 981.71 ms |
| PG container CPU time / interval | 8.097s / 142.38s | 14.104s / 223.49s |
| PG CPU, percentage of one core | **5.69%** | **6.31%** |
| PG cgroup throttled time delta | 0 | 0 |
| Sampled total connections, including observer | 3-4 | 3-4 |
| Sampled idle connections | 2-3 | 2 |
| Sampled non-observer active connections | 0-1 | 0-1 |
| Sampled Dapr connections | 2 | 2 |
| Completed HTTP requests | 0 | 53 |
| HTTP mean / p50 / p95 | N/A | 175.66 / 152.91 / 327.80 ms |
| Durable workflow to saved | N/A | 3.778s, one completion |
| Connect failures | 0 | 0 |

Active POST latency was 319.45ms (n=1). List GET mean/p95 was 166.37/296.30ms
(n=23); detail GET mean/p95 178.07/327.80ms (n=29, includes polling and foreign denial).
These small samples do not establish stable tail latency.

| Consumer / path | A full-window connects | B full-window connects | Confidence and limits |
| --- | ---: | ---: | --- |
| Async application, total | 437 | 1,091 | High: direct successful connect records; includes fixture model DB calls |
| Runtime/removal reconciliation-labelled path | 282 | 460 | High for path; B includes request-triggered runtime reconciliation, not exclusively background |
| Presentation reconciliation-labelled path | 145 | 252 | High for path, including per-record work |
| Monitoring reconciliation-labelled path | 10 | 16 | High for path |
| Remaining foreground/activity async connects | 0 | 363 | High count; not separated into individual API versus activity transactions |
| Telemetry, synchronous | 0 | 21 | High: separate wrapper, corroborating audit rows |
| Dapr new physical connections | UNKNOWN | UNKNOWN | Stable pool occupancy is not a connection-creation counter |
| Health probes / other residual sessions | UNKNOWN individually | UNKNOWN individually | No authenticated per-consumer server session log |

The reconciliation rows partition the async total, not additional consumers.
In A, runtime/removal yielded **1.880 connects/s**, presentation **0.967/s** and
monitoring **0.067/s**. The runtime/removal path includes two scans per iteration;
roughly 141 such paired passes, 145 presentation scans and 10 monitoring scans
are consistent with configured work-plus-sleep cadence. This is not an exact
independently instrumented callback invocation count. B's per-record and
request-triggered work prevents deriving background loop frequency from its counts.

For aligned first/last database sample timestamps, direct connects numbered
**433 async / 0 telemetry** in A and **1,070 async / 18 telemetry** in B.
Subtracting only these from aggregate session deltas leaves **71 / 115 residual
sessions**. These residuals are not attributed independently to Dapr or health
checks: counters lag and connection completion timestamps differ from server
session creation. Probe cadence is consistent with much of the residual but does
not prove its ownership. Async connects alone explain about 86% / 89% of the
aligned aggregate deltas; this is defensible dominance, not exact accounting.

Two Dapr sessions were present in every sample; their grouped earliest backend
start remained `08:53:04.500265 UTC` before either window. Final inspection found
two idle Dapr sessions. This supports existing pool reuse, but the grouped minimum
cannot exclude replacement of the other session between samples. Dapr physical
creation counts, effective pool maximum and acquire-wait metrics remain UNKNOWN.

Full-window application + telemetry connects / completed HTTP request in B =
**1,112 / 53 = 20.98**. This is an inclusive operating ratio containing background
and workflow work, **not** a causal per-request count. The foreground/activity
bucket is 363/53 = 6.85, also mixes workflow and API work. Pure incremental
connections per API operation remain UNKNOWN without request-correlated spans.

## Confirmed cost versus hypotheses

- Connection churn exists without HTTP traffic, and reconciliation materially
  contributes to **connection counts**. It dominates the directly observed idle
  application workload; its exclusive CPU share is not measured.
- Async connect-call durations sum to about **6.69s** in A and **13.74s** in B;
  synchronous connects add **0.220s** in B. Async transaction contexts sum to
  **10.78s / 23.05s**. These overlap across activities/requests and include diagnostic
  overhead: do not divide them by workflow/API latency or call them recoverable savings.
- PostgreSQL consumed measurable but modest CPU at this scale; this includes
  handshakes, SQL, health probes, observer queries and cgroup-read subprocesses.
  CPU cannot be causally partitioned between connection creation and useful work.
- No lock/resource wait was sampled, no connect failed, and no CPU throttling was
  recorded. Dapr's sampled waits were `ClientRead` (idle client), not pool pressure.
  Sparse snapshots cannot rule out brief waits. There is no application pool to
  measure acquire wait against today. Exclusive SQL execution timing is UNKNOWN.
- The original 10.83/s magnitude is **not reproduced** by this small current fixture
  workload. The earlier DEV image, data and maintenance composition differ; this
  result neither validates nor disproves that historical aggregate observation.
- TEST omits optional retention/learning and real provider latency; fixed model
  fixtures add their own DB writes. One data item and one workflow are not a DEV
  capacity benchmark. Shared-host noise and uncalibrated diagnostics limit inference.

## Owner decision: bounded Experiment 2

There is sufficient evidence to justify a **comparison prototype**, not to assert
that pooling improves end-to-end performance. Compare the current behavior with
one application async pooling design under identical data, image/dependency pins,
resource caps, request schedule, observer instrumentation and reconciliation cadence.
Keep Dapr `maxConns`, PostgreSQL settings and all semantic/authority behavior fixed.
Treat telemetry pooling as a separate factor rather than confounding both changes.

Before comparison, time the actual driver connect call separately from classification;
record transaction-body/commit/close spans and request/activity correlation. Keep
observer connections labelled; obtain bounded per-session role/application attribution
only if separately permitted, otherwise retain UNKNOWN residuals. Collect pool acquire
waits, occupancy, physical connections, CPU, API and workflow latency, errors and
correctness. Predeclare success criteria and owner-approved trial count; a smaller
connection count alone is insufficient evidence of a meaningful performance benefit.

Dapr activity invocations create separate event loops, so a global async pool must
not be shared blindly. Require bounded lifecycle/loop ownership, cancellation,
concurrent activity and shutdown behavior. No prototype, repeat experiment or new
review cycle was initiated. Stop here for the owner's Experiment 2 decision.

## Preserved original blocked attempt

Earlier on 18 October, both selected `desktop-linux` and explicit `default` engine
probes exited 1 because their named pipes were absent. No Docker processes were
running. `.venv-ci/Scripts/python.exe scripts/local_test_stack.py create --owner pg-exp1`
also exited 1 with `Rejected: TEST operation stopped; resources/evidence retained`.
The engine lookup preceded resource creation: no manifest/resources or observation
windows resulted. Docker was not started/reset by the agent and DEV was not used.
All measurement results were then UNKNOWN; active workload and completed operations
were zero. The owner subsequently started Desktop and explicitly authorized this resume.

Original receipt remains at
`C:\Users\ADMIN\AppData\Local\Temp\pii-pg-exp1-20261018\preflight.json`;
the complete original blocked report is preserved as `original-blocked-report.md`
in the resumed run's raw evidence directory. This resumed run is the first executed
measurement trial, not a retry of completed measurement windows.

## Verification scope

Launcher create/up/status/retain/cleanup succeeded; installed-source match and
resource validations passed. Final database check: one COMPLETED run, four fixture
provider-call rows and 21 audit rows. No broad regression, browser or hosted suite
ran. Documentation JSON parsing, reported-number checks, and Git whitespace checks
were used for the saved artifacts. No production changes or additional review cycle.

## Source ownership reference (completed before resume)

| Consumer | Establishment, reuse and closure | TEST identity / role-only attribution limit | Confidence |
| --- | --- | --- | --- |
| Application async repositories | `Database.transaction()` calls `AsyncConnection.connect()` for every context; explicit transaction, local 15s statement timeout, commit/rollback and connection close on exit; 5s connect timeout. No application pool found. Multiple SQL statements reuse that context's connection only. | `pii_migrator`, shared with telemetry and fixture setup; roles alone cannot separate these | High, source |
| Synchronous telemetry | `PostgresTelemetry.emit()` uses `psycopg.connect()` per accepted bounded event, lookup then audit insert, commit/rollback and close; 5s connect timeout. No pool; DB errors suppressed. Synchronous calls can occupy the invoking event-loop/activity thread. | Same `pii_migrator`; roles alone do not identify telemetry; direct counts above | High, source; latency impact unmeasured |
| Dapr workflow state | `state.postgresql` **v2**, actor state enabled. Upstream implementation creates a pgx pool at component initialization, reuses it, closes on component close. | `pii_dapr` is distinct in TEST; new physical creations UNKNOWN; measured occupancy two | High for repository/upstream design; running binary UNKNOWN |
| Runtime outbox / removals | Shared async transaction mechanism; empty outbox and pending-removal scans each open a connection. Outbox transaction remains open across delivery callbacks, which can open further connections and await Dapr. | Application role; background versus request attribution absent | High, source |
| Presentation reconciliation | Shared async mechanism; scans eligible tracking rows even with no HTTP traffic; additional per-record work when eligible | Same application role | High, source |
| Monitoring / optional maintenance | Monitoring scans records; attention may add work. Optional retention, research revocation and learning also use repositories/telemetry when composed. | TEST omits retention and learning constructor arguments; do not extrapolate its background rate to full DEV | High, source |
| PostgreSQL health probe | `pg_isready -U pii_migrator -d <TEST database>` every 2s; connection attempts are infrastructure traffic, not application operations. Do not assume each probe becomes an authenticated counted session. | Shared role; probe contribution UNKNOWN | High for config; session accounting UNKNOWN |
| Other health checks / setup | Runner/gateway identity HTTP probes every 3s have no DB call in the fixture identity handler; sidecar/placement/scheduler HTTP health every 2s. Migrations open async transactions at startup. PG internal workers and Dapr TTL cleanup can add activity. | Separate setup from observation windows; internal workers are not client sessions | High for config; other live activity not independently attributed |

Source references: `src/pib/adapters/postgres/{database,telemetry,runtime,tracking,fulfilment}.py`,
`src/pib/adapters/dapr/runtime.py`, `src/pib/bootstrap/{runtime_server,durable_runtime,retention}.py`,
`src/pib/application/services/tracking.py` and `infra/dapr/components/workflow-state.yaml`.

Dapr activities use a **new `asyncio.Runner` with a `SelectorEventLoop` for each
invocation**, then close the loop. The HTTP/reconciliation loop is separate; eight
activity work items may run concurrently. A future async pool cannot simply be
shared across these loops; lifecycle, cancellation, concurrency and loop ownership
must be designed explicitly. Current per-transaction connections avoid retaining
loop-bound connections across activity invocations.

Dapr metadata contains no `maxConns`, `connectionMaxIdleTime` or cleanup override;
TEST rendering replaces identity/secrets without adding pool settings. The
[v1.18.4 component source](https://github.com/dapr/components-contrib/blob/v1.18.4/state/postgresql/v2/postgresql.go)
uses `pgxpool.NewWithConfig`; its
[authentication configuration](https://github.com/dapr/components-contrib/blob/v1.18.4/common/authentication/postgresql/metadata.go)
retains driver defaults unless overridden. [Dapr documentation](https://docs.dapr.io/reference/components-reference/supported-state-stores/setup-postgresql-v2/)
documents a default maximum of the greater of 4 or CPU count, and default TTL
cleanup interval of one hour. These are design defaults, not measured pool size,
effective CPU count, occupancy or connection rate for this host. Frequent state
operations do not imply a new physical Dapr connection for every operation.
