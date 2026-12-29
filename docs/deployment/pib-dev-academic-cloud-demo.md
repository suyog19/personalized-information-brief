# Cloud Dev environment

## Permanent retirement on 29 December 2026

The founder ended the hosted academic exercise and authorized permanent removal
of disposable demo state. The public service has been retired. The procedures
below describe its history. They no longer provide a working login, update or
restart path. Local Academic Demo Mode remains available through the
[teammate guide](../development/teammate-demo-setup.md).

The operator closed web access, stopped the runtime and sidecar, then stopped
the scheduler, placement and database. All exited cleanly. The launcher removed
the seven project containers and their network. The six project volumes and
their disposable backing data were removed, including demo accounts and
content, PostgreSQL, scheduler state, local credential store and its key.
Demo build images, temporary rollout bundles and launch configuration were
removed. Host verification found no running containers or application listeners.

Accounting, source rights, audit and research evidence remain under restricted
custody. Pending work was retired without redispatch or financial adjustment.
The retained records are for evidence only. There is no supported restoration
of the discarded demo. Earlier installations and the integrated development
application outside this installation were left intact. The owner retained
the host, storage and management access for separate Dev use. The former DNS
name may still resolve. It no longer identifies an available PIB application.
See [retirement record #282](https://github.com/suyog19/personalized-information-brief/issues/282).

## Historical installation

Cloud Dev used the Academic Demo deployment profile at `pib-dev.suyogjoshi.com`.
The following instructions describe the installation before retirement.

The new Compose project has one Caddy edge on 443. Caddy serves one static
build and proxies the same-origin product API and email-only sign-in to one
Academic Demo runtime on its own bridge. The only public Docker publication is
443. The installation has its own PostgreSQL, Dapr scheduler, installation
identity, source witness, encrypted provider credentials and financial state.
The launcher enables the runtime PostgreSQL connection pool on each deployment,
using the default limit of four connections per pool. It serves API requests and
reconciliation on the runtime loop. Dapr activities continue to open fresh
connections.
Caddy reuses the existing domain, TLS certificate store and TLS-ALPN challenge
on TCP 443. The new backend receives bearer authentication without cookies
from the previous site. [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https)

## Host assessment on 20 November 2026

Read-only SSM observations `e9a12028-4ff7-4e47-b842-6f848baddd53` and
`394de8ae-efca-47f3-a1ed-bd5aef4f6381` confirmed the current host and application
state. SSM invocation `2df159c0-459a-4e8b-9d08-fc69bfdca447` also verified the
immutable release identity, metadata rules, dispatch lock and unfenced DB
role. Earlier storage and CPU evidence is in SSM invocation
`e414b024-8b45-46c4-90c6-936bcf92b781` and EC2/CloudWatch inventory from
Phase A. No deployment or provider dispatch occurred during assessment.

| Check | Observation |
| --- | --- |
| EC2 and HTTPS | Mumbai `i-0c486f7aa13ee4121`, t3a.large, current public URL returned 200 |
| Runtime | Docker 29.9.3, Compose 5.7.0, Caddy 2.11.7, seven healthy Platform services |
| Retained release | `4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6`, schema 61, manifest SHA-256 `39a2342e96a037f7c038d47e12e1bd85d114fc4b2b11717198bd1c6605b97e11` |
| Work and accounting | All twelve existing drain counts were zero. The retained model ledger has 49 entries. Recheck in the maintenance window and keep all existing receipts and unresolved obligations. |
| Paths | Encrypted app EBS mounted at `/srv/pib-dev`. Retained database and scheduler are at `postgres/` and `dapr-scheduler/` under that root. TLS data is at `caddy/data/`. The independent old source witness is at `/var/lib/pib-dev-source-policy/pib-dev-demo-20261114`. |
| Capacity | About 6.5 GiB RAM available, 21 GiB free on encrypted root and 49 GiB free on encrypted app EBS. Standard CPU credit mode. |

One stack replaces the other. Allow a maintenance window for shutdown, builds
and startup. Reserve about 4 GiB for new build layers and initial state. Reuse
existing AWS resources and monitor CPU credits and disk in the faculty window.
The expired Platform research programme remains historical evidence. Its expiry
does not gate retirement or admission into the fresh demo.

## 1. Initial cutover only — retire the legacy Platform project

1. Verify the approved remote `main` SHA, current EC2 ID, existing DNS/TLS,
   encrypted EBS UUID, local Docker context and SSM operator access. On the
   host, list the exact `pib-dev` Compose containers, attached networks and
   mount paths. Match the inspection checkpoint above or account for any
   change before executing these commands. Inspect container metadata without
   printing environment variables. Check for automatic starts of the retired
   project during the window. Leave other projects and the existing metadata
   firewall policy alone.
2. In the existing application, pause active schedules if any and let admitted
   jobs finish. Close the public and private ingress and recheck under the
   existing SQL and model dispatch fences. An active or ambiguous dispatch, a
   missing lock, or an unclean stop calls for diagnosis before proceeding.
   Historical terminal holds stay on the old stores with their original
   settlement state.
3. Run the following as root through the authorized SSM shell after approval.
   It uses the retained release's functions and settings solely for identity
   verification, fencing and graceful retirement. The live admission
   validator and empty-installation commands are outside this sequence.
   The command is pinned to the observed release. If its identity changes,
   recheck the paths and project inventory before adapting the procedure.

   ```sh
   set -eu
   cd /opt/pib-dev/releases/4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6/infra/cloud/pib-dev
   export PIB_SOURCE_POLICY_WITNESS_HOST=/var/lib/pib-dev-source-policy/pib-dev-demo-20261114
   python3 -B - <<'PY'
   import hashlib
   import json
   from contextlib import ExitStack
   from pathlib import Path

   import cloudctl
   from populated_handoff import DatabaseFence, FileFence, check_quiescent, durable, graceful, sessions

   root = Path("/srv/pib-dev")
   uuid = "149b9cd3-55ff-4fd1-a168-80f998ce9b4b"
   tag = "4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6"
   mode = dict(workload=True, private_auth=True, live=True, public=True)
   manifest = root / "release.json"
   journal = root / "academic-demo-retirement.json"
   ledger = root / "acceptance/model-ledger.json"

   def digest(path):
       return hashlib.sha256(path.read_bytes()).hexdigest()

   with cloudctl.locked(root, uuid):
       if journal.exists() or journal.is_symlink():
           raise ValueError("Existing retirement receipt. Inspect the last completed step.")
       installation = json.loads((root / "installation.json").read_text())["installation_id"]
       cloudctl.preflight(root, installation)
       cloudctl.verify_metadata_policy(workload=True)
       release = cloudctl.release_identity(tag, uuid, **mode)
       release["live_authority_sha256"] = digest(root / "research/cloud-live-authority.json")
       if release != json.loads(manifest.read_text()):
           raise ValueError("Retained release files or image tags differ from the manifest")
       env = cloudctl.environment(root, installation, tag)
       env.update({"PIB_DEV_" + key.upper(): "1" for key in mode})
       members = (
           "consumer-edge", "operator-edge", "pib-runtime", "pii-runtime-dapr",
           "dapr-scheduler", "dapr-placement", "postgres", "migrate", "secret-check",
       )
       ids = cloudctl.execute(
           ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev"]
       ).split()
       containers = json.loads(cloudctl.execute(["docker", "inspect", *ids]))
       if sorted(item["Config"]["Labels"]["com.docker.compose.service"] for item in containers) != sorted(members):
           raise ValueError("Unexpected retained project inventory")
       one_shots = {"migrate", "secret-check"}
       image_names = {
           "consumer-edge": "consumer-edge", "operator-edge": "admin-edge",
           "pib-runtime": "runtime", "pii-runtime-dapr": "dapr-sidecar",
           "dapr-scheduler": "dapr-scheduler", "dapr-placement": "dapr-placement",
       }
       for item in containers:
           service = item["Config"]["Labels"]["com.docker.compose.service"]
           state = item["State"]
           if service in one_shots:
               expected = state["Status"] == "exited" and state["ExitCode"] == 0
           else:
               expected = state["Status"] == "running"
           if state["OOMKilled"] or not expected:
               raise ValueError("Unexpected retained container state")
           if service in image_names and item["Image"] != release["images"][image_names[service]]:
               raise ValueError("Retained running image identity differs")
           if service == "postgres" and not any(
               m["Source"] == str(root / "postgres")
               and m["Destination"] == "/var/lib/postgresql/data"
               for m in item["Mounts"]
           ):
               raise ValueError("Unexpected retained PostgreSQL mount")

       receipt = {"phase": "closing-ingress", "installation": installation,
                  "release": tag, "manifest_sha256": digest(manifest)}
       durable(journal, receipt)
       for edge in ("consumer-edge", "operator-edge"):
           graceful(cloudctl, edge, env)

       with ExitStack() as stack:
           sql = stack.enter_context(sessions(cloudctl))
           control = stack.enter_context(sessions(cloudctl))
           database = DatabaseFence(sql, control)
           files = FileFence(root)
           stack.callback(files.close)
           database.freeze()
           check_quiescent(database.work_counts())
           files.acquire(timeout=2)
           check_quiescent(database.work_counts())
           original_role, original_mode = database.role_setting(), files.metadata()
           if original_role not in (None, "off"):
               raise ValueError("Existing database fence requires operator diagnosis")
           receipt.update(phase="installing-fences", original_role=original_role,
                          original_file_mode=original_mode, ledger_sha256=digest(ledger),
                          database=database.snapshot())
           durable(journal, receipt)
           files.install(original_mode)
           database.install()
           database.release()
           files.close()
           graceful(cloudctl, "pib-runtime", env)
           check_quiescent(database.work_counts())
           if database.snapshot() != receipt["database"] or digest(ledger) != receipt["ledger_sha256"]:
               raise ValueError("Retirement changed a protected evidence witness")
           files.restore(original_mode)
           database.restore(original_role)
           receipt["phase"] = "runtime-stopped"
           durable(journal, receipt)

       for service in ("pii-runtime-dapr", "dapr-scheduler", "dapr-placement", "postgres"):
           graceful(cloudctl, service, env)
       cloudctl.stopped(env)
       for item in json.loads(cloudctl.execute(["docker", "inspect", *ids])):
           state = item["State"]
           if state["Status"] != "exited" or state["OOMKilled"] or state["ExitCode"] not in (0, 143):
               raise ValueError("Retained process did not exit cleanly")
       cloudctl.compose("down", env=env)
       if cloudctl.execute(
           ["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=pib-dev"]
       ).strip():
           raise ValueError("Legacy project still has containers")
       receipt["phase"] = "retired"
       durable(journal, receipt)
       print("Legacy project retired. Historical data and financial evidence remain on EBS.")
   PY
   ```

   The command leaves legacy bind-mounted data, source and immutable receipts
   on encrypted storage, including old terminal accounting records. It removes
   the stopped project containers and its Compose networks. Image tags may
   still be referenced by unrelated retained containers. Preserve existing
   files and the retirement receipt, keep the source witness separate, and
   avoid volume/image pruning. The new project's only legacy mount is the
   Caddy certificate store. If the command is interrupted, inspect the receipt,
   actual processes and original fence settings before continuing. Never remove
   a fence or force-kill an application with pending work. The existing
   [populated handoff](pib-dev-populated-upgrade.md) documents the primitives.

## 2. Start the fresh demo

With the old project retired, verify port 443 is free and encrypted EBS and
metadata confinement are still in place. From an authenticated workstation,
shallow-clone remote `main` into a fresh staging directory and check its HEAD
against the approved merged SHA. Transfer the clean checkout, including its
shallow Git metadata, using the existing hash-verified SSM transfer. Extract to
the root-controlled `/srv/pib-dev/academic-demo/source` directory. Keep
GitHub credentials on the workstation. Choose an unused private bridge subnet
distinct from the old workload bridge and a free loopback API port.
[Existing SSM transfer evidence](pib-dev-phase2-report-20261106.md)

```sh
set -eu
cd /srv/pib-dev/academic-demo/source
test "$(git rev-parse HEAD)" = "${APPROVED_MAIN_SHA:?Set the approved merged main SHA}"
test -z "$(git status --porcelain)"
python3 dev.py up --demo --providers live --api-port 18124 \
  --subnet 10.254.219.0/27 \
  --academic-cloud-origin https://pib-dev.suyogjoshi.com \
  --cloud-mount-uuid 149b9cd3-55ff-4fd1-a168-80f998ce9b4b
```

The demo initializes its empty SecretStore and existing financial allowances.
Keep both provider credentials empty throughout deployment verification.
Preserve `/srv/pib-dev/academic-demo/data/`, launcher state under
`source/local-dev-private/launcher/` and the new independent witness at
`/var/lib/pib-academic-witness/<installation-id>`. Record the approved Git SHA,
running image IDs, installation ID, data paths and schema version/count. The
source assessed for this PR has 63 packaged migrations.

If startup needs correction after retirement, close the demo edge, retain the
new state and diagnose with the pinned demo release. Use the same checkout and
`python3 dev.py up` for retained startup. Demo containers require an explicit
launcher start after a host reboot. To restart only the runtime in an idle
window, use `python3 dev.py restart-app` with the same protected Workbench
environment. Recovery focuses on the Academic Demo installation.

## Updating a retained Cloud Dev installation

Advance the clean pinned checkout to the approved `main` revision by fast-forward
only. Hold the installation lock across the idle check and release replacement.
Start the retained PostgreSQL service if the host was stopped, verify the existing
stores, and use the launcher’s `prepare_demo_update` check before advancing the
checkout and its recorded `cloud.sha` together. Start with `dev.py up` in the
same protected operator environment so it regenerates the Compose configuration,
uses the unified frontend build and enables pooling. Preserve the existing
installation settings, provider stores, source witness, accounts and accounting.
Use the stopped/idle checkpoint and preserve the state for diagnosis if an update
fails.

Verify the running runtime uses `PIB_POSTGRES_POOL_ENABLED=true`. Check that
`/` serves the unified application and `/demo/` redirects to it. Verify the
release revision and sign-in with read-only requests.

## 3. Accept the initial public installation

- Check valid TLS, the root and compatibility redirect, fixed paths and assets. Verify email-only
  sign-in with one disposable identity. Check reload, sign-out
  and denial for a foreign origin, anonymous Admin and internal routes.
- From the approved throwaway Workbench account, obtain its new user ID from
  `/me` and save that ID in the protected operator environment as
  `PIB_RESEARCH_WORKBENCH_DEV_OWNERS`. Apply it through `dev.py restart-app`
  during an idle window. Verify Workbench for the intended account, classic
  Admin, Evaluation Evidence and Overall Analysis.
- Through existing Admin controls, enable recurring monitoring. Verify the
  setting persists across restart and inspect existing 15-minute cadence
  support, scheduler health and research readiness. Check that consent
  starts off, the model ledger starts empty and test requests without keys
  leave no provider charges or Research reservations.
  [Cadence contract](../contracts/recurring-fulfilment-v0.1.md#academic-demo-15-minute-cadence)
- Faculty can configure dedicated OpenAI and Exa credentials through existing
  Administration and use the demo's existing allowances and controls.
  Fresh installs start without published briefs or saved schedules.
  Confirm populated briefs, Workbench timelines and a due schedule during
  the faculty exercise. Unverified email grants the existing demo Admin
  role, so use only disposable accounts and data.
