Superseded for DEV content/retention decisions by the owner-corrected [v0.2 full-fidelity policy](../contracts/dev-llm-execution-trace-v0.2.md). Historical verification below applies to its stated revision.

# PR #136 targeted follow-up

Review baseline: `86203806f30f65c550f61d626da710ef0b29d025`.
Scope: the three owner-requested concerns and diagnostic failure isolation.
Architecture is retained. No DEV data, deployment, production policy, provider
call, paid operation or financial ledger was changed. PostgreSQL tests use only
a disposable synthetic database. No product infrastructure or dependency was added.

## Findings and corrections

1. **Confirmed: conversation joins multiplied financial rows.** The old finance
   and gap queries joined every tracking record sharing a conversation. Two
   tracking records produced two copies of one Runtime operation, including
   Research operations with their own authoritative tracking identity. Capture's
   `LIMIT 1` also chose an arbitrary conversation match. The queries now use exact,
   scalar identity resolution: Research admission first, then persisted start-run,
   conversation execution, feedback origin or Attention dependencies. Distinct
   candidates are deduplicated; genuine ambiguity leaves the singular association
   unset. Presentation passes its already-owned tracking identity explicitly.
   No conversation-ID ownership inference remains in these paths.
2. **Confirmed: non-durable application traces failed eligibility.** Authenticated
   API scopes used `application:` correlation identities without a Runtime row;
   the liveness rule therefore withheld their otherwise permitted artifacts.
   Additive migration 0054 adds an explicit `APPLICATION` diagnostic kind and
   retains the existing owner, generation, consent, restore, expiry, source and
   evidence checks. The request identity and individual model operation identity
   correlate these calls; they do not create a Runtime run or a financial receipt.
   Unbound conversations/tracking remain explicitly unbound. Admin details show
   the execution kind. Privacy-admission artifacts are still withheld whole.
3. **Confirmed: payload CPU work remained inside execution deadlines.** Earlier
   tests isolated persistence I/O, but not screening, serialization, hashing or
   additional diagnostic JSON parsing. Capture now buffers final argument objects
   and immutable response bytes without that work. The outer flush processes them
   on the existing Python thread executor after execution deadlines. Only the
   calling flush can persist a completed result; a late worker cannot write data.
   Existing policy vetoes discard pending raw artifacts before processing.
4. **Failure isolation hardened.** Public trace boundaries also contain unexpected
   diagnostic exceptions. Settings/preparation, event capture, processing, write
   and flush failures cannot replace PIB results or alter retries, replay or
   settlement. A diagnostic veto fault discards pending bytes while preserving the
   original policy failure and known fee. Genuine caller cancellation still
   propagates and existing request scopes still close. Failures remain visible as
   capture failures/gaps; no partial artifact is represented as an original.

The existing centralized trace service remains the owner of capture policy,
enablement, routing and failure handling. No agent instrumentation or semantic
behavior was changed. Historic migrations 0052/0053 are unchanged.

## Deterministic evidence

The same six targeted assertions were run against a detached `8620380` control:

| Control regression | Observed before correction |
| --- | --- |
| Screening delayed 0.3 s with 0.15 s provider / 0.2 s outer timeout | Timeout |
| Serialization delayed the same way | Timeout |
| Hashing delayed the same way | Timeout |
| Two tracking records sharing a Formation conversation | Two operation rows instead of one |
| Two tracking records sharing a Research conversation | Logical operation count two instead of one |
| Two non-durable calls under the authenticated API request scope | `WITHHELD_BY_POLICY` instead of an eligible original |

Control command selected `full_payload_work`, `shared_conversation`,
`research_authoritative` and `application_api` from the two new test modules:
six expected failures, two deselected, 11.49 s against the original schema 53. The control used a separate sparse
checkout and synthetic owners in the disposable database; it did not alter the
feature checkout, DEV data or application permissions.

Final verification (Python 3.11 on Windows; disposable PostgreSQL 16):

| Check | Result |
| --- | --- |
| Ruff check/format | Passed; 1,557 Python files already formatted |
| mypy Linux target | 300 source files passed |
| Unit/evaluation suite | 3,457 passed, 83 platform-specific skips, two existing serializer warnings; 123.87 s |
| Affected unit/PostgreSQL/conversation/privacy/source suite | 66 passed; 162.00 s |
| Frontend suite | 171 passed across 15 files |
| TypeScript/Vite build | Passed |
| Chrome/PostgreSQL browser boundary | One passed; 15.8 s |
| Populated schema 53 -> 54 migration | Five historic events and one original byte payload preserved exactly |

The migration witness was captured using baseline schema/code 53; the current
migration runner applied 54 only to that synthetic database. No DEV migration was
performed. Windows platform skips are not fresh Linux evidence. No new Dapr or
FULL hosted run is claimed. Final independent review is recorded in PR #136 at
the committed HEAD.

Commands:

- `python -m ruff check .`; `python -m ruff format --check .`;
  `python -m mypy --platform linux src` using the Python 3.11 CI environment.
- `python -m pytest tests/unit tests/evaluation -q --tb=short`.
- `python -m pytest --import-mode=importlib tests/unit/test_execution_trace.py
  tests/unit/test_execution_trace_deadlines.py
  tests/integration/test_execution_trace_postgres.py
  tests/integration/test_execution_trace_dependencies.py
  tests/integration/test_execution_trace_followup.py
  tests/integration/test_conversation_execution.py
  tests/integration/test_personalization_consumption.py
  tests/integration/test_global_source_storage_postgres.py -q --tb=short`.
- `npm test -- --reporter=dot`; `npm run build`;
  `npm run test:browser -- execution-trace.spec.ts` in `web`.

The deadline/fault tests assert one provider invocation, one unchanged financial
settlement, successful receipt replay, no diagnostic payload processing inside
execution scopes, concurrent event-loop progress during a blocked worker, and no
raw/private fields persisted after processing timeout. Deferred OpenAI/Anthropic
tests independently compare actual transport arguments and original response
bodies, including protected thinking. PostgreSQL tests cover exact association,
financial cardinality, derived-run filters, application capture without Runtime,
privacy exclusions, restore denial, generation revocation and physical deletion.

Independent review is requested at the committed final HEAD; its disposition and
exact revision are recorded in the draft PR rather than inferred here.

## Remaining limits

- These are deterministic engineering results, not live-IAM/provider acceptance.
  No paid calls or extra semantic checks were made. Dapr infrastructure was not
  introduced or restarted for this targeted follow-up; the prior PR's Dapr
  evidence is separately revisioned and is not claimed as a new run.
- Thread offload removes synchronous payload work from the event-loop path and
  its awaited work from provider/capability deadlines. This is not a hard realtime
  CPU/memory sandbox: Python GIL contention, host exhaustion and process failure
  remain shared-process limits. Diagnostic timeouts discard processing results;
  a running worker may finish pure in-memory work after its result is abandoned.
- Final adapter argument objects are borrowed until flush and must not be mutated
  after capture. Current pinned adapter/SDK behavior is covered by deferred
  transport comparisons. No expensive deep copy was moved into a provider budget.
- Truly multi-need or ambiguous operations have no single tracking association;
  their global/run totals remain single-counted. This change does not allocate a
  shared charge among information needs or fabricate an association.
- Existing immutable captures are not backfilled or repaired. Any captures made
  before correction retain their original diagnostic history; the new live
  financial projection is corrected. No historical payload is reconstructed.
- Default diagnostic processing/storage timeouts can produce capture gaps under
  load. Logging remains best effort; gaps never grant a retry or release money.
  Backups/downloads retain their existing independent lifecycle obligations.

PR #136 remains draft. Owner review, latest-head Foundation checks, deployment,
installed-schema upgrade, populated restore and merge remain separate decisions.
