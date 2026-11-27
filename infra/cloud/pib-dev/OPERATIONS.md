**11 November 2026: 2M-token/USD4 DEV candidate.** Use the [bounded capacity handoff](../../../docs/deployment/pib-dev-capacity-2m.md) for versioned cloud authority and immutable tool allocations. This does not authorize initialization/reset of an existing installation or activation of other capabilities.

**11 November 2026: fresh DEV testing configuration.** Owner-scoped recovery admission and smaller versioned funding partitions support an explicitly authorized fresh DEV programme. Historical financial obligations must remain in the retired installation; defaults and publication safeguards remain unchanged. See the [fresh DEV procedure](../../../docs/deployment/pib-dev-fresh-testing.md). Deployment and live acceptance remain separate evidence.

# pib-dev local candidate operations

**8 November populated upgrade preparation:** use the
[DB/file fence, drain, acceptance and rollback procedure](../../../docs/deployment/pib-dev-populated-upgrade.md).
`prepare-populated`, `accept-populated` and `rollback-populated` supplement the
existing operator; they never settle obligations or use empty-state promotion.
No AWS handoff has run. Keep the current healthy installation running until the
owner approves the final reviewed tool revision, source and operational sequence.

**8 November review note:** use the [PR #160 readiness reconciliation](../../../docs/implementation/pr160-owner-merge-readiness-20261108.md)
for source/deployment and Platform release-gate disposition. The 7 November
accounting numbers below are dated snapshots, not the current balance after
later acceptance runs. No merge/review action here invokes a cloud operation.

## Current retained installation — 7 November 2026

The reviewed health-command correction is deployed. It removes repeated
full-application imports while retaining the same server checks and timing.
After the backend-only handoff, all seven services passed health checks and credits
rose from 0.104380 to 0.582344. Only OpenAI/Exa were re-enabled through Admin.
This introduces no new deployment command or infrastructure. Retain the controlled
running window, existing spending ceilings and historical financial holds.

Actual private Admin run monitoring and original request/response loading pass.
Complete diagnostic capture remains partial (final Admin refresh: 87 events,
GAPS_PRESENT, 17 process capture failures). Durable results and ledgers remain
authoritative. Current provider exposure is USD1.550994, including USD0.313044
historical holds; no release/reset is authorized. The broader Admin-owned run was
withheld by independent publication controls; the regular User brief is published.

Deployed release: `e13e840e7a0c95cafbaef1f6d255a74061b5eafa` (same image IDs as `a72ce82`). Consumer:
<https://pib-dev.suyogjoshi.com/>. Private Admin: <http://127.0.0.1:18080/>, available
only while the authorized SSM tunnel is open, with real Platform Admin sign-in.
The initial host, IAM, Platform and public DNS gates have passed. The older
preparation/empty-installation sections below are historical and must not be
reapplied to populated state.

Open the Admin tunnel from an authorized Windows PowerShell session, then leave
that terminal running (requires AWS CLI and the existing Session Manager plugin):

```powershell
$env:PATH = 'C:\Users\ADMIN\pib-dev-host-trial-20261106\ssm-client\portable\bin;' + $env:PATH
aws ssm start-session --target i-0c486f7aa13ee4121 --document-name AWS-StartPortForwardingSession --parameters file://C:/Users/ADMIN/pib-dev-execution-20261107/admin-tunnel-parameters.json --region ap-south-1
```

Enter OTPs and provider keys only through the application. Consumer uses ordinary
public DNS and trusted HTTPS; no temporary hostname mapping or private CA is needed.
Admin sessions are memory-only; refreshing Admin requires sign-in again.

Inspect current service status through the existing AWS CLI/SSM path:

```powershell
aws ssm send-command --instance-ids i-0c486f7aa13ee4121 --document-name AWS-RunShellScript --parameters 'commands=docker ps --filter label=com.docker.compose.project=pib-dev' --region ap-south-1 --query Command.CommandId --output text
```

Read the returned command with `aws ssm get-command-invocation --command-id <id>
--instance-id i-0c486f7aa13ee4121 --region ap-south-1`. Avoid unrestricted Docker
inspect/config/log output: it can contain secrets or private research contents.

Keep the existing interface: Docker Compose handles services; `cloudctl.py` owns
installation identity, mount/release checks, restart and encrypted cold backup;
`preflight.py`, `metadata_policy.py`, the metadata-deny script/systemd service and
`state.py` retain their safeguards. Existing entrypoint/migration scripts remain
necessary. One-off Platform preview and SSM transfer/rollout files are execution
evidence, not additional deployment interfaces. No broad consolidation or deletion
is needed for personal use.

Manual deployment from a development branch does not require hosted CI. It still
requires exact-source independent review, relevant local verification, a compatible
retained-state handoff and rollback. PR merge separately requires current-head
Foundation. The reviewed backend-only `a72ce82` handoff succeeded; this is not proof
of a universal populated update/stop command. Do not use `promote-empty`,
`admit-live`, initialization or `safe-stop-empty` on this populated installation.
In particular, `safe-stop-empty` closes ingress before refusing populated data.

There is currently no verified one-command populated shutdown. Keep the approved
controlled running window and preserve in-flight operations; do not force EC2 or
containers to stop. The earlier encrypted off-host backup protects the credential/
private-acceptance checkpoint, not the later research records. Those remain on
retained encrypted EBS. Full populated cold recovery remains an explicit limitation.

## 7 November personal-use candidate

The [consolidated decision](../../../docs/deployment/pib-dev-personal-use-20261107.md)
supersedes unrestricted Parameter Store reads. New `--live` and `--public` modes
are preparation only. The existing host is stopped at Phase 2, with verified backup.

After independent review, latest-head checks and exact owner approval:

1. Prove private authenticated workload mode against the approved Platform patch.
   User enters OTPs/provider credentials through private Admin; execution stays OFF.
2. While quiescent, prepare protected UID10001 files `research/research.json`,
   `research/cloud-live-authority.json`, and `acceptance/model-ledger.json`.
   The runtime's `pib.bootstrap.cloud_live` validates the fixed USD10/USD40 shape.
   Use actual approved source rights, catalogue tariff and programme identity.
3. Run `promote-empty` with common UUID/root/installation/new SHA arguments,
   `--previous-source`, `--previous-tag`, `--workload --private-auth --live`.
   Add `--public` only after DNS/Consumer443 approval. This is an empty same-schema
   handoff; retain all prior source/images/manifests.
4. Run `admit-live` with the same retained arguments/mode flags. Only PostgreSQL
   starts; previous programmes/records refuse; existing programme admission runs;
   PostgreSQL stops. No provider call. A second admission refuses; restart uses
   `start`, never admission or initialization.
5. Run `start` with retained flags. Enable only OpenAI/Exa through Admin after
   credential/rights checks. Existing ledgers enforce exposure, not Admin fields.
   Never delete/recreate a ledger to retry or release unknown holds.

Authority JSON has exactly `version` (`cloud-live-partition-v0.1`), `approval_ref`,
`programme_ref`, `research_sha256`, `model_usd` (10), `research_usd` (40). The model
ledger requires that approval, max_usd10, bounded max_calls, exact catalogue price
ceilings, single_attempt_per_operation=true and initially empty calls. Startup and
dispatch retain existing holds. No synthetic grants or automatic license inference.

Public mode overrides only Consumer443/Caddy; Admin stays loopback18080. Transition
while empty, before provider enablement/paid records. Do not use empty promotion
to switch populated state. Populated drain, serving restoration and upgrade remain
unproven: keep a bounded operating window and never force-stop to fit a schedule.

Commands do not grant deployment or spending authority. The owner-approved
private empty installation is recorded in the
[Phase 2 report](../../../docs/deployment/pib-dev-phase2-report-20261106.md).
Public access, IAM/DNS changes, existing-data migration, paid calls and merge
remain separately gated. Host entrypoint: `cloudctl.py`, including private overlay.

Phase 3 adds explicit `--workload` and conditional `--private-auth` modes, strict
SDK/metadata confinement and a same-schema `promote-empty` handoff. They are not
applied to the installed host. Use only after the [single IAM/rollout decision](../../../docs/deployment/pib-dev-phase3-iam-approval.md).
The ordinary start path still refuses changed source/images/configuration/mode;
never overwrite `release.json` or rerun initialization to adopt the retained state.
`deny-container-metadata.sh` defaults to deny; only approved workload releases
select its `workload` argument in the service required before Docker.

## Build and verification

From the repository root, build Linux AMD64 images with one reviewed source-SHA tag:

```bash
docker build --platform linux/amd64 -t pib-dev-runtime:<sha> .
docker build --platform linux/amd64 -f infra/cloud/pib-dev/Dockerfile.frontend --build-arg PIB_FRONTEND_PROFILE=browser --build-arg PIB_EDGE_CONFIG=Caddyfile.consumer -t pib-dev-consumer-edge:<sha> .
docker build --platform linux/amd64 -f infra/cloud/pib-dev/Dockerfile.frontend --build-arg PIB_FRONTEND_PROFILE=production --build-arg PIB_EDGE_CONFIG=Caddyfile.admin -t pib-dev-admin-edge:<sha> .
docker build --platform linux/amd64 -f infra/dapr/Dockerfile --target placement -t pib-dev-dapr-placement:<sha> .
docker build --platform linux/amd64 -f infra/dapr/Dockerfile --target scheduler -t pib-dev-dapr-scheduler:<sha> .
docker build --platform linux/amd64 -f infra/dapr/Dockerfile --target sidecar -t pib-dev-dapr-sidecar:<sha> .
```

For disposable local verification, use `integration` as the tag instead. Build
`tests/cloud/Dockerfile.verify` as `pib-cloud-verify:integration`, then run
`python tests/cloud/run_docker.py`. This uses only uniquely named TEST volumes,
loopback ports, the existing unavailable model and a deny-only IAM substitute.
The HTTPS CA is local TEST-only. `--private-empty` instead exercises the production
cloud entrypoint and private Caddy configurations with no IAM fixture. The Product API and Dapr worker are real; the
probe under `/browser/_test/scope` exists only in the mounted test file. The image
does not include that file. Other browser routes return 503. No successful login,
cookie persistence or real semantic quality is established.

## Host prerequisites and compatibility

Application Python 3.11, a Linux stdlib host Python, Linux AMD64 Docker Engine/Compose with volume-subpath support,
`findmnt`, root operator access, an independently verified encrypted EBS filesystem,
its exact UUID and all six reviewed images are required. The data root must be a
dedicated empty mountpoint; existing filesystem metadata such as `lost+found` must
be addressed in the separately approved mount procedure, never silently deleted.
The script never formats or mounts a device. Do not use an owner's existing DEV
files, credentials, volumes or ledger. Root access and Docker access are privileged.

Commands share a host-wide lock outside backup state and reject an existing project
bound to a different PostgreSQL path. Only `cloudctl.py` is the host entrypoint;
direct Compose invocation bypasses host preflight. Do not enable Docker daemon
autostart of this installation before the approved mount and host checks complete.
Missing state on Docker restart is refused by PostgreSQL/scheduler guards and
encrypted-store verification; those checks cannot prove EBS identity or encryption.

The accepted #155 source revision is now included in this candidate without
modifying its branch. Platform #763 remains a separate delivery/release gate.
`cloudctl` always includes `compose.private.yaml`: loopback-only Consumer HTTPS
and Admin, local TLS authority, and closed auth/API routes. Real PlatformIAM wiring
is retained; successful live authentication remains unaccepted. See the
[Phase 2 plan](../../../docs/deployment/pib-dev-phase2-execution.md) for host scope,
metadata isolation, cost envelope and the unapplied workload IAM proposal.
Public access requires a separately approved release; never bypass those gates.

Only Caddy at `172.30.156.2` is trusted by Uvicorn for forwarded headers. The
edge network reserves `.2` outside its dynamic allocation pool. Check subnet
availability on the future host. Public ingress is 443 only with TLS-ALPN ACME;
HTTP redirects and HTTP challenges are disabled. Actual issuance/renewal is unrun.
Admin binds only `127.0.0.1:18080`; it still requires Platform bearer/ADMIN checks.
SSM transport has not been exercised. Backend services publish no host ports.

IMDSv2 hop limit two is insufficient container isolation. Before granting workload
permissions, separately review and test host metadata egress restrictions for
Consumer/Admin and all other containers, including IPv6, while allowing only the
intended backend credential path. The current CloudFormation role grants SSM only;
it cannot yet authorize PIB workload actions. No SSO caches or static AWS keys.

## Explicit first initialization and restart

After separate host/deployment approval, invoke as root:

```bash
python3 infra/cloud/pib-dev/cloudctl.py initialize --root <mount> --filesystem-uuid <uuid> --installation <id> --tag <sha>
python3 infra/cloud/pib-dev/cloudctl.py preflight --root <mount> --filesystem-uuid <uuid> --installation <id> --tag <sha>
python3 infra/cloud/pib-dev/cloudctl.py start --root <mount> --filesystem-uuid <uuid> --installation <id> --tag <sha>
```

Initialize creates one retained installation identity, three independent random
database passwords, and the existing encrypted store/key. It initializes PostgreSQL
and the scheduler, applies existing append-only migrations/grants and uses the
existing empty-knowledge initializer. It stops stateful services and records image
IDs and migration hashes in `release.json`. It imports no keys, programmes or funds.
Partial failure is not automatically repaired or retried; preserve all state.

Start refuses a changed image inventory/source tag/migration set before migrations
or worker startup. Upgrades/rollback need a separate reviewed backup and rollout;
changing the tag is not an upgrade mechanism. Protect `deployment.env`, Docker
inspection/configuration output and operator logs. Docker logs rotate at 10 MiB × 3
per service; do not log OTP, bearer, provider keys, private contents or model bodies.

## Stop, encrypted backup and quarantined restore

`safe-stop-empty` closes both ingress services, refuses any Runtime run, tracking
record, research programme or budget operation, or any acceptance/research file,
then gracefully stops worker and state services. It is deliberately a no-execution,
no-funding installation control. On refusal, ingress stays closed and workers keep
running. It never cancels work, releases money or stops EC2. Populated operation
requires a reviewed admission/recurrence drain and uncertain-charge reconciliation;
there is no universal safe-stop claim or scheduled StopInstances job.

`backup` requires all project containers exited/created (paused, restarting, running,
dead or unknown states refuse), matching installation preflight, and an independent
32-byte random backup key in a 0600 file outside the installation. Supply `--archive`
and `--key` in addition to the common arguments. The archive is AES-256-GCM protected
and includes PostgreSQL, scheduler, provider key/store, finance/configuration,
authority, release and certificate state. Never commit backups or keys. Keep the
backup key separately protected. Destination must be outside the installation,
on protected encrypted operator storage. Export to an approved encrypted off-host
destination before calling it disaster protection. No remote storage is provisioned.

Temporary plaintext tar data stays on the verified encrypted installation filesystem;
allow free space for a complete additional archive. Output is exclusive and fsynced;
on interrupted backup preserve the failed file and use a new filename. Record its
SHA-256, byte size, release revision, completion time and owner-approved retention.
No automatic retention deletion is implemented or authorized.

`restore` requires a separate host with no `pib-dev` containers and a fresh empty
verified mountpoint. Supply the archive and independent key. Authentication and
member/path validation precede extraction; no links/special files are accepted.
A durable quarantine marker is established before extraction, ownership is retained,
and knowledge authority is invalidated. It starts no worker. Preflight/start reject
the restored installation. An isolated operator may inspect PostgreSQL to verify
identity/schema/retained records. Existing knowledge policy expressly forbids
self-certification of populated restores. Independent reconciliation and an approved
release procedure are required before serving any restored data; never remove the
marker as a shortcut. No new retention or consent authority is introduced.
