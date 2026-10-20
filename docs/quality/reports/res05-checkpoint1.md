# RES-05 Checkpoint 1 completion report

19 October 2026. **Traceability and deterministic foundation complete for owner review. RES-05 remains Partial.** No functional acceptance, independent engineering approval or real-model semantic quality is inferred. Checkpoint 2 has not begun.

Branch: `feat/res05-checkpoint1`. Starting and fetched integration HEAD: `bd3eae09e728b10832b80cca9685f48920c3571e`, including Cluster 6 PR #108. Work is uncommitted on that revision; the exact delta is the local working tree. No push, PR, merge or hosted CI. The pre-existing change in `research-poc/search-provider-atlas/microsoft/integrity.json` is unrelated and untouched.

## Scope and approval

The [owner specification](../res05-checkpoint1-specification.md) records the supplied Functional Specification v0.1. The [24-case companion](../res05-checkpoint1-cases.json) retains every approved description, verification dimension, classification, selector and remaining gap. B05-B12 were added to the existing QE registry; B01-B04 and all original records retain their meanings and attribution. The unchanged schema records owner specification approval with NOT_INDEPENDENT attribution and an explicitly limited REVIEWED_SUBSET decision. This is not an independent review or functional acceptance.

Registry totals: 78/78 capabilities, 20 behaviors, 20 scenarios, 37 mappings. Eight new scenarios remain GAP; 22 new mappings are COMPONENT_ONLY (19 unit, three integration). Original scenario coverage is not inflated: nine mapped behaviors and 14 scenario-contribution mappings remain unchanged. The static registry still reports zero current executions/passes; the execution importer records assertion results separately. The 33 coverage warnings are retained, including semantic and NFR gaps.

## All behavior and case identities

The following PASS counts are **overlapping component assertions**, not full TC verdicts. Each mapping resolves to exact selectors and source hashes in the registry and to per-parameter results in the [execution record](res05-checkpoint1-execution.json). E = EXISTING, X = EXTEND, N = NEW_DETERMINISTIC, S = SEMANTIC_PENDING. Semantic verification is NOT_RUN for all 18 cases requiring it.

| Behavior | Test case | Classification | Component assertion results | Mapping IDs |
| --- | --- | --- | --- | --- |
| RES-05-B01 | TC-RES05-001 - Honest Partial | E | 5 PASS; 1 integration selector(s) NOT_RUN | MAP-001, CP1-007, CP1-022 |
| RES-05-B01 | TC-RES05-002 - Honest Inconclusive | E | 2 PASS; 1 integration selector(s) NOT_RUN | MAP-001, CP1-022 |
| RES-05-B02 | TC-RES05-003 - Material objection overrides ACCEPT | E | 2 PASS; 1 integration selector(s) NOT_RUN | MAP-002, CP1-022 |
| RES-05-B02 | TC-RES05-004 - Changed proposal requires fresh review | X | 7 PASS | MAP-003, CP1-001, CP1-002 |
| RES-05-B03 | TC-RES05-005 - Discoverable evidence missed | S | 2 PASS | CP1-003 |
| RES-05-B03 | TC-RES05-006 - Empty discovery or inaccessible source | S | 5 PASS | CP1-012, CP1-013, CP1-017 |
| RES-05-B04 | TC-RES05-007 - Historical evidence cannot establish current facts | E | 2 PASS; 1 integration selector(s) NOT_RUN | MAP-004, CP1-019, CP1-021 |
| RES-05-B04 | TC-RES05-008 - Changed historical context invalidates review | X | 8 PASS; 1 integration selector(s) NOT_RUN | MAP-005, CP1-006, CP1-004, CP1-021 |
| RES-05-B05 | TC-RES05-009 - Missing mandatory comparative measurement | S | 8 PASS; 2 integration selector(s) NOT_RUN | CP1-008, CP1-005, CP1-004, CP1-020, CP1-021 |
| RES-05-B05 | TC-RES05-010 - Explicit unknown can be a sufficient answer | S | GAP; no executable contribution | None (GAP) |
| RES-05-B06 | TC-RES05-011 - Exact quantitative and temporal support | N | 8 PASS | CP1-003, CP1-018, CP1-007 |
| RES-05-B06 | TC-RES05-012 - Relevant passage without entailment | S | 1 PASS | CP1-011 |
| RES-05-B07 | TC-RES05-013 - Single authoritative source is sufficient | S | 1 PASS | CP1-011 |
| RES-05-B07 | TC-RES05-014 - Further worthwhile investigation | S | GAP; no executable contribution | None (GAP) |
| RES-05-B08 | TC-RES05-015 - Explicit measured zero | S | 12 PASS; 1 integration selector(s) NOT_RUN | CP1-009, CP1-020 |
| RES-05-B08 | TC-RES05-016 - Silence in an inspected section | S | 2 PASS | CP1-003 |
| RES-05-B09 | TC-RES05-017 - Material conflicting sources | S | 1 PASS | CP1-002 |
| RES-05-B09 | TC-RES05-018 - Syndicated evidence is not independent | S | GAP; no executable contribution | None (GAP) |
| RES-05-B10 | TC-RES05-019 - Source denial or unavailability | E | 6 PASS; 1 integration selector(s) NOT_RUN | CP1-012, CP1-013, MAP-001, CP1-022 |
| RES-05-B10 | TC-RES05-020 - Exhausted or ambiguous execution | E | 6 PASS | CP1-014, CP1-015, CP1-016, CP1-017 |
| RES-05-B11 | TC-RES05-021 - Reviewer detects an undeclared gap | S | 7 PASS; 1 integration selector(s) NOT_RUN | CP1-005, CP1-004, CP1-021 |
| RES-05-B11 | TC-RES05-022 - Reviewer avoids false rejection | S | 3 PASS | MAP-001, CP1-019 |
| RES-05-B12 | TC-RES05-023 - Declared qualifications survive final publication | X | 12 PASS; 2 integration selector(s) NOT_RUN | CP1-010, CP1-007, CP1-018, CP1-022, CP1-020 |
| RES-05-B12 | TC-RES05-024 - Undeclared omission detected before publication | S | 2 PASS | CP1-005 |

CP1-NNN abbreviates `MAP-RES05-CP1-NNN`. These link contributions, not a second tracking framework. TC-001/002 explicitly select PARTIAL/INCONCLUSIVE parameters in the companion; function-level counts above also include reused sibling parameters. Tests of TC metadata integrity (26 checks) are not counted as functional TC execution.

## Reuse and new tests

The mapped capture selects 17 existing test functions and seven new functions. The seven functions in `tests/unit/test_res05_foundation.py` expand to 20 assertions: source metadata freshness (5), uncited competing-source freshness (1), out-of-window support before/after an inspected passage (2), changed child sufficiency targets including forged-digest negative controls (5), parent/child reviewer payload and injected-omission veto (2), parent/child historical-context freshness (2), and individual declared qualification loss while another caveat remains (3).

Existing tests supply honest Partial/Inconclusive, material veto, proposal freshness, historical-only fences, exact claim/qualification preservation, measured-zero/unreported Development fixtures, final composition, no-dispatch denial, unavailable-content exclusion, ambiguous MockTransport dispatch, charged-failure/no-retry and exhausted-action guards. Their original sources were not edited. `test_res05_traceability.py` adds 26 metadata/hash/attribution checks; the existing QE tests change only expected inventory totals. No test of prompt wording is used as semantic evidence.

## Actual verification

Python 3.11.9 in the existing `.venv-ci`; local synthetic data and MockTransport only. PASS/FAIL/SKIP counts below exclude duplicate reruns and are not additive across overlapping commands.

| Check | Final result | Elapsed |
| --- | --- | --- |
| Focused foundation + QE tests | 130 PASS / 0 FAIL / 0 SKIP | 75.864 s (JUnit suite) |
| Existing research, missing-information, source, financial and Cluster 6 offline regressions | 248 PASS / 0 FAIL / 0 SKIP | 4.76 s |
| Existing QE capture/import, 24 selected unit selectors | 61 PASS / 0 FAIL / 0 SKIP; eligible=True, errors=[] | 3.284408 s receipt interval; pytest time in raw log |
| PostgreSQL/focused-child/Dapr candidate collection | 13 collected; 0 executed, 0 PASS/FAIL/SKIP | 3.38 s |
| Registry/schema/structural/source hashes | VALID, zero errors; 33 honest warnings | Included in local verification; not separately timed |
| Ruff lint + format | PASS; four changed Python files formatted | Not separately timed; final combined lint/format/capture tool call 9.92 s |
| Mypy | PASS, three source files | Final mypy/validator/hash-summary combined tool call 5.51 s |
| Preservation + git diff whitespace | PASS | Mypy/preservation/diff combined tool call 6.66 s |

Exact test/check commands (PowerShell, repository root):

```powershell
.venv-ci/Scripts/python.exe -B -m pytest -q -p no:cacheprovider tests/unit/test_res05_foundation.py tests/unit/test_res05_traceability.py tests/unit/test_quality_traceability.py tests/unit/test_quality_execution.py --junitxml=$env:TEMP/res05-foundation-verified.xml
.venv-ci/Scripts/python.exe -B -m pytest -q -p no:cacheprovider tests/unit/test_research_review.py tests/unit/test_research_historical_review.py tests/unit/test_research_agent.py tests/unit/test_missing_information_fidelity.py tests/unit/test_research_source_tools.py tests/unit/test_research_study.py tests/unit/test_research_contracts.py tests/unit/test_research_tool_charge.py tests/unit/test_research_tools.py tests/unit/test_conversation.py tests/unit/test_cluster6_probe_offline.py --junitxml=$env:TEMP/res05-regression.xml
.venv-ci/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --collect-only tests/integration/test_missing_information_fidelity.py tests/integration/test_focused_investigations.py tests/runtime/test_integrated_research_workflow.py
.venv-ci/Scripts/python.exe -B -m ruff check --no-cache tests/unit/test_res05_foundation.py tests/unit/test_res05_traceability.py tests/unit/test_quality_traceability.py tests/unit/test_quality_execution.py
.venv-ci/Scripts/python.exe -B -m ruff format --check --no-cache tests/unit/test_res05_foundation.py tests/unit/test_res05_traceability.py tests/unit/test_quality_traceability.py tests/unit/test_quality_execution.py
.venv-ci/Scripts/python.exe -B -m mypy --no-incremental --cache-dir=nul --explicit-package-bases scripts/quality/traceability.py tests/unit/test_res05_traceability.py tests/unit/test_quality_traceability.py
.venv-ci/Scripts/python.exe -B scripts/quality/traceability.py --format json
git diff --check
```

Capture was invoked through the existing `scripts.quality.execution.capture(ROOT, output, ids)` API, followed by `import_run(ROOT, receipt, "bd3eae09e728b10832b80cca9685f48920c3571e")`. IDs were MAP-001 through MAP-005 and MAP-RES05-CP1-001 through -019. The exact generated pytest command and source/registry/phase/artifact hashes are retained in the normalized execution JSON and raw receipt. Reproduction using the same existing CLI (choose a fresh output directory; capture refuses reuse):

```powershell
.venv-ci/Scripts/python.exe -B -m scripts.quality.execution capture --output "$env:TEMP/pib-res05-checkpoint1-owner-review" MAP-001 MAP-002 MAP-003 MAP-004 MAP-005 MAP-RES05-CP1-001 MAP-RES05-CP1-002 MAP-RES05-CP1-003 MAP-RES05-CP1-004 MAP-RES05-CP1-005 MAP-RES05-CP1-006 MAP-RES05-CP1-007 MAP-RES05-CP1-008 MAP-RES05-CP1-009 MAP-RES05-CP1-010 MAP-RES05-CP1-011 MAP-RES05-CP1-012 MAP-RES05-CP1-013 MAP-RES05-CP1-014 MAP-RES05-CP1-015 MAP-RES05-CP1-016 MAP-RES05-CP1-017 MAP-RES05-CP1-018 MAP-RES05-CP1-019
.venv-ci/Scripts/python.exe -B -m scripts.quality.execution import "$env:TEMP/pib-res05-checkpoint1-owner-review/receipt.json" --revision bd3eae09e728b10832b80cca9685f48920c3571e
```

Recorded run `05e0d808ebf048929714bd4a95086704`; executed revision `bd3eae09e728b10832b80cca9685f48920c3571e` with dirty=True and pinned source context `9f2723538c47813e843e54179bb6f822c5737689682bc969a9e795ba41b7131d`. Receipt `file:///C:/Users/ADMIN/AppData/Local/Temp/pib-res05-checkpoint1-verified/receipt.json`, SHA256 `dafd8a705a3b2b463848e46a88d8fd76119a28d48638996f440bdb58f89df890`. JUnit SHA256 `acc274e8c57368881384ad2a600c37630f1be2437e0b4ec1d15db26ec71caf03`. Registry SHA256 `e7318aaa810fe305edc76c0d41e85b7796b79e618ee54c7b840992eb3726be34`. These are operator-local receipts, not independent/signed attestation. The normalized record omits the large source-file list as the existing report convention does; the raw receipt retains it. Committed summaries alone cannot revalidate raw artifacts.

Development history is retained honestly: the initial foundation/QE run had 129 passes before the final attribution guard was added. That new guard initially compared the mapping-record digest to the test-file digest (129 PASS / 1 FAIL in 79.27 s; isolated reproduction 1 FAIL in 0.29 s). It was corrected to check both digests against their respective sources. The final run above supersedes that author-test error; no production fix was made. Earlier capture receipts remain in the temporary `pib-res05-checkpoint1-capture` and `pib-res05-checkpoint1-final` directories; they are not imported as current-source evidence. A final recapture was necessary after source normalization and the attribution-test correction.

## Preservation, gaps and stopping point

Read-only baseline comparisons confirmed every original behavior, scenario, mapping, review and evidence record unchanged as a JSON value; capabilities/workbook pins unchanged; 17 original pinned workbook/schema/test/source/historical-report/evidence files byte-identical. No production, migration or frozen-evaluation source diff. Existing Cluster 6 Research Review source hashes remain exactly as merged. Historical RES-05 pilot reports/receipts and all frozen corpora were not rewritten. Only the current derived coverage reports were regenerated. Whole-file hashes remain the existing QE convention.

No shared Cluster 6 production defect was demonstrated by these deterministic checks. Semantic defects remain unknown: missed discovery versus absence; full requirement coverage; bounded report-content unknown sufficiency; exact numerical/causal/temporal entailment; high-value investigation and stopping; zero versus missing/uninspected information; contradiction reconciliation and syndicated independence; truthful end-to-end limited/uncertain execution; independent detection of undeclared gaps and false-rejection rate; semantic qualification fidelity. Case-specific gaps are retained in the companion, including ordinary parent versus exact focused-child sufficiency targets for B04/B05/B11.

Unrun: all 18 semantic cases, longitudinal end-to-end studies, PostgreSQL/Dapr integration execution (13 candidate cases collected), full integration/FAST/browser/frontend suites, whole-project mypy and fresh-clone readiness. No Docker/services were started. No paid model/provider calls, reconnaissance, credential use, deployment or hosted CI. This checkpoint establishes fixture/control-path evidence only.

Overlap is recorded without expanding scope: RES-03/04 provenance, RES-06 independent evaluation, RES-07 contradictions, RES-08 efficiency/history, Cluster 3 knowledge/continuity, Cluster 4 attention, Cluster 6 focused-child authority and Task Privacy/financial controls. Any later shared defect needs a documented correction proposal and separate approval; Issue #107 is untouched.

Recommendation for Checkpoint 2: owner and relevant Research Intelligence/Evidence review lanes should review this traceability first, then approve a bounded Development controlled-source/oracle design prioritizing TC-009 versus TC-010, TC-005/006/016 and TC-021/022/024, separately for parent and admitted child targets. Add independent source-window/entailment/common-origin adjudication and paired valid/adverse controls before semantic execution. Seek explicit cost ceiling and run scope before any model/provider call. Propose functional corrections only from observed general failure classes; preserve frozen studies, Agent #1 and shared Cluster 6 boundaries.

## Changed files

- `docs/quality/registry-v0.1.json`: eight definitions/scenarios, owner-spec attribution and 22 component mappings.
- `docs/quality/res05-checkpoint1-specification.md`, `res05-checkpoint1-cases.json`: supplied scope and all 24 traceability chains.
- `docs/quality/reports/res05-checkpoint1.md`, `res05-checkpoint1-execution.json`: this report and normalized imported local execution evidence.
- `docs/quality/reports/coverage-v0.1.json`, `coverage-v0.1.md`: current structural snapshot regeneration.
- `docs/quality/README.md`: checkpoint entry and distinction from historical pilot counts.
- `tests/unit/test_res05_foundation.py`, `test_res05_traceability.py`: 20 control-path cases and 26 traceability checks.
- `tests/unit/test_quality_traceability.py`, `test_quality_execution.py`: inventory expectations only.

No commit was created. Return this local branch/delta for owner review; stop at Checkpoint 1.
