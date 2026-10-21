# Minimal Provider Administration — engineering report

21 October 2026. Review candidate; final verification table below records actual
results, not real-provider acceptance. The owner's latest scope defers the financial
model: **Budget — not yet enforced.** This report supersedes the earlier prototype
checkpoint for implementation status, while preserving that historical document.

## Reconciliation and branch

Remote references were re-read with `git ls-remote` and fetched: `sj-integrated`
`fdf8eba374a64362f0441d4db00b18c9e97a4bfb`, feature
`a05e2864cea99fb9fbf23235bb9245e3264cf1e7`. Work continues on
`feat/admin-operator-provider-controls` in the isolated `pib-provider-admin` worktree.
The user's original `feat/cluster7-discovery-reuse` checkout and its modified Atlas
integrity file/untracked owner-review archive were not touched.

The interrupted attempt had uncommitted source changes and unapplied draft
migrations for a model registry, per-user/task/operation budgets, tariffs and
new reservations. Both interrupted checkpoints and failure logs were preserved
outside Git under the developer's local `.codex/work-preservation` directory.
Those out-of-scope mechanisms are absent from the final candidate. No secret-store
integration, IAM grant, model registry, OPERATOR permission or new financial model
is introduced. The unnecessary competing local branch reference is retired after
reconciliation; no work or commit is discarded.

Classification of resumed work:

| Classification | Finding and disposition |
| --- | --- |
| Useful | Existing API/UI entry points, PostgreSQL conventions, immutable audit and optimistic version checks were retained and corrected. |
| Incomplete | Additional search wiring, comprehensive model boundaries, dynamic discovery, platform role revocation, tests and exact Docker documentation were completed. |
| Defective | Domain imports of infrastructure, role-sensitive owner equality, Exa-wide readiness failure and unguarded model factories were corrected. |
| Out of scope | Spending-enable, per-operation/user/task controls, OPERATOR, credential references, model-registry and new financial machinery were removed from active code. Historical SQL/evidence remains intact. |

Retained/corrected: existing React navigation, current Platform ADMIN checks,
database access conventions, immutable audit and version conflict handling.
Migration 0041 is unchanged history. Additive 0042 creates exactly seven disabled,
zero-budget, unselected provider records. Earlier operation-level enablement,
spending-enable and credential-reference fields are no longer API/UI/runtime
configuration. Their historical records and financial receipts are not deleted.

## Final behavior

The screen has Enabled, OpenAI Model, Budget and Save/Refresh. Budget explicitly
says **not yet enforced**. Only supported `gpt-6-sol` is selectable; no model registry
or agent-specific routing exists. Enablement/model changes are read at the actual
execution boundary. Missing DB/configuration, keys or selected model denies calls.
The application starts without provider keys so administration remains accessible.

Only `GET /api/v1/admin/providers` and `PUT /api/v1/admin/providers/{provider}`
are implemented. Every request uses authenticated current `/me` roles; no client
claim can grant ADMIN. Responses are private/no-store, updates require the current
version, and configuration/audit commit atomically. Transient roles affect neither
durable identity serialization nor owner equality/hashing. UI access revocation
also removes loaded controls after denial.

Platform source checked at `origin/main@f55988a66910b36d2b2bc081a656ea793b1f0a37`
and `origin/dev@c7b5149295e586b1c22fcb2b13b93dcd3888edfe`. No shared IAM change was
required. Real interactive Platform OTP was not performed during this assignment.

OpenAI paths audited: normal local and non-local startup, Intent Formation and
Fidelity, presentation, research/review/composition, privacy, knowledge/feedback
and conversations through their shared provider; the configured-model CLI factory
and composer evaluation factory also enforce DB settings. Existing historical
model expectations and pricing/cache/timeouts are preserved. No existing run
version or recorded response is rewritten, and an in-flight attempt keeps its
selected model. Historical standalone study grants/scripts remain frozen and
were not executed or renewed.

## Search readiness

| Provider/operation | Adapter + application wiring | DB enablement | Controlled transport evidence | Real execution in this assignment |
| --- | --- | --- | --- | --- |
| OpenAI Responses | Implemented | Enforced/model selected | Synthetic model boundary tests | Not performed |
| Exa metadata | Implemented | Enforced | Successful response + timeout/rights denial | Not performed |
| Tavily search | Implemented | Enforced | Successful response + timeout/rights denial | Not performed |
| Parallel search | Implemented | Enforced | Successful response + timeout/rights denial | Not performed |
| Brave Web | Implemented | Shared Brave setting | Successful response + timeout/rights denial | Not performed |
| Brave News | Implemented | Shared Brave setting | Successful response + timeout/rights denial | Not performed |
| Perplexity search | Implemented | Enforced | Successful response + timeout/rights denial | Not performed |
| Firecrawl search | Implemented | Enforced | Successful response + timeout/rights denial | Not performed |

The existing versioned research record now optionally supplies provider-specific
rights/tariffs required by existing adapters. Missing, invalid, expired or revoked
authority denies that provider; Exa failures also isolate correctly. Exact pins
prevent silent upgrades. No account entitlement or actual tariff was invented.
Perplexity Fast requires its separate existing tariff inputs; it otherwise remains
unavailable while Web can remain admitted. Credentials are environment bootstrap.
Source candidates remain metadata; original-source acquisition, retained lineage,
privacy and independent publication checks are unchanged.

New families are only offered within the existing programme/Runtime financial
protection. Conversation/shared personalization paths that exclude paid source
discovery remain excluded. No provider is made financially safe merely by setting
the stored Admin budget or observing a successful mock response.

## Financial preservation

No new reservation, settlement, accumulator, spending endpoint or budget enforcement
exists. The old prototype model wrapper was removed. `LocalAcceptanceBudget`,
`ConversationAllowance`, personalization budget verification, feedback funding,
PostgresResearchSessions reserve/settle and Runtime accounting have no source changes
against the integration baseline. All ceilings, owner checks, locks, full-activity
serialization, duplicate-operation defenses, unknown-charge protection and terminal
proofs remain intact. Historical liabilities and allowances are neither reset nor
transferred. Existing local campaign behavior can conservatively retain a reservation
after a new inner DB denial; this increment introduces no automatic release/recovery.

## Verification

All commands are unpaid and use Python 3.11.9 on Windows, Node 24.15.0/npm 12.0.2,
existing local Docker PostgreSQL/Dapr,
controlled transports and synthetic TEST identities. No HOLDOUT was inspected.

| Command | Actual result |
| --- | --- |
| `.venv/Scripts/python scripts/verify.py fast --part python` | 2,571 passed; 5 native-Windows skips; 2 existing Pydantic serializer warnings; Ruff/format/strict mypy and DEVELOPMENT corpus inspection passed |
| `npm test` in `web` | 140 passed, 11 files; repeated successfully in a fresh checkout |
| `npm run build` in `web` | Passed in the working tree and fresh checkout |
| `.venv/Scripts/python -m pytest tests/integration/test_provider_administration.py` with isolated TEST DSN | Passed; real PostgreSQL defaults, stale/concurrent updates, rollback on audit failure, restart persistence and unchanged financial receipts |
| `npx playwright test --workers=1` with isolated TEST DSN | 23 passed, 3 skipped; includes actual React/ProductAPI/PostgreSQL provider administration, regular-user denial, ADMIN edits, actual process restart, persistence and disable |
| `.venv/Scripts/python -m pytest` focused feature/security/authority group | 49 passed independently; broader affected regression group 126 passed; final diagnostic correction independently rerun: 19 passed |
| `docker build --tag pii-provider-admin-review:20261021 .` | Passed; packaged module + migration verified with network disabled and no credentials |
| `scripts/check_onboarding_readiness.py` | Passed after new documents were staged: 4,681 paths, 1,693 relative Markdown links |
| `scripts/test-local-dev.ps1 -FullRuntime -TestDatabase pii_provider_admin_tests` | 571 passed, 2 explicitly documented disruption-test skips; 2,821.90 seconds; exit 0 |

Raw command output, the browser screenshot and earlier failure contexts are
retained outside Git under `%USERPROFILE%\.codex\work-preservation\pib-provider-admin-budget-deferred-20261021\verification-final`
(and the earlier preservation checkpoints). These are local engineering artifacts,
not hosted CI or private ledgers added to the repository.

Initial failed evidence is retained: an earlier broad Python run had 10 failures,
2,530 passes and five skips; corrected boundary imports, factory injection, owner
claims, explicit historical-source drift tests and provider readiness caused the
later successful runs. Two initial browser failures were test harness defects
(render synchronization, then fixed-decimal string formatting), preserved locally;
the actual browser acceptance subsequently passed. No test expectation was reduced
to hide a missing security/financial control. Archived paid manifests stay unchanged.

The three browser skips are existing consent-local, final-brief-local and research-local journeys whose separate local fixture servers were not started. Provider Administration itself was run, not skipped. Five Windows skips cover native Linux ACL/descriptor lifecycle checks. The Docker
helper skips `test_A12_database_stopped_inside_resume_transaction_no_partial_state`
(explicit disposable PostgreSQL container required) and
`test_A13_kill_restart_actual_sidecar_persistent_workflow_state`
(explicit owned sidecar process required). Shared DEV infrastructure was not
interrupted to turn those skips into passes. A skipped
cohort or real IAM/provider test is not a PASS. No hosted workflow was triggered.

## Independent review

The reviewer inspected the complete feature diff versus `sj-integrated`, including
new source/migration files. Resolved Major findings: ephemeral role equality broke
canonical owner checks; Exa rights invalidated unrelated provider/source readiness;
malformed Exa schema needed isolated parsing; API/domain imports violated adapter
boundaries; non-local and evaluation model factories needed the shared DB check.

The final preflight correction also replaced an obsolete environment-model comparison
with enabled, supported PostgreSQL selection matching the programme model. Exa
credential diagnostics respect DB eligibility. The reviewer independently reran
all 19 configuration/preflight tests.

Final independent conclusion: no unresolved Critical/Major finding in the reviewed
candidate. The reviewer separately ran 49 focused tests successfully and confirmed
the existing financial implementations are unchanged. This is an independent agent
engineering review, not a fabricated external owner/security approval or paid
semantic acceptance. Human review lanes and owner merge approval remain required.

## Operator procedure and publication gates

Use the [exact Windows/Docker guide](../development/provider-administration-local-dev.md)
and [versioned technical contract](../contracts/provider-administration-v0.1.md).
No DEV migration/application redeployment was performed; its database remained at
0040 during inspection. Only isolated TEST databases received migrations. No cloud
change, provider/model call, budget reserve release, force push or merge occurred.
Remote publication/PR creation is deferred where it would trigger unapproved hosted
checks; the local feature revision is prepared for owner review instead.

Implementation revision: `4e1200745ee8d100997534d2aa5c3bd698fe5689`. Subsequent
commits update verification/setup documentation only. A fresh detached local clone
was checked at that revision; its initial long-path checkout failure was resolved
with repository-local `core.longpaths=true`, now included in the setup guide.
Dependency installation, all 2,571 Python tests (five native-Windows skips),
Ruff/format/strict mypy, all 140 frontend tests and the build succeeded there.

All required unpaid local feature/regression checks completed successfully, with
the exact platform/fixture skips above. No implementation blocker remains.
Real provider quality and real OTP remain unverified and require their appropriate
separate authority. Human review across the five existing lanes and latest-head
Foundation/merge gates remain required; none is bypassed by this local result.

The feature branch contains implementation commit `4e12007` and a subsequent
verification/documentation commit. Both remain local ahead of
`origin/feat/admin-operator-provider-controls@a05e286`; no push, PR workflow, merge
or deployment was triggered. The source tree is unchanged from the revision that
passed fresh-checkout verification. Test helper containers stopped on completion;
the separate owned browser-test PostgreSQL container was stopped with data retained.
The original checkout's unrelated changes remain untouched.

**READY FOR OWNER REVIEW**
