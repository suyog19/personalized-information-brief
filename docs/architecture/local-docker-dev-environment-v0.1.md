# Local Docker DEV Environment v0.1

**Status:** Accepted deployment decision for current DEV  
**Recorded:** 7 October 2026  
**Scope:** Personalized Information Brief — Responsibility #1 Runtime  
**Related:** [Full Runtime Integration v0.1](intent-formation-runtime-integration-v0.1.md), [Temporary AWS DEV Access](../development/aws-dev-access.md)

## 1. Decision

The current DEV deployment target for `suyog19/personalized-information-brief` is **local Docker on the developer Windows machine**.

This decision is intentionally independent of any future cloud-hosting decision.

The purpose is to run the complete Responsibility #1 Runtime in an environment that is:

- persistent across container restarts;
- close to the implemented production-oriented architecture;
- inexpensive;
- easy to inspect and debug;
- capable of exercising real Dapr, PostgreSQL, OpenAI and platform DEV IAM integrations.

No AWS, OCI or other cloud compute platform is selected by this decision.

## 2. Target topology

```text
Windows host
│
├── Docker Desktop
│   ├── PII Runtime application
│   ├── Dapr sidecar
│   ├── Dapr placement
│   ├── Dapr scheduler
│   └── PostgreSQL
│
├── persistent Docker volumes
│   ├── PostgreSQL application data
│   └── Dapr scheduler/workflow durability
│
└── temporary AWS credentials
      ↓
   PII DEV workload role
      ↓ SigV4
   platform DEV IAM
   https://api-dev.suyogjoshi.com
```

The PII application remains a modular monolith for current DEV.

## 3. Identity and IAM

Local DEV must use the **real platform DEV IAM**, not a local authorization bypass.

Human/developer access uses:

```text
AWS IAM Identity Center
→ platform-dev-sso
→ AssumeRole
→ pii-dev-workload
→ PiiDevWorkloadRole
```

The workload role is restricted to:

`execute-api:Invoke`

for the exact DEV route:

`POST /internal/authorization/pii-v0.1`

No root credentials, long-lived AWS access keys or production credentials may be supplied to Docker.

Temporary workload credentials are injected at container start and expire automatically.

## 4. Application authentication

The local Runtime HTTP API continues using the normal platform DEV user session path.

Ingress authenticates the user through platform DEV `GET /me`.

Durable worker authorization uses the SigV4 workload path.

These are intentionally separate:

```text
Human request
→ platform DEV bearer session
→ Principal

Durable worker action
→ temporary PiiDevWorkloadRole credentials
→ platform DEV AWS_IAM authorization
```

## 5. PostgreSQL

PostgreSQL runs as a local Docker container and is the authoritative DEV store for PII-owned runtime/domain state.

Use a named persistent Docker volume.

The environment must apply the repository migrations automatically or via one explicit bootstrap command before application startup.

The same PostgreSQL server may back both:

- PII-owned schema/tables;
- Dapr PostgreSQL workflow state.

These must remain logically separated.

The Dapr component continues using its own workflow table prefix/metadata table.

## 6. Dapr

Run the actual self-hosted Dapr components required by the implemented Runtime:

- `daprd` sidecar for app ID `pii-runtime`;
- placement service;
- scheduler;
- PostgreSQL v2 state store with actor/workflow support.

The local environment must persist scheduler/workflow state sufficiently to exercise restart recovery.

Dapr internals remain infrastructure state and are not PII canonical state.

## 7. Secrets and configuration

Secrets must not be baked into images or committed.

At minimum:

- `OPENAI_API_KEY` is supplied from host runtime environment or another non-repository secret source;
- AWS temporary credentials are injected at runtime through the approved PowerShell helper;
- PostgreSQL credentials are local DEV credentials and stay outside committed files;
- no platform bearer token is committed or written to durable runtime state.

A committed `.env.example` may contain names/placeholders only.

Committed real `.env` files remain prohibited.

## 8. Container image

Add a repository-owned Dockerfile suitable for local DEV.

The image should:

- use a supported Python version;
- install the required project extras for Runtime, OpenAI and IAM;
- include application code and required migration assets;
- run as a non-root user where practical;
- not contain credentials;
- expose only the application port required for local access.

Prefer one application image with explicit commands for:

- migration;
- Runtime service;
- diagnostic/smoke operations.

Do not create separate semantic-service images unless a concrete requirement demands it.

## 9. Docker Compose

Provide a checked-in Compose configuration that starts the complete local environment coherently.

It should include:

- PostgreSQL;
- Dapr placement;
- Dapr scheduler;
- PII Runtime application;
- Dapr sidecar.

Use health/dependency checks rather than arbitrary sleeps where practical.

Named volumes must preserve PostgreSQL and Dapr durability state.

Do not introduce Redis, Kafka, RabbitMQ, Kubernetes or a separate queue for this environment.

## 10. Network exposure

Local DEV is for one developer.

Bind the PII HTTP API to localhost by default.

Do not expose PostgreSQL, Dapr gRPC/HTTP/control-plane ports beyond what the host/dev tooling genuinely requires.

The environment should be usable without opening Internet ingress to the local machine.

Outbound network access is required for:

- OpenAI;
- platform DEV IAM;
- AWS STS/Identity Center credential flows from the host.

## 11. Temporary AWS credential handoff

Use the already merged `scripts/run-dev-docker.ps1` logic as the security baseline.

For the full Compose environment, implement an equivalent safe launcher that:

1. verifies `pii-dev-workload` resolves to `PiiDevWorkloadRole`;
2. exports temporary credentials in memory;
3. supplies them only to the PII application container;
4. does not expose AWS credentials to PostgreSQL or Dapr control-plane containers;
5. restores/clears host process environment after launch;
6. clearly reports credential expiry;
7. supports rebuilding/recreating only the PII app container when credentials expire.

Do not mount the full host `.aws` directory into containers.

## 12. Developer lifecycle

Provide simple PowerShell commands/scripts for:

### First setup

```text
AWS SSO login
build images
start PostgreSQL/Dapr
apply migrations
start Runtime
verify health
```

### Normal start

```text
aws sso login --profile platform-dev-sso
local-dev up
```

### Normal stop

Stop containers without deleting persistent volumes.

### Reset

Provide a clearly destructive explicit reset command that removes local PII/Dapr data volumes only after confirmation.

Normal stop must never delete data.

## 13. Health/readiness

The local environment must provide deterministic readiness checks for:

- PostgreSQL reachable;
- migrations current;
- Dapr sidecar/workflow worker usable;
- PII Runtime HTTP ingress available;
- platform DEV IAM reachable/authorized;
- model configuration present.

Do not make an OpenAI paid call merely for container health.

A separate explicit paid semantic smoke may be used when requested.

## 14. Local end-to-end acceptance

Local DEV setup is complete only when the assembled Docker environment proves:

1. fresh startup from a documented command;
2. database migrations succeed;
3. platform DEV authentication/authorization works;
4. a Responsibility #1 run starts through the HTTP API;
5. a direct Intent reaches CanonicalIntent;
6. a clarification enters WAITING_FOR_USER and resumes;
7. application container restart preserves PostgreSQL state;
8. Dapr/sidecar restart preserves workflow continuation;
9. canonical result remains durable;
10. normal stop/start preserves state;
11. AWS credential expiry/recreation procedure works without persisting credentials.

Use a small bounded real-model smoke only for the semantic end-to-end proof.

Do not rerun broad DEV/VAL/HOLDOUT evaluation.

## 15. Logging and observability

Container logs must not contain:

- AWS access keys/session tokens;
- OpenAI API keys;
- bearer session tokens;
- full signed authorization headers;
- hidden chain-of-thought.

Runtime/domain telemetry remains stored according to the existing Responsibility #1 design.

Provide convenient local log commands for the app and Dapr components.

## 16. Cost boundary

Local Docker infrastructure itself adds no cloud-hosting cost.

Usage-based costs remain:

- OpenAI API calls;
- negligible platform DEV API Gateway/Lambda/DynamoDB authorization calls.

No additional managed cloud service is introduced by this deployment decision.

## 17. Portability

The Docker composition is a DEV packaging choice, not a domain architecture.

A later deployment to OCI, AWS or another Linux host should preserve:

- PII Runtime contracts;
- PostgreSQL schemas;
- Dapr boundary;
- Agent semantics;
- canonicalization;
- IAM abstraction.

Cloud-hosting selection remains a separate future decision.

## 18. Explicit non-goals

This decision does not select:

- AWS compute hosting;
- OCI hosting;
- production infrastructure;
- Kubernetes;
- a public PII endpoint;
- autoscaling;
- HA;
- multi-user production operations.

It does not replace platform IAM with a local fake.

## 19. Completion statement

The local Docker DEV environment is complete when the full Responsibility #1 Runtime can be started, stopped, restarted and exercised end-to-end using:

- real PostgreSQL durability;
- real Dapr workflow durability;
- real platform DEV IAM;
- temporary least-privilege AWS credentials;
- real model access only for explicit semantic smoke.

The environment must be easy enough to use as the normal development workbench, not merely as an automated test fixture.
