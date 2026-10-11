# Microsoft Atlas isolated workbench

The authorized live lifecycle attempt is recorded in [dossier PR #65](https://github.com/suyog19/personalized-information-brief/pull/65). Free service PUT returned 201 in Japan East; the initial adapter wrongly rejected the returned region display label `Japan East` and immediately deleted the service (DELETE 200, GET 404). After explicit user approval for one additional Free-only lifecycle, the corrected adapter received `400 ServiceNameUnavailable`; cleanup returned DELETE 204 and GET 404. A scoped resource-group inventory returned zero resources. Neither run reached indexing or Search/retrieval. No Basic or paid dependency ran. Nominal Search cost is US$0; post-cleanup account billing observations stay private, with invoice posting unverified. One empty, unbilled owned group remains.

`live_execution.py` is a separate explicitly invoked adapter, not a switch on `dispatch_provider()`. It uses a private authorization/binding outside Git, normal Azure CLI OAuth credentials in memory, immutable operation checks, 34 combined scoped REST requests, a retained US$5 reservation and a separately authenticated cleanup process. The recovery preserves the first journal and request count and excludes Basic. The original frozen proposals and all offline controls remain unchanged. The actual two attempts used 12 experimental requests plus one scoped cleanup inventory audit; login/OAuth discovery was not instrumented. No creation retry or name/region fallback is automatic. Raw response JSON fields and original wire hashes are retained; original wire byte buffers were not persisted. Actual IDs/journals stay private.

The two approved creation attempts are exhausted. Do not rerun by constructing another private directory. A future lifecycle/name release probe or role grant requires separately scoped authorization. The adapter contains the display-label regression fix; that fix is tested but the six-document provider basket remains unexecuted. The sections below preserve historical offline proposal context; their earlier NO-GO/no-transport statements describe that stage rather than the current separate adapter.

Historical admission: **NO-GO**. Read-only Portal Resource Explorer confirms FreeTrial_2014-09-01 and spendingLimit On. Exact credit expiry, scoped roles, allocation and live integration remain unresolved. The user registered Microsoft.Search and Portal now confirms Registered. The agent submitted no registration or resource creation. Private binding files must stay outside Git worktrees; the loader rejects repository paths. No real identifiers, email, credits or card data belong in public fixtures.

The zero-cost rehearsal is separate from the original positive funded-lease simulator. It retains the lock/fsync/hash-chain/history-floor controls with a zero ceiling, never refunds failed requests, never renews ownership, and permits exact cleanup after a fence. A lost create response cannot be retried; a lost delete response requires bounded GET reconciliation. Only service GET 404 closes the lease. No HTTP client, credential loader or live adapter was added.

Independent research POC for [draft dossier PR #65](https://github.com/suyog19/personalized-information-brief/pull/65), branched from main. No production PII imports or package changes. No provider transport, credentials, Azure SDK, Azure CLI, MCP server, subscription, permissions, billing activation or provisioning path exists. `dispatch_provider()` always raises.

**Actual workload provider exposure: USD 0.** The user subsequently authorizes trial-credit-funded paid resources with a US$5 operational target. The separate immutable `trial-plan.json` proposes one Basic SU and Free premium plans; it is not a Free fallback or dispatch authorization. `trial_readiness.py` assesses the proposal and rehearses a fully reserved positive funded lease without transport. Azure has no custom US$5 spending limit and deletion delay is unbounded; the target is not a hard provider bill cap. No PAYG upgrade is allowed.

**Original offline dispatch authorization: USD 0.** The USD 25 retained ceiling is a proposed future admission envelope simulated locally, not permission to spend or a guaranteed maximum Azure bill. Unknown server fan-out, tariffs and failed cleanup remain blockers. No new M365 license, Fabric capacity, Work IQ credits or deep-research execution is included.

The revised first basket is a frozen **INR 0 Free Search proposal** in `execution-plan.json`: one index, six supplied-vector synthetic documents, one indexed knowledge source and stable KB, four Search calls and two retrieve calls, then exact owned-object/service cleanup. Its 21 operation records allow at most 34 experimental requests. `python execution_plan.py` verifies the canonical digest/body hashes and reports missing account/entitlement/approval gates; it never authenticates or dispatches. Public subscription/tenant IDs remain null; the intended sandbox is bound only in a private file outside Git. India signup/billing context and Japan East synthetic deployment are separate choices; no alternate region or paid tier is a fallback.

The new setup schema subset and its independent canonical digest preserve all 52 transitive definitions needed for structural setup/retrieval checks. Swagger's extensible `x-ms-enum` lists scalar data types while collection spelling is required for vector fields; a validation copy explicitly admits only the reviewed `Collection(Edm.Single)` spelling. Captured source remains unchanged. This is structural evidence, not service acceptance. Prior fixtures, byte hashes, ledger and funded-lease controls are preserved. The separate zero-cost durable lifecycle rehearsal in `free_readiness.py` binds the pinned plan, persists creation/deletion intent, fences ambiguity/expiry, enforces bounded polling and reconciles service absence. This remains offline simulation; live integration requires separate review and readiness booleans cannot enable execution.

From this directory:

```text
python -m pip install -r requirements-dev.txt
python contracts.py
python execution_plan.py
python trial_readiness.py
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

63 deterministic tests verify contracts, provenance distinction, idempotency, recovery, ambiguity, concurrent processes, tamper/rollback/partial records, stale locks, owned resource lifecycle, cleanup and frozen-proposal gates. Linux/Windows CI repeats the isolated checks with no provider secrets.
