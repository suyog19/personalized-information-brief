# User Understanding consent and normal local runtime

For checkout-owned installations launched with `dev.py`, follow the
[launcher personalization procedure](developer-quickstart.md#personalization-setup-no-paid-calls).
The PowerShell operator commands below target the separate legacy `pii-local-dev`
stack and must not be used to initialize a launcher's database.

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

The PR #46 correction supplies `pib.adapters.model.local_knowledge_privacy` as
Compose's default local implementation of the existing privacy and sanitizer
ports. Its factory receives the real configured ModelPort. Automatic screening
minimizes owner-authored excerpts and denies sensitive/uncertain content; whole
narrative admission denies rather than rewrites. It reuses the technical guard,
existing learning and privacy gates, without a new user approval step or critic.

For previously empty knowledge storage, ordinary local setup is:

```powershell
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 initialize-knowledge
.\scripts\local-dev.ps1 restart-app
.\scripts\local-dev.ps1 knowledge-preflight
```

The explicit operator command refuses existing controls, narratives, evidence,
deletion barriers, dispatches, prior learning runs, database gate or external
authority. It persists the independent authority before the database gate; an
incomplete operation fails closed. The application reads the ignored external
`local-dev-private/knowledge-authority/authority.json` mount, but cannot modify
that mount or write the PostgreSQL restore gate. Startup never initializes it.

Before **any** storage/database restore, run
`.\scripts\local-dev.ps1 invalidate-knowledge`. The live fence reads the authority
on every verification, closing knowledge access in already-running processes.
Populated restores stay quarantined; no populated restore certification command
is supplied. Never copy back an old authority file or remove deletion barriers
to reopen knowledge. This operator protocol cannot detect out-of-band restoration
that bypasses invalidation; it is not production disaster recovery or a full
independent deletion ledger. Populated restore support requires independent
deletion reconciliation and remains outside this local integration.

Capability availability does not grant permission. Ordinary local configuration must
supply all of these existing independent boundaries:

- `PIB_LOCAL_KNOWLEDGE_POLICY_MODULE`: a trusted, importable deployment Python module
  exporting `privacy` (`PrivacyReview`) and `sanitizer` (`LearningSanitizer`) objects.
  The sanitizer returns minimized, privacy-approved excerpts or `None`; no raw-chat
  fallback is provided. This is deployment code, never a user-supplied module name.
- `PIB_LOCAL_KNOWLEDGE_AUTHORITY`: the local external authority file matching the
  PostgreSQL restore gate. `PIB_KNOWLEDGE_RESTORE_EPOCH` remains an alternative
  existing deployment configuration for independently reconciled environments.
- Existing authenticated Platform IAM authorization and task ownership checks.

Compose packages the local policy and mounts the authority. Missing privacy, sanitizer or restore
configuration makes knowledge operationally UNAVAILABLE (HTTP 503), with no learning
admission or protected context. Primary tasks remain usable. An opted-out owner in
a correctly configured environment has persisted OFF controls and DISABLED context.

The local implementation is not a production rollout. Existing cloud/production invocation without `--local`
retains disabled knowledge composition. A future production rollout must independently
provide reviewed policies, IAM permissions and restore/deletion reconciliation; this
change neither authorizes nor performs that rollout.

## Selectivity and expense

Only owner-authorized, successfully accepted tasks and their explicit user responses
are considered. Assistant output, inherited context and unrelated conversation history
are excluded. Sanitizer denial/empty excerpts produce NO_CHANGE without a Learning Agent call.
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
reservation gate without invoking the provider. Onboarding and settings need no
model calls. The local privacy policy uses an additional real model call before
excerpt admission and before previously unseen narrative content passes existing
privacy gates, including correction and retrieval. Identical narrative gates cache
owner-scoped content hashes and decisions in memory; sanitized excerpts are cached
in memory, never as a raw-chat disk cache. Screening calls are additional to the
existing learner's per-run allowance.

PR #46's initially approved ceiling was 12 calls / USD 0.60. Suyog expanded the
call ceiling to 24, then 28 on 8 October 2026, keeping the same USD 0.60 total, without paid
graders. Ordinary startup auto-mounts the existing ignored
`local-dev-private/acceptance/active-budget.json`. `LocalAcceptanceBudget` reserves
conservatively and persists before every provider call, including screening,
task formation and learning. Ambiguous failures consume the reservation; restart
preserves it. No input/output text is logged. Never reset it to replenish approval.

The completed bounded run used 28 calls / USD 0.191324. Its call allowance is
exhausted; another model-backed acceptance/manual-testing allowance needs explicit
authorization. Consent, controls and deletion themselves do not spend model calls.
Actual normal-browser evidence and limitations are recorded in
`docs/implementation/local-consent-readiness-investigation-v0.1.md`.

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
