# Application PostgreSQL pooling implementation - 18 October 2026

**READY WITH CONDITIONS**: the localized opt-in implementation and focused checks
are ready for integration consideration. Keep the default disabled; retain the
normal latest-head CI/merge gates before integration. This report does not authorize
hosted execution, deployment, automatic DEV enablement or another independent
review cycle. No material correctness blocker remains from these checks.

## Scope and source

Dedicated branch `feat/postgres-connection-pooling`, separate worktree
`C:/Users/ADMIN/repositories/pib-postgres-pooling`, based on freshly fetched
`origin/sj-integrated` = `842cde681eed70083e7d86cfc00ac1cb5d3f6eb7`.
No push, PR, hosted CI, merge, deployment, model/provider request or independent
review was authorized or performed. Cluster 5 / PR #90 and frozen studies are untouched.
The original experimental worktree and its unrelated Microsoft integrity modification
are preserved. The new checkout also reports an unrelated integrity-file line-ending
difference; it is excluded from this change and every consumed source context.

The original [Experiment 2 report](postgres-connection-experiment2-2026-10-18.md),
reports and summaries are carried forward byte-for-byte from commit `16dea5e`.
Raw evidence remains at its original paths. None was rewritten or deleted. Only the reset/ownership design and the bounded
measurement schedule were reused; no prototype monkey patch enters production.

## Ownership and configuration

`Database` owns at most one `AsyncConnectionPool`, explicitly opened on the ASGI
lifespan loop before worker startup. Every transaction compares event-loop object
identity. HTTP and existing reconciliation tasks on that loop reuse the pool.
Dapr activities retain fresh connections on their short-lived loops. A foreign loop
cannot open, close or inspect the owner's pool. Instances without a started lifecycle
retain fresh connections, including migration commands and existing standalone tools.
A closed owner-loop pool does not silently fall back; construct a new Database for
a new lifecycle. Pools are never constructed per request or transaction.

The ASGI lifespan cancels and awaits reconciler tasks, stops the Dapr worker, then
closes the pool on its owning loop before acknowledging shutdown. A finally block
also closes it on startup failure or abnormal lifespan exit. Pool startup and close
use five-second bounds. Checked-out connections return through their context
managers; ASGI drains requests before normal lifespan shutdown. The pool's close
bound does not impose a new deadline on the existing Dapr worker shutdown.

Runtime composition reads these environment settings; the adapter itself has no
implicit environment behavior. TEST uses an explicit private evidence config file,
without allowing DEV configuration or credentials into its synthetic server.

| Setting | Default | Validation / meaning |
| --- | --- | --- |
| `PIB_POSTGRES_POOL_ENABLED` | `false` | Explicit boolean; invalid values fail configuration |
| `PIB_POSTGRES_POOL_MIN_SIZE` | `1` | 1-64, no greater than maximum |
| `PIB_POSTGRES_POOL_MAX_SIZE` | `4` | 1-64 physical sessions per instance/owned loop |
| `PIB_POSTGRES_POOL_MAX_WAITING` | `8` | 1-1024 queue entries; zero/unlimited rejected |
| `PIB_POSTGRES_POOL_ACQUIRE_TIMEOUT_SECONDS` | `2` | Finite, greater than zero, at most 60 seconds |

Additional fixed bounds: 5s connect timeout, one maintenance worker, 600s maximum
connection lifetime, 60s idle shrink and 3s reconnect cycle. There is no transaction
body replay on disconnect. Existing explicit transaction commit/rollback and
`SET LOCAL statement_timeout = '15s'` remain. Psycopg exceptions, pool timeout,
queue rejection and closed-pool errors retain `PERSISTENCE_UNAVAILABLE` /
`postgres_unavailable`; API mapping remains 503. Cancellation is propagated.

Checkout health checks reject dead sessions. Return reset clears SQL session state
using autocommit `DISCARD ALL`, restores driver isolation/read-only/deferrable defaults,
autocommit false and dict rows. Automatic preparation is disabled on reusable sessions;
reset executes with `prepare=False`. A failed reset causes Psycopg to discard the
connection rather than offer dirty state. The repositories do not customize driver
adapter registries or force explicit `prepare=True`; those are outside this contract.

`pool_stats()` exposes supported Psycopg counters only on the owning loop. No DSN,
SQL values, principal, user payload or credentials are emitted by the added numeric
TEST instrumentation. Production telemetry is unchanged.

Fallback: leave ENABLED absent/false and restart normally. This retains the original
connection-per-transaction implementation, including activity paths. No deployment
configuration is automatically enabled or edited. Rollback requires no schema or
state migration; disable and restart, or revert this implementation commit and
rebuild with the prior lock file.

Resource limits apply to each pool, not the entire process or PostgreSQL. Budget
`max_size * ASGI processes/Database instances`, plus concurrent fresh activity
connections, synchronous telemetry, Dapr's independent state-store connections,
health probes and administration. No PostgreSQL max_connections/roles/schema,
Dapr pooling, reconciliation cadence, business/authorization/retention logic,
workflow/publication authority or financial controls changed.

The runtime extra and Linux runtime hash lock add `psycopg-pool==3.3.3`. No other
runtime version changes or infrastructure components. Supported API references:
[Psycopg lifecycle/reset/health checks](https://www.psycopg.org/psycopg3/docs/advanced/pool.html)
and [pool API and counters](https://www.psycopg.org/psycopg3/docs/api/pool.html).

Proposed local DEV configuration: keep pooling disabled by default. For an explicit
owner-enabled trial, use 1 minimum / 4 maximum / 8 waiting / 2s acquisition. These
small bounds match the successful experiment without claiming capacity validation
or a universal optimum. They require reserving additional idle sessions; do not
copy them into persistent DEV automatically.

## Experimental corrections

The original first B warm-up failed with missing prepared statements following
DISCARD ALL. Disabling automatic preparation and preparing neither reset nor cleanup
addresses the general driver/server cache mismatch. The original failed source,
run `1dcf489cbb04426da42c0b4899ca03ef`, logs and evidence remain preserved.

The original concurrency checker expected all 12 simultaneous calls to succeed
with only eight waiting slots while asynchronous reset withheld connections. That
expectation conflicts with bounded admission. However, allowing arbitrary PortError
results would be insufficient correctness evidence. New tests separately require
all admitted work to succeed, hold the only connection and fill exactly two waiting
slots, require the next request to reject with the existing persistence category,
and require waiting requests to time out while capacity remains held. Recovery and
cancellation are checked separately. No pool limits or business assertions were
relaxed. Original `first-exp2-correctness*` receipts remain in the experiment evidence.

## Verification and measurements

### Correctness and tooling

- Windows Python 3.11 isolated venv: `python -m pytest
  tests/unit/test_postgres_pool.py tests/unit/test_local_test_stack.py
  tests/unit/test_local_test_stack_review.py -q`: **76 passed, 4 expected POSIX skips**.
  This includes ten pool configuration/lifecycle cases. Linux TEST also ran those
  ten cases together with the four final pooling integration tests: **14 passed**.
- Initial isolated PostgreSQL pytest selection: **10 passed, 1 failed**. The failure
  was the immediate post-saturation recovery assertion described below. Seven
  existing persistence cases passed: both `test_postgres_tracking.py` cases and
  these `test_postgres_runtime.py` cases: `test_canonical_receipt_replay_history_and_cas`,
  `test_atomic_start_and_replay`, `test_resume_durable_replay_and_immutable_evidence`,
  `test_operation_replay_and_budget_survive_repository_restart`, and
  `test_database_failure_is_bounded`. These exercise the default nonpooled fallback.
- All four final `test_postgres_pool.py` integration cases passed against the
  owned PostgreSQL database on both variants. A executed the exact final test
  functions from retained stdin source; B ran them with pytest from a temporary
  file plus the ten pool unit cases (14 passed). Frozen images/contexts were not edited.
- `python -m pytest tests/local_stack -q -p no:cacheprovider`: **1 passed per
  variant**, through the installed server, real PostgreSQL and real Dapr. The same
  durable witness **passed again after the pooled runner stop/start**.
- A real manifest-owned PostgreSQL stop returned **HTTP 503 in 2.016s**. After start,
  a bounded probe recovered **HTTP 200 in 0.922s**. The runner then stopped cleanly
  and restarted; HTTP recovered in **4.203s** and fresh durable work completed.
  These faults occurred after all performance windows. This does not establish
  recovery of an interrupted paid operation or replay safety beyond existing tests.
- Ruff lint and `ruff format --check`: **passed** on the ten affected Python files.
- Strict `python -m mypy src/pib/adapters/postgres/database.py
  src/pib/adapters/postgres/pool.py src/pib/bootstrap/runtime_server.py
  src/pib/bootstrap/durable_runtime.py`: **passed**, without ignores or relaxed flags.
- `git diff --check` on the scoped implementation/docs: **passed**.

The final pool integration cases cover commit/rollback, repeated physical reuse,
SET LOCAL, clearing temp tables/listeners/prepared SQL/advisory locks/search path,
nondefault driver isolation/read-only/deferrable reset, actual owner/tenant repository
reads, concurrent admitted requests, exact queue rejection, acquisition timeout,
acquisition and transaction cancellation, dead-session replacement, mid-transaction
disconnect without replay, foreign activity-loop fallback and open/close rejection,
closed-pool classification, unavailable startup and explicit close. The SQL-error
case confirms the existing persistence classification and later recovery.

**Preserved implementation-test failure:** after two queued requests timed out,
the first test immediately submitted recovery work while Psycopg still held those
entries in its queue until background reset returned a connection. The recovery
call correctly rejected. A repeated diagnostic run reproduced the failure and
retains the complete traceback in `pool-integration-first-visible.txt`. No production
code or pool bound changed. The final test observes both `pool_available == 1` and
`requests_waiting == 0` within **one second**, then requires successful recovery.
Queue-observation loops also have one-second deadlines. Saturation assertions still
require exact persistence-category rejection and both admitted waiting calls to
time out while the connection is held; they accept no unexpected exception. This
synchronizes a documented asynchronous lifecycle rather than weakening correctness.
It also documents that 503 backpressure can briefly continue after callers time out.
Final test source SHA-256:
`5c79bad532cf8ee0702177bf4ad9214dc70d13009ef344d996b0c6e02d0ec0de`.

Not run: broad regression/load/stress, frontend/Vitest/TypeScript/browser suites,
full fresh-clone/onboarding acceptance, hosted CI, native-Windows PostgreSQL pool
execution, paid/live-model evaluation, frozen studies and a new independent review.
The installed immutable Linux TEST snapshot passed the launcher's source-agreement
check; that is narrower evidence than full fresh-clone readiness. Deterministic
models and synthetic authorization establish control paths, not semantic quality
or DEV IAM acceptance. The model/provider spend for this task is **zero**.

### Matched A/B method and provenance

One comparison only: disabled A then enabled B, each a fresh isolated Issue #91
stack. Both consumed file maps match exactly, context SHA-256:
`71b6866efbfb2225e576c11a15b6134f0277be41c87c3409a27811203956a94a`.
Source was uncommitted and explicitly hashed, based on `842cde6`; commit identity
alone does not identify the measured candidate. Final source differs from the
frozen candidate only by tracked line-ending normalization and the test-only recovery
synchronization above; production Python content is equal after newline normalization.
The four historical reports/summaries were subsequently copied unchanged and docs
were completed after measurement. The same numeric TEST instrumentation and schedule
were installed in both images; only `pool-config.json` enablement differed. No pool
settings, source or infrastructure were tuned between A and B.

| Variant | Run ID | Local IST measurement windows (excluding warm-up) |
| --- | --- | --- |
| A, disabled | `e8d7f2a73e3247f595e9d6566b9d098c` | 15:03:49-15:05:37 |
| B, enabled | `110b8be96ebe402cac30b78c074dcb09` | 15:08:15-15:10:03 |

Each variant: one 10s warm-up followed by two blocks of 18s quiescent, 18s scheduled
API reads and 18s durable workflow observation: **118s per variant / 236s total**
including warm-up. Each API block schedules six detail/list pairs at 3s intervals,
12 reads per block, with the same saved-row evolution. Three direct saved journeys
per variant include warm-up. Both start with empty databases. Adaptive completion
polling produced 50 A / 51 B requests, including warm-up; scheduled API counts remain
identical. No extra comparison or performance retry was performed.

Python 3.11.17, PostgreSQL 17.6, Psycopg/binary 3.3.6, pool 3.3.3, Dapr SDK/workflow
1.18.3 and sidecar 1.18.4. Linux containers on the same Windows Docker Desktop engine
as Experiment 2. The [machine-readable summary](postgres-pooling-implementation-summary-2026-10-18.json)
contains exact image IDs, package inventories, raw-file hashes, intervals and counters.
The runner image IDs differ because labels, manifests and fingerprints identify
independently owned runs; consumed code/dependencies match. Ownership/engine/resource
checks preceded launch, faults and disposal. Only one candidate stack ran at a time;
no existing DEV resources, Docker settings, schemas or credentials were altered.

### Results

| Scheduled API reads | Disabled A median / mean / max | Enabled B median / mean / max | Median reduction |
| --- | --- | --- | --- |
| Block 1, n=12 each | 134.85 / 139.02 / 183.81 ms | 38.52 / 51.51 / 92.86 ms | 71.4% |
| Block 2, n=12 each | 204.24 / 189.62 / 262.75 ms | 64.01 / 84.89 / 229.54 ms | 68.7% |

| Block/phase | New database sessions/s A / B | PostgreSQL CPU A / B |
| --- | --- | --- |
| 1 quiescent | 3.579 / 0.469 | 6.08% / 3.85% |
| 1 API | 7.692 / 0.470 | 10.47% / 3.54% |
| 1 workflow | 9.806 / 2.878 | 6.35% / 2.36% |
| 2 quiescent | 3.406 / 0.470 | 5.92% / 2.59% |
| 2 API | 9.221 / 0.528 | 10.71% / 3.42% |
| 2 workflow | 10.513 / 2.525 | 8.35% / 2.36% |

CPU is PostgreSQL cgroup usage divided by wall time, percentage of **one core**,
including observers/probes. Five-second host samples yield short within-phase
intervals; exact endpoints are retained. New sessions/s comes from cumulative
PostgreSQL database counters sampled by a separate persistent observer every second,
not the directly instrumented application counts below.

| Application metric, six measurement windows | A | B |
| --- | ---: | ---: |
| Persistent-loop physical connections | 668 | 1 |
| Activity-loop physical connections | 36 | 36 |
| All application physical connections | 704 | 37 |
| Persistent-loop transactions | 668 | 704 |
| Activity-loop transactions | 36 | 36 |
| Connect / transaction failures | 0 / 0 | 0 / 0 |
| Measurement / CPU-observer errors | 0 / 0 | 0 / 0 |

Physical connections fell **94.7% overall**, **99.85% on the persistent loop**.
B also created **three persistent connections before measurement**, including
startup/warm-up; the fourth was created inside the measured windows. Idle sessions
and growth costs are not hidden. Activity paths retained exactly 36 fresh connects.
Pool size observed at transaction boundaries was **3-4**, available **0-3**.
Supported pool counters between first/last measured transaction snapshots show
**3 queued acquisitions, 46ms accumulated wait, zero request errors**. These are
sampled counter deltas, not continuous peak or per-request tail measurements.
The raw `acquire` event times include transaction entry and SET LOCAL, so they
must not be described as isolated pool-checkout or SQL execution time.

Workflow-to-saved times (one each per block): **2.935 -> 2.752s** and
**3.494 -> 2.396s**. This does not establish a general workflow improvement:
activities do not reuse pool connections, and polling/scheduler alignment varies.
PostgreSQL memory ranged **86.3-90.3 MiB A / 93.0-99.8 MiB B** in these windows;
this is a fixture-level range, not an isolated per-connection memory allocation.
Runner CPU/memory and whole-system savings are not established.

**Interpretation:** connection reuse is directly reproduced. API latency and
PostgreSQL CPU improve in both matched blocks, repeating Experiment 2's direction,
with a larger and therefore variable magnitude. Exact performance gains, stable
tails, capacity and whole-DEV savings remain inconclusive. Sequential order,
shared-host noise, small n, evolving row counts and differing workflow poll counts
prevent a statistical-significance or universal 70% latency claim. The complete
pooled adapter (health checks/reset/disabled automatic preparation) is measured,
not an isolated connection-handshake intervention.

## Exact change inventory and integration conditions

- `src/pib/adapters/postgres/database.py`: owned lifecycle, pooled/fresh selection,
  supported stats and pool-failure translation; migration SQL unchanged.
- `src/pib/adapters/postgres/pool.py`: validated adapter-local settings and reset.
- `src/pib/bootstrap/runtime_server.py`: environment composition and ASGI lifecycle.
- `src/pib/bootstrap/durable_runtime.py`: nonlocal runtime composition settings.
- `pyproject.toml`, `requirements-runtime.lock`: pinned companion pool dependency.
- `tests/unit/test_postgres_pool.py`, `tests/integration/test_postgres_pool.py`:
  focused lifecycle/configuration and actual PostgreSQL correctness evidence.
- `scripts/test_stack_probe.py`, `scripts/local_test_stack.py`: explicit TEST-only
  configuration/instrumentation and narrow frozen-context allowlist additions.
- `scripts/test_stack_pool_metrics.py`, `scripts/test_stack_pool_measure.py`:
  bounded numeric instrumentation and identical A/B workload, TEST-only.
- `README.md`, `docs/status/current-project-status.md`,
  `docs/architecture/current-working-system.md`, `docs/onboarding/developer-setup.md`:
  link ownership/configuration/rollback guidance.
- This report and `postgres-pooling-implementation-summary-2026-10-18.json`.
- The four `postgres-connection-experiment{1,2}[-summary]-2026-10-18` report/summary
  files: historical originals carried forward byte-for-byte, with no content changes.

No domain contract, SQL migration or financial ledger changed. Existing five review
lanes remain intact; this is Product & Platform connection management. This task
commissions no additional independent review cycle. The focused scope is ready for
a reviewable future PR after owner authorization, with default-off behavior and
honest unrun-suite/native-Windows/capacity limits retained. Integration still requires
the repository's normal latest-head gates; no silent merge is proposed.

Hosted CI estimate for a future authorized ready PR: Foundation scope/gate plus
both FAST jobs and the INTEGRATION job, and onboarding if routed. Their existing
timeout ceilings sum to **34 Foundation runner-minutes + up to 3 onboarding = 37
Linux runner-minutes per attempt**. This is a conservative configured ceiling, not
a measured forecast or currency quote; actual runtime/cache effects and the account's
billing rate are unknown. No FULL, broad hosted run or paid budget is requested here.
Hosted CI spend for this task: **zero**.



## Evidence retention and rollback handoff

Both new TEST stacks were retained and disposed with manifest-owned cleanup only.
Containers, networks and disposable fixture volumes were removed; image/build caches
and original evidence directories remain. Raw events, measurements, failures,
corrected test sources, fault receipts, manifests and frozen source contexts are
also archived outside temporary storage in the ignored local directory
`local-dev-private/postgres-pooling-2026-10-18/`:

- `A.zip`: SHA-256 `0a3dfbd4fd8f5923b1f3159422cee2a6e8f07a983bbae9681debd08c98c7e2ca`.
- `B.zip`: SHA-256 `ee85c3f9e2cb7da04acb347d25a42f4ad4c0cd387b844ce6fff4715249cf9b29`.

These archives are forensic copies, not valid relocated lifecycle manifests; do not
use them to operate resources. The machine-readable summary records exact absolute
archive/original paths and hashes. They are intentionally untracked local evidence,
so sharing or deleting the worktree requires separately preserving those archives.
Historical Experiment 2 raw evidence remains at its original paths; this task did
not move or dispose those historical resources/evidence.

Operational rollback is configuration-only: set `PIB_POSTGRES_POOL_ENABLED=false`
and restart the application through the existing operator workflow. There is no
schema rollback, new container or data transformation. Code rollback can revert
this one implementation commit and reinstall the prior runtime dependencies.
No persistent DEV environment was changed during implementation or verification.
