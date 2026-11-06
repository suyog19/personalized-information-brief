**6 November 2026: non-deployed pib-dev integration candidate.** Cloud drafts #156-#159 are consolidated on a dedicated branch with Linux AMD64 packaging, isolated checks and bounded state operations. Real IAM/session integration, populated drain and restore reconciliation remain deployment gates. [Evidence and prerequisites](pib-dev-integration-evidence-20261106.md).

# PIB DEV on-demand EC2 deployment design pack

Current convergence plan: [first deployment, staged gates, permissions and rollback](pib-dev-first-deployment-proposal.md).
It supersedes the earlier all-before-provisioning checklist; #160 remains draft.

Current decision: [read-only account preflight and host-only GO/HOLD](pib-dev-host-trial-decision-20261106.md).

Latest execution evidence: [approved host-only trial completed; instance stopped](pib-dev-host-trial-report-20261106.md).

**Status (2026-11-06): host-only trial completed; application not deployed.**
The trial report records actual provisioning. Historical design documents remain
proposals; no production security, live Platform acceptance, populated restore or
realized savings is inferred.

Decision context: The owner chose a **publicly reachable authenticated Consumer DEV sign-in**, a **private operator Admin UI**, one **on-demand t3a.large in Mumbai**, Docker/Compose with the existing PostgreSQL/Dapr backend, **30 GiB root + 50 GiB encrypted persistent data**, SSM administration, Caddy TLS, and minimal incremental AWS hosting cost. Existing Platform IAM and #143's cookie bridge must be preserved and integrated only after their separate gates.

Read in order:

1. [Architecture / boundaries / alternatives](pib-dev-ec2-architecture-v0.1.md)
2. [Cloud Compose and public/private ingress contract](pib-dev-cloud-compose-spec-v0.1.md)
3. [AWS infrastructure-as-code and cost plan](pib-dev-aws-infrastructure-plan-v0.1.md)
4. [Backup, isolated restore, manual start and safe stop](pib-dev-backup-start-stop-runbook-v0.1.md)
5. [Exact acceptance matrix and Codex implementation slices](pib-dev-acceptance-and-handoff-v0.1.md)

### Active work deliberately not modified

- PIB Issue #143 / PR #155 browser sign-in and Platform PR #763 shared IAM.
- PIB PR #153, which is a separate private cloud-development concept.
- Existing Windows local DEV, its volumes, credentials, schemas and governance data.
- Old AI Orchestrator EC2 retirement, delegated separately.

### Immediate approved use

Review and refine documentation; use it for **offline Codex packaging and non-applied IaC** after an impact assessment. Do not provision AWS, alter Platform DEV/PROD IAM, change DNS, migrate data, merge runtime code or make paid model calls based solely on this pack.

### Before any AWS deployment

Security/architecture review, capacity observations, verified full restore, exact approved AWS changes/cost envelope, the #143 and Platform companion release gates, and real DEV IAM/browser acceptance remain outstanding.

The cost target of roughly **$20/month before tax and extras at ~176 compute hours** is illustrative, not a provider quote or guaranteed monthly bill. EBS and retained IPv4 are still billable while EC2 is stopped; CPU credits/backups can add cost.
