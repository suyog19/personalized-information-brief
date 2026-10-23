# Source Directory C1: isolated local application health

21 October 2026. **PASS for isolated application health and image identity.**
This is not authenticated readiness, research effectiveness or browser acceptance.
The new C1 stack remains running for inspection. The historical DEV application
and campaign environment were not replaced or resumed.

## Image and source identity

- Branch: `feat/cluster7-discovery-reuse`.
- HEAD: `aa2b0bd2622dc71936deb9d0de60e7340e629a65`, with the existing uncommitted
  Source Directory implementation included. No checkout, commit, PR or merge.
- New tag: `pii-source-directory-c1:20261021-8b6049a1`.
- Image ID: `sha256:3d3563038861f19bc682894f7cee4388cc863cd3b9fda3c3bf0edca64f174d75`.
- Image creation: 04:59:18 UTC (10:29:18 IST).
- Python in image: 3.11.17.
- All 223 packaged, non-evaluation Python source files matched the working-tree
  byte hashes. Source Directory imported successfully; its optional lookup was
  DISABLED and `DirectoryResearchDecision` exposes the four-suggestion bound.
- Source-manifest SHA256:
  `08a1fbf6742a935bd074586c25d35771cf14d6f04665bd0d95e697e9e96a72f0`.
- `pii-c6-terminal:local` remained unchanged at image ID
  `sha256:371c4939f69be12e66fc3624d092cffd02de05a952d1e540b32f1fe1bc6e72f8`.

The repository Dockerfile and its allowlisted context were used. Credentials,
local campaigns, ledgers and private exports were not build inputs. No production
source, tracked Compose file, IAM policy, privacy policy or source-rights grant changed.

## Isolated configuration

Project: `pii-source-c1-8b6049a1`. Temporary override:
`local-dev-private/source-directory-c1-20261021/compose.c1.yaml`.

The base ordinary application entrypoint was selected explicitly. Research,
conversation, feedback and acceptance-ledger paths were empty; Source Directory
was explicitly disabled for health verification. The application mounted no host
directories, so it could not read/write historical campaign or financial files.
The supported privacy/IAM implementations remained in place; no authenticated
request, fake principal, permissive policy or restore certification was introduced.
No AWS credentials or Exa key were passed to the application. Its existing operator
model credential was used only for ordinary constructor configuration, not dispatch.

PostgreSQL and Dapr placement/scheduler/sidecar were newly created in this project.
All state volumes and the internal network have unique C1 names. Existing DEV
volumes, networks, services and reservations were not reused. Database credentials
were generated only for this isolated database and never printed or stored in the
report/override. The standard launcher was not invoked, avoiding implicit selection
of `active-budget.json` or any historical campaign configuration.

Docker initially rejected creation because its default address pools were exhausted.
A read-only check of existing Docker subnets and host routes established that
`10.253.242.0/24` was unused. The temporary override then assigned that explicit
subnet to `pii-source-c1-8b6049a1-network`. No existing network or Docker daemon
address-pool configuration changed. The initial failure log was retained separately.

The network is internal, preventing external provider/cloud access. Docker did not
publish the requested loopback mapping on this internal network: host
`127.0.0.1:18123` is unreachable. Health was verified through a real HTTP request
to `127.0.0.1:8000/healthz` **inside the running application container**, as well as
Docker's ordinary application healthcheck. No host/browser accessibility is claimed.

## Actual verification

Verified at 05:01:46 UTC (10:31:46 IST).

| Check | Result |
| --- | --- |
| Application startup | Uvicorn reports application startup complete; container healthy |
| HTTP `/healthz` inside application container | 200 |
| PostgreSQL connectivity | true |
| Migration compatibility | true; all 40 repository migration versions match |
| Dapr sidecar | true |
| Workflow worker | true |
| PostgreSQL, placement, scheduler, sidecar Docker health | All healthy |
| Migration container | Exited 0 |
| Source file identity | 223 compared; zero mismatches |
| Research programs / UAT releases | 0 / 0 |
| Runs / operations / pending-work outbox / tracking | 0 / 0 / 0 / 0 |
| Research runs / financial operation reservations | 0 / 0 |
| Historical image preservation | Same image ID before and after |
| Readable historical private files | 47,359 compared; zero changed |
| Original changed/untracked worktree artifacts | 22 compared; zero changed |

Sixty-six pre-existing inaccessible historical pytest paths were excluded from
byte hashing and left untouched. The Atlas integrity modification, review ZIP,
financial records and prior Source Directory changes were preserved.

No paid model/search operations, research experiments, new research programs,
financial allowances, authenticated readiness, credential renewal, browser
acceptance, hosted CI or deployment occurred. New metered expenditure: **USD0.00**.

## Commands and retained evidence

The private operator helper is
`local-dev-private/source-directory-c1-20261021/run_c1.py`. The executed phases were:

```powershell
.venv-ci/Scripts/python.exe local-dev-private/source-directory-c1-20261021/run_c1.py prepare
.venv-ci/Scripts/python.exe local-dev-private/source-directory-c1-20261021/run_c1.py build
.venv-ci/Scripts/python.exe local-dev-private/source-directory-c1-20261021/run_c1.py start
.venv-ci/Scripts/python.exe local-dev-private/source-directory-c1-20261021/run_c1.py verify
.venv-ci/Scripts/python.exe local-dev-private/source-directory-c1-20261021/run_c1.py preservation
```

The initial `start` failed before containers/state were created. The explicit IPAM
correction above preceded the successful `start`. The helper captures private
logs, redacts credential/DSN values and validates resolved configuration without
publishing interpolated secrets. It directly issues `docker build` with the separate
tag and source labels, followed by Compose with explicit project/base/override
arguments and `up --detach --no-build --pull never --wait --wait-timeout 150`.
No implicit launcher, environment file containing credentials or historical override
is used. The original tracked Dockerfile/Compose/helper files were not modified.

Evidence in that ignored directory includes `receipt.json`, the override, source
manifest, before/after preservation results, build/startup logs and redacted logs
for the six isolated services. The receipt records container/image identities,
health response, migration versions, zero-operation counts and configuration checks.

Stop point: isolated C1 health verification complete. Host-access/network exposure,
authenticated readiness, fresh campaign/accounting configuration and any Source
Directory evaluation remain separate Stage C2 decisions. This report grants no
authority to activate them or to resume historical campaigns.
