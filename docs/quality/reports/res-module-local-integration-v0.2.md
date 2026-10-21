# RES module local integration witness v0.2

This scoped Development witness covers the owner-approved shared Specialization
v0.2 registry with Research as its integrated consumer. It uses Python 3.11,
actual isolated PostgreSQL/Dapr, production research/orchestration/independent
review/storage, authored semantic responses and HTTP MockTransport. It does not
establish real-model reliability or live-provider observations. Estimated and
actual external expenditure are **USD 0**; all model/tool usage amounts in TEST
financial records are synthetic and do not represent incurred expenditure.

The [v0.1 consolidated receipt](res-module-local-integration-v0.1.md) remains
unchanged evidence of **113 passed and 6 failed**. Its 104 PostgreSQL passes apply
to that recorded source revision, including history, sufficiency, World Knowledge,
financial controls and RES-05 longitudinal coverage. They are not represented as
104 new v0.2 passes. The six fixture-program identity failures are retained there;
the new fixture now uses its own immutable programme namespace. No old programme,
ledger or failed result was rewritten or reset.

## Scoped cases

The v0.2 run selects 12 tests:

- Five substantive Dapr domain journeys: AI/ML population difference, Cricket
  original corrected scorecard, generic municipal original evidence, unresolved
  cross-domain Cricket prediction replication and independently withheld AI
  certainty. Each checks actual retained skill ID/version/digest, original-source
  citations, public owner denial and immutable readback. Each also rebinds the
  actual produced independent review's identity and observes PostgreSQL rejecting
  the missing exact Runtime skill-context receipt without altering the completion.
- One real PostgreSQL lifecycle witness: approved builtin v0.2 instruction pins
  survive an approved v0.3 activation, rollback, deactivation and deprecation;
  historical stored catalog and exact attribution remain unchanged.
- Five previously affected portfolio journeys: single-provider original discovery,
  sequential complementary providers, bounded parallel search, settled failure
  fallback and unresolved financial ambiguity stopping before further dispatch.
- The previously affected original integrated supported/replay/restart/owner/
  canonical-version/deletion journey.

The previously passing portfolio no-results case is explicitly deselected. The
five domain journeys use the shared v0.2 definitions with approved governance,
domain identity and the `understand-world` / `investigation` consumer scope;
no skill supplies provider rights, IAM, financial or publication authority.
Semantic decisions are authored fixtures, while production code enforces the
resulting authority, provenance and independent-review boundaries.

The approved v0.2 move changes the imported catalog schema at the PostgreSQL
commit boundary. Consequently, after the scoped 12 tests the remaining 103
previously selected PostgreSQL tests run again on this current source. Together
with the lifecycle test in the scoped collection this provides 104 v0.2
PostgreSQL checks without counting or rerunning the lifecycle test twice. The
scoped and PostgreSQL selections total 115 distinct tests. Existing fixtures use
UUID-isolated records; completed workers are stopped, while ambiguous synthetic
financial records are retained. No failed programme/ledger is reset to rerun.

## Reproduction and source identity

Owned TEST project:
`pii-test-resmodulev2-9fa397ee010e44b79f3a03338be98725` (loopback port 28573).
`scripts/local_test_stack.py create --owner resmodulev2 --port 28573` and `up`
provisioned new PostgreSQL volumes, Dapr services and an isolated network. Its
background fixture runner was stopped before this run; only the selected worker
fixtures consume this TEST sidecar. DEV resources/configuration were not used.

The disposable Python 3.11 runner shares the owned sidecar network namespace,
mounts repository source read-only at `/workspace`, mounts only the owned evidence
directory writable at `/evidence`, and receives the synthetic manifest TEST DSN,
`PIB_TEST_DAPR=1` and `PYTHONPATH=/workspace/src`. No model/provider credentials
are supplied.

```text
python -m pytest
  tests/runtime/test_res_module_workflow.py
  tests/integration/test_res_module_skills.py
  tests/runtime/test_portfolio_research_workflow.py
  tests/runtime/test_integrated_research_workflow.py::test_api_research_supported_replay_restart_owner_version_delete_fences
  -k "not no-results" -q -p no:cacheprovider
  --basetemp=/tmp/resmodule-v2 --junitxml=/evidence/resmodule-v2.xml
```

The PostgreSQL command repeats the 12 integration files from the v0.1
consolidated command, excluding `test_res_module_skills.py` already run above,
with `--basetemp=/tmp/resmodule-v2-postgres` and
`--junitxml=/evidence/resmodule-v2-postgres.xml`. Its separate terminal log is
`resmodule-v2-postgres.log`.

The local owned evidence directory retains `resmodule-v2.log`,
`resmodule-v2.xml` and `resmodule-source-receipt.json`. The source receipt records
every production Python and runtime/integration fixture SHA-256 plus their combined
digest: `7116f45f5fd64fc7c6e23f11a5ef047e4fdf5028426a5bb1de7d2479e4ce9a7b`
at Git HEAD `fb16badc34cbd643f21b2240344eea455de446c7`, including working-tree
implementation changes. This is a working-tree witness, not fresh-clone evidence.

## Results

Scoped result: **12 passed, 1 deselected in 239.14 seconds**. This includes all
six previously failed journeys after the new fixture's programme namespace fix,
five amended domain flows and the lifecycle/storage witness. No production or
runtime/integration fixture bytes changed during this execution; the recorded
source digest matched after the scoped run.

Remaining PostgreSQL result: **103 passed in 200.56 seconds**. Together these
are **115 distinct current-source tests passed**, with zero failures, errors or
skips. One previously passing no-results Dapr scenario was intentionally
deselected. The retained JUnit files independently report 12 and 103 test cases.

The final source check found **zero changed production/runtime/integration Python
files** against the captured digest across both runs. The owned evidence directory
also retains `resmodule-final-source-check.json`, with the exact JUnit totals and
unchanged-source result, and `resmodule-stop-receipt.json`. All containers in the
three owned `resmodule`, `resmodulefinal` and `resmodulev2` TEST projects were
stopped; their PostgreSQL/Dapr volumes, manifests, synthetic accounting records,
failed-attempt evidence and logs were retained. Existing DEV resources were not
stopped or changed. No push, PR, hosted CI or deployment occurred.
No UI changes or new browser claim are made; the accepted RES-05 browser deferral
remains in place. Paid/live semantic validation and functional acceptance remain
subject to separate owner decisions; no workbook capability status is promoted.
