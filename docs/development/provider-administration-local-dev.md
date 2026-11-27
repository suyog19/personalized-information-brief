# Provider Administration: Windows 11 / Docker DEV

Historical feature-branch setup recipe. New capstone checkouts and PRs use `main`
and the [current quickstart](developer-quickstart.md); the branch commands below
retain their original review context and are not the current bootstrap procedure.

For synthetic local Admin/User without AWS, use the [cross-platform quickstart](developer-quickstart.md).
The Platform IAM requirements here describe the existing owner/operator stack.

Scope: PostgreSQL provider enablement, OpenAI model selection and a stored budget.
**Budget — not yet enforced.** Existing approved financial mechanisms still govern
every paid operation. This guide grants no paid execution, IAM change or deployment
approval. No provider call is needed to configure or test disabled administration.

## Prerequisites and checkout

Use the existing approved Platform DEV account with current `ADMIN` membership,
personal IAM Identity Center/workload credentials, Windows PowerShell 5.1+,
Docker Desktop's Linux engine/Compose v2, Git, Python 3.11 and Node 24 LTS/npm
(the repository's supported setup). Keep personal volumes, credentials and authority
files private. Do not copy another developer's credentials, sessions or ledgers.

```powershell
git config core.longpaths true
git fetch origin sj-integrated feat/admin-operator-provider-controls
git switch feat/admin-operator-provider-controls
git status --short
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e '.[dev,openai,runtime,iam,evaluation]'
Push-Location pib-app
npm ci
Pop-Location
python scripts/verify.py fast
```

For a new Windows checkout, use `git -c core.longpaths=true clone --branch feat/admin-operator-provider-controls https://github.com/suyog19/personalized-information-brief.git`
because the existing evidence archive contains long filenames. The local setting
above preserves that behavior for subsequent checkouts.

Use the reviewed feature revision. Do not overwrite dirty local work or merge
`feat/local-dev-live-provider-enablement`. The completed candidate may be local
until an owner authorizes remote publication/hosted CI. Do not run two worktrees
against the same Compose project simultaneously.

## Build, migrate and start

```powershell
aws sso login --profile platform-dev-sso
aws sts get-caller-identity --profile pii-dev-workload
.\scripts\local-dev.ps1 build
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 status
```

`up` builds the existing runtime image, starts the existing PostgreSQL/Dapr
services, applies packaged migrations through the migrator, then starts PIB on
`http://127.0.0.1:8123`. It applies unchanged migration 0041 followed by corrective
0042, then privilege correction 0043. The final bootstrap grant transaction
reasserts 0043 so broad grants cannot restore prototype write permissions. New
provider records are disabled, budgets zero, and model unselected.
Existing 0041 financial/audit records are preserved; its prototype operation-level
settings are no longer operational authority. No schema reset is required.

The launcher still requires the legitimate DEV workload role and short-lived
credentials for existing IAM authorization. It no longer requires a provider API
key merely to start Admin. No new AWS permission or secret-store access is used.
Existing optional campaign, knowledge and source-authority setup remains exactly
as documented in [local Docker DEV](local-docker-dev.md).

In another terminal:

```powershell
Set-Location web
npm run dev
```

Open `http://127.0.0.1:5173`. The existing Vite proxies use Platform DEV OTP and
PIB's local API. Sign in using the existing approved ADMIN email and actual OTP.
Choose **Manage providers**. A regular user has no management link, and direct
Admin API requests are denied. Revocation is checked on every protected request.

## Configure and verify persistence

Select the supported OpenAI model (`gpt-6-sol`) if needed. Enable/disable each
provider and enter its stored budget, then press that row's **Save**. Brave Web
and News share the same Brave row. Press **Refresh** to discard stale edits.
If another administrator saved first, refresh after the conflict and review the
current values. Changing the stored budget neither authorizes spending nor alters
any existing financial receipt, allowance or unresolved exposure.

Refresh the browser, then restart only the existing application:

```powershell
.\scripts\local-dev.ps1 restart-app
```

Log in again if necessary and check the saved values. No rebuild/restart is needed
for subsequent enablement, model or budget edits: dispatch checks PostgreSQL live.
The restart above is solely a persistence check.

## Credentials and source authority

Credentials are optional deployment bootstrap until an independently authorized
operation needs them. Supply only the required keys from your approved private
source in the launcher process environment: `OPENAI_API_KEY`, `EXA_API_KEY`,
`TAVILY_API_KEY`, `PARALLEL_API_KEY`, `BRAVE_API_KEY`, `PERPLEXITY_API_KEY`,
`FIRECRAWL_API_KEY`. Compose passes them into the existing container. For example,
to avoid an echoed key/history entry:

```powershell
$providerKey = Read-Host 'OpenAI key from your approved private source' -AsSecureString
$env:OPENAI_API_KEY = ([pscredential]::new('unused', $providerKey)).GetNetworkCredential().Password
.\scripts\local-dev.ps1 restart-app
Remove-Item Env:OPENAI_API_KEY
```

Never put keys into Git, PostgreSQL, UI forms or shared logs. A credential bootstrap
change requires container recreation; changing the three Admin settings does not.
No key or grant is fabricated when one is missing.

Existing research programmes still require their authorized source scope and
financial authority. The bounded provider-specific record extension is documented
in [the contract](../contracts/provider-administration-v0.1.md). It carries existing
rights/tariff inputs, not another enablement policy. Do not invent licence rights,
reuse Exa's licence for another account, or fund a provider with an old unrelated
allowance. Invalid/missing authority leaves the affected operation unavailable.

## Unpaid verification

Keep providers disabled while checking the UI/API. A disabled OpenAI provider or
an unselected model denies dispatch. **A stored zero budget is not a denial rule
in this version**; test its persistence only. Do not initiate a real user journey
with an enabled provider merely to test its budget.

```powershell
python scripts/verify.py fast
.\scripts\test-local-dev.ps1 -FullRuntime -TestDatabase pii_provider_admin_tests
```

The second command uses an isolated TEST database and sidecar, controlled models
and no inherited provider credentials. It does not reset DEV. Its documented
platform/owned-process skips remain distinct from successful tests.

The feature's actual browser test serves built React and ProductAPI against an
explicit isolated PostgreSQL TEST DSN, with synthetic TEST-only authentication.
Do not supply a DEV DSN. The test needs a fresh migrated TEST database to prove
defaults and launches/restarts its own loopback process on port 18148:

```powershell
# Set PIB_TEST_POSTGRES_DSN to your already provisioned isolated TEST database.
Push-Location pib-app
npm run build
npm run test:browser -- --project=platform provider-admin.spec.ts
Pop-Location
```

This proves the browser/configuration boundary, not real OTP or provider semantics.
Any live model/search check still requires separate explicit financial authorization
under the unchanged existing mechanisms. There is no automatic paid validation.

## Troubleshooting and safe shutdown

```powershell
.\scripts\local-dev.ps1 logs -Service pii-runtime
.\scripts\local-dev.ps1 logs -Service migrate
.\scripts\local-dev.ps1 logs -Service pii-runtime-dapr
.\scripts\local-dev.ps1 down
```

Missing management link: verify the current active ADMIN role through the existing
Platform IAM process; never fabricate roles in request headers. API 409 means a
stale version. API 503 means configuration/database/authentication is unavailable;
execution fails closed. Enabled but unavailable search usually means missing key,
expired/revoked authority, invalid tariff or the existing programme's financial
constraints. An Admin budget edit cannot repair those independent safeguards.

`down` preserves named volumes and all financial history. Do not use reset,
`down -v`, ledger deletion or a reverse migration as rollback. Before an
owner-approved code rollback, stop the app, retain database/authority history and
review the older revision's configuration compatibility. Migration 0042 is additive
and needs no destructive rollback. No cloud deployment or integration merge is
part of this guide.

## Prepared credential and page refinement extension

The owner-approved extension is documented in [Provider Credential Management v0.1](../architecture/provider-credential-management-v0.1.md). It separates LLM selection from provider settings, stages all edits and uses one Save Changes action. New budget submissions are whole dollars including zero, remain informational and grant no spending authority. [Credential setup and acceptance](provider-credentials-local-dev.md) require a separate owner-approved DEV deployment.
