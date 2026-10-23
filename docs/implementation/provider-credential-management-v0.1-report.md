# Provider Credential Management v0.1 — engineering review

Owner-review follow-up: the two e95db01 bootstrap blockers are corrected and
independently reviewed. Current verdict: **READY FOR LOCAL DEV ACCEPTANCE**;
see [focused correction evidence](provider-credential-management-blocker-resolution.md).
Deployment and real Platform-session functional acceptance remain unperformed.

**READY FOR OWNER IMPLEMENTATION REVIEW** — 23 October 2026.

Combined scope includes encrypted provider credentials and the owner-approved
Provider Administration UI refinement. Branch: `feat/provider-credential-management`.
Baseline: `ef3245f65fc0fa29a2306870910eef9b3276c309`, PR #112 merge, fetched and
verified against `origin/sj-integrated` before branching. No changes to main,
push, PR, hosted CI, merge or existing DEV deployment were performed.

This is engineering readiness, **not functional acceptance**. Actual Platform DEV
ADMIN/USER browser acceptance requires a separate owner-approved deployment.

## Delivered behavior and decisions

- Provider-neutral async SecretStore with opaque CAS revisions, encrypted Linux
  DEV implementation and synthetic in-memory TEST implementation. Runtime-only
  reads; no saved-plaintext ADMIN endpoint. Seven existing provider identities.
- AES-256-GCM via pinned cryptography 50.0.2; independent random master key in a
  separate read-only Docker volume, authenticated store marker and bounded/versioned
  per-provider files. Stable process lock, fresh nonces, fsync/atomic replacement,
  tombstones, explicit corruption refusal and metadata-only audit witnesses.
- Real Platform `/me` ADMIN authorization path preserved, strict bounded input,
  no-store replies and sanitized failure behavior. Ordinary USER cannot administer.
- OpenAI and all research/search operations resolve the current credential per
  newly admitted attempt in encrypted mode. Brave Web/News share the credential.
  Catalog refresh discovers additions; retained adapters cannot reuse removed keys.
  In-flight snapshots may finish. Rights, selected models, tariff authority and
  existing financial/dispatch safeguards remain independent and enforced.
- The page now has LLM Configuration and Provider Configuration, no Model table
  column, integer-only new budget values including zero, no individual Save buttons,
  one page-level Save Changes, Discard Changes and unsaved-navigation warnings.
  Config and credential edits stay in a memory-only draft until submission.
- Metadata/results are checked for credential echoes on decoded values, including
  quoted/backslash tokens. Search retains known cost while withholding content;
  OpenAI withholds output/identifiers before fingerprinting and retains numeric
  usage evidence. Existing uncertain-exposure reservations are not released.

See the [architecture and exact save semantics](../architecture/provider-credential-management-v0.1.md),
[versioned contract](../contracts/provider-credential-management-v0.1.md),
[DEV provisioning/backup/recovery/acceptance](../development/provider-credentials-local-dev.md)
and [independent security review](provider-credential-management-v0.1-security-review.md).
The AES-GCM API/nonce/tag choice follows the maintained library's
[authenticated encryption documentation](https://cryptography.io/en/latest/hazmat/primitives/aead/).

## API and failure semantics

`PUT /api/v1/admin/providers` now accepts `updates`, a closed array of unique
provider patches with expected versions and only edited fields. Complete validation
and all version checks precede any mutation. Settings and each changed provider's
audit commit atomically in one PostgreSQL transaction. No-op settings do not receive
new versions/audits. Individual-provider PUT remains, now rejecting fractional new
budgets. No existing budget values are migrated or rounded.

Credential GET/PUT/DELETE use the provider `/credential` endpoint. PUT/DELETE
require the current opaque revision. Status is configured/not configured/unavailable.
The separate credential audit records requested before persistence and completed
after persistence, without values/fragments/credential hashes. A missing completion
is unresolved. An API 503 can mean a file change already applied; it never promises
rollback or complete success when auditing failed.

The page saves the PostgreSQL configuration batch first, then credentials one at
a time. Configuration failure retains the draft and submits no secrets. Credential
failure stops further submissions, clears the attempted secret, retains unsubmitted
drafts and displays confirmed/partial/unconfirmed outcomes. Confirmed secret changes
are removed from the draft; uncertain ones require current-status/audit review and
explicit acknowledgement before a new entry. Refresh rebases explicit settings
edits on current versions without silently replacing staged secret CAS tokens.
There is no atomic transaction across PostgreSQL and the encrypted store, no blind
replay and no rollback of already confirmed outcomes.

## Verification

All provider/SDK responses and credential values used below are synthetic. No paid
OpenAI/search calls or credential-validity probes occurred. Python 3.11 only:
Windows venv 3.11.9 and isolated Linux TEST image 3.11.17. Linux focused tests ran
as UID/GID 10001 against a separate synthetic PostgreSQL 17.6 container, including
actual restricted `pii_app` logins. No existing PostgreSQL/Dapr/financial volumes
were opened or reset.

| Check | Result |
| --- | --- |
| Final Python full unit/evaluation regression after review fixes | 2676 passed, 21 platform skips |
| Final Linux storage/runtime/batch/PostgreSQL/audit/financial/OpenAI regressions | 119 passed, no skips |
| Existing Linux native ACL/POSIX cases skipped by Windows | 5 passed, no skips |
| Final affected model exposure/rotation/capacity/OpenAI synthetic-transport checks | 45 passed |
| Full frontend Vitest suite | 146 passed, 12 files |
| TypeScript + Vite production build | Passed |
| Playwright combined page, controlled responses and actual encrypted TEST backend | 2 passed, no skips |
| Ruff lint/format and strict mypy for Linux | Passed |
| Docker runtime image, pinned hash-verified dependencies | Built successfully |
| Separate-container encrypted-volume persistence, read-only key mount, UID 10001 | Passed |
| Independent architecture/security review | Findings corrected; no remaining static blocker |

The final broad Windows regression and final Linux/model runs include all review
corrections. The
16 Linux storage skips in the Windows run are covered without skips on Linux.
The other five skips are existing native permission/ACL cases, separately rerun
and passed on Linux with the proper native tools.
These deterministic fixtures demonstrate control paths, not real-model quality.

Principal commands (from repository root; use web as cwd for npm):

```text
.venv-ci/Scripts/python.exe -m pytest tests/unit tests/evaluation -q --tb=short
.venv-ci/Scripts/python.exe -m ruff check .
.venv-ci/Scripts/python.exe -m ruff format --check .
.venv-ci/Scripts/python.exe -m mypy --platform linux
npm test
npm run build
npm exec playwright test browser-tests/provider-credentials.spec.ts
docker build -t pii-provider-credentials-test:local .
```

The actual-backend browser case sets `PIB_TEST_CREDENTIAL_BROWSER_URL` to a
loopback-only synthetic TEST server. It exercises the built page, actual batch and
credential APIs, PostgreSQL audit, encrypted Docker volume and direct USER denial.
`tests.provider_admin_server` supports optional TEST secret-directory/key-file mounts;
its synthetic IAM cannot be selected by production composition. The browser case
is explicitly skipped when this fixture is not supplied. Existing provider-admin
restart browser selectors were updated for the page-level Save and Refresh controls;
that separate spawn/restart suite was not rerun in this Windows environment.

The final 119-case Linux selection is:

```text
tests/unit/test_encrypted_secret_store.py
tests/unit/test_provider_credentials.py
tests/unit/test_provider_configuration_batch.py
tests/unit/test_credential_runtime_rotation.py
tests/unit/test_openai_credential_exposure.py
tests/integration/test_provider_credential_storage.py
tests/integration/test_provider_configuration_batch_postgres.py
tests/integration/test_provider_administration.py
tests/integration/test_provider_administration_privileges.py
tests/integration/test_guarded_model_accounting.py
tests/integration/test_discovery_financial_batch_postgres.py
tests/integration/test_model_capacity_runtime.py
tests/integration/test_openai_adapter.py
```

It covers restart/nonce/tamper/wrong-key/absent-provider identity validation,
permissions, interrupted replacement/post-replace fsync ambiguity, multiprocess
CAS, actual audit failure boundaries, config rollback/no-op/partial patches,
historical fractional preservation, authorization, all seven search operations,
model checks, exhausted funding, in-flight removal, escaped echoes, cancelled audit
witnesses and existing usage/uncertainty safeguards.

Original failed evidence was retained. The first Linux broad run had 2651 passes
and 21 failures because the reused image lacked git/ACL utilities. A follow-up
recovered 34 cases but encountered a source-file removal during the UI rewrite;
it was interrupted after 10m52s rather than represented as a pass. Native Windows
rerun of the quality/onboarding files passed 55 tests, and the full Windows run
then passed all 2669 applicable cases. The first combined focused collection also
found duplicate unit/integration module names; the integration file was renamed
and the subsequent Linux selections passed. No failures were deleted or used to
alter frozen corpora/criteria.

Machine JUnit and build/test-only artifacts remain in ignored
`local-dev-private/provider-credential-v01-evidence/`; browser screenshot is in
`web/test-results/provider-credentials-combined.png`. The tracked
`provider-credential-management-v0.1-evidence.json` records aggregate counts and
digests without credentials or raw provider output.

## Changed implementation areas

| Area | Files |
| --- | --- |
| Contracts/service | application/provider_credentials.py; application/provider_administration.py |
| Storage/composition | adapters/secrets/{encrypted_file,memory,configuration}.py; bootstrap/provision_secrets.py |
| PostgreSQL | adapters/postgres/{credential_audit,operator_controls}.py; migration 0044; bootstrap/local_dev.py |
| API/runtime | api/product_api.py; adapters/model/provider_control.py; adapters/openai/model.py; adapters/research_tools/credentials.py; bootstrap/{research,runtime_server}.py |
| UI | web/src/{ProviderAdmin,ProviderCredential,App}.tsx and component tests |
| Local DEV | compose.credentials.yaml; scripts/local-dev.ps1; pyproject.toml; requirements-runtime.lock |
| Tests/docs | new focused unit/integration/browser tests; TEST server; existing restart selectors; README, status, architecture, onboarding, contracts and operator instructions |

The pre-existing Microsoft atlas `integrity.json` line-ending worktree status is
excluded from this feature and left untouched as requested.

## Remaining limits and owner gates

No real DEV/Platform-session browser acceptance, full Dapr integration/failure
injection, cohort suite, fresh-clone readiness, hosted CI or cloud deployment was
performed. These are explicit gaps, not passing evidence. AWS Secrets Manager,
enterprise key rotation, anti-rollback detection and protection from a compromised
application/privileged host remain out of v0.1. Python cannot promise memory
zeroization. Backups require separate key protection and matching snapshots.

Requested audit witnesses can outlive failures/cancellation and need operator
reconciliation. Accepting a refreshed status in the UI does not fabricate a missing
completion audit. Credential removal cannot revoke a request already admitted or
an external provider key; external revocation is separate. The existing financial
budget semantics and all historical ledgers remain intact.

## Proposed PR and CI plan — not executed

Proposed title: **Add encrypted DEV provider credentials and staged administration saves**.
Target `sj-integrated`; retain this feature branch. Present the local revision,
architecture, exact semantics, independent review and evidence to the owner first.
After explicit push/PR/hosted-budget approval, use existing Foundation FAST and
INTEGRATION routing, latest-head gate and five review lanes. Product/Platform owns
the UI/API/storage work; Research Intelligence and cross-boundary security review
cover dispatch integration. Configure the encrypted TEST browser fixture explicitly
so that its case is not mistaken for coverage when skipped. Do not auto-merge.

Estimated one approved hosted verification: 20–40 rounded Linux runner-minutes,
about USD 0.12–0.24 compute at GitHub's currently published USD 0.006/minute Linux
2-core rate; propose a USD 0.30 compute ceiling for one run. Storage/cache overages
are separate and unestimated; account allowances are unknown. This is a planning
estimate, not expenditure authorization. See [GitHub runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing).
Provider/cloud/hosted CI spend for this implementation: **USD 0**. No run/retry or
reserve release is authorized by this report. Owner-approved DEV deployment and
the real-session manual acceptance procedure follow implementation review.
