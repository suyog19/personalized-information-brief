# Phase 2: private empty installation verified, EC2 stopped

**PASS for the bounded private empty installation.** On 6 November 2026, Consumer
and Admin static applications, Product API, PostgreSQL and Dapr ran on the existing
EC2. Private Consumer access was exercised through a real SSM HTTPS tunnel; no
successful sign-in is claimed. Both frontends return 503 for auth/API routes.
After acceptance, the actual empty-stop control succeeded and EC2 was gracefully
stopped: **21:58:51 IST / 16:28:51 UTC**. Persistent resources remain retained.

The [consolidated execution/approval plan](pib-dev-phase2-execution.md) records the
cumulative $5 / 24-running-hour / original 48-hour envelope, exact unapplied IAM
proposal, acceptance, rollback and later release gates. No additional infrastructure,
IAM/DNS change, Platform deployment, main merge or paid model/provider call occurred.
PR #160 remains draft. Chhotu's branches and implementation were not modified.

## Exact installation

| Item | Observed value |
| --- | --- |
| Account / region | `533267271027` / `ap-south-1`; existing operator `suyog-devops` |
| EC2 / EIP | `i-0c486f7aa13ee4121` / `65.1.45.254` |
| Root / data EBS | `vol-0a41cd79744c51b4c`, 30 GiB / `vol-02f461d5007dba24d`, 50 GiB; both encrypted gp3 |
| Data mount | `/srv/pib-dev`, ext4 UUID `149b9cd3-55ff-4fd1-a168-80f998ce9b4b`, `nodev,nosuid` |
| Installation identity | `pib-dev-20261106-empty` |
| Installed source / six-image tag | `83c56d2bb5216fad9599862926a020d7e3a62ef3` |
| Accepted #155 source / integration merge | `7aadd8af56330ef2ba1eb51d822dba06f20a85fa` / `42ae2a2526e3d2750798b0ad57e8991408ac1959` |
| Deployment build-input archive SHA-256 | `f0802dba42aa4d4297e10dbd6781a4efd355700a6600b3833f5e7bc968fa0918` |
| Host packages | Ubuntu 24.04; APT reports zero pending upgrades; Docker 29.9.3 / Compose 5.7.0 |
| Private listeners | Consumer `127.0.0.1:18443` HTTPS; Admin `127.0.0.1:18080`; no public application listener |

Source lives at `/opt/pib-dev/releases/83c56d2bb5216fad9599862926a020d7e3a62ef3`.
The allowlisted Git archive was transferred through SSM and hash-verified before
extraction. Fresh host builds produced all six Linux AMD64 images. Runtime/store
state, three independent database credentials, provider master key, Caddy local CA
and release inventory are retained on encrypted data EBS. No developer AWS/session
cache, provider key or synthetic runtime server was copied. Build-only frontend
fixtures never become a runtime IAM substitute.

| Image | Host image ID (SHA-256) |
| --- | --- |
| runtime | `b9dfc7a0f6023a90887f7998979c5cfe25b0c764551ec4363d1431dc170ffa5d` |
| consumer-edge | `8c41f18e4616cc56ea314dba3a650e2e6bb79e12fd765f5f7234455dc9117bebd` |
| admin-edge | `d98b2072462040d6cb46b390144b888ecbcbbd5fe012f209324fd42314826065` |
| dapr-placement | `269b113a21c49763a73c1b503f0016b060ff229858132fefbd9d8704956bfea15` |
| dapr-scheduler | `edb0887be90a40119e689e1dd0730651475ccecfcc750eb588371286c8a09fbda` |
| dapr-sidecar | `9e770c4d8f1b73dca3c9fa31128c2807a884d03a7c430565382f19532333e278` |

## Actual acceptance evidence

| Check | Result |
| --- | --- |
| Initial disk safety | AWS attachment/encryption reverified; exact NVMe serial, 50 GiB, no children, filesystem, signature or mount before formatting. Only this raw disk initialized; only newly created empty `lost+found` removed with `rmdir` |
| Startup ordering | Docker requires the data mount, explicit UUID `findmnt` check and metadata-denial service. After EC2 restart metadata service active at 16:24:56 UTC, UUID check successful 16:24:57, Docker active 16:25:00. Wrong UUID operator call refused with exit 1 and no repair |
| Health / migrations / grants | Seven long-running services healthy; migrate and secret-check jobs exited 0; 59 migrations. Dapr cannot use `pii` schema; app cannot update knowledge restore authority. Production cloud entrypoint uses accepted BrowserSession and real PlatformIAM wiring |
| Empty / unfunded | Zero runs, tracking, research programmes and research budget operations. Provider administration disabled with zero budgets; legacy control rows disabled, no automatic paid execution, zero reserved/spent funds. `enable_recurring_monitoring=false` |
| Private HTTPS / routing | Host curl trusts the retained local CA and receives Consumer 200; SSM-forwarded Consumer 200 witnessed. Consumer browser/auth/API routes and Admin auth/API routes return 503; Admin static page 200. Local CA is not a public trusted certificate |
| Port isolation | Exact Docker bindings are loopback-only; no backend/PG/Dapr published ports, privileged/host-network containers or socket mounts. Public EIP probes of 22/80/443/5432/3500/50001/18080/18443 all closed/timed out; no host 443 listener |
| Container metadata | All nine services drop NET_RAW/NET_ADMIN. IPv4/IPv6 bridge metadata rules installed before Docker. Seven live services denied/unreachable before/after Docker restart and after EC2 restart; IPv4 DROP counter 12 before EC2 cycle, 6 after reboot. IPv6 endpoint remains disabled/unrouted and deny rules installed; an IPv6 packet-drop witness is not claimed. Host SSM remained usable |
| Docker restart | Services recover healthy; source/image/migration/config inventory accepted. Database system identifier, mount UUID and hashes of deployment credentials, master key, store identity, installation/release records and local CA certificate unchanged |
| EC2 stop/start | Empty-stop exit 0, all project containers stopped; graceful EC2 stop observed 16:23:55 UTC. Restart launch 16:24:42; same EIP/volumes/UUID, successful SSM, healthy services and identical retained-state checks. EC2 system/instance checks both `ok` |
| Final controlled stop | Empty-stop exit 0 again at 16:27:56 UTC; final ordinary StopInstances requested 16:28:18, stopped observed 16:28:51. No force, terminate, detach, deletion or automatic restart task |
| IAM unchanged | Instance role still has no inline policy; workload trust still contains only its original SSO principal. Proposed JSON was not applied. Standard CPU credits retained; no unlimited-credit surcharge mode |

After a safe stop, application restart is explicit through the same `cloudctl`
source/tag/UUID/installation arguments in the plan. Docker boot ordering alone does
not re-enable deliberately stopped application containers. SSM shell/forwarding
must use the operator's existing identity; no SSH or copied credential workaround.
Consumer tunnel targets host port 18443, Admin tunnel 18080. Trust only the inspected
installation CA for private Consumer access; never export its private key. No
machine-wide DNS/hosts change is necessary for bounded per-client resolution.

Raw host package/build logs, release and equality witnesses remain under protected
`/root/pib-phase2-evidence`; local inputs/account/billing observations are outside
Git at `C:/Users/ADMIN/pib-dev-phase2-20261106`. No secret values enter this report.

## Offline tests, review and honest limits

- Linux backend/Consumer/Admin builds pass; corrected Admin build also passes
  uncached. The first fresh host Admin build failed because `.dockerignore`
  omitted test fixtures required by TypeScript; corrected the shared build context
  rather than excluding type checks. Failed host logs remain retained.
- Ruff check/format pass; mypy Linux target passes for 308 sources. Initial local
  mypy runs lacked runtime libraries/stubs; rerun with the required dependencies
  passed, without ignores or source changes.
- Focused Linux cloud/browser-session checks: **89 passed, 26 subtests**.
  Consumer **30** and web **187** unit tests pass; both frontend builds pass.
- Actual HTTPS cookie harness: **8 scenarios pass**, including profile restart,
  exact Origin rejection, logout uncertainty, revocation and disable. Uses synthetic
  IAM and supported explicit local Chromium selection; initial default browser
  executable was absent. No real OTP/IAM acceptance is inferred.
- `python tests/cloud/run_docker.py`: real isolated PostgreSQL/Dapr **45 passed,
  2 explicit destructive-failure prerequisites skipped**; HTTPS/routing, restart,
  encrypted cold-copy and quarantined TEST PostgreSQL inspection pass.
- `python tests/cloud/run_docker.py --private-empty`: PASS with the real production
  cloud entrypoint and no fixture IAM server; healthy fresh migrations, private
  TLS, closed auth/API routes, empty state and no funding verified.
- Initial broad collection lacked the dev-only `jsonschema` dependency; no tests
  were executed in that attempt. Broader Linux unit/cloud rerun after installing
  it: **3,699 passed / 25 failed / 3 skipped**.
  Failures were test-environment prerequisites: missing Git/ACL tools and a Windows
  worktree `.git` pointer invalid inside Linux. With Git/ACL installed, affected
  three-file rerun gave **75 passed / 19 Git-pointer failures**; native supported
  Python 3.11 rerun of quality execution gives **39 passed**. A corrected read-only
  Git-mount Linux retry was stopped because source hashing over the Windows bind
  mount was impractically slow; it is not relabeled green. Full Linux Foundation
  remains a release gate; no test/gate weakened to make these runs pass.
- Independent security/architecture review: **PASS at exact installed `83c56d2`**,
  no source blocker for private empty scope. Host restart prerequisites were then
  exercised as above. This is not approval for IAM/public/funded/populated use.

## Costs and next decision

Phase 2 ran for less than 25 observed minutes across two boots. Resource-time
estimate is **about $0.04 pre-tax**, including one $0.01 Cost Explorer request,
before unmeasured transfer; cumulative host trial plus Phase 2 is approximately
**$0.06**, comfortably within the existing $5 allowance. These are estimates,
not final billed charges. The actual billing query still returned no matching
allocated tag rows and `Estimated=true`; ingestion/tag attribution and the untagged
root volume remain limitations. No billing settings or tags changed to disguise it.
Retained encrypted 80 GiB EBS plus EIP remain about **$10.95/month** while stopped.

**GO: retain the initialized, stopped installation for the next approved milestone.**
**HOLD: real authenticated access.** Review the exact two-document workload IAM
proposal together with its backend-only metadata/SDK follow-up, complete coordinated
Platform #763 release conditions and ready-candidate CI, then separately authorize
public HTTPS/DNS and live USER/ADMIN/revoke/disable/logout checks. Existing private
empty acceptance requires no further resource creation. Do not enable funding or
recurrence. Populated restoration, workflow drain and financial reconciliation
remain unproven and separately gated. Review retention by 8 November, 21:07 IST;
do not automatically delete persistent resources if the next milestone slips.
