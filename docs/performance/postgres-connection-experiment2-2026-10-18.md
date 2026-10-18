# PostgreSQL connection reuse - Experiment 2

18 October 2026, Asia/Calcutta. **Recommendation: INVESTIGATE FURTHER.**

Bounded reuse materially improved persistent-loop API operations in this TEST
fixture. Median read latency fell **49% and 39%** in the two matched blocks.
Physical application connects fell **683 to 37** across the measured windows;
the persistent-loop portion fell **647 to 1**. Activity loops still established
**36 connections in each variant**. Workflow completion improved in one block
and regressed in the other: no consistent workflow benefit is established.

This is a TEST-only prototype, not production adoption. The first pooling warm-up
failed due to prepared-statement/reset interaction; that failure and the corrected
run are retained. No subsequent experiment or review cycle was initiated.

## Source, environment and isolation

- Branch: `feat/postgres-pooling-experiment2`, based on local Experiment 1 commit
  `0973ea4882cea04a6708c9316e462b502c2d091d`. Production source remains the
  integration baseline `842cde681eed70083e7d86cfc00ac1cb5d3f6eb7`.
- The [Experiment 1 report](postgres-connection-experiment1-2026-10-18.md), its
  summary and external evidence are preserved. The pre-existing local change in
  `research-poc/search-provider-atlas/microsoft/integrity.json` was preserved and
  excluded from the experimental commit and consumed source context.
- Final A/B consumed file maps match exactly. Context SHA-256:
  `b709e5f0f7934dd4825055e465196fd556160e6d9465c482d54133d985c853e5`.
  The source was dirty; new experiment files are explicitly hashed in the map,
  so Git SHA or tracked-patch hash alone does not identify the experiment.
- Docker context `desktop-linux`, local Linux Engine 28.3.2, engine ID
  `ce586408-244d-4be1-bfec-797a86f55e1d`. Docker Desktop/WSL shared host;
  16 engine CPUs. Other host workloads were not suspended or modified.
- TEST Python **3.11.17**, PostgreSQL **17.6**, Dapr sidecar **1.18.4**;
  `psycopg`/binary **3.3.6**, `psycopg-pool` **3.3.3**,
  `dapr`/`dapr-ext-workflow` **1.18.3**. The pool package is hash-pinned only in
  `requirements-test.lock`; the runtime lock and production dependency declarations
  are unchanged. Both variants installed the same dependencies.
- PostgreSQL image ID:
  `sha256:ef257d85f76e48da1c64832459b59fcaba1a4dac97bf5d7450c77753542eee94`.
  A runner: `sha256:b04aabc61f6610ceb75e8cd67244d4c9e3e8a3504f5be38b61ff9d5fb35ea34f`;
  B runner: `sha256:21cafa5b66208a5cb75adc7cea4d99b0d40d48ed0d753dfdac5e7955542f6ebc`.
  Per-run ownership labels make image IDs differ; consumed source and dependency
  inputs match. Full base/Dapr image IDs, locks and timing distributions are in the
  [bounded summary](postgres-connection-experiment2-summary-2026-10-18.json).

Issue #91 ownership/engine/resource checks passed before execution, faults and
cleanup. Each stack had its own internal network, PostgreSQL database/container/
volume, scheduler volume, placement, Dapr app/worker identity and gateway ingress.
Only one experiment stack was running at a time. No DEV resource, credential,
Docker setting, PostgreSQL setting or Dapr pool configuration was changed.
Installed production-source agreement was verified by the launcher. Synthetic
identities and fixed `TestModel`/`TestAuthorization` only; no paid provider traffic.

Final matched run IDs:

| Variant | Run ID | Local observation start/end |
| --- | --- | --- |
| A | `d17f8d9c9f9e4fdc89a64864065410c6` | 14:46:13-14:48:01 |
| B | `197cdc3a49854084917af999309bedd3` | 14:49:50-14:51:38 |

All four manifests, including preliminary/failed attempts, were retained and
disposed using only manifest-owned cleanup. Images, caches, contexts and evidence
were retained. Raw evidence lives under
`C:\Users\ADMIN\AppData\Local\Temp\pii-test-v1\<project>\evidence`.
Exact paths are in the summary. Frozen contexts/manifests are in their parent
directories; host drivers are also retained in B's evidence directory. Temporary
directory expiration remains a retention limitation; nothing was automatically erased.

## Prototype and controls

`scripts/test_stack_pg_pool_experiment.py` is imported only by the synthetic TEST
bootstrap when an explicit `/evidence/exp2-config.json` selects
`{"experiment":"pg-pool-v1","variant":"A"}` or `B`. No production module changed.
The launcher allowlist includes the prototype, measurement and correctness scripts.
Normal TEST launches without that file retain their existing composition.

| Concern | A: baseline | B: opt-in prototype |
| --- | --- | --- |
| Persistent HTTP/reconciliation loop | Original `Database.transaction()` | One `AsyncConnectionPool` owned by that exact loop |
| Activity loops | Original fresh connection per transaction | Same original behavior; no per-activity pool created |
| Bounds | Existing 5s connect timeout | 1-4 connections, 8 waiting slots, 2s acquire timeout; 5s connect timeout |
| Lifecycle | Context closes connection | Explicit `open(wait=True, timeout=5)`; close on owning loop after server/worker shutdown, 5s close bound |
| Transaction | Existing explicit transaction and `SET LOCAL statement_timeout = '15s'` | Same explicit transaction and timeout; commit/rollback before pool return |
| Health/reset | Fresh session | Supported checkout health check; async return reset, autocommit `DISCARD ALL`, driver isolation/read-only/deferrable defaults and row factory restored |
| Prepared statements | Existing default | Automatic preparation disabled on pooled connections; reset explicitly `prepare=False` |
| Telemetry / Dapr | Existing management | Unchanged |

Other pool bounds: one maintenance worker, 600s maximum lifetime, 60s idle shrink,
3s reconnect cycle. No resizing/tuning during performance measurement. The cap
applies to the persistent loop, not the sum of activity-loop connections.

Pool access requires object identity with the owning event loop. A foreign-loop
transaction delegates to the original adapter; foreign-loop pool close is rejected.
No Dapr activity scheduling or loop lifecycle redesign was attempted. Supported
mechanisms follow [Psycopg's pool documentation](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)
and [pool API](https://www.psycopg.org/psycopg3/docs/api/pool.html).

## Method, budget and preserved failures

The preliminary plan used two 30s quiescent/API/workflow blocks and a 10s warm-up.
Preliminary A completed (190s). Initial B failed during warm-up: POST 202,
foreign-owner 404, two owner reads 200, then 503. No B measurement phase began.
Logs showed nonexistent prepared statements during `DISCARD ALL` reset and
discarded connections. Its run `1dcf489cbb04426da42c0b4899ca03ef` and preliminary
A `e3bc473083294168804baa3dd86bc037` remain separate historical evidence.

The correction disables automatic statement preparation on reusable sessions and
executes reset without preparing it. This addresses the reset/cache failure class;
it does not special-case an error identifier or scenario. The failed source context
is retained. Fresh A/B stacks with the corrected, identical source were then used.
Only final matched results below enter the comparison.

Final schedule: one 10s warm-up journey, then two blocks of **18s quiescent,
18s API and 18s durable-workflow observation**, 118s per variant. Each API phase
has six scheduled detail/list pairs (12 requests) at 3s intervals. Each workflow
phase creates one `direct` tracking item, checks foreign-owner denial and polls
every 250ms until saved, capped at 20s. Both start with empty databases and one
warm-up item. Block 2 has more saved records in both variants; compare like blocks.
IDs differ because resources/users are independently owned; fixture definitions,
model outputs and row-count evolution are matched, not byte-identical identifiers.

Definition and cadence match; adaptive completion polling yields different total
HTTP counts: **48 A / 52 B including warm-up**, but both have exactly 24 scheduled
API reads, three saved journeys (one warm-up) and no errors in the corrected run.
Those differing polls limit workflow-phase CPU comparison. Timings use the runner
HTTP endpoint, not browser/gateway latency. A was executed before B; no randomized
ordering, confidence intervals or statistical significance claim.

Driver connect time excludes classification/logging. Transaction wall time includes
acquisition, `SET LOCAL`, body, commit/rollback and return/close. Reset runs in a
background pool task and is timed separately. Acquire time includes checkout
validation, not just queue wait. Body timers have different setup boundaries and
are not used as comparative SQL-execution evidence. Exclusive server SQL time is
UNKNOWN. A 1Hz persistent labelled observer reads database sessions/activity;
container cgroup CPU/memory is sampled about every 5s. Counter lag, short windows,
observer I/O and shared-host noise limit precision. CPU intervals inside each phase
are only about 10-16s; exact intervals are in the summary.

Generated observation/warm-up time was approximately **427s**, including the
preliminary A and failed B, plus approximately **23s** of focused/fault/restart
checks: approximately **7.5 minutes**, excluding preparation and disposal.
No additional performance trial followed the corrected comparison.

## Results

Session rates below are aggregate PostgreSQL counter deltas over approximately
17s between samples in each 18s phase. They are not separately attributed Dapr,
telemetry or health-check counts.

| Block/phase | Sessions/s A | Sessions/s B | PG CPU A | PG CPU B |
| --- | ---: | ---: | ---: | ---: |
| 1 quiescent | 3.524 | 0.470 | 4.91% | 3.11% |
| 1 API | 7.695 | 0.470 | 9.11% | 2.96% |
| 1 workflow | 8.400 | 2.584 | 6.61% | 3.24% |
| 2 quiescent | 3.407 | 0.470 | 4.36% | 2.60% |
| 2 API | 9.106 | 0.470 | 8.53% | 3.11% |
| 2 workflow | 9.869 | 2.761 | 4.20% | 4.77% |

CPU is percentage of **one core**, for the PostgreSQL container, including probe/
observer activity. API-phase CPU fell consistently; workflow-phase CPU did not.
This does not prove an equal percentage improvement in whole-application cost.

| Scheduled API reads | A mean / p50 / p95 | B mean / p50 / p95 | Median reduction |
| --- | ---: | ---: | ---: |
| Block 1, n=12 each | 107.65 / 110.38 / 135.65 ms | 57.68 / 56.56 / 74.93 ms | 48.8% |
| Block 2, n=12 each | 141.26 / 147.33 / 237.31 ms | 91.63 / 89.24 / 156.02 ms | 39.4% |

Small-sample p95 here is the observed maximum, not a stable tail estimate.
Workflow-to-saved times (n=1 per block/variant): **1.601 -> 1.285s** and
**2.772 -> 3.392s**. Scheduler/phase alignment and polling variability prevent
attributing either change to worker connection reuse: workers had none.

| Directly instrumented metric, all six final windows | A | B |
| --- | ---: | ---: |
| Persistent-loop physical connects | 647 | 1 |
| Persistent-loop transaction contexts | 647 | 671 |
| Activity-loop physical connects / contexts | 36 / 36 | 36 / 36 |
| All application physical connects | 683 | 37 |
| Persistent transaction mean / p50 / p95 | 16.02 / 14.71 / 24.04 ms | 7.66 / 6.77 / 13.18 ms |
| Persistent driver connect mean / p50 / p95 | 8.35 / 7.67 / 12.56 ms, n=647 | Only one measured pool growth connect; not a useful distribution |
| Pool checkout mean / p50 / p95 | N/A | 0.571 / 0.446 / 0.810 ms, n=671 |
| Pool return reset mean / p50 / p95 | N/A | 1.63 / 1.88 / 3.11 ms, n=671 |
| Normal workload connect/transaction failures | 0 / 0 | 0 / 0 |
| Sampled lock waits | 0 | 0 |

Persistent physical creation fell **99.85%**, and all instrumented application
physical creation fell **94.58%**. Four initial B pool sessions were created before
measurement; they are not hidden costs. One additional session was created during
measured operation as the bounded pool changed size. Thus the 671 checkouts
represent reuse, not 671 new sessions. These are client connect records, not
estimates obtained by subtracting aggregate database counters.

The physical-connect reduction is directly caused by reuse. Latency and CPU
measurements evaluate the complete prototype, including checkout health checks,
async cleanup and disabled automatic preparation, rather than isolating the
handshake alone. Shared-host/order variability is not independently eliminated;
no exact fraction of API latency or CPU is claimed as recoverable connect cost.

Both variants sampled two Dapr sessions throughout comparison. Its image,
PostgreSQL v2 component, default pool metadata and telemetry implementation were
unchanged. Their new-session counts and the residual probe/other session counts
remain **UNKNOWN**; occupancy does not independently count creation. After the
intentional database outage Dapr later had one idle session, outside comparison.

## Resource overhead and correctness

B pool size was **3-4** during measured checkouts; sampled available connections
ranged **0-3** at those instants (after borrowing), reaching zero briefly in a
workflow phase. This is not continuous peak instrumentation. Maximum checkout time
was **19.52ms**, with no acquisition timeout during measured work. Pool counters
and per-phase occupancy are retained. PostgreSQL cgroup memory was **86.4-90.6 MiB
A versus 95.5-100.9 MiB B**, consistent with an approximately 9-10 MiB increased
footprint, not an isolated per-pool allocation measurement. Runner memory ranges
overlapped (**132.3-146.6 versus 131.0-143.5 MiB**); no reliable process-memory
increase can be isolated. The new pool adds maintenance tasks, idle sessions,
checkout checks and reset SQL; CPU savings are net of those costs in this fixture.

Focused real-PostgreSQL checks passed for rollback/reuse, physical reuse after
clearing temporary tables, prepared statements, listeners, advisory locks, timeout
and search path; `SET LOCAL 15s`; cancellation rollback; actual owner/tenant-scoped
repository reads; foreign-loop fallback/close rejection; terminated-backend
detection/reconnect; bounded acquisition exhaustion; injected connect outage/recovery.
Default isolation settings are reset in code; a separate non-default isolation-level
mutation test was not run. No production IAM or least-privilege claim is made from
the synthetic migrator-role fixture.

The first correctness harness incorrectly expected 12 simultaneous calls to all
succeed while only eight wait slots were available during async reset. It failed
with bounded rejection; logs and its passed-prefix receipt are preserved under
`first-exp2-correctness*`. The revised check collects both success and explicit
backpressure, verifies committed rows, and verifies eight concurrent operations
succeed. It changes only the test harness, not the measured pool configuration.
Its exact stdin source/hash is retained separately; the performance contexts still
contain the original checker. No image or frozen context was edited to rerun it.

A real manifest-owned PostgreSQL stop returned expected HTTP **503**, followed
by **200** after start. Runner stop/start then completed fresh durable work in
**0.938s**, outside performance windows. This establishes new-work restart readiness,
not in-flight recovery across an interrupted paid operation. Final state: four
COMPLETED runs, 16 fixture model-call rows and 89 audit rows (including fault
diagnostics). All test pools reported explicit close; the server pool closed on
owned runner shutdown. No authorization or semantic controls were relaxed.

Verification: focused launcher pytest **66 passed, 4 Windows/POSIX skips**;
Ruff and formatting on five changed scripts passed; strict mypy on the pool module
passed (`--follow-imports=silent --ignore-missing-imports`). Earlier exploratory
typing/lint errors were corrected before final source freezing. The pool/live
correctness checks and bounded recovery receipts are retained. No broad regression,
browser, hosted CI or live semantic evaluation was run.

## Owner decision

**INVESTIGATE FURTHER**, specifically a bounded persistent-loop implementation
candidate if the owner wants to pursue it. The consistent API latency/CPU signal
and directly observed connection reuse are meaningful enough not to dismiss as
negligible. Exact magnitudes remain uncertain: sequential order, shared-host noise,
two small samples, evolving row counts and adaptive polling prevent statistical or
whole-DEV extrapolation. Prepared-statement reset failure shows that session hygiene
and driver state need explicit design and review before adoption.

Benefits do **not** extend to activity connection reuse in this prototype. Avoid
claiming a shared global async pool would solve that path or starting a loop-lifecycle
redesign. Any owner-approved adoption would need lifecycle/configuration ownership,
backpressure/error policy, session cleanup and dependency review as a separate
production change. No such change, further experiment, push, PR, merge or review
cycle was initiated here. Stop after Experiment 2.

Platform scope is the supported Windows host with Linux TEST containers; native
Windows application-pool operation was not established by these measurements.
