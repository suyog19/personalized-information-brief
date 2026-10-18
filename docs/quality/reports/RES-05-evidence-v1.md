# RES-05 capability evidence pilot

Inventory: 78/78 capabilities; 12/12 unchanged scenarios.

Selected eligible outcomes: {'PASS': 28}.

Eligibility was evaluated at import against the recorded source context. Re-rendering normalized records does not refresh eligibility or validate raw artifacts.

Run `41e633570fbc4462bda6c7bc9a6f0129`: eligible=True; errors=[]. Source `e80ba02a38ae41dcc25970ad5ef86b00ea381edc`; started 2026-10-18T10:21:27.867114+00:00; profile `TARGETED_DETERMINISTIC_UNIT`.

Receipt `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/receipt.json` SHA256 `cd41b8a0edd7c23b82eea7efcf5225b4b6396ed20c145926f139b06d68f794a9`.

## RES-05 - Evidence sufficiency reasoning

Authoritative workbook status: **Partial** (row 21). Assessment: DETERMINISTIC_CONTRIBUTIONS_ONLY; FULL_CAPABILITY_NOT_ESTABLISHED. NOT_INFERRED; existing owner decisions unchanged.

### RES-05-B01

Preserve honest partial/inconclusive findings and required-source limitations as qualified outcomes.

Do not promote insufficient findings to complete support.

Sources: `docs/architecture/core-invariants.md` SHA256 `e56cc485821798177561047c3c94a3130091ef612623b3b85d466f6ad68d9e75`; `src/pib/core/research_review.py` SHA256 `3cebac9e7ab7c9e8cccbbaa57333d39ed40c6deb980c79ae9b0041a9156587ec`

Scenario `SCN-RES05-POSITIVE-01@v1`; requires DETERMINISTIC; retained assessment state **NOT_RUN**.

Outstanding acceptance evidence: Fixture path mapped; real source-inspection sufficiency quality remains unestablished. No current pilot execution; fixture proves representation/guard only.

Retained evidence: none

Mapping `MAP-001` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_research_review.py::test_honest_insufficiency_is_qualified_outcome`; exists=True; collection=COLLECTED; execution=RECORDED.

Contract-level qualification only; does not independently verify source absence.

- **PASS** `tests/unit/test_research_review.py::test_honest_insufficiency_is_qualified_outcome[PARTIAL]`; 0.008 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_research_review.py::test_honest_insufficiency_is_qualified_outcome[INCONCLUSIVE]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 2}.

### RES-05-B02

Material grounded objections veto false acceptance and changed claims require fresh review.

Never publish a materially objected or stale proposal solely because evaluator says ACCEPT.

Sources: `docs/architecture/core-invariants.md` SHA256 `e56cc485821798177561047c3c94a3130091ef612623b3b85d466f6ad68d9e75`; `src/pib/core/research_review.py` SHA256 `3cebac9e7ab7c9e8cccbbaa57333d39ed40c6deb980c79ae9b0041a9156587ec`

Scenario `SCN-RES05-NEGATIVE-02@v1`; requires DETERMINISTIC; retained assessment state **NOT_RUN**.

Outstanding acceptance evidence: Deterministic guards mapped; evaluator defect detection accuracy not established. Guard acceptance is distinct from evaluator correctness.

Retained evidence: none

Mapping `MAP-002` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_research_review.py::test_material_objection_overrides_false_acceptance_label`; exists=True; collection=COLLECTED; execution=RECORDED.

Material severity veto despite contradictory label.

- **PASS** `tests/unit/test_research_review.py::test_material_objection_overrides_false_acceptance_label[MATERIAL]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_research_review.py::test_material_objection_overrides_false_acceptance_label[CRITICAL]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 2}.

Mapping `MAP-003` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_research_review.py::test_corrected_claim_requires_fresh_review`; exists=True; collection=COLLECTED; execution=RECORDED.

Changed proposal cannot reuse an old review.

- **PASS** `tests/unit/test_research_review.py::test_corrected_claim_requires_fresh_review`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 1}.

### RES-05-B03

Distinguish genuine evidence absence from discovery, retrieval, inspection and reasoning failures; preserve uncertainty.

Never infer source absence from researcher stopping or turn an estimate into exact measurement.

Sources: `docs/architecture/core-invariants.md` SHA256 `e56cc485821798177561047c3c94a3130091ef612623b3b85d466f6ad68d9e75`; `src/pib/core/research_review.py` SHA256 `3cebac9e7ab7c9e8cccbbaa57333d39ed40c6deb980c79ae9b0041a9156587ec`

Scenario `SCN-RES05-SEMANTIC-03@v1`; requires SEMANTIC; retained assessment state **GAP**.

Outstanding acceptance evidence: Dedicated controlled corpus/oracle and approved semantic selector do not exist in this MVP. No fabricated evals selector; source absence remains unknown without replay.

Retained evidence: none

No executable mapping; execution NOT_RUN; adequacy NOT_ESTABLISHED.

### RES-05-B04

Keep historical reporting separate from current evidence and rebind review after evidence/history changes.

Never treat historical-only reporting as fresh support for a current finding.

Sources: `docs/architecture/core-invariants.md` SHA256 `e56cc485821798177561047c3c94a3130091ef612623b3b85d466f6ad68d9e75`; `src/pib/core/research_review.py` SHA256 `3cebac9e7ab7c9e8cccbbaa57333d39ed40c6deb980c79ae9b0041a9156587ec`

Scenario `SCN-RES05-LONGITUDINAL-04@v1`; requires DETERMINISTIC, SEMANTIC, LONGITUDINAL; retained assessment state **NOT_RUN**.

Outstanding acceptance evidence: Temporal contract fixtures mapped; integrated longitudinal sufficiency study still missing. Contributing temporal fence only; no end-to-end semantic reliability claim.

Retained evidence: none

Mapping `MAP-004` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_research_historical_review.py::test_historical_only_evidence_cannot_support_current_findings_even_with_context`; exists=True; collection=COLLECTED; execution=RECORDED.

Historical-only support fence.

- **PASS** `tests/unit/test_research_historical_review.py::test_historical_only_evidence_cannot_support_current_findings_even_with_context`; 0.004 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 1}.

Mapping `MAP-005` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_research_historical_review.py::test_changed_removed_or_replaced_historical_context_invalidates_review`; exists=True; collection=COLLECTED; execution=RECORDED.

Temporal context invalidates stale review.

- **PASS** `tests/unit/test_research_historical_review.py::test_changed_removed_or_replaced_historical_context_invalidates_review`; 0.007 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 1}.

## Limitations

- Only declared selected executions are imported; missing mappings remain NOT_RUN.
- PASS is an assertion outcome, never scenario adequacy or capability acceptance.
- Deterministic fixtures do not establish real-model semantic correctness.
- Integration mappings NOT_RUN: Issue #91 launcher exposes a fixed local_stack witness, not selected native integration/JUnit execution; harness extension excluded here.
- Historical records preserve their identities and original limitations; no CI totals are converted to scenario results.
- Raw receipts/logs/XML remain outside Git. Re-import requires these artifacts; committed summaries alone are not raw-artifact validation or signed attestation.

## Historical context (unchanged; not current scenario executions)
