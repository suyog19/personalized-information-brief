# PIB DEV EC2 architecture — decision proposal v0.1

Status: **PROPOSED FOR REVIEW; NOT IMPLEMENTED OR DEPLOYED**  
Date: 2026-11-06  
Scope: **DEV only**; no production/pilot authorization.  
Base: PIB main at ca1084764da50f2ca06ab0e30454c2539c716149.  
Related: PIB #143 / PIB PR #155, Platform PR #763; cloud-development PR #153 is separate.

## Goals and operating assumptions

- Minimize **incremental** AWS spend after the separate retirement of two obsolete AI Orchestrator EC2 instances.
- Deploy the **existing** PIB modular monolith, PostgreSQL and Dapr, retaining all owner, privacy, publication, evidence-rights and financial gates.
- Make **the consumer sign-in page publicly reachable**, with real Platform DEV IAM authentication required for private resources.
- Keep admin/operator access private; preserve independent consumer/admin build and release artifacts.
- Run EC2 **on demand**, with persistent data through stop/start. Later exercise scheduled recurrence in bounded operating windows.
- No promise of 24×7 availability or execution of every missed recurrence.

## Selected candidate (subject to benchmark and AWS approval)

- AWS Mumbai (ap-south-1), one x86-64 EC2 **t3a.large**, 2 vCPU and 8 GiB RAM; Ubuntu LTS tested against the pinned linux/amd64 dependencies.
- Encrypted gp3: 30 GiB root (OS/images/logs), 50 GiB separately mounted persistent data (PostgreSQL, Dapr scheduler, provider credential store + matching key, financial/evidence state and required private launcher state). The split is a target, not a claim of measured usage.
- One retained Elastic IP, A/AAAA records only when justified; initial DNS candidate **pib-dev.suyogjoshi.com**. DNS ownership and certificate issuance require verification.
- Docker Engine + Compose v2; **built static** consumer and admin assets, no Vite development servers on the live DEV host.
- **Caddy** as a single ingress: TLS and static SPA at consumer origin; narrowly routed **/browser** requests to the PIB browser-session ASGI bridge. Other backend endpoints are **not public by default**.
- Admin served through a **loopback-only operator entry point**, reachable via authenticated SSM port forwarding, not a public admin DNS host. Admin API requires its existing bearer/role checks. No consumer cookie is accepted as admin authority.
- PostgreSQL, Dapr HTTP/gRPC/placement/scheduler and raw Runtime controls remain Docker-internal only. No inbound SSH or DB ports.
- Existing Platform DEV IAM (API Gateway/Lambda/DynamoDB) remains authority; no new identity issuer, session DB, refresh tokens, user store or local fake auth.
- Existing OpenAI and source-provider adapters; no provider or paid-model calls during infrastructure work.

## Trust boundaries and routing

Public internet -> EC2 security group TCP 443 (and TCP 80 only for ACME/redirect if required) -> Caddy.

At **https://pib-dev.suyogjoshi.com**:
- GET static consumer SPA/assets, with protected data never cached in a public cache.
- Requests under /browser are forwarded to the opt-in PIB browser-session bridge. Reverse proxy forwards a tightly validated scheme/host and does not let arbitrary clients forge trusted proxy headers.
- Bridge requires exact configured HTTPS origin (**PIB_BROWSER_ORIGIN**), enforces cookies/Origin/CSRF and forwards only its allowlisted consumer routes. Upstream OTP bearer never reaches browser JavaScript.
- Explicitly deny from public ingress: raw /auth, /me, /api, /v0.1, runtime admin/health/metrics, databases, and any development/test endpoints. Inspect final router so necessary consumer routes are served through /browser without new public bypasses.
- The authentication-required decision applies to **data and actions**, not the anonymous OTP form; rate-limiting and abuse monitoring of unauthenticated endpoints are necessary.

Private operator:
- EC2 IAM/SSM session -> local port-forward -> separate loopback operator listener -> built Admin UI and only those existing APIs required by that UI.
- Verify Admin transport/session behavior against the actual build; do not invent cross-origin privileges or expose unreviewed routes.
- No direct public admin ingress, public SSH, or IAM credential access from browser.

## #143 and IAM dependencies

PIB #143 candidate is **not accepted/deployed**. Its browser bridge is opt-in and has exact-origin/HTTPS requirements; the existing local Vite proxy is not a deployment design. Platform PR #763 is a separate shared-identity dependency with wider cross-consumer impact. Deploy these only after approved merge, protected Platform review, precise DEV deployment review, and real-service acceptance.

Existing PiiDevWorkloadRole trusts an SSO role, not a new EC2 principal. Do **not** copy SSO caches or set permanent access keys on EC2. Review the least-privilege EC2 instance-profile role and exact workload authorization trust/policy path as a separate security-sensitive change. Current local Compose sets AWS_EC2_METADATA_DISABLED=true and injects temporary developer AWS keys; cloud mode must deliberately remove that restriction and use refreshable instance-role credentials **without broadening authorization**.

## Operating model and limits

- Manually start/stop first; automated scheduled EC2 windows deferred until the full safe-start/stop tests pass.
- While stopped, **frontend and API are unavailable**. EBS and the retained Elastic IP still incur charges.
- Startup: check correct volume/key/installation identity, migrations, PostgreSQL, Dapr, worker and HTTPS; no silent data reinitialization, missing financial-ledger replacement, model replay or automatic paid work outside admitted programmes.
- Shutdown must refuse if work remains active/uncertain, or if protected state cannot be consistently preserved. There is no verified universal quiesce/maintenance switch today: implement/test one only after exact code audit or keep shutdown manual and fail closed.
- PIB recurrence contract records missed occurrences and admits **at most the latest eligible occurrence** after recovery; it does **not** promise exact-time execution, full backlog, or availability during EC2 downtime.
- Verify Caddy certificates renew after long stopped periods and persist CA/account state; public TLS should recover automatically on startup, with failure visible and no insecure fallback.

## Alternatives deferred

- Separate frontend CDN: increases cross-origin cookie/gateway complexity for #143 without DEV availability benefit while the backend is stopped.
- RDS/ALB/NAT Gateway/Kubernetes/ECS: unnecessary fixed cost for initial single-operator DEV.
- ARM VM: pinned AMD64 stack has not yet been validated for native ARM.
- Sharing the website/Platform production backend: violates isolation and does not eliminate PIB's PostgreSQL/Dapr requirements.

## Open gates / decisions

1. Prove Linux/EC2 8-GiB full-stack capacity and disk headroom; use CI for heavy test suites.
2. Review internet-facing Caddy routing, OTP abuse controls, security group, cookie/host/scheme and private admin isolation.
3. Review EC2 instance role/SSM/Platform authorization change; test automatic credential refresh and revocation.
4. Obtain separate approval for AWS creation, budget, DNS, live Platform deployment, paid test journeys or data migration.
5. Retain distinct DEV/PREPROD/PROD data and clearly label this deployment DEV; existing DEV data may **not** be silently moved from local Windows.
6. Obtain deployment and security approval separately from this ADR. No PR merge or infrastructure mutation is implied.

Owner's accepted direction: public User sign-in, private Admin, on-demand one-host EC2 DEV; **this document is an implementation proposal, not a production launch decision**.
