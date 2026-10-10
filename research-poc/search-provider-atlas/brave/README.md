# Brave Search capability workbench

Independent Python 3.11+ standard-library CLI. Local official MCP subprocess uses
Node 24 and npm package @brave/brave-search-mcp-server **2.1.4**. No PII imports or
production dependencies. Read [REPORT.md](REPORT.md) and
[source-reference.md](source-reference.md) for findings, evidence classes and limits.

**The first tranche is sealed.** $0.1120 exposure is permanently retained against
the $0.15 ceiling; overall Brave authorization is $0.30. Published-rate estimate
for successful requests is $0.0500; invoice cost is unverified. The remaining
$0.15 and unused first-tranche headroom are unavailable for automatic continuation.

From the repository root in PowerShell:

```powershell
$poc = 'research-poc/search-provider-atlas/brave'
python "$poc/workbench.py" plan
python "$poc/workbench.py" run web                    # dry run
python "$poc/workbench.py" mcp web                    # dry run
python "$poc/workbench.py" budget
python -m unittest discover -s $poc -v                # offline, fake fetch only
python "$poc/verify_evidence.py"                      # read-only, offline
python "$poc/verify_evidence.py" --credential-check   # HKCU comparison in memory
python -m ruff check $poc
python -m ruff format --check $poc
python -m mypy --config-file "$poc/mypy.ini" $poc
```

Independent tooling can be installed in a separate ignored venv:

```powershell
python -m venv "$poc/.venv"
& "$poc/.venv/Scripts/python.exe" -m pip install -r "$poc/requirements-dev.txt"
```

Historical commands below are for audit, **not instructions to reopen spending**.
Requests already executed or reserved are blocked on replay; new identities are
blocked by the durable seal. Don't delete locks/ledger/floors, change ceilings,
rename operations or remove seals to obtain another execution.

```powershell
python "$poc/discovery.py"  # public specifications only; snapshots skip when present
npm install --prefix "$poc/.local/mcp" --ignore-scripts --no-audit --no-fund --save-exact '@brave/brave-search-mcp-server@2.1.4'
python "$poc/workbench.py" mcp catalog --execute
foreach ($case in @('web','web-filtered','web-freshness','goggles','llm-get','llm-post',
                   'news','images','videos','places','suggest','spellcheck')) {
    python "$poc/workbench.py" run $case --execute
    if ($LASTEXITCODE -ne 0) { throw 'Stopped; no retry' }
    Start-Sleep -Milliseconds 1200
}
python "$poc/workbench.py" mcp web --execute
python "$poc/workbench.py" seal
```

Discovery references are replayable, but the reviewed upstream source snapshots
must be fetched at the exact commits in schemas/mcp-source-audit.json and
schemas/skills-inventory.json to inspect them again. The installation manifest
was generated **before** the first MCP execution. Don't generate a new pin to
bypass an integrity failure. The changed external policy is an offline correction
and intentionally differs from that original pin. The sealed workbench is an
audit/reproduction artifact; future live investigation needs new reviewed authority.

Budget authority is shared across this Windows user's clones/worktrees at
`%LOCALAPPDATA%\PII-Research-Budgets\brave-atlas-2026-10-10\ledger.jsonl`.
Git evidence/budget-ledger.jsonl is a restart floor. Exclusive-create admission
and execution locks reject concurrency, and a crash leaves a lock for manual
investigation. Reservations precede dispatch and retain exposure through crashes,
timeouts, provider errors and local MCP rejection. There are no paid retries.

HKCU BRAVE_SEARCH_API_KEY is read directly; process-level overrides are ignored.
REST uses fixed Brave HTTPS hosts and denies redirects. The MCP subprocess gets
a minimal environment and BRAVE_API_KEY mapping; catalog fetches are disabled.
The original paid MCP policy allowed one exact Web GET, but failed closed when
upstream schema defaults changed the URL. No public HTTP MCP server was started.

Actual response content exists in memory only. Standard terms restrict result
storage and no account-specific exception was established. Each execution has
response-readable.md plus investigator notes describing factual structure,
differences, error codes and limitations. Titles, returned URLs and excerpts are
omitted; none are invented or recovered from hashes. `.local/` is gitignored and
contains public documentation, MIT source, fixture probes and local npm files,
never raw search responses or saved credentials.

Engineering dependency decision: the official npm server is necessary to capture
the actual official MCP protocol/catalog. HTTP requests alone cannot establish
STDIO tool discovery. Its 97 installed packages are isolated in ignored storage;
the committed dependency lock pins that experiment. Operational cost is local
Node/npm disk/process overhead, with no service or production deployment. It is
replaceable independently of the stdlib REST workbench. No vendor SDK dependency
was added to PII. Ruff/mypy are independent test tools only.
