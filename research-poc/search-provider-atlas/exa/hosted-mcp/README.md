# Hosted MCP experiment: PowerShell reproduction

Run from the repository root. Python uses only the standard library for this POC.
No local MCP server, SDK or agent framework is required.

```powershell
Set-Location research-poc/search-provider-atlas/exa
python -m unittest -v test_workbench test_hosted_mcp test_hosted_session
python verify_hosted.py
python hosted_mcp.py budget
```

`verify_hosted.py` is offline/read-only. Do not run the original
`verify_evidence.py` script entrypoint to regenerate historical evidence; the new
verifier invokes its read-only function. Never reset the authoritative ledger.

The actual execution used:

```powershell
python hosted_mcp.py prepare
python hosted_session.py
```

These are **historical reproduction commands, not permission for another basket**.
The session reserved the entire $0.15 hold, then performed authenticated default
and explicit-selector discovery and one attempt each of A/B/C. Both tranches are
now sealed. Repeating `hosted_session.py` skips the reserved basket before any
network call, including after a crash or incomplete capture. Credentials must
already exist as `EXA_API_KEY` in the Windows process environment; never print them.
Changing arguments does not bypass the fixed session operation identity.

The original `hosted_mcp.py discover` is a strict cost-bound audit and remains
blocked. The explicitly accepted unknown-charge exception lives in
`risk-acceptance.json` and authorizes the fixed `hosted_session.py` basket only.
It does not establish a provider maximum. New sessions require separately reviewed
authorization and code; neither the old seal nor this seal has a reset command.

```powershell
# Repository-level offline checks, from repository root
.venv/Scripts/python.exe -m ruff check .
.venv/Scripts/python.exe -m ruff format --check .
.venv/Scripts/python.exe -m mypy
.venv/Scripts/python.exe -m pytest tests/unit
```

Raw third-party responses were memory-only; retained projections preserve shapes,
lengths, hashes, source hosts, protocol facts and available provider metadata.
Full public documentation and execution-time source copies live in ignored `.local/`.
See [REPORT.md](REPORT.md) for the numeric usage capture gap and financial limitations.
