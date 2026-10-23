**23 October 2026: new developers should use the [short cross-platform guide](developer-quickstart.md).**
`python dev.py up` needs no AWS SSO or provider keys and uses its own disposable
installation. This document describes the existing Windows owner/operator DEV
stack; its AWS requirements apply to real Platform IAM/provider execution.

**21 October 2026: provider setup correction.** The
[Provider Administration guide](provider-administration-local-dev.md) supersedes
earlier normal-app provider/model enablement instructions below. Initial Admin
startup needs no provider keys. PostgreSQL governs enablement/model selection;
configured provider budgets are stored **but not yet enforced**. Existing campaign
and programme financial safeguards remain binding. Earlier deployment/evidence
instructions remain historical and do not grant new spending authority.

# Local Docker DEV: Responsibility #1

Cluster 6 continuation: [integrated engineering/setup report](../implementation/cluster6-engineering-report-v0.2.md).
The Provider Administration candidate extends migrations through 0042. Semantic execution requires a **new** approved
inclusive allowance; no calls are authorized by engineering implementation alone.
Explicit optional `PIB_LOCAL_CONVERSATION_CONFIG` and `PIB_LOCAL_FEEDBACK_CONFIG`
point to approved JSON files inside the existing `/acceptance` mount. Missing or
incompatible identity, privacy, restore, source or financial configuration fails
closed. Leave them unset for ordinary unfunded startup. No new DEV IAM permission
or cloud resource is introduced. Earlier setup details below retain their dates.

This workbench runs the existing production composition: PostgreSQL, Dapr
Workflow, PlatformIAM, OpenAI and canonicalization. It is local Windows DEV;
platform IAM requests go only to `https://api-dev.suyogjoshi.com`.

## Prerequisites

- Docker Desktop with the Linux container engine, Compose v2, outbound HTTPS,
  and enough memory for Python, PostgreSQL and Dapr.
- Windows PowerShell 5.1 or newer, AWS CLI v2, and the two profiles in
  [AWS DEV access](aws-dev-access.md).
- A provider API key from your existing approved source only when separately
  authorized paid execution needs it. Initial Admin startup needs no provider key.
  Never paste credentials into a command saved in shell history.
- Host Python 3.11 with `.[dev,openai,runtime,iam]` for repository checks and
  the explicit smoke client. The image uses Python 3.11 and hash-locked Linux
  dependencies; Docker/Dapr/PostgreSQL bases are pinned by digest.

Python 3.11 is the sole supported baseline. Future upgrades need separate
evaluation and approval. See the [CI/local profiles](ci-execution-policy.md).

The supported OpenAI selection is `gpt-6-sol`; PostgreSQL initially leaves it
unselected and the provider disabled. Defaults preserve the existing Runtime smoke rates:
standard input $2/M and output $10/M, per-token values `0.000002` and `0.000010`
from `scripts/runtime_smoke_worker.py` and the recorded Runtime evidence.
They are conservative estimates without cached-input discounts.

## First setup and daily commands

Run from the repository in Windows PowerShell:

```powershell
aws sso login --profile platform-dev-sso
aws sts get-caller-identity --profile platform-dev-sso
aws sts get-caller-identity --profile pii-dev-workload
.\scripts\local-dev.ps1 build
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 status
.\scripts\local-dev.ps1 logs
.\scripts\local-dev.ps1 logs -Service pii-runtime-dapr
.\scripts\local-dev.ps1 config
.\scripts\local-dev.ps1 restart-app
.\scripts\local-dev.ps1 down
```

`up` builds the application and Dapr probe images, starts PostgreSQL, runs the
four migrations, starts the control plane/sidecar and waits for application
health. The migrator uses a transaction lock and version registry, so repeated
startup is safe. `migrate` is a one-shot service using the same application image;
an exited status of 0 is success.

The launcher explicitly reads the committed `.env.example` for non-secret
defaults. A local `.env` is never automatically consumed. Host environment
overrides take precedence. `config` validates Compose and lists service names
without rendering interpolated credentials. Do not run unrestricted
`docker compose config` while secret environment variables are set.

## Services, ports and persistence

| Service | Purpose | Host exposure |
| --- | --- | --- |
| `postgres` | PostgreSQL 17, `pii_dev` database | none |
| `migrate` | migrations 0001–0004 and PII DML grants | none |
| `dapr-placement` | Dapr 1.18.4 placement | none |
| `dapr-scheduler` | Dapr 1.18.4 scheduler/embedded etcd | none |
| `pii-runtime-dapr` | sidecar, app ID `pii-runtime`, ports 3500/50001 inside network | none |
| `pii-runtime` | `pib-runtime`, ingress and durable worker | `127.0.0.1:8123` |

Compose project and network: `pii-local-dev`. Set host `PIB_HTTP_PORT` to a free
port if 8123 conflicts. PostgreSQL and Dapr are never published to the LAN.
The infrastructure verifier currently uses default port 8123.

| Named volume | Persistent contents |
| --- | --- |
| `pii-local-dev-postgres-data` | PII `pii` schema and separate Dapr tables |
| `pii-local-dev-scheduler-data` | scheduler embedded etcd data |
| `pii-local-dev-config` | generated local database password, mode 0600 |

The launcher generates the database password once in its owned Docker volume,
then reads it into process memory for Compose. Losing the config volume while
retaining PostgreSQL requires restoring that password; use explicit reset only
when all local data may be discarded. Database credentials are DEV credentials;
they are never committed. Dedicated `pii_migrator`, `pii_app` and `pii_dapr`
roles separate DDL, PII DML and Dapr tables. PII uses schema `pii`; Dapr uses the
existing `dapr_workflow_` prefix and `dapr_workflow_metadata` table.
`actorStateStore: "true"` is retained. No Dapr table is canonical domain state.

## Temporary AWS credentials

`up` and `restart-app` first verify account `533267271027` and the exact
`assumed-role/PiiDevWorkloadRole/` ARN prefix. They capture temporary credentials
using `aws configure export-credentials --profile pii-dev-workload --format process`,
check expiry, and inject values through Compose's inherited process environment
only into `pii-runtime`. The prior host process environment is restored in
`finally`. No credential export file or AWS directory mount is used.

The expiry is printed without credentials. Static container credentials cannot
refresh themselves. Before expiry, or after a credential-related denial:

```powershell
aws sso login --profile platform-dev-sso
.\scripts\local-dev.ps1 restart-app
```

This recreates only the application container, retaining the sidecar, database,
control plane and volumes. Durable runs, waits, operation results and budget
usage survive. Docker administrators can inspect runtime environment values in
Docker's container metadata; restrict Docker access. Memory-only handoff means
no host credential files, build layers or Compose output, not invisibility from
Docker's container configuration. OpenAI is likewise app-only runtime config.

## Unpaid health, readiness and infrastructure proof

```powershell
Invoke-RestMethod http://127.0.0.1:8123/healthz
.\scripts\local-dev.ps1 readiness
.\scripts\verify-local-dev.ps1
```

For an encrypted credential installation, add `-ProviderCredentials` to the
launcher and verifier commands above. The verifier refuses to restart an encrypted
runtime without that switch. It performs writes/restarts and requires separate
owner-approved maintenance; see [credential operations](provider-credentials-local-dev.md).

`healthz` returns only dependency booleans, including a currently connected
workflow worker; it reveals no run/user data and makes no model request.
The authenticated readiness command prompts for a bearer session with hidden
input, passes it to the app on stdin, validates DEV `/me`, verifies container
STS identity/expiry and signs real DEV IAM authorization. It also checks
OpenAI/config presence without invoking OpenAI.

The infrastructure verifier writes a marker in a separate `local_dev` probe
schema, restarts app/sidecar/scheduler/placement, performs normal `down/up`,
checks the marker survives, and checks credential isolation and image history.
Its evidence file contains no secrets. Full workflow continuation is proved
separately by the authenticated bounded smoke.

## Human bearer session and explicit paid smoke

Sign in at [DEV login](https://dev.suyogjoshi.com/learn/) using the normal email
OTP flow. Successful login opens My Learning. The website keeps its session in
browser Session Storage. In Chrome DevTools → Application → Session Storage →
`https://dev.suyogjoshi.com`, copy the value of `sj_learner_access_token` into the
hidden PowerShell prompt when needed. Do not paste it into chat, a repository
file, `.env`, a command argument or a transcript. Clear your clipboard afterward.
The Runtime validates `/me` and derives your principal; never substitute a
hard-coded user ID. The bearer session is ingress-only and never enters durable
Runtime state.

The existing `scripts/smoke_dev_iam.py` accepts the subject from authenticated
DEV `/me` and verifies allow, malformed, unsupported action and developer-role
denial. The local smoke wrapper derives that subject automatically.

```powershell
# Hidden bearer prompt; unpaid readiness and all four live DEV IAM cases:
.\scripts\local-dev-smoke.ps1 readiness
# Explicit paid deployment smoke, only after infrastructure is stable:
.\scripts\local-dev-smoke.ps1 smoke
# Isolated real PostgreSQL and Dapr integration (no provider credentials):
.\scripts\test-local-dev.ps1
```

The paid runner refuses to start if its evidence file already exists. Review
previous run IDs and uncertain paid operations before authorizing another run;
do not delete evidence just to retry. The isolated integration helper uses a
separate `pii_local_tests` database and Dapr namespace `pii-local-tests` and removes
only its owned transient sidecar. Its fake provider/principal fixtures are
test-only; the normal deployment and live HTTP smoke retain real PlatformIAM.

The first deployment probe exposed `CONTEXT_SCOPE_DENIED`: the Agent requested
the current conversation turn, but the smoke request had not included that
owned turn in its declared `conversation_evidence_refs`. The Runtime correctly
failed closed. The client now explicitly declares that conversational ref.
`local-dev-smoke.ps1 continue-smoke` is a one-time guarded continuation for this
diagnosed fixture error: it verifies the old runs are terminal with no unsettled
MODEL operation, preserves the completed direct receipt and failed-attempt
usage, and retries only clarification if prior spend plus its $0.45 cap remains
below $0.90. It changes no IAM, Runtime authorization or semantic behavior.

The bounded deployment smoke uses the normal HTTP start/status/resume routes,
first the requested direct coding-agent Intent, then an ambiguous weekly Intent.
It checks WAITING across application restart and resumes the same run.
Its two per-run budgets total at most $0.90; it does not run corpus evaluation,
DEV/VAL/HOLDOUT or tune semantics. Sanitized evidence retains run IDs, canonical
receipts, usage and outcomes, never credentials or full semantic content.

## Recorded verification

The assembled Docker deployment passed unpaid readiness, the four real DEV IAM
cases (200 allow, 400 malformed, 400 unsupported action, 403 developer-role deny),
and both authenticated semantic smokes. Direct and clarification/resume produced
CanonicalIntent version 1, with respectively two and three model calls, zero
retries and zero model replays. The clarification remained waiting through
app, sidecar, scheduler and placement restarts and resumed the same logical run.
Both completed receipts and usage survived normal `down/up` unchanged.

Total estimated model spend was $0.057212, including the diagnosed first failed
clarification attempt (one additional model call). Exact run IDs, references,
usage, failure history and restart results are in
[semantic smoke evidence](local-docker-dev-smoke-evidence.json) and
[infrastructure evidence](local-docker-dev-infrastructure-evidence.json).

Verification: default complete pytest collection 436 passed / 45 infrastructure
tests skipped; the isolated PostgreSQL integration and two Dapr transport tests
passed all 45 selected tests. The broader A1-A14 conformance suite was not rerun,
as deployment verification deliberately uses the assembled live HTTP path.
Ruff, format check, strict mypy, wheel/sdist build, Docker build and Compose
configuration validation passed. No semantic prompts, architecture or IAM
authorization boundary changed.

## Destructive reset

```powershell
.\scripts\local-dev.ps1 reset
```

This warns and requires the exact confirmation `RESET pii-local-dev`. It removes
only this Compose project's containers, network and three named volumes.
It permanently discards local PII, canonical, workflow and scheduler state.
Normal `down` preserves every volume. No prune command or unrelated resource
deletion is used.

## Troubleshooting and recovery

- Docker unavailable: start Docker Desktop and select Linux containers. Verify
  `docker version` and `docker compose version`.
- SSO expired: complete `aws sso login --profile platform-dev-sso`; verify both
  STS profiles, then `restart-app`. Never replace SSO/MFA with test identities.
- Migrations fail: inspect `local-dev.ps1 logs -Service migrate` and PostgreSQL
  logs. Startup is gated on migration success. Do not manually edit PII tables.
- Dapr unavailable: inspect sidecar, placement and scheduler logs. Restart the
  affected project container; health waits for the workflow stream to reconnect.
  Persisted waits/outbox commands remain in PostgreSQL.
- HTTP 403: verify DEV bearer session, workload expiry and ACTIVE USER eligibility;
  no bypass adapter exists. Re-login and supply a fresh session when required.
- Port conflict: set `$env:PIB_HTTP_PORT` before `up`; use that port in clients.
- Model failure: inspect bounded Runtime error/usage. Ambiguous paid operations
  fail closed and need explicit reconciliation; restarting must not blindly
  repeat a possibly charged call. Do not rerun paid smoke blindly after failure.
- Changed pricing/model: use explicit reviewed configuration; suspended runs
  carry the complete version/configuration fingerprint and may reject changes.

Never commit AWS keys/tokens, SSO caches, `.aws`, real `.env`, OpenAI keys,
bearer sessions, OTPs or credential exports. `.dockerignore` is a build-context
allowlist excluding caches, local secrets, tests and evaluation artifacts.
Use `git diff --check`, secret-pattern checks and the regular test/lint/type/build
checks before committing. Keep the implementation PR unmerged for review.


### Single-attempt funded local allowances

A newly approved local acceptance ledger can opt into
`single_attempt_per_operation: true`. Before provider dispatch, the local funding
wrapper then rejects repeated operation identities and stops all further calls
if an earlier entry is incomplete or lacks token usage. Reservations remain
retained. Existing ledgers without this option keep their previous behavior.
This complements the SDK's disabled retries; it does not authorize new spend,
release reserves, change Runtime contracts or replenish an old allowance.
