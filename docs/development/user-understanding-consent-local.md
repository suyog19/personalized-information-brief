# User Understanding consent and normal local runtime

The normal `scripts/local-dev.ps1` runtime command now assembles knowledge management,
authorized personalization, semantic learning and the accepted-conversation dispatcher.
The shared composition lives in `pib.bootstrap.product_runtime`; `product_pilot` is a
compatibility alias for earlier development scripts. No production rollout is enabled.

## Owner consent

New owners have both persisted controls OFF. The authenticated UI offers **Enable
personalization**, atomically enabling learning and use, or **Not now**, persisting
both OFF. The existing control revision records that a decision was made: revision
zero is unconfigured, and every settings mutation advances it. No migration, third
consent flag or browser storage is required. Existing choices are never overwritten.

The Knowledge page retains independent learning and use switches. Updates use the
existing generation CAS and owner-scoped idempotency receipts. Onboarding and settings
refresh each other's projections. Disabling a permission retains knowledge; generation
fences prevent queued learning and stale personalization from surviving revocation.

Tasks and edits send only the user's message. The temporary compatibility field
`learn_from_conversation` still accepts a strict boolean, but either value is ignored
and excluded from mutation fingerprints. An affirmative field grants no authority.
Authenticated owner consent and policy determine an immutable learning generation.
Responses belong to that admission; subsequent turns cannot renew a revoked generation.

## Required local policies

Capability availability does not grant permission. Ordinary local configuration must
supply all of these existing independent boundaries:

- `PIB_LOCAL_KNOWLEDGE_POLICY_MODULE`: a trusted, importable deployment Python module
  exporting `privacy` (`PrivacyReview`) and `sanitizer` (`LearningSanitizer`) objects.
  The sanitizer returns minimized, privacy-approved excerpts or `None`; no raw-chat
  fallback is provided. This is deployment code, never a user-supplied module name.
- `PIB_KNOWLEDGE_RESTORE_EPOCH`: an externally managed epoch matching the reconciled
  PostgreSQL restore gate. Startup never installs or certifies that gate automatically.
- Existing authenticated Platform IAM authorization and task ownership checks.

Compose forwards the two configuration values. Package the reviewed policy module
in the runtime image before configuring it. Missing privacy, sanitizer or restore
configuration makes knowledge operationally UNAVAILABLE (HTTP 503), with no learning
admission or protected context. Primary tasks remain usable. An opted-out owner in
a correctly configured environment has persisted OFF controls and DISABLED context.

No general production privacy/minimization policy is supplied by this repository.
The default local environment therefore fails closed until reviewed policies and a
reconciled epoch are supplied. Existing cloud/production invocation without `--local`
retains disabled knowledge composition. A future production rollout must independently
provide reviewed policies, IAM permissions and restore/deletion reconciliation; this
change neither authorizes nor performs that rollout.

## Selectivity and expense

Only owner-authorized, successfully accepted tasks and their explicit user responses
are considered. Assistant output, inherited context and unrelated conversation history
are excluded. Sanitizer denial/empty excerpts produce NO_CHANGE without a semantic call.
No keyword classifier decides that a potentially useful disclosure is task-only.
Where approved evidence remains, the existing semantic learner can return NO_CHANGE.
That consideration can require its existing model call even for task-only text.

Normal local automatic learning admits at most 20 events per owner and 200 globally
in a rolling 24 hours. A PostgreSQL advisory lock serializes budget admission; existing
durable Runtime rows and their admission times count slots, including completed
NO_CHANGE. Retention clears execution content but retains those identities/timestamps.
Exact Runtime retries use the same slot. Rate-limited reservations remain pending and
retry with the same references and generation when capacity returns.

Each local learning run permits one model call/attempt, 2,500 output tokens, 20,000
total reserved tokens and USD 0.05 reserved cost. These ceilings are operational limits,
not authorization to spend during development. Large inputs/context can fail the
reservation gate without invoking the provider. There are no new model calls for
onboarding, settings, admission, retrieval or rate-limit checks.

## Unpaid verification

`tests.standard_local_server` serves the built UI and normal `compose_local_runtime`
over localhost with real PostgreSQL/Dapr, fixed model/learner outputs, two synthetic
owners and a single allowlisted disclosure. It cannot authenticate a real account or
invoke a paid provider. This is boundary evidence, not semantic-quality evidence.

With disposable PostgreSQL/Dapr enabled, build the web UI, set
`PIB_TEST_POSTGRES_DSN` and a unique `PIB_CONSENT_TEST_ID`, then run
`python -m tests.standard_local_server`. In `web`, set
`PIB_CONSENT_LOCAL_URL=http://127.0.0.1:18145` and run
`npm run test:browser -- consent-local.spec.ts`. CI runs this actual HTTP journey in
both durable-runtime jobs; the regular browser job runs the isolated UI suite.

Integration coverage includes all permission combinations, fresh-session persistence,
parallel settings CAS, automatic admission without the compatibility field, edit and
response evidence, NO_CHANGE, duplicate dispatch, sanitizer denial, revocation and
budget recovery. Existing suites cover privacy, owner isolation, deletion/clear,
correction, stale model dispatch/replay, restore outages and durable failure recovery.
