# pib-dev integration candidate

Status: **owner-approved host-only trial completed; instance stopped**.
The application candidate remains draft and is not authorized for deployment.
See [actual trial resources, checks and costs](../../../docs/deployment/pib-dev-host-trial-report-20261106.md).

Next: [staged first-deployment proposal](../../../docs/deployment/pib-dev-first-deployment-proposal.md)
separates provisioning, application delivery and authenticated/funded-use gates.

Use [OPERATIONS.md](OPERATIONS.md) for the unified build, compatibility boundary,
initialization, preflight, restart, bounded stop, encrypted backup and quarantined
restore procedures. Use [the evidence report](../../../docs/deployment/pib-dev-integration-evidence-20261106.md)
for actual results and remaining gates. Both Compose files form one project:
`compose.runtime.yaml` plus `compose.edge.yaml`, profile `release-candidate`.

The integration preserves PRs #156-#159 through merge commits. It leaves Chhotu's
PIB #143 / PR #155 and Platform #763 untouched. Their actual Consumer transport and
BrowserSession wiring must be accepted and integrated before real sign-in. The
local test substitute denies all identities and returns 503 for browser operations.
It cannot authorize research or private data access.

This candidate uses existing Platform IAM, Product API, migration/grant tooling,
PostgreSQL 17.6, Dapr 1.18.4 and encrypted provider storage. It adds no identity
issuer, workflow engine, funded programme or AWS service. Three database passwords
are independent. Public ingress is HTTPS-only; Admin remains loopback/SSM-only.

[CloudFormation](cloudformation/README.md) remains non-applied and SSM-only.
Real workload IAM, metadata isolation, pending session integration, populated drain,
restore reconciliation, host capacity, TLS/DNS/SSM acceptance, budget and coordinated
integration approval remain gates. No merge or AWS operation is authorized here.
