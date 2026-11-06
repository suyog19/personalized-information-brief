# PIB DEV cloud acceptance and Codex handoff v0.1

Status: **FUTURE ACCEPTANCE PLAN**, not evidence of a deployed system. This pack is docs-only and may be reviewed in parallel with PIB #143, Platform #763 and the separate old-EC2 retirement.

## Four bounded implementation slices

**A. Container and ingress packaging (offline first)**  
Add a cloud-only Compose project/overlay, immutable backend image and independent built consumer/admin artifacts, Caddy public/private listener configuration, readiness checks and a Linux bootstrap. Leave existing local dev.py and test Compose unchanged. No AWS resource creation or paid calls. Tests should run isolated on Linux/CI.

**B. Infrastructure as code (validate, do not apply)**  
Create CloudFormation DEV-only template, explicitly scoped EC2 instance profile, EBS/EIP/SG configuration, DNS/certificate plan, SSM access, tags, cost-alert proposal. Security-review any Platform trust changes separately. Run lint/validation and *review* a change set only if read-only access permits; do not execute it or modify live policy.

**C. Operations and persistence (offline tests)**  
Implement version/volume identity preflight, safe drain/stop refusal, startup, consistent encrypted backup and isolated restore tests, health/logs and a preflight report with no secrets. Demonstrate simulated failure/mismatched-key/unfinished-finance cases.

**D. Integration after #143 readiness (explicit new owner gate)**  
Rebase/adapt #143 browser-session bridge and companion Platform #763 as approved. Test actual fixed HTTPS origin, real IAM and browser restart, and the independent Admin operator UI. Paid real capture/research requires a separate bounded campaign and funding authority. No merged/deployed claim from fixture success.

Prefer independent small PRs. All slices must branch from current main or be reviewed for integration conflicts, not be stacked blindly onto draft #153/#155. Do not silently merge, deploy or provision.

## Acceptance matrix (none claimed yet)

| Gate | Required evidence | Failure/stop condition |
| --- | --- | --- |
| Source/install | pinned images, install in fresh Linux x86-64, code SHA, Compose config, all required CI | local-only Docker workaround or missing migrations |
| Capacity | real simultaneous backend/Dapr/PostgreSQL/frontend memory+disk observation under 8 GiB; CPU credits; realistic requests | OOM, swap thrash, persistent CPU-credit growth or low disk headroom |
| Public route isolation | internet 443 works with real certificate; only static consumer + bridge routes exposed; negative checks of raw /auth, /api, /v0.1, DB/Dapr/admin | direct raw bearer API or controls available publicly |
| Consumer auth | real approved Platform DEV OTP, same-origin Secure/HttpOnly/Strict cookie, no bearer in JS, correct logout and cross-tab invalidation | mock auth, token leak, wrong Origin or host/scheme |
| 30-day session | actual deployed TTL proof plus simulated day 1/29/30, browser close/reopen and revocation/disable | source-code default only, stale user access, session extension |
| Admin access | SSM-only private loopback UI, independent build, role checks, no access via public edge | Admin endpoint exposed or cookie accepted for Admin |
| Platform safety | exact IAM principal allow/deny, auto refresh, no shared website/training regression | broader permissions, expired developer static creds or unreviewed Platform impact |
| Research journey | real user capture -> deliberate one research -> authenticated published or honestly withheld brief; correct citations/rights/finance | fake result, forced publish, undocumented spend or duplicate paid dispatch |
| Recurrence | schedules survive stop/start, latest-only missed reconciliation, no auto-paid dispatch outside enabled programme | duplicate paid operation, lost ledger or claim of precise scheduling |
| Persistence | separate encrypted EBS, restart retains complete installation identity, DB/Dapr/keys/ledgers | partial volume/key rebuild, lost financial records |
| Recovery | encrypted snapshot restore in isolated environment with verified DB/worker/permissions and key match | backup merely completed, no usable restore |
| Stop safety | gate blocks new work; refuses while active or ambiguous operations; manual stop only after proof | unconditional timer or force stop |
| Security/observability | no secrets/OTP/private contents in logs; audit-friendly metadata, alerts and bounded retention | disclosure or privileged open port |
| Costs | EC2/EBS/EIP/backup actual monthly run rate, capped log retention, charges distinguished from assumptions | unbudgeted resources or cost attribution unknown |

Mark each gate **PASS / FAIL / BLOCKED / NOT RUN** and include exact source SHA, route/resource identity (redacted if sensitive), commands, clock/timestamp and environment. Source unit tests and mocked browsers do not count as deployed IAM or real-model evidence.

## Required security and approval boundaries

- No IAM role/trust, certificate/DNS, AWS infrastructure, billing settings or production/shared Platform mutations without exact reviewed scope and owner authorization.
- Preserve PI/PII authorization, independent review, source rights, retention and ledger fences; no broad live model/search calls or generic retries to make acceptance green.
- #143 and companion Platform #763 are active, independent; cloud package may document dependencies but must not modify their branch or release order.
- #153 is a separate **private cloud-development** mode and not a prerequisite for deploying a real Platform DEV IAM runtime.
- Old orchestrator retirement must be verified before claiming recovered AWS budget. Do not touch those instances.
- A DEV deployment is **not** public-pilot/PROD readiness. Public sign-in is for DEV only; require explicit account/use controls and noindex/abuse monitoring.

## Handoff protocol

Codex should start with a read-only review of this pack and baseline. Produce:
1. change list by file/route and trust boundary, with conflicts against active PRs;
2. proposed small implementation PR sequence and test matrix;
3. cloud-only package and IaC **without applying**;
4. reviewer findings and evidence of isolated tests;
5. a concise owner approval sheet for any actual EC2/DNS/IAM/paid changes.

Keep the canonical current architecture and status files unchanged until executable behavior actually changes. Report costs as estimates unless Cost Explorer confirms them.

### Source of truth

- docs/deployment/pib-dev-ec2-architecture-v0.1.md
- docs/deployment/pib-dev-cloud-compose-spec-v0.1.md
- docs/deployment/pib-dev-aws-infrastructure-plan-v0.1.md
- docs/deployment/pib-dev-backup-start-stop-runbook-v0.1.md
- docs/contracts/recurring-fulfilment-v0.1.md
- PIB #143 and PIB PR #155, Platform PR #763
