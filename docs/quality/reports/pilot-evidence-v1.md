# Aggregate capability evidence pilot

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

## BRF-06 - Attention and delivery policy

Authoritative workbook status: **Partial** (row 52). Assessment: DETERMINISTIC_CONTRIBUTIONS_ONLY; FULL_CAPABILITY_NOT_ESTABLISHED. NOT_INFERRED; existing owner decisions unchanged.

### BRF-06-B01

Represent legitimate optional SEND, bounded DEFER and justified SUPPRESS choices under authorized policy.

Do not force communication for every optional finding.

Sources: `docs/architecture/cluster4-attention-intelligence-v0.1.md` SHA256 `795c41d2b04683cb4d47bd4a76bd2685c48ca1819cde038d6887d9234a9a136d`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-BRF06-POSITIVE-01@v1`; requires DETERMINISTIC; retained assessment state **NOT_RUN**.

Outstanding acceptance evidence: OPTIONAL DEFER/SUPPRESS have unit fixtures; OPTIONAL selective SEND/DEFER has MAP-015 PostgreSQL assertions, not executed here. No dedicated OPTIONAL SEND unit selector verified. MAP-014 uses UNRESOLVED policy and is excluded from scenario coverage. Actual decision appropriateness remains semantic work. No new publication or model evaluation claimed.

Retained evidence: none

Mapping `MAP-006` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_attention.py::test_valid_optional_alternatives_are_representable`; exists=True; collection=COLLECTED; execution=RECORDED.

Fixture representation of OPTIONAL DEFER/SUPPRESS/RESEARCH alternatives only; OPTIONAL SEND contributes through MAP-015, not MAP-014; no real relevance judgment.

- **PASS** `tests/unit/test_attention.py::test_valid_optional_alternatives_are_representable[DEFER]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention.py::test_valid_optional_alternatives_are_representable[SUPPRESS]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention.py::test_valid_optional_alternatives_are_representable[RESEARCH]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 3}.

Mapping `MAP-015` (SCENARIO_CONTRIBUTION), selector `tests/integration/test_attention.py::test_recovery_publication_cannot_fulfil_a_different_decisions_unpublished_findings`; exists=True; collection=UNVERIFIED; execution=NOT_RUN.

OPTIONAL policy with selective SEND/DEFER: asserts publication exposure includes only the selected finding and retains the other pending commitment. Deterministic PostgreSQL fixture, NOT_RUN; no semantic appropriateness claim.

### BRF-06-B02

Preserve protected findings, independent vetoes and deterministic publication authority despite low relevance.

No protected finding may be silently filtered even with independent ACCEPT.

Sources: `docs/architecture/cluster4-attention-intelligence-v0.1.md` SHA256 `795c41d2b04683cb4d47bd4a76bd2685c48ca1819cde038d6887d9234a9a136d`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-BRF06-NEGATIVE-02@v1`; requires DETERMINISTIC; retained assessment state **NOT_RUN**.

Outstanding acceptance evidence: Fixture protection mapped; real evaluator false-accept/reject rates unknown. No relaxation of existing guards.

Retained evidence: none

Mapping `MAP-007` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_attention.py::test_protected_findings_cannot_be_filtered_even_with_accept`; exists=True; collection=COLLECTED; execution=RECORDED.

Critical protected-finding guard.

- **PASS** `tests/unit/test_attention.py::test_protected_findings_cannot_be_filtered_even_with_accept[DEFER]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention.py::test_protected_findings_cannot_be_filtered_even_with_accept[SUPPRESS]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention.py::test_protected_findings_cannot_be_filtered_even_with_accept[RESEARCH]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention.py::test_protected_findings_cannot_be_filtered_even_with_accept[BLOCK]`; 0.002 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 4}.

### BRF-06-B03

Judge relevance, novelty, uncertainty and justified silence from authorized full context while distinguishing actual exposure from reading.

Do not label a repeated delivered fact as new or assume delivery proves reading.

Sources: `docs/architecture/cluster4-attention-intelligence-v0.1.md` SHA256 `795c41d2b04683cb4d47bd4a76bd2685c48ca1819cde038d6887d9234a9a136d`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-BRF06-SEMANTIC-03@v1`; requires SEMANTIC; retained assessment state **INCONCLUSIVE**.

Outstanding acceptance evidence: Historical B recognized delivery but failed reference admission; C and personalized pair unrun; prompt-version mismatch retained. Original BLOCKED result is not semantic success or evaluator-error proof.

Retained evidence: EVD-C4-HISTORY

No executable mapping; execution NOT_RUN; adequacy NOT_ESTABLISHED.

### BRF-06-B04

Conserve outstanding commitments through defer, reconsideration, actual publication and justified silence.

Never fulfil a commitment from a proposal, duplicate exposure, or lose unsent obligations.

Sources: `docs/architecture/cluster4-attention-intelligence-v0.1.md` SHA256 `795c41d2b04683cb4d47bd4a76bd2685c48ca1819cde038d6887d9234a9a136d`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-BRF06-LONGITUDINAL-04@v1`; requires DETERMINISTIC, SEMANTIC, LONGITUDINAL; retained assessment state **INCONCLUSIVE**.

Outstanding acceptance evidence: Existing integration fixture not run here; historical semantic continuation is blocked and incomplete. Deterministic fixture does not repair historical meaning or establish longitudinal semantic acceptance.

Retained evidence: EVD-C4-HISTORY, EVD-C4-CLOSURE

Mapping `MAP-008` (SCENARIO_CONTRIBUTION), selector `tests/integration/test_attention.py::test_three_investigations_defer_reconsider_publish_then_justified_silence`; exists=True; collection=UNVERIFIED; execution=NOT_RUN.

Deterministic durable transition sequence; no real-model continuity assurance.

### Component context (excluded from scenario coverage)

Mapping `MAP-014` (COMPONENT_ONLY), selector `tests/unit/test_attention.py::test_holistic_two_calls_and_input_identity_minimization`; exists=True; collection=COLLECTED; execution=RECORDED.

Default SEND with UNRESOLVED policy and conservative protection; two-call envelope and identity minimization only. Does not verify OPTIONAL SEND; excluded from scenario/behavior coverage.

- **PASS** `tests/unit/test_attention.py::test_holistic_two_calls_and_input_identity_minimization`; 0.005 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=False; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 1}.

## USR-09 - Feedback-driven learning

Authoritative workbook status: **Partial** (row 45). Assessment: DETERMINISTIC_CONTRIBUTIONS_ONLY; FULL_CAPABILITY_NOT_ESTABLISHED. NOT_INFERRED; existing owner decisions unchanged.

### USR-09-B01

Apply permitted learning proposals as scoped reversible changes; distinguish brief feedback from established durable preference.

Never promote a one-brief reaction automatically into permanent user or public world truth.

Sources: `docs/architecture/user-understanding-and-personalization-v0.1.md` SHA256 `50e419d99f22d41267086eb09730113de086bd9106f34d4238f65cbb900bbb5e`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-USR09-POSITIVE-01@v1`; requires DETERMINISTIC; retained assessment state **GAP**.

Outstanding acceptance evidence: General learner operations and feedback reference fence exist; brief-feedback-to-learning integration deferred to Cluster 5. Component contribution only; full USR-09 promise unimplemented.

Retained evidence: none

Mapping `MAP-009` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities`; exists=True; collection=COLLECTED; execution=RECORDED.

General learner operation mapping; no brief-feedback ingestion.

- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities[CREATE]`; 0.008 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities[REFINE]`; 0.004 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities[MERGE]`; 0.005 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities[SPLIT]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities[RETIRE]`; 0.004 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 5}.

Mapping `MAP-010` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_attention_feedback_reference_boundary.py::test_scoped_feedback_is_a_basis_not_durable_personal_knowledge`; exists=True; collection=COLLECTED; execution=RECORDED.

USR-08/Attention boundary contribution, not durable USR-09 learning.

- **PASS** `tests/unit/test_attention_feedback_reference_boundary.py::test_scoped_feedback_is_a_basis_not_durable_personal_knowledge[basis]`; 0.007 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention_feedback_reference_boundary.py::test_scoped_feedback_is_a_basis_not_durable_personal_knowledge[personalization]`; 0.005 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_attention_feedback_reference_boundary.py::test_scoped_feedback_is_a_basis_not_durable_personal_knowledge[user_knowledge]`; 0.004 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 3}.

### USR-09-B02

Reject unsupported learning changes and consent-revoked writes; protect scoped facts and the existing learner fidelity veto.

No inferred preference or failed review may bypass consent or write unsupported prose.

Sources: `docs/architecture/user-understanding-and-personalization-v0.1.md` SHA256 `50e419d99f22d41267086eb09730113de086bd9106f34d4238f65cbb900bbb5e`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-USR09-NEGATIVE-02@v1`; requires DETERMINISTIC; retained assessment state **GAP**.

Outstanding acceptance evidence: General consent/fidelity fixtures contribute; feedback-driven path is not implemented. These checks cannot establish feedback-loop safety.

Retained evidence: none

Mapping `MAP-011` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_knowledge_learning_agent.py::test_failed_review_discards_all_prose_and_leaves_knowledge_unchanged`; exists=True; collection=COLLECTED; execution=RECORDED.

General learner fidelity veto.

- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_failed_review_discards_all_prose_and_leaves_knowledge_unchanged[REJECT]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_failed_review_discards_all_prose_and_leaves_knowledge_unchanged[REVISE]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
- **PASS** `tests/unit/test_knowledge_learning_agent.py::test_failed_review_discards_all_prose_and_leaves_knowledge_unchanged[PASS]`; 0.003 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 3}.

Mapping `MAP-012` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_user_knowledge_foundation.py::test_consent_change_fences_queued_write`; exists=True; collection=COLLECTED; execution=RECORDED.

General learning consent fence.

- **PASS** `tests/unit/test_user_knowledge_foundation.py::test_consent_change_fences_queued_write`; 0.001 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
  Artifact `file:///C:/Users/ADMIN/AppData/Local/Temp/pii-qe-pilot-90d1e81bfdd94d8182380625bda464ca/junit.xml`, SHA256 `9a36c3572f7ebdf4da2d9b64df6653e93de4cd7e56f7eb98fc802a18529bf3c4`.
Retained attempts: {'PASS': 1}.

### USR-09-B03

Interpret feedback within task scope and future utility; preserve uncertainty and explicit-intent precedence; permit no learning.

Never generalize a transient dislike into a global preference or override explicit current intent.

Sources: `docs/architecture/user-understanding-and-personalization-v0.1.md` SHA256 `50e419d99f22d41267086eb09730113de086bd9106f34d4238f65cbb900bbb5e`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-USR09-SEMANTIC-03@v1`; requires SEMANTIC; retained assessment state **GAP**.

Outstanding acceptance evidence: Feedback-loop implementation, independent calibration and approved semantic mapping deferred; no selector invented. No INVALID_EVALUATION label without adjudicated evidence.

Retained evidence: none

No executable mapping; execution NOT_RUN; adequacy NOT_ESTABLISHED.

### USR-09-B04

Carry scoped corrections/retirements across time without resurrecting deleted or revoked understanding; measure matched benefit separately.

No stale background write may resurrect deleted knowledge or claim personalized benefit from a prettier answer.

Sources: `docs/architecture/user-understanding-and-personalization-v0.1.md` SHA256 `50e419d99f22d41267086eb09730113de086bd9106f34d4238f65cbb900bbb5e`; `docs/implementation/cluster4-engineering-integration-v0.1.md` SHA256 `6e74c59c18bcd76e511c13cb2d819df594f648b3a2214853dbf47b357cfb1414`

Scenario `SCN-USR09-LONGITUDINAL-04@v1`; requires DETERMINISTIC, SEMANTIC, LONGITUDINAL; retained assessment state **GAP**.

Outstanding acceptance evidence: General delete fence mapped; durable feedback loop and paired adaptation remain deferred to Cluster 5. No longitudinal personalized benefit established.

Retained evidence: none

Mapping `MAP-013` (SCENARIO_CONTRIBUTION), selector `tests/unit/test_user_knowledge_foundation.py::test_delete_and_clear_fence_stale_background_updates`; exists=True; collection=COLLECTED; execution=RECORDED.

General deletion boundary only; not feedback adaptation.

- **PASS** `tests/unit/test_user_knowledge_foundation.py::test_delete_and_clear_fence_stale_background_updates`; 0.001 s; run `41e633570fbc4462bda6c7bc9a6f0129`; call executed=True; scenario contribution=True; mapping version `a7a552024bb55591638effecbe8d02936713f505e2990e41e15ae0dfb7dd2485`.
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

- EVD-C4-HISTORY: `evals/attention/results/cluster4-historical-meaning-20261017.json`, SHA256 `197ec0f1f06e60e7d3e43a44cb0eb68c0a93617c8e0e2aee04258c5578f6d0b4`, source `33347ef8d9d26efbad8126f3eee43acded7034f6`, run `res_15e2826a18ff9e029e757c5ece3d68bc`, original BLOCKED. B admission failed; C/personalized sequence unrun; original versions, failures and financial uncertainty preserved.
- EVD-C4-CLOSURE: `evals/attention/results/cluster4-closure-20261017.json`, SHA256 `817a150e1ae7a7b24427f58e42865df1b139f2307c91306546219aa46d908de8`, source `e62c23face761a1d53860c941d21355f712faaa8`, run `cluster4-closure-20261017`, original REVISE / BLOCKED. Original independent whole-journey objections remain; no new assertion of acceptance or learning.
