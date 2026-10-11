# Microsoft Atlas offline workbench

Independent research POC for [draft dossier PR #65](https://github.com/suyog19/personalized-information-brief/pull/65), branched from main. No production PII imports or package changes. No provider transport, credentials, Azure SDK, Azure CLI, MCP server, subscription, permissions, billing activation or provisioning path exists. `dispatch_provider()` always raises.

**Authorized spend and actual provider exposure: USD 0.** The USD 25 retained ceiling is a proposed future admission envelope simulated locally, not permission to spend or a guaranteed maximum Azure bill. Unknown server fan-out, tariffs and failed cleanup remain blockers. No new M365 license, Fabric capacity, Work IQ credits or deep-research execution is included.

From this directory:

```text
python -m pip install -r requirements-dev.txt
python contracts.py
python -m unittest discover -v
python -m ruff check .
python -m ruff format --check .
python -m mypy --config-file mypy.ini .
```

Package installation is ordinary public development tooling; test execution and contract verification are network-denied. Unit tests patch socket construction, connection and urllib dispatch, including in multiprocessing workers. Static implementation-import checks exclude HTTP/SDK/subprocess transports. These checks are not a host firewall or proof against arbitrary malicious code.

Eight authored, synthetic fixture requests cover lexical/vector/hybrid/semantic Search, stable/preview retrieval, Graph Search and Copilot Retrieval. Synthetic response examples test the documented MCP/REST projection difference and optional Copilot scores. They were **never sent or observed** and are not semantic quality or EXECUTED evidence. The Graph/Copilot validator intentionally accepts a narrow synthetic basket and a single reviewed Path filter; it is not a general KQL compiler. Invalid/unreviewed KQL is rejected locally because provider docs say malformed KQL can execute without scope.

Two verbatim OpenAPI definition subsets preserve transitive references from official Azure REST source commit `65eb9311d304dcf9874d05fdec39ea65baae8db8`, with upstream MIT license. Integrity hashes cover both subsets and the fixture file. JSON Schema checks cover captured structural constraints; Swagger discriminator/service semantics need separate explicit policy and real acceptance evidence. Full source contracts and examples remain in PR #65.

The durable simulation ledger uses integer micro-USD, exclusive cross-process locks, fsync, hash chains, a retained history floor, pre-operation reservations, exact idempotency fingerprints, no refund on failure, unfinished/ambiguous/bound-breach fences, and sealing. Locks never clear automatically. Budget history is outside the repository during tests (temporary directories only). A crash between ledger and history-floor writes can leave an older floor; unmatched operations still fence new dispatch. This is not a hostile-admin tamper-proof database.

Resource simulations accept only `offline:` IDs, require an owned reserved lease before creation, prohibit lease reuse, fence expiry and creation/deletion ambiguity, and require deletion_pending before deleted. Cleanup remains possible after a fence and holds are retained. No local flag can promote simulation into cloud execution. A future live adapter, exact resource ownership/lease manifest, same-day rates, rights disposition, cleanup identity and separately approved account scope would require a new reviewed change.

32 deterministic tests verify contracts, provenance distinction, idempotency, recovery, ambiguity, concurrent processes, tamper/rollback/partial records, stale locks, owned resource lifecycle and cleanup. Linux/Windows CI repeats the isolated checks with no provider secrets.
