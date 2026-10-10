# Tavily isolated offline verification workbench

## Current campaign status (supersedes historical authority below)

The owner authorized 249 existing credits / USD0. The separate immutable
`campaign/consolidated-20261010-v1/activation.json` pinned the original 19 paid
cases, original plan and new transport code. Nine eligible Search calls actually
executed: eight REST and one pinned local MCP. All returned HTTP200. REST reported
10 credits; the refreshed account counter changed10 to21 (11 credits total),
leaving979. Permanent exposure11, cash0, no open jobs, ledger sealed.

The new public CC0 fixture repository exists, but GitHub Pages inherits the
account custom domain: the default github.io URL returns301 to suyogjoshi.com.
No redirect was followed or DNS/production configuration changed. The eight
fixture-dependent Core cases and two Research cases were NOT_DISPATCHED.
Research retention/work-duration/entitlement gates and stream task-ID recovery
remain unresolved. This campaign is closed; full provider closure is incomplete.

See [campaign observations](campaign/consolidated-20261010-v1/observations.md).
The default historical CLI remains disabled. Explicit campaign execution requires
the separately hashed activation, eligible case, fresh account check and durable
reservation; its sealed ledger now rejects every further dispatch. There is no
automatic continuation or credit reuse. `verify_evidence.py`'s zero-execution count
describes the historical offline record; `verify_campaign.py` verifies actual calls.

```powershell
python verify_campaign.py
python -m unittest -v test_workbench test_recovery test_campaign
python -m mypy --config-file mypy.ini
```

The older sections below preserve the original preparation context.

2026-10-10. **Authority: zero credits / USD0.** No provider dispatch, authenticated
read, keyless quota, hosted/documentation MCP handshake, research creation, feedback,
account setting or other-provider allocation was used. The user's Windows user-level
TAVILY_API_KEY confirmation is recorded; its value is not read or validated here.

Documentation PR63 contains the full provider dossier. This separate branch/PR contains
offline controls, pinned schemas/releases/catalogs, exact prepared requests, original
CC0 fixtures and reproducible checks. No production PII package imports this code.

`plan.json` has22 proposed/gated operations,12 blocked families and249-credit/$0
combined proposal: first29-credit core tranche, separate220-credit Research tranche.
PAYGO equivalent $1.992 is **not** spending authority. Cash-free execution requires
existing sufficient free/prepaid credits and verified no incremental cash/PAYGO charge.
Research retention/recovery, fixture accessibility, account tariff/entitlements,
performance-disclosure permission and paid-MCP interception are still gates.

## PowerShell quick start

```powershell
Set-Location research-poc/search-provider-atlas/tavily
python -m pip install -r requirements-dev.txt
python workbench.py plan
python workbench.py inspect search-basic
python workbench.py budget
python validate_plan.py
python verify_evidence.py
python -m unittest -v test_workbench
python -m ruff check .
python -m ruff format --check .
python -m mypy --config-file mypy.ini
node test-network-deny.mjs
```

Python3.11+ and Node22+; no venv activation required. `python workbench.py execute`
always rejects before credential reads, ledger mutation or network access. There is
no flag, budget number or environment variable that enables it. Default inspection
does not call a provider. Installing the development tools downloads public packages
only; runtime controls use the standard library. No new production dependency.

## Reproduce actual local metadata

```powershell
New-Item -ItemType Directory -Force .local/mcp | Out-Null
Copy-Item sources/mcp-package.json .local/mcp/package.json
Copy-Item sources/mcp-package-lock.json .local/mcp/package-lock.json
npm.cmd ci --prefix .local/mcp --ignore-scripts --no-audit --no-fund
python package_integrity.py --download-public
python mcp_catalog.py --output .local/reproduced-catalogs
```

Use `npm` outside Windows. Release tavily-mcp0.2.22 and dependency resolution are
pinned; archive SHA256/SHA512 and every published build file are verified. Child
environment allowlists system paths only; empty dotenv working directory; fixture
or absent credential. Node preload denies sockets/DNS/TLS/HTTP(S)/fetch/WebSocket/
datagrams with no loopback exception. It is a JavaScript guard for audited pinned
code, not an OS security sandbox. Only initialize, initialized notification and
tools/list are sent; tools/call is absent. Output directories cannot overwrite old
captures. Reproduction compares complete tool catalogs, not changing timestamps.

The actual catalogs negotiate2025-03-26, identify tavily-mcp0.2.22 and expose five
tools in both profiles. No outputSchema/annotations. A listed Research/Crawl/Map
tool does not establish keyless support. Hosted catalogs remain DOC, not DISCOVERED.

## Financial and lifecycle controls

Append-only, fsynced, hash-chained JSONL defaults outside checkout at
`%LOCALAPPDATA%/PII-Research-Budgets/tavily-atlas-offline-20261010/ledger.jsonl`.
Credit/USD ceilings independently default0; reservations are permanent even on errors,
zero usage or claimed refunds. Exclusive-create cross-process locks serialize the
whole case and admission; no automatic stale-lock breaking. Stable operation ID and
full-case hash include body, reservation and policy. Replay, unfinished dispatch,
ambiguous outcome, torn/tampered/divergent floor, bound breach or open task fences
new work. Seal rejects unresolved/ambiguous/breached cases and prevents further writes.
Committed ledger floor is empty for zero-spend preparation. Hashes detect corruption;
they cannot stop a malicious user rewriting/deleting every local ledger copy.

`run_synthetic` is an injected deterministic test seam, not the CLI transport. It
registers Research request_id before bounded polling, marks terminal execution
separately from retained-state deletion, and leaves timed-out jobs unresolved.
No cancellation/delete endpoint is invented. Stream recovery is explicitly blocked:
documentation does not prove event ID is durable task ID. No SDK/CLI/Toolkit retry,
MCP stream fallback or autonomous agent is used for execution preparation.

Future live activation requires a reviewed change binding explicit authorization
to immutable plan hash, account preflight, one-attempt fixed-origin no-redirect
transport, Windows registry credential reader, paid-MCP outbound interception,
HTTP/SSE limits and job identity handling, rights-specific projection and usage
reconciliation. These are explicit remaining live activation work, not secretly
enabled transports. Approval alone does not alter this hard-disabled checkout.

## Evidence and public sources

`schemas/rest-contracts.json` preserves ten main operations; Enterprise page specs
add three separate-origin key operations. Descriptions/examples/code samples omitted;
schema quirks/defaults/refs are retained. `research-stream-fields.json` is a prose
field register, not an invented executable SSE schema. Python AST signatures and
MIT JS declarations preserve release functional interfaces; JS license is included.
Public page register116 attempts,115 successes, trust portal403; six immutable repo
commits/file hashes,40-repo organization portfolio, five pinned package artifacts.
All capability/implementation claims are DOC/SRC until observed.

```powershell
python discovery.py --reproduce-public
python capture_contracts.py
```

Public refresh writes ignored storage without changing historical hashes. Dynamic
pages may drift. `capture_contracts.py` verifies frozen source hash before deriving
the main structural contract into ignored storage; Enterprise YAML projection is
already frozen and source-linked. Clone recorded public repository SHAs separately
to compare source file hashes. Raw documentation/legal text and archives are ignored.
No onboarding instructions embedded in fetched pages are executed.

`evidence.py` can write immutable sanitized factual request/response/readable/manifest
bundles; received wire bytes are hashed transiently and not retained. Source URL/title/
date/order/ID/score/usage facts remain human-readable, with content/generated report/
image bytes omitted. URL queries/fragments and credentials are removed and transformations
declared. Rights clearance is still required even for public performance facts. Full
third-party response storage is disabled. Human PII review remains necessary; regex
redaction is not proof of privacy. No EXECUTED bundle exists. Test bundles are temporary
and explicitly SYNTHETIC; local MCP captures are DISCOVERED only.

Fixtures require an approved owned HTTPS origin with certificate/accessibility/robots/
rights/graph-size/hash checks. The plan uses `tavily-fixture.invalid`; no Firecrawl
origin is reused and nothing is deployed. Missing page must return a controlled404.

Do not merge or dispatch automatically. Approved live evidence and billing reconciliation
must precede final execution matrix and provider closure. Microsoft/Google remain out of scope.

## Approved Core tranche: pre-dispatch safety stop

User authorized up to 29 existing credits / USD0, as recorded in PR63 document11.
Actual read-only billing inspection found PAYGO enabled, Set limit off and an
unlimited PAYGO allowance. Displayed account usage is 10/1500; key/account binding
is unverified. The cash gate failed before dispatch. Fixture .invalid and disabled
live transport/MCP interception remain additional gates. No settings changed.

[Preflight record](evidence/TVL-CORE1-PREFLIGHT-STOP/preflight.json),
[17 individual operation statuses](evidence/TVL-CORE1-PREFLIGHT-STOP/operations.json),
[readable observations](evidence/TVL-CORE1-PREFLIGHT-STOP/observations.md) and
[sealed ledger snapshot](evidence/TVL-CORE1-PREFLIGHT-STOP/ledger.jsonl) preserve the
actual safety stop. Zero basket requests, zero holds, zero estimated executed costs;
actual account debit not independently measured. No new transport, tests or scope
were introduced. Historical proposed plan/zero-authority offline phase remain frozen;
current approval is separate and cannot bypass account/fixture/transport gates.
The primary persistent ledger is now sealed. Do not reopen/rewrite this tranche.
Research remains unauthorized. Validation and head-specific CI are in the PR body.

## Offline recovery after sealed first tranche

[Owner billing steps](recovery/account-actions.md) distinguish disablement from an
unproven zero/soft limit. No billing/API/account requests or changes made; public
billing documentation only. Six direct hosting readiness GETs use strict TLS and
no redirects; all fail certificate hostname validation. Read-only GitHub/local
source inspection shows original CC0 two-page fixture graph, no external links,
missing robots file in published root and no Tavily calibration/table/path match.
Permission to reuse is absent; no origin binding, deployment or DNS change.

[Fresh immutable proposal](recovery/activation-core2.json),
[per-case disposition](recovery/case-disposition.json) and
[recovery integrity manifest](recovery/manifest.json) preserve exact original Core
cases and sealed history. New persistent empty ledger at
%LOCALAPPDATA%/PII-Research-Budgets/tavily-core-recovery-20261010-v1/ledger.jsonl
has0-credit/USD0 ceilings and no authority, holds or execution. Original plan,
five first-tranche evidence files and persistent sealed ledger remain unchanged.

Recommended next candidate: eight Search plus MCP Search =11 credits/USD0,
conditionally after account/rights/new authorization and reviewed live adapter.
Remaining three Extract, two Map, two Crawl and MCP Extract =18 credits/USD0
stay fixture-blocked. No case can dispatch now. Full original Core remains29;
Research and extra tests excluded. Host/path binding needs a superseding immutable
record and explicit reuse/publication permission, not edits to this frozen proposal.

Offline REST checks exercise actual serialization with an injected connection and
socket denial: hold before connection, strict TLS context, fixed443 origin/POST,
30s timeout,1MiB response cap, no retry/redirect/fallback, retained holds/ambiguity
for HTTP failures, timeout, oversized/malformed responses. No real HTTPS connection
or credential reader is wired in. Pinned actual MCP0.2.22 runs with network denial
and synthetic Axios adapter: Search/Extract success/429/500/timeout each1 attempt;
Advanced default override denied. Adapter enforces exact plan body/route and removes
legacy body API key, keeps Bearer, forces no proxy/redirects and30s. This demonstrates
an OFFLINE boundary, not a functioning paid adapter or provider execution. Future
live response reconciliation and artifact rights still need activation review.

```powershell
python recovery.py
python -m unittest -v test_workbench test_recovery
python mcp_interception.py
python verify_evidence.py
python -m ruff check .
python -m ruff format --check .
python -m mypy --config-file mypy.ini
```

No provider dispatch, real credential read, account change, purchase or PII change.
No new authority requested through CLI; workbench execute remains hard-disabled.

## Search11 account verification and exact activation draft

[Search11 activation record](activation/search11-20261010-v1/activation.json)
records refreshed PAYGO Disabled/both controls off, Auto upgrade off and990
existing Free credits. Exact local environment/dashboard key equality is verified
without returning or storing the key. Original sealed evidence stays unchanged.
Fresh separate Search11 ledger/floor is empty with zero authority. Nine exact Search
operations total11 proposed credits/USD0. No fixture-dependent or Research case.

Approval, reviewed live REST/MCP adapter activation and public disclosure/output
rights remain blockers. Offline tests/interception pass; current CLI is still disabled
and the adapter is synthetic. Cash assessment is scoped to the observed Free account,
with no enabled overflow/upgrade path; recheck at activation. No provider API dispatch,
account/billing write, purchase or production change. Details and limitations are in
[readable observations](activation/search11-20261010-v1/observations.md).

## Isolated Cloudflare Pages proposal

[Exact publication proposal](hosting/cloudflare-pages-v1/APPROVAL.md) and seven
allowlisted CC0 assets are prepared. No Cloudflare project or deployment is created.
Read-only account inspection: Free current plan, one existing project, proposed
name accepted on the Pages Direct Upload form. Publication awaits explicit approval.

Run `python fixture_pages.py offline` and `python -m unittest test_fixture_pages`.
Reproduce the upload ZIP with `python fixture_pages.py package --output <new.zip>`.
Public verification requires a separate approved deployment receipt; no provider
dispatch is implemented by this helper. The eight remaining exact Core cases total
18 credits; historical Search evidence and its permanent 11-credit exposure remain
unchanged. Research retains its separate cost/ownership/recovery/retention blockers.

## Verified Pages deployment and sealed remaining Core campaign

The approved fixture is live at https://tavily-atlas-fixture-20261010.pages.dev/atlas/.
Deployment/13 public readiness observations are preserved under
`hosting/cloudflare-pages-deployment-20261010-v1`. Existing infrastructure is unchanged.

Eight remaining Core requests each ran once and returned HTTP 200. Basic and multi
Extract plus guarded MCP Extract returned owned content; advanced Extract reported
a fetch failure, and both Map/Crawl variants returned empty results. They are
executed evidence with explicit failure/inconclusive limits, not positive graph tests.
The new 18-credit ledger is sealed, with aggregate retained exposure 29/USD0.
Displayed usage changed 21 to22 (one displayed credit), with978 remaining; this is
not an individual debit/fractional-billing audit. No held credits are released.

Read-only verification: `python verify_core_remaining.py`; evidence and exact
activation: `campaign/core18-pages-20261010-v1`. `core_remaining.py` and the MCP
bridge use a fixed fresh ledger, exact cases, immutable pins, strict TLS and one
provider POST per operation. The sealed ledger prevents replay. Default workbench
remains disabled. Neither Research task was created; contract/recovery blockers
remain in document19. Historical Search and sealed stop evidence are unchanged.

## Read-only Core anomaly and Research contract follow-up

Run `python analyze_core.py` and `python -m unittest test_analyze_core` to reproduce
the historical functional classifications, exact REST/MCP input differences and
local graph/filter/robots analysis. No network, credential read or ledger write.
The follow-up capsule is `followup/core-research-review-20261010-v1`.
Its manifest pins the review, original Research cases and a **zero-authority**
three-credit diagnostic proposal with an empty ledger floor. It grants no dispatch.

HTTP 200 with failed URLs is extraction failure; empty Map/Crawl is inconclusive.
Documented batched usage explains why zero reported usage cannot establish free
execution. The one-credit displayed delta agrees with the REST usage sum, but
per-request debit/carry attribution remains unverified. All 29 Core holds persist.
Research mini's published 110-credit maximum and known-ID polling are documented;
account applicability, finite provider work, task ownership/retained state and
streaming recovery still prevent creation. No Research evidence is simulated.
