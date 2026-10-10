# Parallel capability verification workbench

Independent Python 3.11+ standard-library CLI. No `pib` imports, vendor SDK installation, production changes, or shared Exa authority. Read [REPORT.md](REPORT.md) and [source-reference.md](source-reference.md).

The 2026-10-10 first tranche is **sealed**. Published tariff estimate: **$0.022**; permanent reservations: **$0.044**; actual billing unreconciled. First-tranche ceiling $0.15; overall authorization $0.50. The remaining $0.35 and unused first-tranche headroom are not available for automatic continuation.

From the repository root in Windows PowerShell:

```powershell
$poc = 'research-poc/search-provider-atlas/parallel'
python "$poc/workbench.py" plan
python "$poc/workbench.py" run fast                 # dry run
python "$poc/workbench.py" budget
python -m unittest discover -s $poc -v
python "$poc/verify_evidence.py"                    # read-only, offline
python "$poc/discovery.py"                          # public metadata; existing snapshots skipped
python "$poc/workbench.py" run fast --execute       # historical replay skips; no dispatch
```

Historical live commands, documented for audit (already reserved/sealed):

```powershell
python "$poc/workbench.py" discover search --execute-free
python "$poc/workbench.py" discover search --authenticated
python "$poc/workbench.py" discover task --authenticated  # initialize/catalog only
foreach ($case in @('turbo','fast','basic','advanced','objective','complementary',
                   'source-freshness','exclude-location','extract','image-fast')) {
    python "$poc/workbench.py" run $case --execute
    if ($LASTEXITCODE -ne 0) { throw 'Stopped; no automatic retry' }
}
python "$poc/workbench.py" seal
```

`credential()` reads `PARALLEL_API_KEY` directly from HKCU\Environment. No key output, process override, config copy, or credential persistence. REST uses x-api-key; hosted MCP uses Bearer on fixed Parallel HTTPS hosts. No redirects or automatic paid retries. No Task creation command or generic paid endpoint is exposed.

Budget authority: `%LOCALAPPDATA%\PII-Research-Budgets\parallel-atlas-2026-10-10\ledger.jsonl`, shared by worktrees/clones for this Windows user. Git's `evidence/budget-ledger.jsonl` is an immutable restart floor. An exclusive-create lock gates admissions; a crash can leave a stale lock and must be investigated manually. Reservations permanently consume their maxima, including dispatch ambiguity. Do not delete the authority, reset the ledger, remove seals, or change ceilings to resume. A future tranche requires explicit authorization and reviewed code.

Source outputs exist only in memory. `.local/` contains ignored public documentation snapshots, not raw provider page content. Git evidence is the exact synthetic input plus actual sanitized factual response projection: source URLs, IDs, counts, lengths, hashes, dates, metadata shapes, numeric usage where returned, and timestamps. It deliberately does not retain page prose, titles, images, or credentials. Raw-response hashes establish provenance but cannot reconstruct discarded bodies.

`execution-source/workbench.json` (base64 to preserve exact Windows source bytes) preserves the actual live client source; `execution-code.json` records its digest. Current Python differs only by string wrapping for lint. Public OpenAPI, SDK definitions, licenses, source manifests, operation inventory, requests, responses and budget events are covered by `artifact-index.json`. CI is offline on both Windows and Linux and has no provider credentials.

Current scope is internal research in this private repository. The customer-terms publication restriction is recorded in the source notes; no public results publication or wider distribution is authorized here.
