# PIB Local DEV — live OpenAI and six-provider search

**Status:** Engineering candidate on `feat/local-dev-live-provider-enablement`.
**Target:** `sj-integrated` after independent review and CI. **Not a deployment record**.
**Safety:** No live calls, provider charges, source-rights grants or API-account entitlements were verified during authoring.

## 1. What this enables

- OpenAI Responses API already has a real DEV adapter. `OPENAI_API_KEY`, the exact configured model, authorised DEV principal and operation budget remain mandatory.
- Research mode `EXA_METADATA` preserves the existing single live Exa adapter.
- New explicit mode `LIVE_PORTFOLIO` offers **Exa, Tavily, Parallel, Brave Web, Brave News, Perplexity Search and Firecrawl Search** to Research. These are **six provider families / seven discovery operations**. It is conditional on every key, per-provider documented rights and tariff, approved ResearchProgram and `PIB_LIVE_SEARCH_ENABLED=true`.
- In `DISABLED` mode, source discovery is disabled. Source Directory remains disabled by default and is unrelated to live search.
- Each provider's adapter uses a newly created HTTPS transport with redirects disabled, environment proxies disabled and no automatic retry. Discovery only yields locators; the independent original-source inspection and publication gates remain mandatory.
- Normal paid conversation/personalization composition still rejects concurrent paid discovery until shared budget accounting is supported. Do not bypass this restriction.

## 2. Prerequisites

Windows 11, PowerShell, Docker Desktop/Linux containers, Compose v2, AWS CLI v2, Git, Python 3.11, Node.js 24 LTS, approved DEV AWS SSO/workload access, personal approved provider credentials, verified live-provider terms and tariffs. Do not copy another developer's AWS/SSO cache or private ledger.

**Before any live research:** obtain operator approval for (a) a NEW immutable ResearchProgram ID and approval reference, (b) one inclusive model+search total ceiling, (c) individual search-provider metadata rights including retention/display and Brave-specific account rights, (d) exact tariff evidence for each provider, (e) original-source scopes and licenses, (f) real DEV IAM. The code cannot create those approvals.

## 3. Install this feature branch (until reviewed/merged)

```powershell
git clone https://github.com/suyog19/personalized-information-brief.git
cd personalized-information-brief
git fetch origin
git switch --track origin/feat/local-dev-live-provider-enablement
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools
python -m pip install -e '.[dev,openai,runtime,iam,evaluation]'
npm --prefix web ci
python scripts/verify.py fast
```

If the change is later merged after verified CI/review, switch to `sj-integrated` and `git pull --ff-only origin sj-integrated` instead.

## 4. Provide credentials without putting them in Git or .env

In the SAME PowerShell shell that will launch the Docker stack, supply secrets from the approved credential source. The helper below prompts without echoing; process environment and Docker container metadata remain visible to privileged local administrators.

```powershell
function Set-PibSecret([string]$Name) {
  $secure = Read-Host $Name -AsSecureString
  $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
  try {
    [Environment]::SetEnvironmentVariable(
      $Name, [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr), 'Process')
  } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
}
@(
  'OPENAI_API_KEY', 'EXA_API_KEY', 'TAVILY_API_KEY',
  'PARALLEL_API_KEY', 'BRAVE_API_KEY', 'PERPLEXITY_API_KEY',
  'FIRECRAWL_API_KEY'
) | ForEach-Object { Set-PibSecret $_ }
$env:PIB_DEPLOYMENT_ENVIRONMENT = 'DEV'
$env:PIB_LIVE_SEARCH_ENABLED = 'true'
$env:PIB_RESEARCH_CONFIGURATION = '/research-configuration/program.json'
```

Provider credentials must be real and personally/organisationally authorised; placeholder values do not prove provider access.

## 5. Prepare the Research configuration

The normal launcher reads `local-dev-private/research/program.json` via the existing **read-only** `/research-configuration` mount. Start from an existing separately approved and valid `ResearchConfiguration`, not a synthetic test fixture. Preserve its `source_rights`, `discovery_rights` and correct `source_policy_ref`. Create a **new** approved programme (new `program_ref`, `approval_ref`, current expiry, approved aggregate budget, model tariff and Runtime limits). Do not edit or refill historical stopped ledgers.

Set:

```json
{
  "discovery_mode": "LIVE_PORTFOLIO",
  "live_provider_permissions": [
    {
      "provider": "tavily",
      "approval_ref": "OPERATOR_APPROVAL_REFERENCE",
      "rights": {
        "rights_ref": "ACCOUNT_SPECIFIC_RIGHTS_REFERENCE",
        "expires_at": "APPROVED_ISO8601_TIMESTAMP",
        "retention_until": "APPROVED_ISO8601_TIMESTAMP",
        "allow_query_submission": true,
        "allow_metadata_retention": true,
        "allow_metadata_display": true
      },
      "tariff_ref": "VERIFIED_PROVIDER_TARIFF_REFERENCE",
      "max_cost_usd": 0.05,
      "cost_per_unit_usd": null
    }
  ]
}
```

**This is a FIELD SHAPE EXAMPLE, not a complete or authorised programme.** Do not use those rights flags unless the specific provider account permits the named operation, retention and display. The programme must contain **six** distinct provider permission entries with `provider` equal to:

`tavily`, `parallel`, `brave_web`, `brave_news`, `perplexity`, `firecrawl`.

Use reviewed per-operation `max_cost_usd` values (strictly positive and ≤ USD0.50 per adapter; each must not exceed the programme run ceiling). For `brave_web`, `brave_news`, `perplexity` and `firecrawl`, supply a reviewed positive `cost_per_unit_usd` no greater than the per-operation ceiling. The existing Tavily and Parallel adapter price logic is versioned historical engineering logic; the operator must verify those assumptions before live paid tests. Perplexity Fast mode remains unavailable without its separate admission tariff.

The original Exa `discovery_rights` must remain current, match `program.provider_rights_ref`, and extend at least through the programme's expiry. Each new provider has its own independent rights grant, approval reference and tariff. All original-source acquisition rights must remain valid.

Unpaid local schema/preflight check:

```powershell
python -c "from pathlib import Path; from pib.bootstrap.research import load_research_configuration; c=load_research_configuration(Path('local-dev-private/research/program.json')); assert c.valid(), 'Provider rights, tariffs or programme invalid'; assert c.discovery_mode == 'LIVE_PORTFOLIO'; print('Six-provider live portfolio preflight: valid configuration')"
```

This check validates local constraints, NOT real entitlements, external tariffs or live provider availability.

## 6. Build, deploy and start locally

```powershell
aws sso login --profile platform-dev-sso
aws sts get-caller-identity --profile pii-dev-workload
.\scripts\local-dev.ps1 config
.\scripts\local-dev.ps1 build
.\scripts\local-dev.ps1 up
.\scripts\local-dev.ps1 status
Invoke-RestMethod http://127.0.0.1:8123/healthz
.\scripts\local-dev.ps1 logs -Service pii-runtime
```

The launcher requires a real `OPENAI_API_KEY`, a current authorised `pii-dev-workload` role, and a functioning Docker engine. It applies migrations using the existing migrator and starts PostgreSQL 17, Dapr placement/scheduler/sidecar and PIB application. The API binds to loopback `127.0.0.1:8123`.

Install the NEW approved research programme only after configuration preflight and database readiness:

```powershell
.\scripts\local-dev.ps1 install-research
```

If this approved programme is specifically staged for UAT, an independently authorised operator can release that phase using:

```powershell
.\scripts\local-dev.ps1 release-research-uat -ApprovalReference 'EXACT_OWNER_UAT_APPROVAL_REF'
```

Do NOT release UAT simply to make a blocked programme run. Never infer budget or permission from installation.

Open a SECOND terminal for the frontend:

```powershell
cd personalized-information-brief
npm --prefix web run dev
```

Open `http://127.0.0.1:5173`, use real DEV OTP authentication, and inspect your own authorised saved need and Research Workbench. For a real Research operation, confirm signed IAM and programme release via the existing owner-bearer preflight:

```powershell
.\scripts\local-dev.ps1 research-preflight
```

This preflight prompts for an authorised bearer. It does not make a paid LLM/search request. Only start a controlled real research need **after** the operator has approved its cost/run envelope. Even a single user journey can invoke multiple model and search operations. Do not treat a successful `/healthz` as evidence that all seven discovery operations were exercised.

## 7. Troubleshooting and shutdown

```powershell
.\scripts\local-dev.ps1 logs -Service migrate
.\scripts\local-dev.ps1 logs -Service pii-runtime-dapr
.\scripts\local-dev.ps1 logs -Service pii-runtime
.\scripts\local-dev.ps1 status
.\scripts\local-dev.ps1 down
```

- Research absent: inspect `PIB_RESEARCH_CONFIGURATION`, `PIB_LIVE_SEARCH_ENABLED`, all provider keys, programme version and expiry, signed IAM and current source grants.
- HTTP 403: refresh only your own DEV SSO and role permissions; never bypass IAM.
- Budget/usage denial: preserve the run and ledger, reconcile unknown charges before any retry. No blind repeat of a dispatched operation.
- Provider refusal or schema mismatch: retain original evidence; no success claim.
- Dapr/migration failure: inspect named service logs. Do not edit canonical database/migration history.
- To refresh expired temporary AWS role credentials: `aws sso login --profile platform-dev-sso`, then `.\scripts\local-dev.ps1 restart-app`.
- `down` preserves volumes. **Never use `reset` on valuable DEV state**; it destroys this project's database/scheduler/config volumes.

## 8. Verification limits and review gates

This branch was authored remotely; no local Python, mypy, PostgreSQL, Dapr, browser, hosted CI or live provider calls have been executed as part of this change. Do **not** treat it as fully verified or merge without the accepted CI/independent-review gates. Execute:

```powershell
python scripts/verify.py fast
# on approved isolated TEST resources only:
python scripts/verify.py integration
# real DEV / actual providers only under separate approved financial envelope
```

Expected areas for independent review: correct provider-specific prices/usage, strict TLS/domain dispatch, identity/rights, neutral metadata, model/tool aggregate reservations, revocation/replay, complete preflight, and all-existing offline test compatibility.

**Source references:** `docs/onboarding/developer-setup.md`, `docs/development/local-docker-dev.md`, `docs/development/ci-execution-policy.md`, `docs/contracts/research-discovery-reuse-v0.1.md`, `src/pib/bootstrap/research.py`, `src/pib/adapters/research_tools/portfolio.py`.
