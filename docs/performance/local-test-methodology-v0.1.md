# Local TEST operator and measurement method v0.1

18 October 2026. Read the [architecture and limitations](local-test-architecture-v0.1.md).
All commands are opt-in. Never point existing integration helpers at DEV to obtain
this evidence. PR #90 and its preserved databases/logs are excluded.

## Prerequisites and setup

This operator recipe is supported only for the demonstrated Windows/Docker Desktop
workflow. Linux controls tested inside disposable containers do not establish
Linux-host ACL provisioning support. Do not use an unverified Linux-host ACL
configuration as an accepted Issue #91 environment.

Use Python 3.11, Docker Desktop/Linux containers, existing project frontend
dependencies and installed Chrome. The existing cached Dapr test-capable images
(`pii-dapr-sidecar:local-dev`, `pii-dapr-placement:local-dev`,
`pii-dapr-scheduler:local-dev`) and `pii-postgres:local-dev` (built from `infra/postgres`) must exist. Creation
resolves their exact IDs; it does not rebuild, replace or restart DEV images.
Missing prerequisites fail closed. Do not run DEV startup just to supply them.

Build the UI and make a manifest using your short contributor identifier:

```powershell
npm --prefix web run build
$manifest = & .venv-ci/Scripts/python.exe scripts/local_test_stack.py create --owner alice
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py up --manifest $manifest
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py status --manifest $manifest
```

The image build can download public pinned Python packages. It forwards no
provider credentials or SSH/build secrets. There is no paid model/search work.
Use a normal authorized Docker installation; registry authentication is Docker's
own mechanism, not copied application credentials. Do not publish full Docker
configuration, environment values or raw logs.

To reproduce an earlier run, compare its consumed file/context hashes and package
inventory, not just its Git SHA. An intentionally dirty or patched tree is labelled
as such. Build a new manifest after changes; contexts are frozen. Changing browser
test/config/package-lock files after creation also rejects browser execution.

## Focused execution and retained evidence

```powershell
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py run --manifest $manifest
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py browser --manifest $manifest
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py retain --manifest $manifest
```

`run` executes only `tests/local_stack/test_boundary.py` in the image. It witnesses
synthetic authenticated HTTP creation, foreign-owner denial, actual PostgreSQL/Dapr
canonical completion and stable readback. `browser` runs the separate Playwright
configuration and one Chrome sign-in/create/Saved journey against that exact
manifest. No Vite server, DEV server reuse, account session or live IAM is involved.
These are fixture control-path witnesses, not semantic-quality or full UI coverage.
The broader integration/full suite is not routed through this launcher.

Each witness is attempted once per manifest. Failure preserves state/evidence;
make a fresh run for a new attempt. Do not edit flags to relabel or repeat it.

The evidence directory beside the manifest contains:

| File | Meaning |
| --- | --- |
| `runtime.json` | Python/package inventory and consumed source fingerprint |
| `installed-source.json` | Installed production Python/source agreement |
| `schema.json` | Actually applied migration versions |
| `junit.xml` | Selected pytest result and combined testcase duration |
| `timings.jsonl` | Separate pytest phases, migrations and SDK worker lifecycle |
| `browser.json` | Allowlisted Playwright status, counts and duration only |
| `faults.jsonl` | Explicit owned fault actions and monotonic timestamps |
| `retained.json` | Resource/image/context receipt |
| `disposal-receipt.json` | Targets validated before cleanup |

The manifest retains execution/run identity, engine/image/resource IDs and
results. Raw evidence stays outside Git. Export/copy that directory to another
private location before normal OS temporary-directory expiration if longer
retention is needed. There is no automatic retention deletion.

## Two-stack negative witnesses

Create and boot a second manifest, then explicitly select both on the host:

```powershell
$env:PII_TEST_FIRST_MANIFEST = $manifest
$env:PII_TEST_SECOND_MANIFEST = $secondManifest
try {
  & .venv-ci/Scripts/python.exe -m pytest tests/local_stack/test_host_isolation.py -q -p no:cacheprovider
} finally {
  Remove-Item Env:PII_TEST_FIRST_MANIFEST,Env:PII_TEST_SECOND_MANIFEST
}
```

The opt-in host tests verify foreign DSN/app-ID, worker-fault, volume-cleanup and
occupied-port rejection; compare peer start identities; test direct foreign
PostgreSQL network refusal; and compare installed production sources. They never
select DEV resources. Run the focused deterministic guard tests separately:

```powershell
& .venv-ci/Scripts/python.exe -m pytest tests/unit/test_local_test_stack.py -q
```

For disposal non-interference, record the surviving TEST stack's container IDs,
start timestamps and `SELECT count(*) FROM pii.runs` before and after disposing
its peer. For DEV, read only container identities/start times/restart counts,
volumes, database/role names and migration registry. Normal background DEV writes
may continue; do not claim byte-for-byte immobility of an active database.

## Controlled fault and disposal

```powershell
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py fault --manifest $manifest --service runner --fault-action kill
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py fault --manifest $manifest --service runner --fault-action start
```

Readiness and a subsequent unused witness establish new-work capability after
restart. They do not establish in-flight workflow recovery. Docker start alone
does not establish SDK readiness. PostgreSQL/sidecar targeting exists but this
milestone exercises only worker crash/start followed by fresh work. No in-flight
recovery witness or A1-A14 sweep is included in this milestone.

After retaining evidence, explicitly dispose only the manifest's TEST state:

```powershell
& .venv-ci/Scripts/python.exe scripts/local_test_stack.py cleanup --manifest $manifest --discard-state
```

There is no automatic image/cache deletion or recursive host directory cleanup.
For an interrupted setup, use `retain` to recover validated receipts; it does not
resume verification. Ambiguous/missing/replaced resources stop cleanup rather
than silently adopting them. Retain errors and inspect before manual recovery.

## Timing interpretation

Observer format v1 uses `format_version`, event name and `monotonic_ns`.
Migration events have a separate `migration_version`; test nodes are hashed.
Records are strictly bounded to 512,000 bytes per timing stream, including the
complete next encoded row, under a file lock. Observer I/O failures
do not change application/test outcomes. Failure traceback/captured streams are
removed from selected pytest reports while FAIL and phase remain unchanged.
The selected JUnit is generated from hashed test IDs, phase outcomes and durations
using atomic no-follow writes; arbitrary exception/captured output is omitted.
Each command retains at most 1,000,000 bytes of stdout and counts/discards stderr
under the same per-stream bound while reading. Excess output stops the command;
the browser summary bound is 4,096 bytes. Playwright uses a restricted reporter,
suppressed page snapshots, sanitized failure errors and `preserveOutput: never`.
Browser stdout/stderr and full Playwright JSON are not retained. This protects the
fixed synthetic witness; it is not a general sanitizer for arbitrary new tests,
reporters, attachments or compromised browser dependencies. Incomplete witnesses
have a persisted UNKNOWN outcome before invocation and TIMEOUT on caught deadline
expiry. Kill/power loss can leave UNKNOWN; never infer PASS from missing output.

Pytest setup/call/teardown durations are measured independently. Worker spawn is
the in-process SDK worker start invocation, readiness is successful SDK start
return, and exit is SDK stop completion. PID and manifest worker ID link them to
the container; these do not measure Docker creation or interpreter startup.
Crash kill has a host fault receipt and may lack a worker-exit event by design.

Migration timings cover each version's migrate/check and the aggregate pass;
nested durations are not additive. Call duration includes application work and
polling/waiting. Database connect/query/event-loop spans are not implemented.
Process monotonic clocks are not cross-machine wall clocks. Preserve JUnit and
browser timestamps for coarse correlation. Observer overhead is not independently
calibrated; do not use these few witnesses as a Windows/WSL performance benchmark.

## Opt-in cohort profile (Issue #99)

The default boundary profile retains the two-user pilot suite. Explicit
`create --profile cohort-v1` instead runs the fixed eight-user journey selectors
and selects the email/OTP-free browser subset. After an owned runner stop/start,
`cohort-check` performs a one-time read-only state witness. See the
[bounded recipe and limitations](../quality/eight-user-cohort-v1.md).
