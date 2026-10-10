# Closure source records, 2026-10-10

This directory appends public source discovery to the dossier; it does not replace PR #59 evidence. [sources.json](sources.json) records unauthenticated documentation GETs, timestamps, response byte hashes and functional specification hashes. Initial incorrect retrieve/cancel documentation URLs returned 404; corrected `agent-get` and `agent-cancel-post` URLs succeeded. These are documentation lookup outcomes, not API rejections. No provider API/MCP request was made.

Functional OpenAPI JSON preserves machine constraints/references and omits prose, summaries and examples. Full public documentation bytes are locally gitignored; hashes pin observed bytes but do not make unavailable text reconstructible. These files are DOC evidence, not independently executed endpoint evidence. Legal review is linked in document 11 and the preserved PR #59 legal manifests; terms bodies are not copied here.

[releases.json](releases.json) rechecks current published releases and GitHub revisions. MCP 1.3.0, Python 0.43.8, TypeScript 0.38.8, Search SDK 0.2.0 and the three previously inspected repository heads were unchanged. Their inspected definitions remain in [POC schemas](../../../../../../research-poc/search-provider-atlas/perplexity/schemas/). [cli-source.json](cli-source.json) additionally pins CLI v0.2.3 repository/installer discovery; no binary was installed or executed. The public CLI tree contains distributed binaries, so no claim of inspected retrieval internals is made.

## Verification and reproduction

From the repository root in Windows PowerShell, these commands are read-only, offline and do not read the API key:

```powershell
.venv/Scripts/python.exe docs/research/search-provider-atlas/providers/perplexity/closure-20261010/verify_sources.py
.venv/Scripts/python.exe research-poc/search-provider-atlas/perplexity/verify_evidence.py
git diff origin/main -- research-poc/
```

The first checks the committed append-only snapshot's hashes, functional definitions and evidence labels. The second validates historical execution artifacts and sealed ledger. The third must remain empty before merge. Refetching a URL later may return different source bytes; a mismatch is drift, not permission to overwrite this snapshot or earlier evidence.

## Closure boundary

Additional provider spend/exposure: **$0 / $0**. Retained exposure remains **$0.064**, published-tariff estimate **$0.032**; initial tranche sealed, aggregate authorization $0.30, second allocation $0.15 untouched and unauthorized for automatic execution. No authenticated hosted metadata discovery met the zero-charge evidence gate. There are no new request/response execution bundles because no new provider operation ran. Exact remaining gaps and the non-dispatchable research design are recorded in documents 09–12.
