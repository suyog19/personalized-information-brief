# Phase 2 pilot completion and local verification

18 October 2026. Branch: `feat/quality-capability-evidence-pilot`.
Starting integration revision: `5accd6f8a596b9c46e198031fe97c209f7728e20`.
Executed implementation revision: `e80ba02a38ae41dcc25970ad5ef86b00ea381edc`.
The following documentation/evidence commit does not alter that source context.

## Result and changed files

The first end-to-end evidence chain is demonstrated using actual existing unit
tests. No workbook status, registry behavior/scenario, historical assessment or
owner acceptance changed. All 78 capability IDs, 12 pilot behaviors, 12 scenarios,
15 mappings and the separate 11 proposed NFR entries remain intact.

Implementation is localized to:

- `scripts/quality/execution.py`: mapped unit capture, provenance validation and
  read-only JUnit/phase import with whole-run quarantine.
- `scripts/quality/pytest_receipt.py`: exact collection/node IDs and phase witness.
- `scripts/quality/capability_report.py`: record-derived JSON/Markdown reporting.
- `docs/quality/schemas/execution-v1.schema.json`: execution receipt contract.
- `tests/unit/test_quality_execution.py`: 39 synthetic importer contract cases.
- `docs/quality/README.md`, `execution-pilot-v1.md` and this completion record.
- `docs/quality/reports/pilot-evidence-v1.json`, `pilot-evidence-v1.md`,
  `RES-05-evidence-v1.md`, `BRF-06-evidence-v1.md`, `USR-09-evidence-v1.md`:
  bounded derived evidence, not raw model/source/test payloads.

The original static coverage report remains a historical structural snapshot;
Phase 2 is the separately named execution report. Scenario gap and assessment text
in the new reports is retained verbatim from that registry snapshot. Phrases such
as "No current pilot execution" describe that original assessment, while the
adjacent RECORDED test results show the new bounded contributions. Scenario adequacy
has not been adjudicated or promoted by this importer.

## Genuine execution

Run `41e633570fbc4462bda6c7bc9a6f0129`, 18 October 2026,
15:51:27-15:51:29 Asia/Calcutta (UTC 10:21:27-10:21:29).
Python 3.11.9, LOCAL_SYNTHETIC_UNIT, TARGETED_DETERMINISTIC_UNIT.
Pytest: **28 passed in 1.40 s**, 0 FAIL, 0 SKIP, 0 ERROR; one execution, no retry.
All 28 have setup/call/teardown receipts and actual parameter identities.

| Capability | Selected mappings | Actual passing cases | Coverage limit |
| --- | ---: | ---: | --- |
| RES-05 | 5 | 7 | Qualification, material veto, fresh-review and historical-support fences |
| BRF-06 | 3 | 8 | 7 scenario contributions; 1 component-only default SEND case |
| USR-09 | 5 | 13 | General learner mapping/fidelity, scoped-feedback boundary, consent/delete fences |
| Total | 13 | 28 | 27 scenario contributions, 1 component-only result |

Raw artifact directory (outside Git):
`C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/`.
Receipt SHA256: `cd41b8a0edd7c23b82eea7efcf5225b4b6396ed20c145926f139b06d68f794a9`.
JUnit SHA256: `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Mapping-registry SHA256:
`a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
Relevant source context SHA256:
`ef3ddecd9e8e5d8743290193681d37673c0e50a96a16861f4549c3e4e5db2313`.
Dirty state is honestly recorded: the unrelated Microsoft atlas integrity edit
and in-progress quality documentation were present. Source code/tests/schema were
committed before execution; consumed content was stable through the run. Patch and
status hashes remain in the normalized record; no local patch content was exported.

Exact capture command, using `.venv-ci/Scripts/python.exe`:

```powershell
python -m scripts.quality.execution capture --output C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca MAP-001 MAP-002 MAP-003 MAP-004 MAP-005 MAP-006 MAP-007 MAP-009 MAP-010 MAP-011 MAP-012 MAP-013 MAP-014
python -m scripts.quality.capability_report C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/receipt.json --revision e80ba02a38ae41dcc25970ad5ef86b00ea381edc --output docs/quality/reports
```

The receipt also records the actual underlying pytest argv, timestamps, duration,
platform and package versions. The output directory cannot be reused for capture.

## Example RES-05 chain

RES-05, workbook **Partial**, row 21 -> RES-05-B01 (honest qualified insufficiency)
-> SCN-RES05-POSITIVE-01@v1 -> MAP-001 ->
`tests/unit/test_research_review.py::test_honest_insufficiency_is_qualified_outcome[PARTIAL]`
-> actual PASS, 0.008 s, run/revision above -> digest-pinned JUnit plus phase and
provenance receipt -> contract-level contribution only -> semantic source-discovery,
retrieval, inspection and sufficiency oracle still missing -> no owner acceptance.
The INCONCLUSIVE parameter is independently recorded as PASS, never folded into
an invented unparameterized execution.

The [RES-05 report](reports/RES-05-evidence-v1.md) also records veto/fresh-review and
temporal fences. A researcher not obtaining evidence does not show that the source
lacked it. The independently licensed controlled corpus, known search opportunity,
retrieval/window replay, availability oracle and criterion-level adjudication remain
needed. Fixture results do not validate evaluator defect-detection quality.

The [BRF-06 report](reports/BRF-06-evidence-v1.md) traces OPTIONAL DEFER/SUPPRESS/
RESEARCH and protection guards. MAP-014's default SEND is explicitly component-only;
it cannot establish OPTIONAL SEND. MAP-015 selective SEND/DEFER/publication and
MAP-008 three-investigation persistence remain NOT_RUN. Issue #91 exposes a fixed
local_stack witness, not a selected native integration/JUnit command. No custom
stack execution was introduced. Historical B admission blockage, C/unpaired stages,
prompt attribution and semantic continuity remain unresolved as originally recorded.

The [USR-09 report](reports/USR-09-evidence-v1.md) traces existing general learner,
fidelity, scoped-feedback reference, queued-consent and deletion protections.
All four full-loop scenarios remain GAP. Durable feedback-to-learning integration,
independent scope/utility calibration and paired longitudinal benefit remain deferred;
PR #90 was not enabled, repaired or otherwise changed.

## Verification

Using Python 3.11.9 in `.venv-ci`:

| Command | Result |
| --- | --- |
| `python -m pytest -q tests/unit/test_quality_execution.py tests/unit/test_quality_traceability.py` | 84 passed in 28.31 s (39 importer cases + 45 existing traceability cases) |
| `python -m ruff check scripts/quality tests/unit/test_quality_execution.py` | Passed |
| `python -m ruff format --check scripts/quality tests/unit/test_quality_execution.py` | Passed; 5 files already formatted |
| `python -m mypy --explicit-package-bases scripts/quality/execution.py scripts/quality/capability_report.py scripts/quality/pytest_receipt.py tests/unit/test_quality_execution.py` | Passed; 4 files |
| `python -m scripts.quality.traceability --format json` | Valid; 78 accounted, 12 scenarios; no structural errors |
| Raw import and generated-report reproduction | Eligible; 5 derived files reproduce after LF/single-final-newline normalization |
| `git diff --check` for scoped changes | Passed after LF/single-final-newline normalization |

Synthetic negative checks include PASS/FAIL/SKIP/ERROR, exact parameter identity,
setup skip/error without call execution, unmapped and component-only results,
stale registry and source mappings, revision/patch mismatch, missing provenance,
malformed XML/JSON, missing phase/result/artifact, duplicate/ambiguous IDs, invalid
counts/durations/timestamps, changed digests and retained earlier failures after a
later pass. These synthetic fixtures are not capability execution evidence.

Unrun: native PostgreSQL/Dapr integration selectors (2), full FAST/full mypy,
Vitest/TypeScript, browser regression, fresh-clone proof, broad regression, semantic
and longitudinal campaigns, load/stress and all hosted CI. No application, agent,
frontend or runtime code changed; no fresh-clone or full gate claim is made.
No model/search/semantic spend or unknown charged operations were incurred.
DEV pooling remains default-off; workbook and frozen historical evidence unchanged.
The unrelated local Microsoft atlas integrity modification remains uncommitted.

## Remaining decision and PR readiness

This is a locally verified, reviewable Phase 2 candidate. It is not a Foundation
gate result, capability acceptance or authorization to publish. Existing five lanes
and applicable owner/domain review continue to govern any future PR; no additional
review cycle was initiated here.

Minimal next step: owner considers this bounded evidence packet and the separate
push/PR/hosted-cost authorization. The next engineering gap is a scoped extension
of the existing Issue #91 interface for MAP-008/MAP-015 execution with JUnit and
source receipts; that extension is not implemented by this milestone. Paid semantic
source-oracle or continuity/benefit studies need their own prospective scope/approval.

Read-only local routing:
`python scripts/ci_scope.py --base sj-integrated --head HEAD` selects Python FAST,
web FAST and INTEGRATION; FULL=false. Existing onboarding integrity also applies.
Using the historical run observations already recorded in
[prior PR-readiness evidence](pr-readiness-v0.1.md), estimate **19-25 rounded Linux
runner-minutes** for one ready PR run; propose a **45 runner-minute ceiling** to
cover configured job timeouts and rounding. This is an estimate, not a new hosted
execution, current price quote or billing enforcement. No CI pricing lookup or
account billing audit was performed. Retries, additional pushes and FULL are excluded.
No push, PR, hosted check, merge or follow-on phase was initiated.
