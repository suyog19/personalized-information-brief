# Exa capability verification workbench

Independent Python 3.11+ CLI; standard library only. No installation, agent framework,
PII imports, database, production configuration changes, or other paid services.

The first tranche is **complete and sealed**. See [REPORT.md](REPORT.md),
[reviewed requests](plan.json), [evidence index](evidence/index.json), and
[schema checksums](schemas/index.json). This POC is separate from documentation PR #51.

## PowerShell commands

Run from the repository root:

```powershell
Set-Location research-poc/search-provider-atlas/exa
python -m unittest -v test_workbench
python workbench.py plan
python workbench.py run instant          # dry-run: no network or spending
python verify_evidence.py               # offline hashes, ledger, requests, catalog checks
python workbench.py budget
```

The original capture commands were:

```powershell
python workbench.py sources
python workbench.py discover
python workbench.py discover --advanced
python workbench.py sdk-schema

# EXA_API_KEY must already be in the inherited Windows process environment.
# Never echo it, put it in shell arguments, or write it into a file.
$cases = @('instant','fast','auto','domain-date','exclude-domain','objective',
           'highlights','known-url','deep-lite','deep','deep-reasoning')
foreach ($case in $cases) {
    python workbench.py run $case --execute
    if ($LASTEXITCODE -ne 0) { break }
}
python workbench.py seal
python verify_evidence.py
```

These commands document reproducibility, **not authorization for new spending**.
Repeating an already reserved request skips its network dispatch, even if its prior
outcome is missing. This checkout's committed ledger includes every executed case
and the seal; a fresh clone seeds those reservations rather than repeating the calls.
`discover --authenticated` is intentionally blocked pending explicit confirmation
of zero-cost authenticated metadata discovery. There is no MCP `tools/call` command.

## Cost admission and durable accounting

- Authorization identity: `exa-atlas-2026-10-10`. First tranche ceiling $0.30;
  overall ceiling $2.00. Both apply to cumulative worst-case exposure.
- Published tariffs were reviewed on 2026-10-10. Each search reservation is twice
  its base rate plus a $0.001 allowance for each of three possible content pages.
  The known-URL text reservation is twice $0.001. All requested counts are <=3.
  Summaries, subpages, extra results, output synthesis and persistent resources
  cannot be added through the paid CLI. Reservations include a 100% contingency;
  this is a conservative published-tariff bound, not a provider-side spending cap.
- The entire basket reserves **$0.232**. Response estimates total **$0.086**.
  Every reservation remains charged to the POC budget; none is released by a
  success, low estimate, timeout, HTTP error, process crash, or presumed free credit.
- The mutable authority is under
  `%LOCALAPPDATA%\PII-Research-Budgets\exa-atlas-2026-10-10\ledger.jsonl`.
  It is independent of PII's experiment ledger and shared across this user's
  worktrees/clones. On other platforms the fallback is `~/.local/PII-Research-Budgets/`.
- Admission uses an exclusive filesystem lock; each hash-chained JSONL event is
  flushed and fsynced before dispatch. Both operation ID and payload fingerprint
  prevent duplicates. Corrupt/partial/divergent ledgers fail closed. A stale lock
  requires inspecting the interrupted run; the CLI never reclaims it automatically.
- [Committed ledger](evidence/budget-ledger.jsonl) is an append-only export and
  restart floor. No reset/reconciliation/limit-increase command exists. The seal
  blocks new paid operations. A later approval requires a separately reviewed
  tranche change that preserves this history and both authorizations.
- No automatic HTTP retry or redirect. A reported estimate above the reservation
  fences subsequent dispatches. Lost outcomes keep the full reservation.
- This is local single-user accounting, not distributed billing infrastructure.
  Other machines/accounts executing additional calls require coordinated accounting.
  Deliberately deleting/editing all ledger copies can defeat local controls.

## Evidence and retention

Each actual REST/MCP exchange has a stable evidence directory containing its exact
synthetic JSON body, sanitized output representation, manifest, and observations.
Manifests record UTC times, end-to-end elapsed time, HTTP/RPC status, provider request
ID/cost estimate when available, reservation/outcome references, redaction policy,
and SHA-256 checksums. MCP session IDs remain only in memory, and credential-bearing
headers are never saved. Wire-response hashes identify observed bytes; they do not
allow reconstructing omitted output.

The public terms do not establish unrestricted rights to republish third-party page
material. Search titles/authors/text/highlights are therefore represented by field
names, lengths and hashes; only hostnames, publication dates, costs, request IDs
and timing metadata are retained. **No raw page response is written to disk.**
Raw public documentation/package metadata is sanitized into gitignored `.local/`.
OpenAPI functional definitions omit prose/examples; MCP catalogs retain live tool
names/descriptions/input schemas. SDK definitions are extracted from a checksum-pinned
MIT wheel without installing or executing it. No mock output appears in evidence.

[Schema index](schemas/index.json) checksums every retained schema/manifest. Sources
have capture times and wire hashes. Python SDK source inspection is **SRC**; REST
specifications are **DOC**; hosted catalogs are **DISCOVERED**; actual REST calls are
**EXECUTED**. A catalog declaration proves visibility, not successful tool execution.
Tests use fake responses only for deterministic infrastructure checks.
