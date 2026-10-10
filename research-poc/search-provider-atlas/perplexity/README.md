# Perplexity Search capability verification workbench

Independent Windows PowerShell-friendly Python 3.11+ CLI, isolated from PII production.
The approved first tranche is **complete and sealed**. Read [REPORT.md](REPORT.md),
[plan.json](plan.json), [comparison.json](comparison.json) and the actual
[evidence bundles](evidence/). Eight real Search requests succeeded. No other paid
provider, Agent API, MCP tool, LLM, Embeddings, Orchestrator or Decisions call ran.
This branch/PR is separate from documentation PR #58.

## Reproduce offline verification

From the repository root, in PowerShell:

```powershell
Set-Location research-poc/search-provider-atlas/perplexity
py -3.11 -m pip install -r requirements-dev.txt
py -3.11 -m unittest discover -v
py -3.11 verify_evidence.py
py -3.11 workbench.py plan
py -3.11 workbench.py run standard     # dry run; no credential read or network
py -3.11 workbench.py budget
py -3.11 -m ruff check .
py -3.11 -m ruff format --check .
py -3.11 -m mypy --config-file mypy.ini .
```

Tests use fixtures only for engineering controls. The Node network-policy test
requires Node 24+; CI supplies it. REST transport uses Python's standard library;
response contract validation uses jsonschema. Public OpenAPI extraction uses PyYAML.
These dependencies stay in this POC's tooling; no production dependencies changed.

## Original capture commands

These document the executed procedure, **not authorization for additional spending**:

```powershell
python discovery.py                    # public documentation/package capture only
npm.cmd install --prefix .local/mcp --ignore-scripts --no-audit --no-fund `
    --save-exact @perplexity-ai/mcp-server@1.3.0
python mcp_catalog.py                  # local MCP SDK transport; fixture auth; sockets denied

# Key already exists in Windows HKCU\Environment as PERPLEXITY_API_KEY.
# The workbench reads HKCU directly, not process-level overrides or shell arguments.
$cases = @('standard', 'fast', 'multi-query', 'domain', 'date', 'recency',
           'language-location', 'limit')
foreach ($case in $cases) {
    python workbench.py run $case --execute
    if ($LASTEXITCODE -ne 0) { break }
}
python workbench.py seal
python verify_evidence.py
```

`discovery.py` preserves existing captured artifacts; it does not refresh them in
place. Fresh source snapshots have new retrieval dates/hashes and are not provider
execution evidence. The supplemental source inspection in REPORT.md describes the
Search SDK package/repository platform inventory and TypeScript aliases.

There is no arbitrary-query, arbitrary-endpoint, paid MCP, retry, reset, unseal,
second-tranche or budget-increase command. A new approval requires a separately
reviewed change preserving this ledger. A fresh clone seeds committed reservations
and the seal, so it cannot recreate the original searches.

## Durable cost and concurrency controls

Authorization identity: `perplexity-atlas-2026-10-10`. Aggregate ceiling **$0.30**;
first tranche **$0.15**. Published-tariff estimate **$0.032**; cumulative retained
exposure **$0.064**. All reservations remain held; successful results, rejections,
free credits, process crashes and presumed billing discounts cannot release them.
The remaining **$0.15** is not authorized for automatic execution.

The authority is `%LOCALAPPDATA%\PII-Research-Budgets\perplexity-atlas-2026-10-10\ledger.jsonl`,
shared by this user's checkouts/worktrees. The committed append-only
[ledger export](evidence/budget-ledger.jsonl) is a restart floor. Both ceilings apply
to cumulative reservations. Each paid request reserves twice its fixed successful
request tariff before dispatch. This is a conservative documented-tariff bound with
contingency, not a provider-enforced invoice cap or billing receipt.

An exclusive execution lock serializes dispatch and sealing; a separate exclusive
ledger lock guards append, admission and export. Each hash-chained event is flushed
and fsynced. Atomic export does not truncate the authoritative ledger. Stable
operation IDs and original request fingerprints block replay. Missing paid outcomes
and ambiguous responses fence further admission. Corrupt/partial/divergent ledgers,
missing/stale/modified pricing, unreviewed requests and undersized reservations fail
closed. Stale locks require investigation; none is automatically reclaimed.

No redirects, ambient proxies, or automatic HTTP retries are allowed. Only the fixed
synthetic Search basket can carry the real credential. Content/response size and
result-count checks fail closed. This is single-user local accounting; independent
machines or intentional removal of all ledger copies require separate coordination.

## Evidence and rights

The governing [Atlas protocol v0.2](https://github.com/suyog19/personalized-information-brief/blob/docs/atlas-parallel-discovery-20261010/docs/research/search-provider-atlas/evidence-preservation-protocol-v0.2.md)
was read directly from PR #54 without merging documentation branches. Each executed
REST bundle preserves the actual sanitized request, machine projection, original
wire hash, exact file hashes, provider ID, timing, ledger links and human-readable
source sequence. Source URLs, hosts, publication/updated dates and snippet lengths
are factual metadata; URL query strings/fragments are discarded. Titles/snippets are
represented by lengths and hashes because unrestricted third-party retention and
republication rights are unconfirmed. No raw Search response is written to disk.
No omitted content is reconstructed. No source page was independently inspected.

The separate Search Addendum does not automatically inherit other API ZDR/ownership
commitments. Only synthetic technical documentation and space-program queries were
submitted. No user personalization or personal data entered Search.

The local MCP catalog used the actual unmodified official package with in-memory
MCP SDK negotiation, fixture authentication and a socket deny policy. It proves
local tool/schema visibility only. Hosted API MCP and Docs MCP were not contacted;
their connection definitions were source-discovered. Two local bootstrap failures
are preserved. Windows newline hash corrections are appended in
[integrity-amendments.json](evidence/integrity-amendments.json); original artifacts,
manifests and ledger remain intact. REST readable files were written as exact bytes.

All retained schemas/evidence/source snapshots are indexed in
[artifact-index.json](artifact-index.json). Execution source snapshots identify the
code used for the paid tranche. Offline validation checks hashes, ledger and identity
links, source locators, redaction and the complete artifact inventory.
