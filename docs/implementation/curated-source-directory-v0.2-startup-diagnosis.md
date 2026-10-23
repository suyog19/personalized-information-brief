# Source Directory preflight recovery: Blocker 1 startup diagnosis

21 October 2026. Scope: diagnose the local application exit, apply a safe minimal
correction if possible, and perform non-paid startup/readiness checks. Tariff/token
plans, experiment accounting, IAM, privacy policies and source rights are excluded
from modification. Stage D/E evaluation and browser acceptance remain stopped.

## Root cause

The current `pii-local-dev-pii-runtime-1` container still uses the historical
`pii-c6-terminal:local` image and Cluster 6 completion/terminal Compose overrides,
rather than only the repository's base Compose configuration. Its entrypoint is
`python /c6-campaign/launch.py`. The image was created on 19 October 2026 at
13:27:07 UTC; its image ID is
`sha256:371c4939f69be12e66fc3624d092cffd02de05a952d1e540b32f1fe1bc6e72f8`.

The selected configuration paths are:

- Research program: `/c6-terminal/research-program.json`.
- Conversation binding: `/c6-terminal/binding.json`.
- Existing campaign ledger: `/c6-original/ledger.json` (not modified).

Both the selected research program and conversation binding expired on
19 October 2026 at **14:30:43.347648 UTC (20:00:43 IST)**. The installed code's
`ResearchConfiguration.valid()` rejects that expired program, so
`compose_research()` returns `None`. The conversation binding remains configured;
`configure_conversations()` then correctly rejects composition without Research:

```text
ValueError: Conversation requires supported briefing and knowledge composition
```

The recorded process started on 20 October at 04:41:54 UTC and exited at
04:41:59 UTC with code 1. Docker reports no OOM kill or engine error. There are no
recorded application healthcheck attempts for that start: the guard fails during
composition, before the HTTP application/worker starts.

Classification: **stale/expired local campaign configuration**, not a Source
Directory code failure. A network-disabled inspection of the actual installed
image confirmed it contains no `pib.source_directory` module. Its environment also
has no directory enable/path settings. No code change is needed to explain this
failure, and the guard is enforcing the existing campaign boundary.

The earlier Stage D/E static preflight examined the normal host-side
`local-dev-private/research/program.json`, which remains a different file from
this container's selected campaign program. Its static validity was not evidence
that the stopped container's actual configuration was valid. This inspection
resolves that configuration-selection distinction without changing either file.

## Corrective action and scope boundary

**No application correction was applied.** There is no demonstrated safe startup
correction within the authorized exclusions:

- Extending the expired research/conversation bindings would amend financial
  authorization, outside this task.
- Removing the conversation binding, weakening its dependency guard or silently
  switching away from the campaign overrides would change the selected financial
  configuration rather than repair an environmental fault.
- Starting another configuration without confirming its funded background work
  would not establish compliance with the no-paid-operation instruction. Normal
  ASGI startup launches existing work/presentation/monitoring reconcilers.

The existing workload-credential expiry metadata is also 19 October 2026,
14:30:38 UTC. Those stored credentials are expired. This is a remaining obstacle
to authenticated readiness after configuration recovery, not the exception that
caused the recorded exit. No IAM call, credential refresh, cached session reuse or
permission change was attempted.

The application was not started, restarted, rebuilt, recreated or replaced. No
source code, Compose overrides, financial records, historical evidence, source
rights or privacy policy was changed. The original campaign program and binding
byte hashes were compared before/after diagnosis and remained identical. Existing
Source Directory edits, the Atlas integrity modification and the review ZIP remain
preserved. Only this diagnosis and its status pointer were added to repository docs.

## Non-paid verification

| Check | Result |
| --- | --- |
| Docker application state/logs | Exited (1); repeated identical composition exception in retained logs; raw logs/credentials were not published |
| Actual installed image and selected mounted program | Reproduced `configuration.valid() == False` and `compose_research(None) is None` in a disposable container with network disabled and only the campaign configuration mounted read-only; diagnostic exit 0 |
| Source Directory attribution | Installed module absent; no directory opt-in environment settings |
| PostgreSQL | `pg_isready -U pii_app -d pii_dev`: accepting connections |
| Dapr sidecar | Outbound health probe exit 0; supporting placement/scheduler containers healthy |
| Application `/healthz` at `127.0.0.1:8123` | Unreachable (`ConnectError`), consistent with exited application |
| Full application startup/readiness | NOT RESTORED; blocked by expired selected campaign composition |
| Signed/authenticated readiness | NOT RUN; no active application and expired stored workload credentials |
| Model/research/evaluation/browser operations | Zero |
| New metered expenditure | USD0.00 |

No paid checks, hosted CI, browser acceptance, deployment or merge occurred. No
tariff/token-plan or USD12 experiment-accounting recovery was attempted.

Stop point: **Blocker 1 is diagnosed but remains unresolved**. Owner direction on
the authorized local configuration/financial binding is required before attempting
application recovery. This report grants no authority to renew a stopped campaign,
refresh IAM or resume Stage D/E. Default Source Directory enablement remains off;
AC5/AC6, functional acceptance and cluster closure remain pending.

## Authorized recovery inspection: existing bindings and provisioning

Later on 21 October, the owner authorized replacing the expired overrides with
existing supported DEV configuration, approved workload-credential renewal and a
local feature-branch image rebuild, conditional on no new financial authorization,
unavailable signing authority or out-of-permission changes. Tariff/token plans and
experiment accounting remained excluded. The following inspection stopped at that
boundary before reconfiguration or image build.

Configuration inventory found currently unexpired research programs, including
the normal Exa configuration and later RES-05 zero-paid-discovery programs. Static
schema/time validity alone does not authorize reusing their campaign allowances.
All discovered Cluster 6 conversation bindings are expired. The later unexpired
conversation binding candidates belong to the RES-05 capacity acceptance campaign;
the alternatives are draft/template variants, not an independent active DEV grant.

The executed RES-05 child program passes `ResearchConfiguration.valid()`, but its
existing binding and ledger fail the supported read-only `conversation_preflight`
for `QUESTION` with **`ACTIVITY_BUSY`**. The authoritative ledger retains an active
admitted activity, and its execution directory contains a stop marker. The
[campaign closure](../quality/reports/res05-final-functional-acceptance.md) explicitly
states that the campaign is stopped and must not be restarted merely to obtain
application/browser access. No reservation was released or repurposed. The actual
child binding, program, ledger and stop-marker hashes were unchanged by inspection.

Credential provisioning was inspected through the approved repository mechanisms:
`scripts/local-dev.ps1` uses the operator's `pii-dev-workload` profile, validates
`PiiDevWorkloadRole`, exports temporary credentials in memory and recreates the
container without putting keys in arguments or files. The approved prerequisite
is `aws sso login --profile platform-dev-sso`, as documented in the
[DEV access guide](../development/aws-dev-access.md).

A read-only `aws sts get-caller-identity --profile pii-dev-workload` check exited
255 because its SSO session is expired or unavailable. No usable workload identity
was established by this check. No credential values, user ARN, caches or sessions
were printed/copied. No interactive SSO renewal was started after the financial
binding prerequisite failed; no new credential expiration can be reported.

| Requested recovery step | Actual outcome |
| --- | --- |
| Inspect current DEV programs/bindings | Completed; unexpired executed conversation candidate fails read-only preflight with ACTIVITY_BUSY and belongs to a stopped campaign |
| Replace expired Cluster 6 overrides | NOT APPLIED: no reusable active conversation binding established within current accounting constraints |
| Renew workload credentials | NOT COMPLETED: approved profile check reports expired/unavailable SSO; no IAM policy/profile change or bypass |
| Rebuild feature-branch application image | NOT RUN: stopped at the required binding prerequisite; no new image created |
| `/healthz`, authenticated readiness, conversation startup | NOT RESTORED/NOT RUN against a replacement application |
| Configuration/accounting/tariff/source-rights/privacy changes | None |
| Metered model/provider/research operations | Zero; USD0.00 new expenditure |

The selected container and image remain unchanged:
`pii-c6-terminal:local`, image ID
`sha256:371c4939f69be12e66fc3624d092cffd02de05a952d1e540b32f1fe1bc6e72f8`;
the application is still exited (1). The working branch remains
`feat/cluster7-discovery-reuse` at HEAD
`aa2b0bd2622dc71936deb9d0de60e7340e629a65` with the prior uncommitted work preserved.

Precise remaining prerequisite: provide an existing active DEV conversation binding
with a compatible program and usable independent allowance, or explicitly authorize
the separate financial/accounting disposition needed to provision one. The USD12
Source Directory experiment authorization is not silently converted into a new
binding or used to revive the held RES-05 activity. Approved SSO renewal and local
rebuild can follow once that prerequisite is satisfied. This attempt stops after
Blocker 1 inspection; no further Stage D/E preflight or evaluation is resumed.
