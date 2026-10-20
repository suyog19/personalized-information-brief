# Model output capacity v0.1

This opt-in platform policy separates concise, complete responses from hard provider
capacity and financial authorization. No real-model execution established these
initial profiles; retained RES-05 non-completion motivates headroom, but its precise
cause remains unconfirmed. These are engineering defaults, not semantic guarantees.

| Operation | Hard output tokens | Hard input bytes |
| --- | ---: | ---: |
| Research decision | 1,536 | 48,000 |
| Research synthesis | 8,192 | 48,000 |
| Independent evaluation | 6,144 | 48,000 |
| Privacy | 1,024 | 72,000 |
| Planning, conversation, learning, fidelity, general | 4,096 | 48,000 |
| Final composition | 6,144 | 48,000 |
| Presentation | 3,072 | 48,000 |

The schema-owned role chooses the profile, including inherited versioned schemas.
The appended instruction requests concise completeness, never padding or a minimum
length. Required evidence, citations, limitations and objections remain mandatory.
The provider output ceiling includes reasoning and visible output. Reasoning usage
is retained separately but never added a second time to reported output usage.
Input bytes include instructions, payload, exact output schema and a 1,024-byte
protocol margin; bytes conservatively bound input tokens for the supported provider.
Exceeding input capacity rejects before dispatch, rather than silently truncating.

## Configuration and admission

Set `program.limits.output_capacity_policy` in an approved local research
configuration; `{}` selects the defaults. For example,
`{"evaluation":{"max_input_bytes":48000,"max_output_tokens":8192}}`
overrides evaluation only. Each output maximum is bounded to 800..32,768; input
bounds are 1,024..240,000 bytes. These validation ranges confer no spending authority.
Configure the identical policy in the conversation financial binding and any
feedback interpretation/learning Runtime limits sharing that allowance. Composition
loads the same policy into the funded model and direct privacy calls. Unconfigured
legacy runs retain their original scalar limits, serialized fields and fingerprints.
Changing profiles requires fresh approved configuration/admission, not mutation of an
active run or historical ledger. Run-wide tokens, dollars, calls and attempts still
apply independently; a smaller legacy scalar cannot silently cap an opted-in reviewer.

`model_capacity_preflight(limits, input_price_usd, output_price_usd)` in
`pib.runtime.policy` explains the conservative full Runtime envelope, including
run-wide token/cost incompatibility. `ConversationAllowance.preflight(mode)` explains
whole-activity roles, enforced input/output bounds, per-role expenditure, total
calls/reservation, insufficient capacity and unsettled operations. Cold-start
`conversation_preflight(binding, ledger, mode, capacity_plans)` works without opening
an allowance or modifying an unsettled ledger. These unpaid reports grant no authority;
admission and dispatch recheck the authoritative records and quotas under locks.
Use the Runtime report as well as the inclusive activity report before paid approval.
A legacy Runtime has no role-specific input maximum, so its report cannot certify a
complete envelope. Composition's existing uniform proof still governs legacy activity.

Activity plans retain existing full-chain call maxima, including privacy, handoff,
review and authorized recovery. Interchangeable research operations reserve the most
expensive eligible profile per call; privacy has a separate quota. Feedback retains
its entire existing call bound at the maximum eligible profile, conservatively.
Plans, policy digest and per-call roles are stored in the existing sole financial
ledger. OS file locking serializes independent local dispatchers. Profile changes,
parallel dispatch, role exhaustion and retry cannot create money or call capacity.
Profile-aware continuation is unsupported and fails closed: frozen continuation
proofs use uniform per-call gross prices and cannot be reinterpreted safely. Existing
legacy proofs/continuations and prior uncertain reservations remain unchanged.

## Concrete fixture comparison

At conservative rates USD 0.000002/input token and 0.000010/output token, a 24-call
child activity with 48,000-byte common input and uniform 8,192 output reserves
USD 4.27008. The tested role plan reserves USD 1.78688 with **enforced** 16,000-byte
privacy input (18 privacy, five research/review, one conversation slots). Default
72,000-byte privacy instead reserves USD 3.80288 and correctly cannot fit USD 2.
Reducing a bound rejects larger requests; it is never an assumption about averages.
The old 1,600 global reviewer ceiling becomes 6,144 without increasing any authorized
whole-activity dollar/call ceiling. Short valid responses still pass immediately.

## Lock acquisition

`LocalModelLock` applies one monotonic acquisition deadline across the in-process
and native OS gates. Default: 300 seconds, allowing lengthy legitimate operations.
Override `acquisition_timeout_seconds` on the gate or `lock_timeout_seconds` on
`LocalAcceptanceBudget`; the normal runtime entry point accepts
`PIB_MODEL_LOCK_TIMEOUT_SECONDS`. Values must be finite and positive. This controls
waiting only, never expires a holder's work or extends existing Runtime/provider
deadlines. Earlier caller cancellation/deadlines still apply.

Timeout raises `RESOURCE_LIMIT_REACHED / LOCAL_MODEL_LOCK_TIMEOUT`; a permanent
filesystem/locking error raises `LOCAL_MODEL_LOCK_UNAVAILABLE`. Neither is eligible
for automatic billable retry. A waiting cancellation/timeout closes only its own
file descriptor and releases its own in-process acquisition, retaining the holder's
lock. The budget gate precedes ledger reservation and provider dispatch; a timed-out
waiter adds no financial entry. Native Windows and Linux fixtures exercise both
contention layers and a separate holder process.

## Failures and evidence

A simulated incomplete response retains completion status, allowlisted reason,
operation/model/response fingerprints, configured ceiling, latency and supplied
input/output/reasoning usage after the scoped client closes. The typed diagnostic
travels on `ControlError`, persists in the existing operation JSON and local ledger,
and emits a content-free diagnostic telemetry event. Raw prompts, passages, outputs,
provider exceptions and identifiers are excluded. Existing protected in-process
`last_response_metadata` remains available to operators; it is not automatic telemetry
or an accounting authority. Concurrent callers use their own exception diagnostic.

Incomplete, refusal, local schema, timeout and authorization failures retain distinct
safe error codes. An incomplete output never becomes a usable result. Usage on a
failure is diagnostic evidence only: the financial record remains ambiguous and its
full reservation retained, even when usage is supplied. Missing usage remains unknown.
Only existing authoritative settlement procedures can resolve exposure; no retry,
release, independent review, privacy or publication veto is relaxed.

Verification uses provider fixtures, focused units, isolated PostgreSQL and native
Dapr synthetic research paths. It establishes engineering behavior, not actual model
competence or successful DEV product acceptance. Historical campaigns remain sealed.

## Local verification (20 October 2026)

Base: `f06858e0327f5619dc201bafbc8162b507d5f01e`; branch
`feat/platform-model-capacity-diagnostics`. No billable calls, retries, new cloud
resources or historical ledger changes. The isolated TEST stack was retained for
local evidence, then disposed through its ownership-checked cleanup command.

- Focused pytest: **249 passed, 0 failed/skipped**, 6.83 s. Command:
  `.venv-ci/Scripts/python.exe -m pytest tests/unit/test_model_capacity.py tests/unit/test_local_acceptance_budget.py tests/unit/test_local_acceptance_ceiling.py tests/unit/test_local_model_concurrency.py tests/unit/test_conversation_budget.py tests/unit/test_conversation_continuation.py tests/unit/test_conversation_terminal.py tests/unit/test_conversation_operating_limits.py tests/unit/test_research_agent.py tests/unit/test_research_review.py tests/unit/test_task_privacy_v02.py tests/unit/test_typed_task_privacy.py tests/integration/test_openai_adapter.py -q`.
- Isolated PostgreSQL: `python -m pytest tests/integration/test_model_capacity_runtime.py tests/integration/test_postgres_runtime.py -q -p no:cacheprovider`:
  **27 passed**, 25.02 s.
- Native Dapr/PostgreSQL: `python -m pytest tests/runtime/test_integrated_research_workflow.py -q -p no:cacheprovider`:
  **4 passed**, 87.57 s. Scripted semantic decisions, not DEV acceptance.
- PostgreSQL child compatibility: `python -m pytest tests/integration/test_focused_investigations.py -q -p no:cacheprovider`:
  **7 passed**, 108.07 s. Synthetic authorization/privacy fixtures.
- Container commands used the existing TEST runner image, the owned disposable
  `capfix` network/database, read-only current source/tests/migrations and synthetic
  TEST credentials. No DEV credentials were forwarded. Baseline TEST worker/gateway
  were stopped before supplemental workers to avoid competing workflow consumers.
- `python -m ruff check src tests/unit/test_model_capacity.py tests/integration/test_model_capacity_runtime.py`:
  PASS; corresponding `ruff format --check`: 234 files unchanged.
- `python -m mypy src`: PASS, 232 source files.
- `python scripts/quality/traceability.py --format json`: PASS.
- 34 retained private evidence/closed campaign hashes match the previously published
  acceptance receipt. Private raw artifacts are not added to Git.

The full suite, browser acceptance, actual provider completion and production IAM
journeys were not run. Profile maxima need fresh authorized funding/configuration
before real execution. No claim of semantic improvement follows from these fixtures.
