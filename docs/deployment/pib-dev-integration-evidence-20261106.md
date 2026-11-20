# pib-dev integration evidence â€” 6 November 2026

Status: **bounded candidate, independently reviewed; deployment blocked**.
No AWS resources, IAM policies, DNS, deployments, existing DEV data, Chhotu branches
or paid providers were changed. No merge into main. Provider spend introduced: USD 0;
no unresolved real charge exposure was created. Synthetic test databases are separate
from existing DEV and are removed only as task-owned disposable fixtures.

## Revisions and scope

Implementation: `8e6310f94401bef543d7f98580523deb9db3de57`, branch
`feat/pib-dev-integration`, based on main `ca1084764da50f2ca06ab0e30454c2539c716149`.
Four non-fast-forward integration merges preserve original commits:

| Draft | Reviewed head |
| --- | --- |
| [#156 architecture](https://github.com/suyog19/personalized-information-brief/pull/156) | `7f100410f6a2eb16246e1b51113ce0854d8d5fde` |
| [#157 edge](https://github.com/suyog19/personalized-information-brief/pull/157) | `e85a00cdbb84fb83aeabc83fe274561e83092d01` |
| [#158 runtime](https://github.com/suyog19/personalized-information-brief/pull/158) | `d90f6ed6442bcb488de8269ef68f58608c5f3acc` |
| [#159 infrastructure](https://github.com/suyog19/personalized-information-brief/pull/159) | `de3cb576f43c8a14c6ef136f08291f5e34216aef` |

The actual code and documentation were reviewed, including the existing application,
IAM adapter, migration grants, encryption and knowledge restore rules. PIB #143 /
PR #155 and Platform #763 remain independently owned dependencies; their branches
were not changed. Existing architecture, canonical semantics, Agent #1, retention,
source rights, publication authority and financial/workflow contracts are unchanged.
The [unified runbook](../../infra/cloud/pib-dev/OPERATIONS.md) replaces the separate
scaffold instructions; the original design documents remain proposal history.

## Findings and disposition

| Class | Finding | Disposition |
| --- | --- | --- |
| Blocking, fixed | Frontend source/Caddyfiles excluded by Docker build allowlist | Narrow frontend/build-config allowlist; no env files, caches or local test server in final images |
| Blocking, fixed | App/Dapr shared the superuser migrator password | Cloud-only initializer and three independent generated credentials; existing local launcher unchanged |
| Blocking, fixed | Proxy scheme trust and static IP allocation unspecified | Only fixed Caddy `.2` trusted; dynamic pool excludes `.2`; hostile forwarded headers tested |
| Blocking, fixed | Empty-install, consistency checks and operations absent | Explicit first install, retained-state guards, encrypted cold archive, quarantined restore, bounded stop/refusal |
| Blocking, fixed | Mutable/downgraded image could run migrations before readiness | Retained six-image inventory, source tag, filesystem UUID and migration hashes checked before start |
| Blocking, fixed | IaC guardrails accepted IAM/network/attachment rebinding | Exact binding/policy/protocol checks and negative mutation tests |
| Nonblocking, fixed | Port 80 mismatch, missing AMD64/digests, unbounded logs | 443/TLS-ALPN only, AMD64 pinned bases, bounded per-container logs |
| Blocking, external | Real cookie transport/session and Platform changes unavailable | Production entrypoint refuses; mounted TEST substitute denies every identity and returns 503 for real browser routes |
| Blocking, pre-deployment | EC2 workload trust/permissions and metadata containment | SSM-only template retained; no IAM changes; exact authorization/refresh and container metadata isolation need approved review/testing |
| Blocking, populated operation | No approved universal drain or populated restore certification | Stop refuses execution/funding state; restore invalidates knowledge and remains quarantined; no forced stop/replay or self-certification |
| Nonblocking, acceptance | Idle local resource observation is not t3a.large capacity proof | EC2 load, disk, CPU-credit, SSM and TLS acceptance explicitly unrun |
| Optional | Automated operating windows, remote backup jobs, extra managed infrastructure | Deferred; manual operation and no new AWS services |

## Actual validation

Environment: Windows host, Python 3.11.9, Docker Desktop 4.43.2 / Engine 28.3.2,
Linux AMD64 engine. Linux fixture images use the existing hashed runtime lock;
Dapr servers are 1.18.4 and PostgreSQL 17.6. No provider/IAM credentials are passed
to fixture services. Real IAM is denied by a TEST-only adapter; models are unavailable
or deterministic existing fixtures. This is control-path evidence, not semantic quality.

| Command / evidence | Actual result |
| --- | --- |
| `python -m ruff check .` | PASS |
| `python -m ruff format --check .` | PASS, repository-wide format check |
| `python -m mypy --platform linux` | PASS, 307 source files; Windows host with Linux target |
| `python -m pytest tests/unit -q` | 3539 passed, 83 skipped; Windows/Linux-only exclusions and existing dependency warnings recorded |
| Linux verifier: `tests/cloud` plus `test_bootstrap_credentials.py`, `test_developer_secrets.py`, `test_encrypted_secret_store.py`, `test_developer_launcher_permissions.py` | 82 passed, 26 subtests passed |
| Consumer build-stage `npm test -- --run` | 21 passed |
| Admin/web build-stage `npm test -- --run` | 187 passed |
| Independent Consumer/Admin `tsc -b` + Vite production builds | PASS |
| `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` in both final images | PASS; formatting warning only |
| `cfn-lint --regions ap-south-1 --template infra/cloud/pib-dev/cloudformation/pib-dev-infrastructure.json` | PASS, cfn-lint 1.60.0 |
| `python infra/cloud/pib-dev/cloudformation/validate_offline.py` | PASS; no AWS account API called |
| Direct production `python -m pib.bootstrap.cloud_dev` with expected cloud settings, network disabled | Expected refusal: missing approved #143 BrowserSession |
| `python tests/cloud/run_docker.py` | Stack, proxy and restart checks PASS; final workflow/cold-restore result recorded below |

The runner renders both actual Compose files into one project and changes only TEST
state, network names, loopback ports, runtime entrypoint and certificate authority.
It performs explicit first initialization, then reinstates the actual PostgreSQL and
scheduler continuity guards before the full stack starts. It verifies all packaged
migrations, restricted app/Dapr roles, real worker health, separately served assets,
trusted TEST HTTPS, public 404s (including encoded/case variants), spoofed forwarded
headers, private Admin 401, absence of backend host ports and health after restart.
No successful test identity or production session bridge is invented.

Earlier attempts remain part of the evidence: an internal-only TEST edge network
prevented Docker Desktop host port publication; the runner now uses the actual edge
routing model. The first expanded workflow run had **8 failures, 37 passes, 2 skips**
because its separate test database lacked the migration prerequisite before the first
tests. The harness now applies existing migrations first; no application special case
or frozen fixture change was made. No paid operation or uncertain charge was retried.

Final expanded workflow execution: **45 passed, 2 skipped in 372.53 seconds**.
The skipped checks require an explicitly controlled disposable PostgreSQL container
or an owned sidecar process for destructive failure injection; no Docker socket or
host process authority was exposed to the test container. Existing product creation,
clarification/resume/removal, Dapr durable recovery, recurring fulfilment, restore
fences and financial-status checks ran against real isolated PostgreSQL/Dapr.

The coupled cold-backup test then passed: graceful service stop, AES-256-GCM archive,
fresh isolated restore, identical PostgreSQL system identifier and retained synthetic
SQL witness, identical provider-key and scheduler database bytes, invalidated knowledge
authority and retained quarantine. Only restored PostgreSQL was started for inspection;
no restored worker or serving process was started. All task containers/networks and
uniquely labelled synthetic volumes were removed. This is cold-copy integrity evidence,
not populated serving recovery certification.

Independent review was performed by a separate read-only agent. Verdict: **PASS for
the bounded, non-deployed candidate**, with external deployment gates retained.
It independently ran 20 Linux state/operator/infrastructure tests plus 4 subtests,
and three additional inventory/release/architecture rejection probes. This is an
independent agent review, not a human Platform IAM approval or deployed acceptance.

## Hosted checks and integration hold

Draft [PR #160](https://github.com/suyog19/personalized-information-brief/pull/160)
contains the candidate. The first onboarding repository check found trailing
Markdown whitespace inherited from the design draft; it was removed and the
full baseline-to-head diff formatting check passed. This was documentation
formatting, not an application failure.

Foundation scope selects Python, web and integration, but the existing workflow
intentionally skips substantive jobs for a draft and fails its final gate on
`DRAFT=true`. It has not been weakened or claimed green. Keep this PR draft until
the coordinated integration decision; mark it ready and obtain the required
latest-head Foundation suites before any merge. Local evidence above does not
waive that requirement.

## Clean source build and artifacts

A fresh local clone at the exact implementation revision contained no local env,
node_modules, provider configuration or credentials. Uncached Linux AMD64 builds of
backend, Consumer and Admin all succeeded. Existing Dapr target builds succeeded.
Frontend assets retained the same content hashes across builds. Local inspected
image identities after the uncached build (not registry publication attestations):

| Image, tag `integration` | `docker image inspect .Id` |
| --- | --- |
| pib-dev-runtime | `sha256:7c219bf74a63a498da843ac647375fff7b595f99931047cb6a6cc3e94c06d197` |
| pib-dev-consumer-edge | `sha256:7a68e5d68429c135376e2c3f428eb3406d31414f819e6071a85896ca6f5781c4` |
| pib-dev-admin-edge | `sha256:86743a2227029e63275700ca90c7db30b074aa9d8d765c7a325380a3ee972f1e` |
| pib-dev-dapr-sidecar | `sha256:2561fb7b28ae1ff1b0e474f1688f34f1327a118edadf650609c0c5460de0c4a3` |
| pib-dev-dapr-placement | `sha256:6d54d0797dc9f16608325896202b66911689d793be6e6b7060a5d923f57b5b4b` |
| pib-dev-dapr-scheduler | `sha256:6a6c1f84b519657aa72ef6112644a385135359c7f7860137c22c29170142cbdc` |

The idle full stack used roughly 0.21â€“0.23 GiB in `docker stats`, on a 31.21-GiB
Docker engine, without real model work or load. That does not establish capacity,
peak memory, backup scratch headroom or CPU-credit behavior on an 8-GiB EC2.

## Costs and pre-provisioning actions

Ordering update: the [staged first-deployment proposal](pib-dev-first-deployment-proposal.md)
supersedes the historical all-before-provisioning list below. Actual instance/TLS/IAM
acceptance follows separately authorized provisioning/deployment; recorded evidence
and the unproven populated-state limitations are unchanged.

Public AWS catalogs checked 6 November 2026; estimates in USD, before tax/free-tier
credits. Existing Platform usage is additional. No account billing lookup was made.

| Item | Rate / assumption | Monthly estimate |
| --- | --- | ---: |
| Mumbai Linux on-demand t3a.large | $0.0493/hour Ã— 176 hours | $8.68 |
| Root + data gp3, baseline performance | $0.0912/GB-month Ã— 80 GiB | $7.30 |
| One public IPv4 / Elastic IP | $0.005/hour Ã— 730 hours | $3.65 |
| Total at 176 compute hours | Excludes backups, transfer, logs, taxes, existing Platform/provider use | **$19.62** |
| Stopped-state storage + IPv4 floor | Full month retained | **$10.95** |
| Continuous 730-hour compute scenario | Same exclusions | **$46.94** |

EC2 rate code `TFFEVX825PSNNRD8.JRTCKXETXF.6YS6EN2CT7` came from the
[AWS public Mumbai Linux rate map](https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/Asia%20Pacific%20%28Mumbai%29/Linux/index.json).
Gp3 SKU `D7RMW443YWTMZ4V5` came from the
[AWS Mumbai EC2/EBS public offer](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-south-1/index.csv).
Both attached and idle IPv4 incur the published rate in
[AWS VPC pricing](https://aws.amazon.com/vpc/pricing/).
Standard CPU credits avoid unlimited-credit overage but can throttle performance.
Backups need measured changed bytes, an approved destination and finite retention;
no snapshot/off-host service cost is included or silently authorized.

Before provisioning, resolve these gates in order:

1. Coordinate the exact PIB #155 / Platform #763 revisions and prove the real
   authenticated Consumer cookie/Origin/CSRF and private Admin boundaries. Keep
   paid capture/research separately unfunded unless explicitly authorized.
2. Approve the exact EC2 workload authorization/trust path and container metadata
   isolation. Verify allow/deny, refresh and revocation; no copied SSO or static keys.
3. Decide and review populated admission/recurrence drain and knowledge restore
   reconciliation under existing contracts. Quarantined restore is not serving recovery.
4. Review AMI/root device, existing Mumbai subnet/VPC/IGW/NACL, SSM, filesystem UUID,
   encryption, patching, image inventory and bootstrap under the approved host plan.
5. Validate actual external TLS issuance/renewal, DNS ownership, SSM Admin tunnel,
   host network isolation, load/disk/CPU-credit limits and approved remote backup
   restoration. No live TLS, SSM, 30-day browser or EC2 claim is made here.
6. Obtain a coordinated integration decision, latest-head Foundation evidence and
   explicit infrastructure/IAM/DNS/deployment authorization with a recurring cost
   ceiling. No merge, change-set execution or AWS provisioning is authorized now.

Unrun: AWS ValidateTemplate/IAM simulation/change set, live Platform identity and
credential refresh, real browser-cookie acceptance, destructive failure-injection
requiring Docker control inside test containers, full integration/browser/FULL suites,
actual EBS/off-host restore, populated serving recovery and EC2 load acceptance.
