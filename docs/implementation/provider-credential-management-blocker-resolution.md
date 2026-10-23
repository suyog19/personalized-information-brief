# Provider credential bootstrap blocker resolution

Date: 23 October 2026. Branch: `feat/provider-credential-management`.
Baseline: `e95db016299d063e58920738aff319a3bb257116`.
Verdict: **READY FOR LOCAL DEV ACCEPTANCE** after the corrections in this commit.
This is readiness to request deployment/acceptance approval, not DEV functional
acceptance. No DEV data, volumes, migrations or services were changed.

## Root causes and bounded correction

**A: model CLI.** `bootstrap/model.py` checked OPENAI_API_KEY before constructing
DatabaseControlledOpenAI, bypassing the selected SecretStore's initialization gate.
All supported evaluation harness/milestone/regrade/semantic-smoke/acceptance callers
share this helper. Its gate now uses selected-backend metadata. The existing
DatabaseControlledOpenAI still resolves the credential again at every external
attempt and retains configured model, expected-model pin and provider checks.
No credential snapshot is cached by the new bootstrap gate.

**B: research preflight.** The OpenAI and conditional Exa presence booleans read
environment variables instead of selected-backend metadata. They now call the
same readiness helper. Output schema/check names remain unchanged. Missing,
corrupt, unreadable or misconfigured storage returns false, not an environment
fallback or a live validity probe. IAM allow/deny checks, programme fingerprint
registration, source validity, provider enablement/model and owner checks are
unchanged. Exa remains optional when disabled or discovery is not admitted.

`adapters/secrets/configuration.py::credential_configured` selects the existing
backend. It calls encrypted `status()` only and projects the configured boolean;
only selected EnvironmentCredentials uses its own internal presence read. It
catches unavailable storage/invalid configuration without reporting raw errors.
CLI initialization raises the generic `Provider credential unavailable` error.
Availability does not imply external provider acceptance or dispatch authority.
ADMIN API status retains its separate unavailable/unconfigured distinction.

**Local DEV readiness did not retain the original environment-only defect at
e95db01.** It already called the selected store's get(). It now uses metadata-only
status through the shared helper, including fail-closed invalid backend handling.
Its existing disabled-provider optionality remains: a disabled OpenAI provider does
not prevent infrastructure readiness merely because it has no credential. Likewise
legacy environment deployments remain non-ADMIN-manageable; readiness presence is
not a new credential-management capability for that backend.

**Adjacent verifier correction.** `verify-local-dev.ps1` previously performed
launcher down/up without the overlay. It now accepts/propagates -ProviderCredentials
and inspects the existing backend before any probe write/restart. If encrypted
mode is active and the flag is absent, it stops before mutation. Mocked-command
PowerShell tests execute all three explicit-mode/guard paths without Docker access.

## Environment reference audit

| Occurrence | Classification/action |
| --- | --- |
| bootstrap/model.py, research_preflight.py presence gates | Defects; corrected |
| bootstrap/local_dev.py readiness | Already resolver-backed; made metadata-only |
| adapters/secrets/configuration.py environment read | Legitimate selected legacy backend; preserved |
| bootstrap/research.py environment branches | Legitimate explicit non-encrypted compatibility; preserved |
| adapters/openai/model.py API_KEY error wording | Constructor validates an injected key, not an environment read; unchanged |
| verify-local-dev.ps1 down/up | Operational backend-loss hazard; guarded and switch propagated |
| Historical paid study scripts, runtime_smoke_worker.py, phase8 tools | Historical/isolated paths outside current integrated bootstrap; unchanged |

No security policy, authorization, financial governance, source/tariff authority,
model capability, dependency, migration, ADMIN/UI contract or SecretStore persistence
format changed. The main seven-provider resolver paths are unchanged.

## Verification and actual results

The exact two expectations were run first against e95 behavior with networking
disabled: **2 failures**, reproducing the CLI exception and false preflight boolean.
The corrected Linux bootstrap matrix then passed **16 tests**, also network-disabled.

| Final check | Actual result |
| --- | --- |
| Focused Linux unit/bootstrap/storage/real PostgreSQL selection | 168 passed, 25.92 seconds, no skips |
| Native Windows verifier with fake Docker/launcher commands | 3 passed, 2.41 seconds, no skips |
| Actual Dapr canonical completion, worker process-kill recovery, context denial | 3 passed, 10.77 seconds, no skips |
| Additional CLI/encrypted store/PostgreSQL Dapr activity and worker-restart witness | 1 passed, 4.71 seconds, no skips |
| ProviderAdmin/ProviderCredential Vitest | 12 passed |
| TypeScript/Vite production build | Passed |
| Ruff check / format check | Passed / 1,393 files formatted |
| Linux-target mypy | Passed, 264 source files |
| Corrected runtime Docker image build | Passed; dependencies unchanged and hash-locked |
| Separate packaged-image CLI process, actual TEST volumes, no environment key, network none | Initialization passed; no dispatch |

New committed tests:
- tests/unit/test_bootstrap_credentials.py: real encrypted store, metadata-only
  checks (get() forbidden), dynamic replacement/removal, stale environment keys,
  missing/wrong key, corruption, invalid backend/deployment, disabled provider,
  incompatible model pin, IAM/programme/source vetoes, optional Exa and explicit
  environment compatibility. Local DEV diagnostics use controlled infrastructure,
  IAM/STS responses and forbid plaintext reads. None makes provider requests.
- tests/integration/test_bootstrap_credential_storage.py: real PostgreSQL programme
  registration/fingerprint, configuration versions, encrypted-only CLI/preflight,
  rotation/removal and disable/model vetoes. External transport is synthetic.
- tests/unit/test_local_dev_verifier.py: real PowerShell execution with fake commands,
  proving the guard precedes mutations and the switch reaches both launcher calls.

The 168-test selection also includes research-configuration, semantic plumbing,
local health, encrypted-store, credential API, batch updates, all-provider dynamic
rotation, redaction, real audit permissions/partial failures, financial accounting,
discovery financial batch, capacity and OpenAI adapter controls. No entire long
integration suite, semantic evaluation, paid provider, hosted CI or DEV browser
acceptance was run. The UI did not change in this correction; the earlier two
isolated browser journeys remain baseline evidence, not real-session acceptance.
Windows encrypted-file support is not claimed; Linux tests were executed rather
than relying on their Windows skips. Windows verifier tests ran separately.

Private evidence: local-dev-private/provider-owner-review/evidence/
blocker-red.xml, blocker-green.xml, blocker-focused-final.xml, verifier.xml,
blocker-dapr.xml and cli-credential-dapr.xml. Earlier intermediate failures remain
in blocker-focused.xml and CLI witness startup/harness-failure XML. Those failures
were a test-only Exa model-field restoration mistake, a disposable sidecar started
before PostgreSQL readiness, and missing application DSN in the added witness.
No production workaround was used; fixtures/setup were corrected and rerun.

The supplemental Dapr CLI witness is review-only, outside product source:
local-dev-private/provider-owner-review/credential_cli_dapr_witness.py,
SHA-256 `9cb4552d3da46a364664b27a0c8d0de4e6670aa8bccc600a3c8bf88820b3fa32`.
It extends the baseline hashed witness to initialize the real CLI adapter in an
activity and after a worker restart. It uses restricted pii_app controls/audit,
real encrypted files and synthetic provider methods. Only metadata stage names
enter workflow input. It does not claim seven-provider real external execution.

Corrected image tag: pii-owner-review-credential-fix:local. Image config ID:
`sha256:04e0eb7f2b22a0465e6c8192d398a5b9dbd2e5cea2a5030655ada3f2807df436`.
The packaged-image CLI proof used separate writable TEST data and read-only key
volumes at UID 10001, without source mounts, with OPENAI_API_KEY absent and network
none. A synthetic credential was provisioned only in those TEST volumes and removed
after proof. No DEV volume or real credential was accessed.

## Independent review and remaining gates

An independent security reviewer audited the corrected production diff and adjacent
entrypoints without implementing them. No blocking findings remained. Confirmed:
encrypted status only; no environment fallback; per-attempt resolution and pins
retained; preflight IAM/source/programme/owner checks unchanged; verifier guard
precedes mutation. The reviewer requested explicit verifier-switch documentation;
that documentation is included.

See [updated credential operations](../development/provider-credentials-local-dev.md)
for CLI filesystem access and [prepared deployment/backup/rollback runbook](provider-credential-management-e95-owner-review.md#owner-approved-deployment-sequence-prepared-not-executed).
Use the corrected reviewed commit/image instead of e95db01. Separate owner approval
is still required for quiescence/egress isolation, verified backups, new DEV key/data
volumes, migration 0044, overlay startup/restarts and real Platform ADMIN/USER browser
acceptance. Keep all external provider dispatch blocked during synthetic acceptance.
Never revert silently to environment mode or restore ledgers to retry a charge.

The runtime image intentionally excludes evaluation modules. CLI bootstrap runs
inside the approved Linux container filesystem/mount configuration; separately
approved evaluation runners require that same backend, writable data lock volume,
read-only key and authorized execution setup. Host Windows Python cannot read Linux
volume state. Preflight booleans deliberately do not expose unavailable storage
internals or claim key validity. Real-session DEV functional acceptance remains
pending. No push, PR, hosted CI, merge, paid call or DEV deployment is authorized
by this readiness verdict.
