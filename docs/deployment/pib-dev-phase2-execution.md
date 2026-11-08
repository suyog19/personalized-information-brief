# Phase 2: private empty application

Scope authorized by owner: prepare the existing `i-0c486f7aa13ee4121`, initialize
only empty encrypted `vol-02f461d5007dba24d`, and install the empty application.
No additional infrastructure, DNS, IAM mutation, main merge, real sign-in, provider
execution or funded research. PR #160 remains draft. #155 accepted source
`7aadd8af56330ef2ba1eb51d822dba06f20a85fa` is merged into this candidate only.

## Consolidated envelope and sequence

Use the existing $5 pre-tax infrastructure allowance cumulatively, including the
host trial, and no more than 24 cumulative running hours before 8 November 2026,
21:07 IST. Target two running hours for Phase 2; compute is about $0.10 at the
reviewed $0.0493/hour rate. At the maximum window the compute/storage/IPv4 base
remains about $1.91; allow the remainder for transfer and metering uncertainty.
No new storage, registry, snapshot, monitoring service or provider budget.
Retained EBS/EIP remain approximately $10.95/month while stopped. These estimates
use the [reviewed prices and billing limitations](pib-dev-first-deployment-proposal.md).
Stop before the allowance/window is exceeded; a planning ceiling is not a hard
AWS billing cap. Delayed billing must not be reported as zero spend.

1. Reverify account `533267271027`, operator, region `ap-south-1`, exact instance,
   encrypted data volume attachment and raw NVMe serial/size/signature/mount state.
   Patch Ubuntu through signed HTTPS APT repositories; use Docker's signed official
   repository. Keep package logs privately. No change to the security group.
2. Format only that verified raw disk once; mount ext4 at `/srv/pib-dev` using its
   new UUID, `nodev,nosuid`, and fail closed if the mount is absent. Docker must
   require the mount and metadata-denial service before restoring any container.
   `rmdir` may remove only the newly created empty `lost+found`; never adopt or
   erase pre-existing installation content. Application Python remains 3.11 in
   pinned Linux AMD64 images; the host operator uses Ubuntu's stdlib Python.
3. Build all six images from one committed source SHA. Transfer only a Git archive
   through an authorized SSM tunnel, verify its SHA-256 before extraction, and
   retain image IDs, source, migrations and configuration hashes in release state.
   No copied AWS/session/provider credentials or synthetic runtime server on the
   host. Frontend compile-time test fixtures are build inputs only; final frontend
   images contain only the static production build and Caddy configuration.
4. `cloudctl` always includes `compose.private.yaml`. Consumer HTTPS binds only
   `127.0.0.1:18443`, Admin only `127.0.0.1:18080`; both close auth/API routes with
   503. Private Caddy uses an installation-local CA, no public ACME/DNS operation.
   Inspect its certificate through SSM; it is not a publicly trusted certificate.
   Product API, PostgreSQL and Dapr publish no host ports. Preserve real PlatformIAM
   wiring; deny-all test substitutes remain local tests only.
5. Initialize through existing `cloudctl initialize`, then preflight/start. Verify
   migrations, distinct database roles, empty runs/programmes/budget operations,
   absent provider configuration/funds and no recurring work. Check health, private
   pages and route denial over SSM. Record only credential/key equality checks,
   never secret values. Preserve database, scheduler, master key and installation
   identity over Docker restart and an ordinary EC2 stop/start.
6. Exercise `safe-stop-empty` on the actual empty installation, then stop EC2 at
   completion. If it refuses, preserve state and investigate; never substitute a
   forced stop or assert populated drain/restore. No automatic deletion/termination.

Rollback: close both edge services, use the empty-stop predicate, retain the whole
installation and six images, and return EC2 to stopped. Preserve partial bootstrap
on failure. No down-migrations, key regeneration, volume deletion or release-file
override. With no previous application release, there is no version downgrade.

## One workload IAM change proposal — review only

The exact two-document delta is in
[`workload-role-proposal.json`](../../infra/cloud/pib-dev/workload-role-proposal.json)
and [`workload-trust-proposal.json`](../../infra/cloud/pib-dev/workload-trust-proposal.json).
Do not apply either document under Phase 2 authorization.

- Proposed instance inline policy `PibDevAssumeWorkloadOnly` on
  `pib-dev-InstanceManagementRole-bKxnsQHjYXwz`: only `sts:AssumeRole` on existing
  `arn:aws:iam::533267271027:role/PiiDevWorkloadRole`.
- Proposed existing workload trust adds only that exact instance-role principal;
  preserve the current exact SSO trust statement. Re-read and compare the live
  trust before any approved apply; refuse drift rather than replace another change.
- Preserve existing workload permissions, including only
  `arn:aws:execute-api:ap-south-1:533267271027:xcq9lacaj4/$default/POST/internal/authorization/pii-v0.1`.
  No direct API grant to the instance role. Execution needs only scoped
  `iam:PutRolePolicy` on the instance role and `iam:UpdateAssumeRolePolicy` on
  the workload role; no Platform deployment or other IAM actions.
- Rollback removes only the new inline policy and new trust statement after
  stopping the app; active STS sessions can persist to expiration. Do not replace
  the complete trust with a stale saved document.

Before that approval, `deny-container-metadata.sh` blocks IPv4/IPv6 metadata
traffic entering Docker bridges in raw PREROUTING, before forwarding/NAT. Install
it as a required service before Docker startup. Host SSM keeps its metadata path.
Every service drops NET_RAW/NET_ADMIN; no host networking, privileged container,
Docker socket mount or credential file is permitted. Verify timeout/denial from
each live service and after restart, without printing metadata tokens/credentials.

A later approved workload release needs a reviewed backend-only exception,
source-address confinement, and a default SDK role-only configuration using
`credential_source=Ec2InstanceMetadata` to assume the existing role. It must prove
automatic refresh and that every other container remains denied. Those grants
and exception are **not applied or proven here**. The backend could otherwise
read the instance's SSM credentials: container isolation and privileged host access
are material trust boundaries, not solved by IMDSv2/hop-limit 2 alone.

Concrete review target for that same IAM release: reserve backend edge IP
`172.30.156.3` outside the dynamic pool, give its network the stable Linux bridge
name `br-pib-dev-edge`, and permit metadata only for that bridge/source pair before
the general IPv4 drop. Keep IPv6 denied. Retain dropped NET_RAW/NET_ADMIN on every
container; disallow host/privileged networking and Docker socket mounts. Mount a
read-only `/home/pii/.aws/config` with default `role_arn` set to the existing workload
role, `credential_source=Ec2InstanceMetadata`, `region=ap-south-1` and session name
`pib-dev-runtime`; no keys, credential file or profile environment override. This
exception/configuration requires implementation tests and independent review before
the IAM delta is approved/applied. Current Phase 2 grants no container an exception.

## Release gates

Private empty installation can be initialized and inspected without a successful
Platform login; both frontends explicitly deny authentication. It is not an
authenticated application acceptance. Real sign-in remains HOLD for the separate
IAM approval/credential isolation proof, coordinated Platform #763 delivery and
release checks, fixed-origin trusted HTTPS/DNS authorization, and actual
USER/ADMIN/revoke/disable/logout/expiry checks. Provider budget remains zero and
recurrence disabled. Populated restore, populated drain and real research are
separate future gates. No broad architecture change is proposed.
