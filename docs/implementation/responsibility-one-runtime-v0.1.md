# Responsibility #1 durable Runtime implementation

Governing contract: [Runtime integration v0.1](../architecture/intent-formation-runtime-integration-v0.1.md).
This implementation does not change that architecture, the Agent, prompts,
semantic schemas, evaluator or canonicalization validation rules.

## Production composition

`pib-runtime` hosts authenticated ASGI ingress, the Dapr workflow worker and a
continuous PostgreSQL command-outbox reconciler in one application. Uvicorn is
the replaceable ASGI transport, not a domain dependency. PostgreSQL/psycopg,
Dapr Workflow and botocore/SigV4 are optional adapter dependencies. They provide
the persistence, durable scheduling and workload authentication capabilities
that process-local adapters cannot supply. Operational costs are PostgreSQL,
the app, Dapr processes and the existing platform IAM; no broker, Redis or
Kubernetes is introduced. Client-per-attempt OpenAI connections avoid sharing
an HTTP connection pool between recovered activity event loops.

Public operations retain PII-owned StartRequest, RunRequest, ResumeRequest,
CancelRequest and RunSnapshot. The Runtime remains Intent-domain-neutral;
`bootstrap/intent_execution.py` binds the existing IntentFormationAgent to it.

## Database and migrations

Apply `migrations/0001_runtime.sql` , `0002_context.sql` and `0003_runtime_constraints.sql`, in order, using
`pib-runtime --migrate --migrations /path/to/migrations`. Migration files are
deployment assets in this repository, not wheel package resources. The runner
uses a PostgreSQL transaction advisory lock and an applied-version registry.
Use a migration role for DDL and a restricted application role for normal DML.
Production DSNs must use verified TLS and a secret-management mechanism.

PII-owned tables live in schema `pii`:

| Tables | Responsibility |
| --- | --- |
| runs | Principal, conversation, versions, limits, usage, working state, status/revision, timestamps, internal workflow mapping |
| commands | START/RESUME/CANCEL fingerprint, scoped idempotency key, immutable logical outcome/revision |
| operations | MODEL/CONTEXT/TOOL/CANONICALIZE identity, fingerprint, attempts, validated result, attribution and bounded failure |
| interactions | Exact HumanInputRequest, revision/schema, OPEN/ANSWERED/CANCELLED, response evidence and resume identity |
| evidence | Original expression, owner/tenant/conversation, immutable kind and source metadata |
| context_evidence | Typed immutable Personal State or prior-Intent context and trusted metadata |
| canonical_heads/versions/operations | Immutable canonical history, expected-version CAS and receipt replay |
| outbox | Transactional START/RESUME/CANCEL delivery to Dapr |
| audit | Bounded correlated factual telemetry |

Unique keys, row locks, revision CAS and transactions arbitrate duplicate
commands, concurrent workers, resume/cancel and canonical commits. A database
advisory lock excludes simultaneous semantic workers, but each published
transition still checks the persisted revision. No Python Lock is authoritative.
Owner scope hashes the tagged tenant/user tuple; null tenants cannot collide
with empty or sentinel values. Immutable evidence/canonical/context tables
reject UPDATE/DELETE with database triggers. A terminal failure also closes any
OPEN interaction. Cancellation and canonical commit serialize on the same run
row: cancellation first prevents a new commit; an already committed Intent
remains authoritative.

## Dapr setup and local startup

The tested versions are Dapr binaries 1.18.4 and Python workflow SDK 1.18.3.
`infra/dapr/components/workflow-state.yaml` uses `state.postgresqlv2`,
`actorStateStore: true`, and a separate `dapr_workflow_` table namespace with
its own metadata table. Dapr-managed history is never PII domain state. The
same PostgreSQL instance can hold both namespaces.

Dapr Workflow requires placement and scheduler control-plane processes in
self-hosted mode. This is a concrete Dapr dependency, not another PII service.
Persist the scheduler's embedded etcd data directory. Do not use ephemeral
scheduler storage for deployment recovery. See [PostgreSQL v2 state store](https://docs.dapr.io/reference/components-reference/supported-state-stores/setup-postgresql-v2/)
and [persistent self-hosted scheduler](https://docs.dapr.io/operations/hosting/self-hosted/self-hosted-persisting-scheduler/).

For disposable Linux tests, `bash scripts/start_runtime_tests.sh` downloads
checksum-verified binaries, starts PostgreSQL 17, placement, scheduler and the
sidecar, then applies migrations. It creates an explicitly named test container;
do not use this script against a production database. Windows was tested with
the equivalent native binaries, Docker PostgreSQL and SelectorEventLoop.

Install `python -m pip install -e '.[dev,openai,runtime,iam]'`. Configure:

```text
PIB_POSTGRES_DSN=<PII application DSN>
PIB_DAPR_POSTGRES_DSN=<libpq connection string for workflow store>
PIB_MODEL=<approved deployed model>
OPENAI_API_KEY=<secret>
PIB_IAM_BASE_URL=https://<platform API host>
AWS_REGION=<platform region>
PIB_INPUT_TOKEN_PRICE_USD=<standard per-token input rate>
PIB_OUTPUT_TOKEN_PRICE_USD=<standard per-token output rate>
```

AWS workload credentials come from botocore's refreshable credential chain.
The local environment secret store is development-only; replace it with the
deployment's managed secret store. Run daprd with app ID `pii-runtime`, gRPC
50001, HTTP 3500, component resources from `infra/dapr/components`, placement
50006 and scheduler 50007. Run `pib-runtime --host 127.0.0.1 --port 8000` behind
an HTTPS ingress. Disable access logs containing bearer credentials or bodies.

## Authentication and authorization prerequisite

The companion [platform IAM PR #754](https://github.com/suyog19/suyogjoshi-platform/pull/754)
is deployed in DEV with `POST /internal/authorization/pii-v0.1` under AWS_IAM.
Deployment must set
`PiiWorkloadRoleArn` and `PiiAuthorizationApiId`, and grant the workload role
the exact execute-api route permission. Blank configuration denies access.
Platform policy v0.1 supports ACTIVE USER principals with no tenant; non-null
tenants are denied. PII enforces resource ownership and tenant/conversation
scope in its database, independently of platform account eligibility.

Ingress validates an ephemeral bearer session with platform GET /me and derives
Principal there. POST JSON containing `principal` is rejected. Sessions and
AWS credentials never enter run state. Durable workers recheck current account
eligibility with SigV4, without retaining or needing the original user token.
Canonicalization independently rechecks IAM, including receipt replay.

The original implementation did not perform live AWS role provisioning,
signed-route checks or deployment. The subsequent local DEV access setup is
recorded separately in [temporary AWS DEV access](../development/aws-dev-access.md).
Client contract tests and the separate platform
150-test suite/SAM CI establish the adapter contract. Automated Runtime tests
use an explicit, narrowly scoped test Principal policy outside production.
There is no production allow-all fallback.

## HTTP contract

- `POST /v0.1/runs`: StartRequest JSON without Principal; returns 202 RunSnapshot.
- `GET /v0.1/runs/{agent_run_id}`: owner-authorized current RunSnapshot.
- `POST /v0.1/resume`: ResumeRequest JSON without Principal; returns 202.
- `POST /v0.1/cancel`: CancelRequest JSON without Principal.

All routes require `Authorization: Bearer <session>`. Bodies are bounded to
256 KiB and ten seconds. HTTP ceilings bound requested limits; the default
deployment ceilings equal ResourceLimits defaults. VersionEnvelope must equal
the complete deployed envelope returned by bootstrap configuration; there is
no automatic migration. Start input is IntentStartInput: conversation_id,
latest_user_input, conversation_evidence_refs, authorized_context_refs and
FormationPolicy. Principal is never supplied to the model as authority to
change ownership.

## Commands, workflow mapping and human wait

PII agent_run_id maps deterministically to a private Dapr workflow instance.
Only run IDs and bounded status/interaction refs enter workflow payloads;
semantic state lives in PII tables. Start atomically stores original evidence,
run, command outcome and outbox before scheduling. A lost scheduling
acknowledgement reconciles the existing workflow instead of replacing it.
Identical commands replay the recorded original outcome; callers use status
for the latest snapshot. Changed fingerprints deterministically conflict.

REQUEST_USER_INPUT checkpoints WorkingIntent, exact question, clarification
count, usage, versions and OPEN interaction in one transaction. Dapr waits on
a unique `resume:<interaction_ref>` external event without a human timer.
Resume checks ownership, revision, full versions, schema and OPEN interaction;
it atomically appends immutable response evidence, answers the interaction,
advances the run and writes the delivery outbox. Duplicate events cannot answer
a future interaction. Cancel atomically closes the interaction and terminalizes
the run before durable workflow termination delivery. Stale responses cannot
revive it. The background reconciler runs continuously after process restart.

## Operation durability and retries

The ModelPort gateway fingerprints provider/model, prompt identity/instructions,
schema, parsed input, Principal, conversation and full versions. Stable Agent
operation refs consult PostgreSQL before any external call. Exact success
replays a validated stored result; changed requests conflict. Each external
attempt reserves budget durably, validates the structured result and stores
result/attribution/usage atomically before returning to semantic execution.
Replay adds neither paid calls nor token/cost usage.

Known HTTP 429/500/502/503/504 model failures retry with persisted bounded
attempts and exponential backoff capped at five seconds; SDK retries are off.
Authorization, invalid schema/request, stale state, version/idempotency conflict
and semantic/canonical rejection never automatically retry. Timeout/connection
outcomes are ambiguous and fail closed, retaining uncertain budget reservation.
An interrupted STARTED paid operation requires provider/operator reconciliation;
it is never blindly charged again. There is no claim of atomicity between a
provider's billing system and PostgreSQL. A result already recorded before an
app crash is replayed automatically, as demonstrated by the paid A1 test.

Context stays behind MemoryPort: IAM before reading or replaying, supplied refs
only, bounded lookup/timeout, trusted kind/source metadata and durable results.
Conversation, Personal State and prior Intent remain distinct typed evidence.
Trusted ingestion is not a user HTTP endpoint; inferred context remains inferred.
Responsibility #1 has no additional consequential external tool invocation;
the ledger has a TOOL kind without adding a generic tool marketplace.

Canonicalization persists the complete trusted request snapshot before invoking
the existing service. The PostgreSQL canonical adapter checks exact receipt
replay before expected-version CAS and atomically commits immutable version,
head and operation receipt. Lost acknowledgement reuses the same receipt.
Runtime retains it, exposes canonical_ref@version and then COMPLETED. Controlled
semantic inability completes with semantic_outcome and no canonical claim.

## Resources, versions and observability

Limits and usage survive all process/sidecar restarts: steps, external model
calls, context/tool calls, clarifications, attempts/retries, input/output tokens,
estimated/provider cost and latency. Worst-case UTF-8 byte input bound plus
framing/schema and capped output reserve tokens/cost before calls. Prices must
be explicitly positive in production and cover the configured provider tier.
Calls also have operation timeouts; human waits do not consume them.

v0.1 compatibility is exact equality of all VersionEnvelope fields, including
Agent/contract/prompt/schema/semantic policy/provider/model/Runtime/configuration
and capability versions. An incompatible recovery terminalizes coherently;
an incompatible resume returns a controlled conflict without accepting input.

Factual audit events cover creation/start/steps, model request/success/failure/
replay/retry, capability request/success/failure/replay, waiting/resume/duplicates,
canonical request/validation/commit/replay/conflict/rejection, cancellation,
completion/failure, resource limits and incompatible versions. Correlation uses
run/trace/conversation, operation/interaction and canonical ref/version. Event
size is bounded to 8 KiB; control codes to 128 characters. Original expressions
and validated structured semantic state are evidence, not hidden chain-of-thought.
Raw SDK exceptions, credentials and hidden reasoning are not persisted.

## Verification and evidence

Real PostgreSQL/Dapr tests require PIB_TEST_POSTGRES_DSN and PIB_TEST_DAPR=1.
A12 additionally requires the explicit disposable PIB_TEST_POSTGRES_CONTAINER.
A13 requires the owned PIB_TEST_DAPRD process path/PID/PID_FILE. Default unit
runs skip unavailable infrastructure; CI deliberately provisions it and enables
all hooks on both Python 3.11 and 3.14. No test counts a mock as durability proof.

| Scenario | Executed evidence |
| --- | --- |
| A1 | Actual process exit after recorded model success; paid GPT-6 Sol direct smoke also replayed once with only two external calls total |
| A2 | Process exit after recorded context success; one context call/result reused |
| A3 | App killed in WAITING_FOR_USER; fresh app resumes same run |
| A4 | Duplicate identical response, including after completion; one logical effect |
| A5 | Process exit after PostgreSQL canonical commit; same receipt and one immutable version |
| A6 | Six simultaneous real workflow resumes; one transition, other identical effects replay |
| A7 | Two provider 503s then success; permanent failures exhaust three persisted attempts |
| A8 | Context IAM denial before provider/Agent data access; zero model calls |
| A9 | Waiting cancellation and stale response rejection |
| A10 | Incompatible deployed version rejects resume without changing wait |
| A11 | Crash after first model result with one-call limit; restart cannot reset budget |
| A12 | PostgreSQL container stopped during staged resume transaction; no response evidence or partial interaction/run state; restart/retry succeeds |
| A13 | Actual daprd process terminated/restarted against persistent workflow store; same waiting run resumes |
| A14 | Newer canonical commit while older run waits; stale proposal fails and cannot replace version 1 |

Additional tests cover optional skip, semantic inability, immutable evidence,
tenant isolation, command/operation conflicts, concurrent CAS, rollback,
resume/cancel races, typed context and IAM client/SigV4 contract. Paid smoke
evidence is in [runtime-semantic-smoke-evidence.json](runtime-semantic-smoke-evidence.json):
three frozen cases, ten external calls, estimated total **$0.0941** at standard
input $2/M and output $10/M (conservative uncached estimate). No broad corpus,
DEV/VAL/HOLDOUT evaluation or semantic tuning was performed. All three completed;
the runner's subsequent Windows log cleanup error was corrected without more
paid calls. This is Runtime semantic smoke, not a broad semantic-quality score.

Live platform IAM deployment and production operational provisioning remain
explicit prerequisites. Final test/CI results and exact reviewed HEADs are
reported in the implementation PR. Both implementation PRs remain unmerged.
