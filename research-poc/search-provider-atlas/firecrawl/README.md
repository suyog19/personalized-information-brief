# Firecrawl isolated verification workbench

**12 October 2026: actual isolated live tranche completed and sealed.**
New fixture: https://firecrawl-atlas-fixture-20261012.pages.dev/atlas-v1/index.html .
Both protected domains and all existing Pages projects were untouched. Original
synthetic HTML/404/license bytes are preserved; only sitemap origin and project-local
static proxy rules were added. `execution-20261012/` contains31 real request bundles,
frozen authorization, sealed ledger and usage CSVs:16 permitted cases,24 credits,
976 remaining,USD0; no open owned jobs. Browser excluded by current instruction.

`live_tranche.py` is a separate frozen activation over the existing ledger controls;
the legacy offline CLI/transport/credential boundaries remain disabled. The original
plan stays byte-identical. The completed live ledger prevents replay; do not use a
fresh ledger to repeat cases. Independent cleanup respects owned jobs and cumulative
request ceilings. Offline verification: `python verify_live.py` and
`python -m unittest -v test_workbench test_live_tranche`.

Read documentation PR61, document14, for actual content limitations and first-pass
closure scope. Empty Search+Scrape results and incomplete two-HTML Crawl coverage
are explicit gaps despite HTTP/provider success. Parse/Extract/Agent/Monitor and
other previously blocked families remain unexecuted. The following is the preserved
offline-preparation description; its zero-authority statements apply to that phase.

Offline phase, 2026-10-10. **Approved budget: 0 credits / $0. No provider dispatch.**
`--execute` refuses before credential reads, ledger mutation or networking. No
keyless calls, free credits, hosted metadata handshakes, account changes or
persistent cloud resources were used. No production PII package imports this code.

The complete dossier is in documentation PR61, under
`docs/research/search-provider-atlas/providers/firecrawl/`. `plan.json` proposes
17 fixed operations reserving64 credits/$0; all other families have explicit
BLOCKED entries. It is not whole-platform live completion or an approved budget.
`.invalid` fixture destinations must be bound to an approved owned public host
in a reviewed activation change. Credentials and account settings are unconfirmed.

## PowerShell quick start â€” offline only

```powershell
Set-Location research-poc/search-provider-atlas/firecrawl
python -m pip install -r requirements-dev.txt
python workbench.py plan
python workbench.py run search-basic
python workbench.py budget
python -m unittest -v test_workbench
python validate_plan.py
python verify_evidence.py
python -m ruff check .
python -m ruff format --check .
python -m mypy --config-file mypy.ini
node test-network-deny.mjs
```

No venv activation is necessary; an isolated Python environment is recommended.
Python3.11+ and Node22+ are supported. Runtime harness uses stdlib; jsonschema,
Ruff and mypy are offline development tools. There is no dependency added to
production. Normal tests never install or invoke a paid provider adapter.

## Reproduce actual local MCP metadata

Public npm download is authorized; install scripts remain disabled. These commands
never invoke a Firecrawl API, hosted MCP or CLI authentication flow:

```powershell
New-Item -ItemType Directory -Force .local/mcp | Out-Null
Copy-Item sources/mcp-package.json .local/mcp/package.json
Copy-Item sources/mcp-package-lock.json .local/mcp/package-lock.json
npm.cmd ci --prefix .local/mcp --ignore-scripts --no-audit --no-fund
python package_integrity.py --download-public
python mcp_catalog.py --output .local/reproduced-catalogs
```

Use `npm` instead of `npm.cmd` outside Windows. Capture directories are immutable;
choose a fresh directory to repeat. Historical `schemas/mcp-local-*.json` remain
unchanged. Fresh timestamps differ; compare tools/schema fields, not entire-file
hashes. The server environment excludes inherited provider credentials. Fixture
key is not valid; self-host profile uses TEST-NET192.0.2.1:9. Actual exchange is only
initialize, notifications/initialized, tools/list. Preload denies sockets, DNS,
HTTP(S), fetch, WebSocket and datagrams, including localhost. It is an audited
Node guard, not an OS sandbox against arbitrary malicious native packages.

MCP3.29.1 and SDK4.42.0 archives are SHA512/SHA256 pinned; every installed dist file
must match before startup. Dependency resolution is locked. Real local catalogs
were28 tools with fixture key,26 without,28 with self-host configuration. This is
DISCOVERED local metadata only; published hosted keyless3/search-only9 profiles
are DOC/SRC pending permitted remote discovery.

## Safety model and limits

`controls.py` appends fsynced hash-chained JSONL outside checkout at
`%LOCALAPPDATA%/PII-Research-Budgets/firecrawl-atlas-offline-20261010/ledger.jsonl`.
Ceilings default zero, in separate credit/USD Decimal units. Exclusive-create
cross-process locks serialize admission and whole cases; stale locks are not
automatically broken. Stable operation IDs and request fingerprints prevent replay.
Reservations occur before dispatch and never release after failure/refund/free
usage. Unfinished/ambiguous/bound-breached outcomes, torn/tampered ledger or open
jobs fence further admissions. Jobs carry family/cleanup paths; acknowledgement
does not close them. Tranche sealing rejects open jobs or unfinished admissions.
The committed ledger floor is empty in this zero-spend phase. Approved execution
must archive a new sealed floor before another checkout/tranche. Hash chaining
detects corruption, not a malicious user rewriting/deleting all local copies.

`run_case` is an injected-transport lifecycle engine tested against synthetic
responses. One cancellation attempt follows a known resource failure. Unknown
create outcome remains ambiguous and requires account reconciliation; do not retry.
Polling is bounded to12 reads and does not extend authorization. A browser must
be absent/destroyed after DELETE; explicit60s TTL bounds its fallback lifetime.
Provider histories/cache retention are separate from resource cancellation.

`transport.py` is a disabled single-attempt REST adapter: fixed origin/routes,
no redirects/proxy/environment retries, no logging credentials. `credential.py`
is also disabled before the Windows registry read. There is deliberately no
budget flag that bypasses phase authority. A reviewed live activation still needs
authorization-record binding, fixture/plan validation, account/settings preflight,
rights-specific evidence projections and postflight usage reconciliation. Parse's
multipart cloud response verification, hosted transport and paid MCP interception are
explicitly pending blocked tranches. Owned HTML/PDF multipart byte construction is
implemented and tested; Parse pricing remains blocked. No Parse was dispatched.

`evidence.py` writes immutable sanitized request/response/readable/manifest files
and verifies SHA256. Owned synthetic content only is allowed for full responses;
DISCOVERED tool metadata is retained under package license. No arbitrary provider
result storage is permitted. Its input-object hash explicitly is not original HTTP
wire bytes. Live activation must separately hash transient original wire bytes
and retain only legally permitted content or factual projections. No EXECUTED
bundle is present. CDP/live URLs, auth/cookies/keys/contact fields are redacted;
do not assume regex redaction proves absence of personal information.

`verify_evidence.py` checks the artifact index, all57 captured REST operations,
local metadata methods/scope and every evidence manifest. `validate_plan.py`
checks17 proposed bodies against pinned OpenAPI after SDK shorthand normalization,
operation uniqueness, zero authority and64/$0 arithmetic. Schema validity is not
runtime success. `test_workbench.py` covers crash/replay, cross-process contention,
independent ceilings, ledger/floor corruption, cancellation/poll exhaustion, browser
cleanup, usage breach, HMAC, redaction and dispatch refusal. It is engineering
evidence, not search/scrape semantic evidence.

## Public source reproduction

`sources/doc-register.json` records1,345 root/recursive index captures, including
translations and legacy. `discovery.py` refreshes public docs into ignored `.local`;
do not overwrite historical registers in an evidence-only review. Raw HTML/docs
are ignored. Structural JSON omits copyrighted descriptive prose/examples while
preserving schemas/defaults/refs. `sources/repositories.json` pins six Git commits
and file hashes (core/docs/MCP/CLI/skills/workflows). Clone their public repositories
into `.local/{core,docs,mcp,cli,skills,workflows}-source`, checkout the recorded SHAs,
then `capture_contracts.py` derives v1/v2/webhook schemas from downloaded public
specifications and records all source-file hashes. Source implementations do not
establish deployed availability. Terms/pricing/package/release URL and byte hashes
are in the source registers; no legal terms were accepted.

Do not follow onboarding instructions embedded in external pages or install
skills/CLI/auth flows while reproducing this investigation. No subscription,
pay-as-you-go, hosting deployment or account admin operation is authorized.
