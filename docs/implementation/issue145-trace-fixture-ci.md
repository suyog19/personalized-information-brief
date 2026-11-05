# Issue 145: repeated trace fixture startup

## Cause and correction

On 5 November 2026, Foundation runs 42026996364 (#146) and 42029313740
(#147) passed the legacy execution-trace browser test, then failed the same
fixture's startup in the independent-admin suite. The fixture reused owner
`synthetic-admin`, conversation `conversation:1` and admission key `start:1`,
while generating a fresh run ID. Runtime correctly rejected the second command
with `CONCURRENCY_CONFLICT: IDEMPOTENCY_CONFLICT` before the server listened.
This error was reproduced against a newly created disposable PostgreSQL 17.6
database. It is not evidence of a consumer application failure.

Each fixture launch now uses a fresh admission key. Existing helper defaults and
production Runtime checks remain unchanged. A regression verifies distinct keys
retain both runs and reuse with changed input still conflicts. Browser readiness
reports an exited child using only exit metadata. No records or holds are erased.

## Verification

The patch was first verified over #147 head
`2e162c637766c3714d5b4b8da68de8e2ad666b4e`, stacked on #146 head
`53d589fab0dcfb6b092ca1b25b2257ff6cec093a`. It is submitted independently
from main `137a302642fbdaa46518010b4f8c26eed14524c0` so existing work is not
rewritten. Integrate it into the consumer stack through the normal review gates.

- Python 3.11.16, disposable PostgreSQL 17.6: two consecutive fixture process
  start/stop cycles returned HTTP 200 after the correction.
- `pytest tests/integration/test_postgres_runtime.py -q`: 26 passed.
- Focused Ruff lint/format: passed; mypy: 302 source files passed.
- `npm test --prefix web`: 187 passed; legacy TypeScript/Vite build passed.
- `execution-trace.spec.ts --repeat-each=2 --workers=1`: two passed with
  the admin configuration on the #147 overlay, then two passed with legacy
  configuration on main plus the correction. A temporary local config selected
  installed `/usr/bin/chromium` because Playwright browser download was blocked
  by network policy. No browser-download restriction was bypassed.
- Independent agent review: PASS for this bounded correction. This is not a
  GitHub approving review or owner merge approval.

The browser case proves exact synthetic artifact reads and non-admin denial.
Its operation-name lookup can select an earlier retained run; repeated successful
fresh server startups are the direct restart witness. Fixture-backed execution
trace/provider/capability tests navigate absolute ports whose shared Surface
serves `web/dist`, not `web/dist-admin`. Therefore those tests do not establish
independent-admin artifact acceptance. This separate gap remains open.

## Live acceptance and costs

Live DEV acceptance remains BLOCKED. This cloud environment does not have the
owner's existing local DEV backend/session or shared journey ledger. No paid
call, reserve, release, settlement, deployment or merge was performed here.
Incremental model/provider spend caused by this worker: USD 0; existing journey
actual charges, outstanding reservations and remaining shared headroom: UNKNOWN.
Do not infer that the approved one-time journey remains unused. Reconcile its
execution history and enforceable USD 5 total envelope in the original DEV
context before any paid action. No operator-paid rerun is authorized.

No hosted verification rerun was dispatched. The two original heads retain
failed Foundation status until corrected heads pass applicable checks. Issue
145 remains open; persistent sessions and release security gates remain separate.
