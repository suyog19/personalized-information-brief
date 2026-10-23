# Provider credentials: local DEV operations v0.1

Prepared instructions only. Applying migration 0044, provisioning DEV volumes,
enabling the overlay or restarting an existing DEV installation requires a separate
owner-approved deployment. No paid provider calls are needed for this procedure.
Preserve PostgreSQL, Dapr, research and financial volumes/history throughout.

## Provision outside Git and application startup

Build the reviewed runtime image using the existing launcher/build procedure.
Use two new dedicated volumes; the following operator command generates the master
key directly in its volume using the OS RNG. It never emits the key to stdout,
environment, a template or the repository. The key is generated independently
of the runtime and all provider credentials. Do not use shell tracing or copy keys
from another developer. Do not mount the key volume into the data backup job.

```powershell
docker volume create pii-local-dev-provider-credentials
docker volume create pii-local-dev-provider-key
docker run --rm --network none --user 0:0 `
  --mount type=volume,source=pii-local-dev-provider-credentials,target=/provider-credentials `
  --mount type=volume,source=pii-local-dev-provider-key,target=/provider-key `
  --entrypoint python pii-runtime:local-dev -m pib.bootstrap.provision_secrets
```

Provisioning accepts only two empty dedicated directories. It sets UID/GID 10001,
0700 directories and 0600 key/identity files, fsyncs them, and refuses an existing
file rather than overwriting it. A failure may leave partially provisioned volumes:
retain and inspect them, do not rerun against partially written material or reset
an existing store. A new empty setup can be prepared under separately chosen volume
names after explicit owner review. No automatic key recovery or regeneration exists.

Approve/apply the additive migration through the existing migrator, then opt in:

```powershell
./scripts/local-dev.ps1 up -ProviderCredentials
```

The switch adds `compose.credentials.yaml`. Use the same switch for later launcher
commands so recreating the runtime keeps the same backend/mounts. Both volumes are
external and are not part of the ordinary Compose-managed PostgreSQL/Dapr lifecycle.
Do not use the launcher's reset operation for credential setup or troubleshooting.
Startup is safe with an empty provisioned store: all credentials remain unconfigured
and no provider is called. Missing/bad key or store makes credential operations
unavailable and blocks external dispatch; it never recreates the store.

Without the overlay the default remains the environment backend. No environment
credentials are imported. Plan each provider's transition explicitly, preserve
its Enabled/Model/Budget values, and remove obsolete environment credentials from
the launch process. Encrypted mode ignores them even if present. Do not revert to
environment mode as a recovery shortcut: that can reactivate obsolete environment
keys. Rollback requires reviewing the backend and dispatch settings explicitly.

## Backup and recovery

Stop the runtime through the approved launcher before taking/restoring a consistent
snapshot. Back up the entire encrypted-data volume, including `.identity`, provider
records and deletion tombstones, using restricted operator tooling. Keep master-key
backup separately in an access-controlled location outside Git and ordinary logs.
Protect file ownership/modes in both backups. Do not export plaintext provider values.
Preserve PostgreSQL audit history independently and record snapshot times/revisions.

Restore the matching encrypted-data and master-key snapshots to the dedicated volumes
with 10001 ownership, 0700 directories and 0600 files. Validate metadata statuses
before enabling any dispatch. Wrong key, malformed data or authentication failure
means stop and preserve originals for investigation; do not delete a failing record
to make it appear unconfigured. Restoring an old snapshot may resurrect a removed
credential/revision. Reconcile provider settings, audit witnesses and external
revocations with the owner before resuming. No automatic rollback detection exists.

Never promote `.pending-*` files. They contain only ciphertext and are ignored after
process death. Retain suspicious orphans for inspection; remove only specifically
identified temporary files while every store-writing process is stopped and after
an operator-approved backup. A post-replace failure may already have changed the
credential: refresh metadata before retrying. A missing completion audit is unresolved,
not evidence that the old key is still current. Never discard financial ledgers.

## Manual browser acceptance

Use the real Platform DEV session and current `/me` ADMIN role. Synthetic browser
fixtures do not establish this acceptance. Record reviewed revision, environment,
time, actor (metadata only), expected results and screenshots without input values.

1. With providers disabled, sign in as real ADMIN and open Manage providers. Confirm
   seven identities, correct credential statuses and unchanged existing settings.
2. Verify LLM Configuration has the sole OpenAI model dropdown and Provider
   Configuration has no Model column. Stage model/settings changes and a synthetic,
   non-working credential. Verify integer budget step 1, zero valid and fraction/
   negative drafts disable Save Changes. Confirm no request mutates storage until
   the single page-level Save Changes is clicked. Save and confirm configured status,
   cleared password input and no saved key/mask in the page or response. Do not click
   any research/model execution action and do not validate the key with a provider.
3. Refresh and confirm configured status. Restart only the approved runtime container
   with the overlay; confirm persistence and the same Enabled/Model/Budget values.
4. Open Replace and confirm the password field is empty. Cancel an entry, reopen and
   confirm it cleared. Stage a replacement and Discard Changes; confirm settings
   restore and plaintext clears. Replace with a second synthetic value, Save Changes
   and confirm status. Verify an unsaved edit prompts before navigating away.
5. Use two ADMIN tabs with the same revision; complete one rotation and verify the
   stale tab receives a conflict and must refresh/review its retained draft. Stage
   Remove, click Save Changes and confirm not configured
   after refresh and restart. No provider call is part of this acceptance.
6. Sign in as a real regular USER. Confirm no administration UI and direct GET/PUT/
   DELETE credential requests are denied, even with an ADMIN-looking custom header.
   Do not publish bearer tokens or request bodies in acceptance evidence.
7. Confirm no saved key in API responses, browser storage, application logs or audit
   records. Audit inspection uses metadata-only queries; do not enable request-body
   tracing. Record any unconfirmed operations for owner reconciliation.

Focused tests separately prove dispatch rotation and in-flight boundaries using
synthetic transports, rights/tariff denials, selected-model checks and financial vetoes.
Live model/search calls remain outside this acceptance and require their own budget.

## Bootstrap diagnostics and terminal CLI access

Runtime execution, terminal model initialization, authenticated research preflight
and local DEV readiness select the same `PIB_SECRET_BACKEND`. Encrypted diagnostics
use `status()` only; the unchanged boolean preflight contract reports false for
missing or unavailable credentials. ADMIN status still distinguishes unconfigured
from unavailable. Neither result is a provider validity check. No provider request
is made to validate a key. Conditional Exa checks remain optional when Exa is
not enabled or discovery is not admitted; unrelated rights/IAM/programme checks
still decide overall admission.

The encrypted backend is a Linux container filesystem contract. A Windows host
Python process cannot access the named volumes or satisfy Linux ownership checks.
Do not export provider credentials to host environment variables to run a CLI.
Run a separate CLI process inside the existing approved runtime container, where
UID 10001, backend configuration, PostgreSQL connection and both mounts already
exist. For example, this terminal-only initialization proof makes no model call:

```powershell
@'
import asyncio
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
async def check():
    async with configured_model(Settings(model="gpt-6-sol")):
        print("Credential configured; external validity not checked. No dispatch.")
asyncio.run(check())
'@ | docker exec -i pii-local-dev-pii-runtime-1 python -
```

This is initialization only, not execution authorization, financial admission,
model-selection validation at dispatch or permission to run a paid evaluation.
The runtime image deliberately excludes evaluation modules. Existing separately
approved evaluation/source runners must run in Linux as UID 10001 with the same
selected backend/path configuration and the same writable data volume (for the
process lock), read-only key volume and existing authorized DB/IAM/financial setup.
Do not create/import a second credential store or copy plaintext keys into a runner.
Historical one-off paid scripts remain outside this supported bootstrap change.

For an owner-approved encrypted installation, preserve the switch for readiness,
research-preflight and lifecycle commands. The authenticated research preflight
can be invoked through the existing launcher with `-ProviderCredentials` and its
existing hidden bearer-session input. The infrastructure verifier also supports
`./scripts/verify-local-dev.ps1 -ProviderCredentials`; it refuses an encrypted
installation without this switch before any SQL or restart. This verifier writes
probe data and restarts services, so it requires separate deployment/maintenance
approval and must not be used as a read-only check.

The [blocker correction report](../implementation/provider-credential-management-blocker-resolution.md)
records focused evidence. The [prepared deployment runbook](../implementation/provider-credential-management-e95-owner-review.md#owner-approved-deployment-sequence-prepared-not-executed)
continues to apply, using the corrected reviewed revision/image. The owner-approved
local deployment of `96e2f2f` and owner-confirmed real-session browser acceptance
are recorded in the [local DEV acceptance report](../implementation/provider-credential-management-local-dev-acceptance.md).
Deployment or maintenance of another installation still requires its own approval.
