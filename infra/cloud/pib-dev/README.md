# pib-dev integration candidate

**Current state, 7 November 2026:** the retained installation is running at
`a72ce82`, with public Consumer HTTPS, private Admin, real Platform DEV login and
a real independently reviewed published brief. Use the current section of
[OPERATIONS.md](OPERATIONS.md) and the
[acceptance evidence](../../../docs/deployment/pib-dev-personal-use-20261107.md).
The Phase 2 candidate descriptions below are historical. Populated cold shutdown
and serving restoration remain unproven; no unconditional stop is authorized.

Status: **owner-approved private empty installation verified; EC2 stopped**.
The application candidate remains draft. Public authentication and IAM changes
remain gated. See [Phase 2 results](../../../docs/deployment/pib-dev-phase2-report-20261106.md).

Next: [staged first-deployment proposal](../../../docs/deployment/pib-dev-first-deployment-proposal.md)
separates provisioning, application delivery and authenticated/funded-use gates.

Use [OPERATIONS.md](OPERATIONS.md) for the unified build, compatibility boundary,
initialization, preflight, restart, bounded stop, encrypted backup and quarantined
restore procedures. Use [the evidence report](../../../docs/deployment/pib-dev-integration-evidence-20261106.md)
for historical results and remaining gates. `cloudctl` uses all three Compose
files: runtime, edge and private, profile `release-candidate`.

The integration preserves PRs #156-#159 through merge commits. It leaves Chhotu's
branches untouched. Exact accepted #155 source is integrated into this candidate;
Platform #763 remains separate. Private-mode frontends close all auth/API routes.
The standard local TEST substitute remains confined to tests; `--private-empty`
uses the actual production entrypoint without it.

This candidate uses existing Platform IAM, Product API, migration/grant tooling,
PostgreSQL 17.6, Dapr 1.18.4 and encrypted provider storage. It adds no identity
issuer, workflow engine, funded programme or AWS service. Three database passwords
are independent. Both frontends are loopback/SSM-only in Phase 2.

[CloudFormation](cloudformation/README.md) provisioned the approved SSM-only host.
All container metadata access is currently denied. Real workload IAM, its
backend-only credential path, Platform release acceptance, public TLS/DNS,
populated operations and coordinated integration approval remain gates.
This document grants no additional AWS or merge authority.
