# pib-dev — backend packaging candidate (NOT LAUNCHABLE YET)

**Status: DRAFT, review-only. No AWS, IAM, DNS, EBS, Docker service or model/provider resource has been created or changed.**

This is the independent backend slice for owner-selected environment **pib-dev**, complementing:
- Design documentation: PIB [PR #156](https://github.com/suyog19/personalized-information-brief/pull/156)
- Separate User/Admin edge scaffold: PIB [PR #157](https://github.com/suyog19/personalized-information-brief/pull/157)
- Persistent sign-in: PIB #143 / PR #155 and companion Platform PR #763 (**not integrated into this main-based branch**).

## Included in this slice

- `compose.runtime.yaml`: PostgreSQL 17.6, migration, Dapr placement/scheduler/sidecar, encrypted provider-credential verification and PIB developer Product API. Explicit `release-candidate` profile; **no published backend ports**.
- `src/pib/bootstrap/cloud_dev.py`: cloud-only entrypoint preserving dedicated `PIB_DEV_AUTH=platform` and simulated/unfunded provider mode, fixed DEV origin, encrypted-file backend, retained installation identity. Rejects injected AWS keys/SSO profile and governed paid-provider configuration. **Requires #143 BrowserSession to be importable before starting**, so the older main branch intentionally refuses to start.
- `preflight.py`: read-only guard for an existing mounted data EBS and coupled data state; it neither formats/mounts the volume nor creates/replaces secrets, keys, database, scheduler state, or financial records.
- `tests/cloud/test_pib_dev_runtime_contract.py`: unpaid structural tests, bootstrap environment rejection and incomplete/corrupt/mismatched retained-state checks.

## Service isolation and state

- Docker network `pib-dev-internal` is internal-only; PostgreSQL and Dapr use it exclusively.
- PIB Runtime joins `pib-dev-internal` plus an *externally created*, separately reviewed `pib-dev-edge` network to serve only the #143 bridge through the public Caddy edge and reach actual Platform IAM/external providers when later authorized.
- No `ports` are configured for PostgreSQL, Dapr or Runtime; do not publish them to a public or loopback host as an undocumented workaround.
- The existing init SQL, Dapr PostgreSQL state component, Dapr distroless images and Python runtime Dockerfile are reused; they are not duplicated or changed.
- Data directories under a separately approved, verified **encrypted EBS mountpoint**: `postgres`, `dapr-scheduler`, `provider-credentials`, `provider-key`, `knowledge-authority`, `acceptance`, `research`; edge PR additionally needs `caddy/data` and `caddy/config`.
- Database and Dapr scheduler refuse to start from empty data roots; no automatic adoption or partial replacement. Their **first-time provision/restore procedure is a separate required operator slice**. The scheduler marker is a continuity guard only, not proof that workflow state is correct.
- Encrypted provider store and matching key must be present and pass the existing `developer_secrets` verification; no keys are generated automatically. Existing financial ledgers and governed research config are **not enabled by this slice**.
- Postgres/sidecar credentials are interpolated from a protected operator-supplied environment (no default). Protect the environment file and `docker inspect` / `docker compose config` output; do not upload them to CI or GitHub.

## IAM and web-session blockers

- Container roles must use a restricted **EC2 instance profile with refreshable credentials**, plus reviewed Platform authorization trust. **No user SSO cache, long-lived key, or IAM bypass.**
- IMDSv2 from Docker containers requires a specifically reviewed metadata-access approach (often IMDS hop limit 2, with protections against unintended access). Do not enable it before reviewing the instance role's exact privileges. The existing local machine's credentials and settings are untouched.
- BrowserSession #143 must be integrated and real HTTPS scheme/host forwarding tested with a specifically trusted Caddy proxy. The public edge cannot expose raw /auth, /me or /api as a workaround.
- Admin remains a separately built, private/SSM-tunneled frontend (PR #157); test its existing bearer auth and access later.
- Container *healthz* is **not** evidence of working real IAM, successful research, financial accounting, or recovered workflows.

## Offline review procedure

Run at repository root with a suitable Python test environment:

```bash
python -m unittest discover -s tests/cloud -p 'test_pib_dev_runtime_contract.py' -v
```

Optionally render **configuration only**, in a disposable authorized Linux Docker environment with dummy test variables, without starting services:

```bash
PIB_DEV_IMAGE_TAG=review-only \
PIB_DEV_INSTALLATION_ID=test-only \
PIB_DEV_POSTGRES_PASSWORD=synthetic-test-only \
PIB_DEV_DATA_ROOT=/nonexistent/never-run \
  docker compose --profile release-candidate \
  -f infra/cloud/pib-dev/compose.runtime.yaml config --quiet
```

**Do not use `docker compose up` yet.** The storage/role/bootstrap/bridge gates are intentionally unsatisfied.

For a previously provisioned/restored host after separate approval, run preflight *before* any `up` (never against the owner's Windows local DEV):

```bash
python infra/cloud/pib-dev/preflight.py \
  --data-root /mnt/pib-dev-data \
  --installation-id '<retained-private-id>'
```

That command must fail if the named path is not the expected mountpoint or the corresponding PostgreSQL/scheduler/key state is missing. Even a passing preflight is **not a usable backup proof**; independent DB/Dapr/rights/ledger restore tests are required.

## Remaining engineering / release gates

1. Build final full runtime+edge Compose integration, fixed Docker network and independent frontend artifact SHAs, and validate exact pinned image versions/digests.
2. Implement a reviewed **first-time empty-install and isolated restore workflow** preserving PostgreSQL, Dapr, launcher identity, credential store/key, finance and evidence. No unverified automatic initialization.
3. Add reviewed **host-safe drain / stop refusal** for in-flight research, pending financial charges, and recurring dispatch. No unconditional EC2 stop timer.
4. Review exact Uvicorn trusted-proxy settings, public /browser route restriction, Admin private access, Caddy TLS expiry after long EC2 downtime, and real negative tests from outside.
5. Build CloudFormation IaC and separately review the IAM role, security group, EIP, EBS and SSM permission scope **without applying it**.
6. Benchmark total memory/CPU/disk usage against proposed t3a.large; do not call 8 GiB sufficient until measured.
7. Obtain new explicit owner approval for exact AWS rollout, Platform DEV IAM/cookie bridge deployments, DNS, model/provider funding, or migrating any existing DEV data.

**No deployment, funded research, resource allocation, state migration or merge is authorized by this package.**
