# PIB Academic Cloud Demo on pib-dev

Phase A candidate for owner and security review. The approved rollout is Phase B.
The existing Platform site serves at <https://pib-dev.suyogjoshi.com/>. The
proposed classic and new UI addresses are <https://pib-academic.suyogjoshi.com/>
and <https://pib-academic.suyogjoshi.com/demo/>. The new hostname preserves the
Platform site's root, its origin-bound `/browser/*` routes and private Admin.
Both demo applications call the same `/auth/local/login`, `/auth/logout`, `/me`
and `/api/v1/*` at the demo origin.

## 20 November 2026 environment assessment

The checks were read-only AWS CLI, SSM, Docker and PostgreSQL observations.
SSM invocations `e414b024-8b45-46c4-90c6-936bcf92b781`,
`b6c26302-d558-461d-ac48-0f64675b01e7` and
`8269fb16-a378-49e5-82c5-dddfe429a0ee` retain the host observations.

| Check | Observation |
| --- | --- |
| Remote main | `4aec4fc84265f7a9da282c91526fc54af02b9a93` at assessment |
| Host | EC2 `i-0c486f7aa13ee4121`, `ap-south-1`, t3a.large, Ubuntu 24.04, SSM online |
| Runtime | Docker 29.9.3, Compose 5.7.0, Caddy 2.11.7 and seven healthy retained services |
| Ingress | Existing HTTPS returned 200. Only consumer 443 is published externally by Compose. Private operator is on loopback 18080. |
| Retained release | `4f5c0dce94b8fcb5833f1fd2b30e8b36f68b11e6`, 61 migrations. Manifest SHA-256 `39a2342e96a037f7c038d47e12e1bd85d114fc4b2b11717198bd1c6605b97e11`. |
| Retained DB | 18 tracking rows, 36 Runtime runs, 18 Research runs and 208 Research accounting rows. This is populated state. |
| Storage | Encrypted 30 GiB root and 50 GiB app gp3. At inspection, 21 GiB root and about 49 GiB app filesystem free. |
| Memory | 7,838 MiB total, 6,640 MiB available, zero swap. Retained containers used about 344 MiB at inspection. |
| CPU | Two vCPUs, Standard credit mode. Seven-day average 24.4%, maximum five-minute sample in the hourly buckets 75.2%, credit balance 392.5 minimum and 864 latest. |
| DNS | The existing name resolves. The proposed name did not resolve at assessment. Current authoritative DNS uses DomainControl. |

**Hold public cutover.** The retained filesystem, installation marker and
metadata boundary passed preflight. The retained `cloudctl.verify_release`
rejected its live authority. The programme expired on 14 November at 20:00
IST, and both configuration validity and discovery admission are false.
SSM invocations `3569e59f-71a5-4bba-9a70-c9e5067e2889`,
`db841c95-d3e6-4ce9-aac4-bfbf9f0f6e0b` and
`b1f25e35-8d02-44c1-a189-e67251f6dc7c` record the checks.
The running Platform release still serves HTTPS. Keep it running and have the
owner and security reviewer approve a retained-state recovery or an independently
verified edge-only rollback before touching public ingress. Preserve the expired
programme and all prior obligations.

A second stack fits the observed memory and disk. The T3a baseline is 30% of
two vCPUs combined, leaving about 5.6 percentage points of sustained CPU at the
observed average. Standard mode can throttle if credits run out. Allow roughly
0.4–0.8 GiB at idle, 1–2 GiB for short demo peaks, and up to 3 GiB of root build
and layers plus 1 GiB initial demo state. These are planning estimates. Measure
the private stack before opening ingress, build one release at a time and keep a
small initial faculty window. Start only with at least 2 GiB available RAM,
5 GiB free on each filesystem after builds and a healthy legacy stack. Compare
CPU and credits before and during the window. If CPU remains above baseline
and credits fall persistently, leave or return demo ingress closed and reduce
concurrency. If that still fails, seek approval for a separate short-lived host.
No additional AWS service or EBS capacity is planned. Incremental fixed AWS
resource cost is zero on current infrastructure. Network egress may be metered.
[AWS burstable CPU credits](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-credits-baseline-concepts.html)

Phase A exercised both production bundles through Caddy with local test TLS and
an isolated Linux Docker Academic Demo stack. The backend used live composition
with empty credentials. Chromium verified both email-only sign-ins, shared
identity, Workbench eligibility, Admin capabilities, navigation, refresh and
sign-out. The protected recurrence toggle survived a runtime recreation.
The stack rejected request creation without a key. The local idle sample used
233 MiB across six containers. The routing overlay applied and rolled back in a
disposable Compose project while preserving the legacy fixture route. This
rehearsal uses test storage and TLS. AWS mount, DNS, ACME and live cutover
acceptance are Phase B checks.

## Install privately after approval

1. Recheck eligible remote `main`, CPU credits, capacity, AWS EBS encryption,
   filesystem UUID, SSM access, active workloads, Caddy config hashes and IMDS
   confinement. Use the approved source revision and a root-controlled clean
   checkout at `/srv/pib-dev/academic-demo/source`. Confirm that the sibling data
   path and the chosen project/network/subnet names are fresh. Choose a free
   loopback API port and two unused private Docker subnets after inspecting host
   routes, VPC CIDR and Docker networks. Retain the existing `pib-dev` project,
   data, software and image references.
2. Create the separate internal ingress bridge and run the existing demo
   initializer through the explicit launcher. An example follows. Replace
   values with those checked on the host.

   ```sh
   cd /srv/pib-dev/academic-demo/source
   git rev-parse HEAD
   test -z "$(git status --porcelain)"
   docker network create --internal --subnet 10.254.218.0/28 pib-academic-ingress
   python3 dev.py up --demo --providers live --api-port 18124 \
     --subnet 10.254.219.0/27 \
     --academic-cloud-origin https://pib-academic.suyogjoshi.com \
     --cloud-mount-uuid 149b9cd3-55ff-4fd1-a168-80f998ce9b4b
   ```

   Live composition with an **empty SecretStore** exercises the actual
   readiness, source and scheduler wiring. Enter no provider keys, copy no
   historical data, and submit no research or model request during deployment.
   Storage is `/srv/pib-dev/academic-demo/data/` (PostgreSQL, Dapr scheduler, demo
   state and ledger, credential store and key in distinct directories).
   The independent witness is on encrypted root EBS at
   `/var/lib/pib-academic-witness/<new-installation-id>`. Retain it separately
   from any application data restore. Launcher state is under the checkout's
   ignored `local-dev-private/launcher/`.
3. Record, in the operator evidence, the new installation ID from launcher
   state (extract only `owner`), root/volume paths, filesystem IDs, Git SHA,
   actual image IDs, PostgreSQL schema version/count, application health,
   capability settings, empty credential status and accounting totals. The
   candidate has 63 packaged migrations. Record the legacy before/after
   manifest, runtime/container identity and financial witnesses using scoped
   counts and read-only hashes. Keep payloads, keys, email addresses and
   bearer material out of transcripts. Measure idle and private smoke capacity.
4. Use a disposable preview connected to the internal ingress bridge to verify
   the production bundles, exact same-origin login and bearer checks before
   assigning public DNS. Use a local test certificate and an SSM tunnel with
   the correct hostname and HTTPS origin. Run the public and prior Caddy config
   validations using the retained image and read-only configuration files.
   Keep preview certificate storage separate from the existing `pib-dev`
   certificate store. Rehearse the routing apply and rollback on a disposable
   Compose project before applying it on the host.
5. Sign in privately with the approved throwaway Workbench account. Read
   `/me` through its existing bearer session to verify its installation-specific
   user ID. Persist the ID in protected operator configuration as
   `PIB_RESEARCH_WORKBENCH_DEV_OWNERS`, apply it with
   `python3 dev.py restart-app` during an idle window, and verify
   `research_workbench` for this account and a control account. Use classic
   Administration to set `enable_recurring_monitoring` ON through its existing
   versioned control. Check the saved value after restart. The supported
   Academic Demo cadence is 15 minutes.
   [Cadence and financial admission](../contracts/recurring-fulfilment-v0.1.md#academic-demo-15-minute-cadence)

The runtime trusts the forwarded scheme from the single static IP of its own
Caddy container on the demo bridge. Caddy matches the exact demo Host and emits
its own upstream scheme after the outer HTTPS site. The runtime compares the
configured HTTPS origin exactly for login and logout. The inner Caddy listens
only on Docker networks. The public edge has no direct route to demo PostgreSQL,
Dapr, health, metrics or raw Runtime endpoints. Application Admin and Workbench
routes use their existing bearer checks. Every demo email still grants Admin.
Anyone who knows a demo email can impersonate it, including an allowlisted
Workbench identity. Use throwaway data and dedicated demo accounts. Keep
credentials absent through deployment, and keep original trace capture off for
public faculty use unless the handling of that study data is approved.

## Public routing and rollback

After private and rollback checks pass, request the DNS operator to add the
approved demo hostname as a CNAME to `pib-dev.suyogjoshi.com`. Leave the
original record in place. Apply the routing overlay to **only** the existing
`consumer-edge` service, using the retained operator and image. The edge will
recreate once, so schedule a short HTTPS interruption. Its existing certificate
storage and imported Platform route file stay in use. The new hostname
obtains its own certificate via Caddy's TLS-ALPN challenge on 443.

Under the retained `cloudctl.py` lock, verify its mount, install marker, IMDS
boundary and unchanged release manifest. Use the actual running release checkout
under `/opt/pib-dev/releases/<retained-sha>/infra/cloud/pib-dev`, its
installation ID, EBS UUID and witness. For the observed release the witness path
is `/var/lib/pib-dev-source-policy/pib-dev-demo-20261114`. Use the existing
`cloudctl.environment` and set `PIB_DEV_WORKLOAD`, `PIB_DEV_PRIVATE_AUTH`,
`PIB_DEV_LIVE` and `PIB_DEV_PUBLIC` to `1`. Add these overlay values in memory
using absolute paths. The existing `deployment.env` and `release.json` stay
in place.

| Overlay value | Approved source |
| --- | --- |
| `PIB_ACADEMIC_HOST` | `pib-academic.suyogjoshi.com` |
| `PIB_ACADEMIC_PUBLIC_CADDYFILE` | New clean checkout's `infra/cloud/pib-dev/Caddyfile.academic-public` |
| `PIB_RETAINED_PUBLIC_CADDYFILE` | Verified retained checkout's `infra/cloud/pib-dev/Caddyfile.consumer` |

Use the retained operator's `compose` function with
`("up", "-d", "--no-deps", "--no-build", "--wait", "--wait-timeout", "60", "consumer-edge")`.
For apply, pass the absolute path to the new release's
`compose.academic-ingress.yaml` as `overlay`. For rollback, pass no overlay
and use the same retained release and command. Both calls must run under
`cloudctl.locked`, after `cloudctl.preflight` and `cloudctl.verify_release`.
Record the new edge container and verify that its image ID still matches the
retained manifest and all non-edge legacy container IDs are identical. Check
valid TLS and the expected Platform root and browser routes on the old host,
then check both demo UIs on the new host. A failed cutover or broken original
route calls for immediate edge rollback and a repeat of the old-host checks.
Remove the demo DNS record after rollback if retiring the route. Keep both
sets of data and their accounting. The overlay must be reapplied after a
retained Platform restart that recreates the edge. Do any Platform release
upgrade or restore with the demo route withdrawn and revalidate its composition
before restoring the overlay.

For a normal demo app restart during an idle window, use the retained checkout,
project, environment and `python3 dev.py restart-app`. For host reboot, confirm
the EBS mount, witness path, IMDS rules and retained process health, and use
`python3 dev.py up` with the same protected Workbench configuration. The demo
does not auto-start from Docker at boot. Observe the same instance, schema,
settings, consent, ledger and Dapr scheduler store on restart. Missing state
requires diagnosis and recovery under existing procedures. Plan a separate
reviewed handoff for an upgrade or restore of populated cloud demo data.

## Faculty hands-on readiness

- Open both HTTPS addresses. Sign in with the same disposable email in each tab
  and verify the same identity via `/me`. Reload a deep link, sign in again, and
  verify sign-out and token revocation in each UI.
- Verify Admin in classic, Workbench capability for the intended demo identity,
  Evaluation Evidence and Overall Analysis in the new UI. Fresh installs start
  with an empty trace index and no published briefs.
- Confirm Snapshot Library and Live Internet are configured. Verify the
  scheduler and saved recurrence toggle without attempting live research.
  Verify unauthorized API and diagnostic paths are denied. Compare the new
  installation's empty billing ledger before and after these checks.
- For hands-on request creation, cross-UI visibility, a populated Workbench,
  timeline, source and citation views, published briefs and a due 15-minute
  recurrence, schedule the separately approved funded faculty journey. Use
  only dedicated funded accounts and existing Admin key entry. Verify charges
  and retained schedule/run state with the existing safeguards before reporting
  success. Any freshly published briefs must come from that installation's
  authorized work.
