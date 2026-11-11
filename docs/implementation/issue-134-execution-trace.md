Superseded for DEV content/retention decisions by the owner-corrected [v0.2 full-fidelity policy](../contracts/dev-llm-execution-trace-v0.2.md). Historical verification below applies to its stated revision.

Follow-up: [PR136 targeted review](issue-136-targeted-followup.md) reproduces and
corrects correlation cardinality, non-durable eligibility and payload CPU deadline
issues missed by the initial coverage below. Its final-HEAD evidence supersedes
those specific initial conclusions; the historical results remain intact.

# Issue #134 implementation and verification

Baseline: main `4ae4eae789f342626faac76e2e49c12d53ed4f3d`.
Branch: `feat/issue134-llm-execution-trace`.
Owner approved the architecture, independent whole-artifact privacy decisions,
implementation, additive migrations and deterministic DEV testing on 4 November
2026. Paid calls, deployment, merge and the F03/F07 branch are excluded.

The [versioned contract](../contracts/dev-llm-execution-trace-v0.1.md) describes
ownership, exact representations, lifecycle, Admin authorization and failure meaning.
This is an engineering candidate; no live semantic or owner acceptance is inferred.

## Requirement traceability

| Requirement | Implementation / evidence |
| --- | --- |
| FR1 centralized attempts | Runtime/application/presentation context, durable gateway lifecycle, shared provider boundary and adapter hooks; unit guards/spies. |
| FR2 exact requests | Complete submitted SDK/JSON argument objects after provider schema projection; transport comparisons. |
| FR3 exact responses | Original HTTP body before parsing, whole-artifact exclusions, error/no-response distinction. |
| FR4 accounting | Reported numeric usage, explicit tariff/settled/reserved/unknown labels; no financial writes; replay/timeout regressions. |
| FR5 correlation | Existing owner, Runtime/research, conversation and tracking identities; occurrence-time pagination and metadata reconciliation. |
| FR6 Admin view | Provider Administration's dedicated LLM Execution Trace section, Workbench links, filters, metadata, segmented viewer and exact downloads. |
| FR7 DEV switch | Persisted default ON, optimistic version/audit, commit notification and insert-time OFF fence, restart tests. |
| Privacy/lifecycle | Pre-persistence technical/protected-content checks; generation/control/restore/source dependencies and privileged physical deletion. |
| Reliability/overhead | Deferred bounded flush outside capability/provider deadlines; gap fallback, synthetic concurrency/storage measurement and browser coverage. |

## Independent review corrections

The requested read-only cross-boundary review identified missing technical-secret
coverage, source deadlines, consent/toggle races, restore checks, cross-application
sink routing and enclosing Knowledge deadlines. The candidate now has whole-envelope
technical guards, inherited dependency checks, shared locks, restore verification,
composition-bound service references and an outer-scope buffer owner. Source and
privacy models remain separate; no Agent #1 behavior or semantic prompt was retuned.
Final independent review of the corrected candidate: **PASS for the bounded DEV engineering scope**, with no remaining Critical or Major findings. The reviewer independently reran the dedicated unit suite (17 passed in 6.41 s). This is a read-only agent review, not a GitHub human approval or owner acceptance. Final corrections also include common post-response policy vetoes, trusted checkpoint generations, saved historical/evidence dependencies, current financial projection, architectural dispatch guards and existing source-passage release checks on Admin reads.

## Verification record

Baseline and refreshed `origin/main`: `4ae4eae789f342626faac76e2e49c12d53ed4f3d` (zero divergence before commit). Normalized engineering snapshot (32 changed/new source, migration, test and web files; CRLF normalized only for hashing): `e2e8d88e3c5ee3fa185bad62d1a35c26ce6a53a4b02679e3344e70ec117731b4`. The PR head identifies the committed revision.

| Check | Result |
| --- | --- |
| `.venv-ci/Scripts/python.exe -m ruff check .` | Passed |
| `.venv-ci/Scripts/python.exe -m ruff format --check .` | 1,554 files formatted |
| `.venv-ci/Scripts/python.exe -m mypy --platform linux src` | 300 source files passed; supported Linux target |
| `.venv-ci/Scripts/python.exe -m pytest tests/unit tests/evaluation -q` | 3,441 passed, 83 platform-specific skips, two existing serializer warnings, 164.91 s |
| Linux Python 3.11, fresh PostgreSQL 16 database, `pytest --import-mode=importlib tests/unit/test_execution_trace.py tests/integration/test_execution_trace_postgres.py tests/integration/test_execution_trace_dependencies.py -q -s` | 30 passed, 24.14 s |
| `npm test -- --reporter=dot` in `web` | 171 passed in 15 files |
| `npm run build` in `web` | TypeScript and Vite passed |
| `npm run test:browser -- execution-trace.spec.ts` with disposable PostgreSQL | Chrome: one passed, 7.6 s; synthetic identity, original-byte download and whole withholding |
| Actual PostgreSQL application privileges | SELECT allowed; payload UPDATE/DELETE and direct purge execution denied |
| Broader PostgreSQL/Dapr regression | All 85 existing cases passed; two infrastructure-control skips. Combined run: 89 passed, two skipped, one obsolete new-fixture failure; corrected isolated rerun passed (details below). |

The isolated trace suite exercises exact OpenAI/Anthropic final arguments and original raw bodies, malformed/protected envelopes, independent artifact decisions, existing semantic vetoes, slow/failing sinks outside deadlines, unchanged replay/accounting, persisted toggle/CAS/restart, owner/role denial, insertion-time OFF, generation/restore fences, source deadlines, history checkpoint changes, generic evidence age/purge, failed diagnostic deletion during authoritative revocation, live financial projection and concurrent large content.

Broader command (Linux, real disposable PostgreSQL/Dapr): `pytest --import-mode=importlib tests/integration/test_execution_trace_dependencies.py tests/integration/test_personalization_consumption.py tests/integration/test_personalized_research.py tests/integration/test_global_source_storage_postgres.py tests/runtime/test_dapr_runtime.py tests/runtime/test_knowledge_workflow.py tests/runtime/test_integrated_research_workflow.py tests/runtime/test_final_brief_workflow.py tests/runtime/test_product_workflow.py -q`. It finished in 906.59 s: 89 passed (85 existing plus four new dependency cases), two skipped, one failed obsolete immutable-timestamp fixture. The skips require explicit PostgreSQL-container and owned-sidecar-process control; no full failure-injection claim is made. The final cancellation cleanup change is covered by the subsequent focused API/unit rerun.

The broader regression originally shared a database with an independently started lifecycle rerun. Its live worker claimed a synthetic unsupported-agent fixture, causing a terminal-run conflict; that was test-resource interference. Final trace tests use a separate fresh database. An earlier test attempted a prohibited immutable timestamp update; it was corrected to seed aged synthetic evidence and exercise the existing lifecycle delete role. No production immutability was weakened.

## Performance measurement

Local Linux Docker under ordinary host load, PostgreSQL 16, four concurrent artifacts of 1,048,615 bytes each, tracing enabled/disabled against the same synthetic payload shape:

| Measurement | Elapsed / size |
| --- | --- |
| OFF: metadata only | 0.1504 s |
| ON: full capture | 0.4307 s |
| Four complete artifact reads | 0.4129 s |
| Exact retained byte total | 4,194,460 bytes |
| `pg_column_size` sum | 48,196 bytes |
| Capture failures | 0 |

The batch difference is 0.2803 s. It is not a per-provider-call latency guarantee. The repetitive synthetic content compresses heavily; physical size is not representative of diverse real responses. Screening and temporary buffering use memory proportional to the full artifact. Deferred persistence adds bounded completion work outside provider/capability deadlines. Process loss can leave trace gaps; it never permits paid replay. No provider throughput, internet latency or live semantic quality was measured.

The final API cancellation correction additionally passed 74 focused API/trace tests (14.83 s). It closes existing request scopes even when diagnostic flush is cancelled. Independent review retained PASS after this change.

## Remaining limitations and owner review

- Real platform DEV IAM plus paid provider end-to-end acceptance is unrun. Tests use explicitly synthetic identity/provider fixtures; no local authorization bypass was added to production composition. No live model/source-provider call was made.
- No deployment, installed-schema upgrade, populated restore exercise, FULL hosted CI, owner acceptance or merge is claimed. Windows skips remain distinct from Linux evidence. Fresh schema migration succeeded; this is not fresh-clone readiness evidence for every developer setup.
- Protected thinking, detected secrets/payment data, unreviewed privacy-admission artifacts and existing policy vetoes withhold entire artifacts. Restricted source wording can be stored under existing storage authority while the entire artifact is withheld from Admin display/copy/download. These are intentional completeness limits.
- Owner ADMIN access does not grant cross-owner access. Unknown provider invoices/exposure remain unknown. Historical event sums and current financial receipts are labeled separately; no new money ledger is introduced.
- Raw copies have at most 30 days and inherit shorter dependencies. If physical cleanup fails, logical denial remains effective; a fixed warning requires operational follow-up and the existing expiry operation retries deletion. Existing backups and downloaded copies require their established independent deletion/restore controls.
- Setting changes are persisted and checked at insertion. The current application's active buffers receive commit notifications. Other already-running processes observe persisted settings on new scopes; an ON change does not retroactively rebuild earlier disabled captures.
- Human review is recommended across the existing Research Intelligence; Evidence & Independent Evaluation; Ongoing Fulfilment & Meaningful Change; Relevance & Personalization; and Product & Platform review lanes, especially for shared privacy, lifecycle SQL and financial interpretation.

Rollback without destructive migration: disable trace capture through the persisted DEV switch, then revert the feature code through a reviewed PR. Keep additive schema/history intact and use established lifecycle expiry for retained bytes. No rollback or deployment was executed.
