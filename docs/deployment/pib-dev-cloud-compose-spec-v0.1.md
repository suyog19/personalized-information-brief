# PIB DEV cloud Compose and ingress specification v0.1

Status: **SPECIFICATION ONLY**; do not run this as an installation or change current dev.py/compose.yaml in-place. Refer to [architecture](pib-dev-ec2-architecture-v0.1.md).

## Required deployment artifacts

Deliver in the later implementation PR(s):
1. Cloud-specific Compose overlay or project (not a mutation of the owner's local launcher) with deterministic project identity and **explicit persisted volume paths on the encrypted data EBS**.
2. Immutable, version-labelled AMD64 backend image and independent static User/Admin build artifacts with exact source SHAs. Container image and UI rollbacks are separate, with compatibility checks.
3. Caddyfile (or equivalently reviewed reverse-proxy config), documented local/admin operator listener and negative public-route tests.
4. Minimal host bootstrap (Docker, Compose, SSM Agent, mounting, OS patching) and deployment scripts with no hard-coded credentials.
5. Health/readiness, backup, restore, start, safe-drain, stop and rollback scripts documented and tested.

## Application topology and service responsibility

| Service | Runtime | Persistent state | Public ingress |
| --- | --- | --- | --- |
| edge | Caddy HTTPS, static User SPA | certificate/account state, separate from app data | TCP 443; TCP 80 only if needed for ACME/redirect |
| operator-edge | loopback-only static Admin SPA + private API proxy | none | no; accessed through SSM port forwarding |
| pib-api | current Python Product API, #143 BrowserSession adapter when approved | uses PostgreSQL and protected state stores | only /browser via edge |
| migrate | one-shot **existing migration path**, fail closed | PostgreSQL | no |
| postgres | pinned PostgreSQL 17.6 | authoritative DB | no |
| dapr-placement | pinned Dapr 1.18.4 | none outside recovery boundary | no |
| dapr-scheduler | pinned Dapr 1.18.4 | persisted scheduler/etcd | no |
| dapr-sidecar | pinned Dapr 1.18.4 | PostgreSQL workflow state | no |
| operator/setup | disabled by default; explicitly controlled jobs | protected credentials/config | no |

Do not introduce separate mandatory microservices, a new recurrence engine, or an additional database.

## Routing contract

- On public origin, deliver static SPA/assets and **only** the allowed /browser routes to the opt-in bridge; do not forward the entire upstream API at /api.
- Upstream login/OTP is reached only through the bridge, which must retain/consume the bearer server-side. Ensure the edge cannot bypass this and return upstream /auth/otp/verify JSON.
- Verify the ASGI scope **scheme=https** and the configured external host are produced using a **fixed trusted proxy configuration**; never trust arbitrary inbound X-Forwarded-* headers.
- Caddy redirects HTTP to HTTPS, secures TLS, adds no-store and no-index for DEV where appropriate, and does not let the public reach operator-edge, internal health, Dapr or PostgreSQL.
- Use per-host/path routing tests; reject unknown routes, traversal/encoded-route bypass, request smuggling, method overrides and direct backend access.
- Frontend/User and Admin remain **separately built**: Consumer build output from consumer/, Admin build output from web/ (build:admin); do not accidentally serve the legacy combined app.
- Admin login/roles/API must work via its own **private loopback origin**; cookie bridge is consumer-only and cannot be upgraded to Admin auth.

## Container hardening and dependencies

- Application container runs unprivileged where already supported; preserve current UID 10001 and secret-store file ownership. Do not weaken controls just to accommodate Linux file permissions.
- Pin image references/digests and toolchain; do not use unbounded latest tags.
- Publish no backend/PostgreSQL/Dapr ports on 0.0.0.0 or public ENI. Loopback-only host ports are permitted for deliberate operator/health needs.
- Database readiness before migrations, migrations before worker and Product API; Dapr readiness before admitting workflow work. An unhealthy component must not be reported as ready merely because the frontend is served.
- Resource caps are proposals: verify peak combined RSS, memory pressure/OOM, CPU throttling/credits and image/storage growth on the selected host. 8 GiB is a **candidate**, not an accepted benchmark.
- Separate and retain **PostgreSQL, Dapr scheduler state, provider credentials, matching provider key, launcher/private instance identity, financial ledgers, governed research and audit/trace records**. Never auto-create a missing subset after previously initialized live operation.
- Ensure Docker data root, logs and cache do not silently fill the 30-GiB system disk. Monitor both filesystems.

## Credential and identity contract

- EC2 instance profile obtains short-lived, refreshable credentials using normal AWS SDK resolution; do not copy developer SSO caches into containers.
- Do not use static AWS_ACCESS_KEY_ID/SECRET_ACCESS_KEY/SESSION_TOKEN in Compose configuration. Remove local AWS_EC2_METADATA_DISABLED=true from the **reviewed cloud-only path**, not the existing local launcher.
- Permit only exact Platform DEV workload authorization as approved; no privileges for unrelated Platform services, destructive AWS APIs, PROD resources or broad execute-api.
- Provider keys remain in the existing encrypted protected store with its matching key; cloud bootstrap and rollback preserve the store and key atomically. Do not put secrets in image layers, repository, user data, logs or GitHub Actions.
- PIB_BROWSER_ORIGIN must exactly match the public HTTPS consumer origin after #143 integration and its companion platform release gates.

## Observability and deployments

- Health: PostgreSQL, Dapr readiness, Runtime worker, Product API, bridge, public TLS and private Admin access.
- Log only metadata safe under PIB privacy policy. Avoid request headers, raw tokens, OTP, model content or private briefs.
- Track EC2 CPU credits, free disk, RSS/OOM, EBS growth, certificate renewal, auth errors, provider exposure and recurrence dispatch/recovery.
- Rollout: verify images and migrations, back up, drain, deploy **with source/artifact SHA**, perform acceptance; retain prior artifacts and rollback plan. Reject downgrade if DB/schema/key state would be incompatible.
- Automated periodic start/stop is deferred. A shell script invoking EC2 StopInstances without application-side drain proof is **not acceptable**.

## Verification before merging an implementation PR

- Clean Linux AMD64 Docker build and Compose config render, no live provider calls.
- Real PostgreSQL/Dapr isolated tests, bootstrap, stop/start and backup restore.
- User HTTPS browser tests including /browser route allowlist, protected data and cookie security.
- SSM/private Admin smoke and public deny checks.
- Static image/asset build isolation, artifact hashes, migration roll-forward/rollback policy.
- Full Github required checks on exact head, independent security review and no claimed live sign-in acceptance until approved deployed IAM/candidate.
