# pib-dev — cloud edge packaging prototype (NOT DEPLOYABLE YET)

Status: **DRAFT, not merged or deployed.** This is Slice A of the separate PIB DEV design in PR #156. This branch starts from main and does not change the original DEV launcher.

## Environment name

- Environment / Docker project / EC2 tag: pib-dev
- Proposed public hostname: https://pib-dev.suyogjoshi.com
- Admin entry: private loopback port 18080 via an authorized AWS Systems Manager tunnel.
- User and Admin have separate static Docker builds. There is no Vite development server in either deployed image.

## What is included

- Dockerfile.consumer builds the independent React consumer.
- Dockerfile.admin builds the independent Admin application.
- Caddyfile.consumer serves only the Consumer SPA and proxies /browser/* to the approved #143 bridge.
- Caddyfile.admin is an operator-only entry; it proxies existing bearer Admin API paths and Platform DEV IAM login paths.
- compose.edge.yaml is edge-only, opt-in using --profile release-candidate, and requires explicit image tag, pre-existing Docker edge network, and verified encrypted EBS mount for Caddy state.

The backend is NOT packaged by this slice. The future pib-runtime service must join the same named pib-dev-edge Docker network while PostgreSQL and Dapr remain on a distinct private network.

## Critical block before any actual start

**Do not start these services on an internet-facing EC2 today.**

Main still contains the older bearer-based consumer sign-in. PIB PR #155 and its Platform PR #763 companion must pass separate reviews, merge/integration and real HTTPS DEV acceptance before this public edge can work. We deliberately do not expose raw /auth, /api or /me routes as a workaround.

Additional preflight gates:

1. Validate the final /browser route/method allowlist, origin, CSRF, cookie and session behavior.
2. Configure Uvicorn to trust the exact Caddy reverse-proxy hop, so ASGI scope scheme is HTTPS. Forwarded headers alone do not prove trusted HTTPS; never trust all upstream IPs.
3. Validate the exact Caddyfile with the intended Caddy binary, browser tests and negative public-route probes. This initial package is not proof of real ingress security.
4. Pin reviewed image digests for reproducible release. Version tags in this prototype are not sufficient.
5. Bind-mount Caddy certificate state from the verified encrypted data EBS and verify renewal after EC2 stop/start.
6. Validate Admin operator proxy, existing authorization checks and SSM-only loopback access.
7. Implement and verify the separate cloud-only backend stack: PostgreSQL, Dapr, migration, provider encrypted store and matching key, financial ledgers, IAM instance role and safe-stop refusal.
8. Obtain explicit owner approval for exact AWS changes, DNS, IAM and deployment before anything is provisioned.

## Offline check

From repository root run:

    python -m unittest discover -s tests/cloud -p 'test_pib_dev_edge_contract.py' -v

Later on a Docker host, for config inspection only (NOT startup):

    PIB_DEV_IMAGE_TAG=review-only PIB_DEV_DATA_ROOT=/a/placeholder docker compose --profile release-candidate -f infra/cloud/pib-dev/compose.edge.yaml config --quiet

The required Docker network and persistent mount must be provisioned separately only after authorization. No Docker/Caddy builds or live TLS integration are claimed without recorded evidence.

## Release shape and evidence limits

The initial edge scaffold is restricted to public Consumer static assets and /browser requests. It is intentionally inoperable as a complete live system until the backend and approved #143 integration are supplied.

Do not merge, deploy or infer release readiness from the offline structural tests alone. See design PR #156 for the architecture, IaC, backup/start/stop, cost and acceptance requirements.
