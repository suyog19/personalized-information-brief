# PII Quality Engineering — 10-capability traceability pilot v0.1

**Issue:** [#105](https://github.com/suyog19/personalized-information-brief/issues/105) · **Parent:** [#104](https://github.com/suyog19/personalized-information-brief/issues/104) · **Management view:** [GitHub Project #4](https://github.com/users/suyog19/projects/4)

**Status:** PROPOSED FOR REVIEW. This is a human-readable view of the [versioned pilot mapping](traceability-pilot-10-v0.1.json), **not** the authoritative `registry-v0.1.json`. Nothing here changes the 78-capability workbook, its implementation statuses, prior accepted semantics, quality assessment or owner decisions.

## Why this pilot exists

Demonstrate the chain **Capability ID → Expected Behavior ID → Test Case ID → executed test evidence → residual gap** for ten representative capabilities, using the existing architecture, versioned IDs and actual CI evidence.

- 10 capabilities (3 existing registry subsets + 7 newly proposed subsets)
- 26 narrowly stated behaviors (12 verbatim from the original registry + 14 proposed/unreviewed)
- 28 behavior-to-test-case links referring to existing native tests; **12** have selected original Phase 2 exact-case mapping receipts, the rest have source + hosted *module/file-level* pass evidence
- 3 semantic behavior requirements intentionally **UNMAPPED**: `RES-05-B03`, `BRF-06-B03`, `USR-09-B03`. Their original registry semantics and gaps are unchanged.

The 28 links are **not** 28 independent freshly executed tests. Some refer to parameterized test functions; the original Phase 2 importer has stronger case-level receipts for only its selected mappings.

## Capability → Behavior → Test Case

| Capability ID | Expected Behavior ID | Definition maturity | Expected behavior | Existing test case ID → native selector and evidence strength |
| --- | --- | --- | --- | --- |
| `INT-02` | `INT-02-B01` | Proposed; unreviewed | Accepted owner-scoped canonical intent preserves immutable version and semantic payload. | `TC-INT02-01@v1` → `tests/unit/test_canonicalization.py::test_acceptance_revision_history_and_canonical_shape` (HOSTED_MODULE_PASS_INFERENCE) |
| `INT-02` | `INT-02-B02` | Proposed; unreviewed | Stale edits cannot overwrite a newer canonical intent version. | `TC-INT02-02@v1` → `tests/unit/test_canonicalization.py::test_v2_cannot_be_overwritten_by_expected_v1` (HOSTED_MODULE_PASS_INFERENCE) |
| `FUL-05` | `FUL-05-B01` | Proposed; unreviewed | Repeated recurring ticks preserve occurrence identity and bounded catch-up. | `TC-FUL05-01@v1` → `tests/integration/test_recurring_fulfilment.py::test_duplicate_ticks_catch_up_only_latest_and_keep_occurrence_identity` (HOSTED_MODULE_PASS_INFERENCE) |
| `FUL-05` | `FUL-05-B02` | Proposed; unreviewed | Owner pause, resume and completion transitions reject stale and foreign-owner writes. | `TC-FUL05-02@v1` → `tests/integration/test_recurring_fulfilment.py::test_pause_resume_completion_edit_and_owner_fences` (HOSTED_MODULE_PASS_INFERENCE) |
| `RES-03` | `RES-03-B01` | Proposed; unreviewed | Inspected original source section retains exact selected passage, offset, content hash and lineage. | `TC-RES03-01@v1` → `tests/unit/test_research_source_tools.py::test_selected_section_not_repeated_irrelevant_prefix_and_exact_hash` (HOSTED_MODULE_PASS_INFERENCE) |
| `RES-03` | `RES-03-B02` | Proposed; unreviewed | Unavailable original content is not admitted as inspected evidence. | `TC-RES03-02@v1` → `tests/unit/test_research_source_tools.py::test_unavailable_content_is_never_observation` (HOSTED_MODULE_PASS_INFERENCE) |
| `RES-05` | `RES-05-B01` | Existing registry | Preserve honest partial/inconclusive findings and required-source limitations as qualified outcomes. | `TC-RES05-01-MAP-001@v1` → `tests/unit/test_research_review.py::test_honest_insufficiency_is_qualified_outcome` (EXACT_CASE_RECEIPT) |
| `RES-05` | `RES-05-B02` | Existing registry | Material grounded objections veto false acceptance and changed claims require fresh review. | `TC-RES05-01-MAP-002@v1` → `tests/unit/test_research_review.py::test_material_objection_overrides_false_acceptance_label` (EXACT_CASE_RECEIPT); `TC-RES05-02-MAP-003@v1` → `tests/unit/test_research_review.py::test_corrected_claim_requires_fresh_review` (EXACT_CASE_RECEIPT) |
| `RES-05` | `RES-05-B03` | Existing registry | Distinguish genuine evidence absence from discovery, retrieval, inspection and reasoning failures; preserve uncertainty. | **UNMAPPED** |
| `RES-05` | `RES-05-B04` | Existing registry | Keep historical reporting separate from current evidence and rebind review after evidence/history changes. | `TC-RES05-01-MAP-004@v1` → `tests/unit/test_research_historical_review.py::test_historical_only_evidence_cannot_support_current_findings_even_with_context` (EXACT_CASE_RECEIPT); `TC-RES05-02-MAP-005@v1` → `tests/unit/test_research_historical_review.py::test_changed_removed_or_replaced_historical_context_invalidates_review` (EXACT_CASE_RECEIPT) |
| `WLD-02` | `WLD-02-B01` | Proposed; unreviewed | Authorized historical relationship and its exact endpoints are supplied to the same independent review context. | `TC-WLD02-01@v1` → `tests/integration/test_world_relationship_admission.py::test_admission_retrieves_relationship_for_shared_independent_review_and_atomic_gate` (HOSTED_MODULE_PASS_INFERENCE) |
| `WLD-02` | `WLD-02-B02` | Proposed; unreviewed | Missing or unauthorized historical relationships are rejected before a semantic call. | `TC-WLD02-02@v1` → `tests/integration/test_world_relationship_admission.py::test_known_missing_or_unauthorized_relationship_admission_fails_before_semantic_calls` (HOSTED_MODULE_PASS_INFERENCE) |
| `USR-03` | `USR-03-B01` | Proposed; unreviewed | Owner consent supports independent learning and personalization controls with version/replay safety. | `TC-USR03-01@v1` → `tests/unit/test_knowledge_product.py::test_owner_api_projection_consent_cas_replay_and_logical_deletion` (HOSTED_MODULE_PASS_INFERENCE) |
| `USR-03` | `USR-03-B02` | Proposed; unreviewed | Consent revocation during learning prevents stale background writes from resurrecting knowledge. | `TC-USR03-02@v1` → `tests/integration/test_product_knowledge_journey.py::test_background_failure_and_revocation_during_learning_cannot_resurrect` (HOSTED_MODULE_PASS_INFERENCE) |
| `USR-09` | `USR-09-B01` | Existing registry | Apply permitted learning proposals as scoped reversible changes; distinguish brief feedback from established durable preference. | `TC-USR09-01-MAP-009@v1` → `tests/unit/test_knowledge_learning_agent.py::test_single_call_maps_all_operations_with_platform_identities` (EXACT_CASE_RECEIPT); `TC-USR09-02-MAP-010@v1` → `tests/unit/test_attention_feedback_reference_boundary.py::test_scoped_feedback_is_a_basis_not_durable_personal_knowledge` (EXACT_CASE_RECEIPT) |
| `USR-09` | `USR-09-B02` | Existing registry | Reject unsupported learning changes and consent-revoked writes; protect scoped facts and the existing learner fidelity veto. | `TC-USR09-01-MAP-011@v1` → `tests/unit/test_knowledge_learning_agent.py::test_failed_review_discards_all_prose_and_leaves_knowledge_unchanged` (EXACT_CASE_RECEIPT); `TC-USR09-02-MAP-012@v1` → `tests/unit/test_user_knowledge_foundation.py::test_consent_change_fences_queued_write` (EXACT_CASE_RECEIPT) |
| `USR-09` | `USR-09-B03` | Existing registry | Interpret feedback within task scope and future utility; preserve uncertainty and explicit-intent precedence; permit no learning. | **UNMAPPED** |
| `USR-09` | `USR-09-B04` | Existing registry | Carry scoped corrections/retirements across time without resurrecting deleted or revoked understanding; measure matched benefit separately. | `TC-USR09-01-MAP-013@v1` → `tests/unit/test_user_knowledge_foundation.py::test_delete_and_clear_fence_stale_background_updates` (EXACT_CASE_RECEIPT) |
| `BRF-06` | `BRF-06-B01` | Existing registry | Represent legitimate optional SEND, bounded DEFER and justified SUPPRESS choices under authorized policy. | `TC-BRF06-01-MAP-006@v1` → `tests/unit/test_attention.py::test_valid_optional_alternatives_are_representable` (EXACT_CASE_RECEIPT); `TC-BRF06-02-MAP-015@v1` → `tests/integration/test_attention.py::test_recovery_publication_cannot_fulfil_a_different_decisions_unpublished_findings` (HOSTED_MODULE_PASS_INFERENCE) |
| `BRF-06` | `BRF-06-B02` | Existing registry | Preserve protected findings, independent vetoes and deterministic publication authority despite low relevance. | `TC-BRF06-01-MAP-007@v1` → `tests/unit/test_attention.py::test_protected_findings_cannot_be_filtered_even_with_accept` (EXACT_CASE_RECEIPT) |
| `BRF-06` | `BRF-06-B03` | Existing registry | Judge relevance, novelty, uncertainty and justified silence from authorized full context while distinguishing actual exposure from reading. | **UNMAPPED** |
| `BRF-06` | `BRF-06-B04` | Existing registry | Conserve outstanding commitments through defer, reconsideration, actual publication and justified silence. | `TC-BRF06-01-MAP-008@v1` → `tests/integration/test_attention.py::test_three_investigations_defer_reconsider_publish_then_justified_silence` (HOSTED_MODULE_PASS_INFERENCE) |
| `UX-02` | `UX-02-B01` | Proposed; unreviewed | Authenticated user can list, open, edit and remove saved intent items through the UI. | `TC-UX02-01@v1` → `web/src/App.test.tsx::lists saved items, opens details, edits, and removes after confirmation` (HOSTED_MODULE_PASS_INFERENCE) |
| `UX-02` | `UX-02-B02` | Proposed; unreviewed | UI reports edit conflicts and provides a safe refresh path. | `TC-UX02-02@v1` → `web/src/App.test.tsx::shows a refreshable friendly edit conflict` (HOSTED_MODULE_PASS_INFERENCE) |
| `PLT-05` | `PLT-05-B01` | Proposed; unreviewed | Concurrent research budget reservations enforce one global authorization and protect reserved allowance. | `TC-PLT05-01@v1` → `tests/integration/test_integrated_research_storage.py::test_global_concurrent_budget_exposure_and_protected_uat_reserve` (HOSTED_MODULE_PASS_INFERENCE) |
| `PLT-05` | `PLT-05-B02` | Proposed; unreviewed | Unknown provider charges remain reserved and prevent fresh unapproved evaluation dispatch. | `TC-PLT05-02@v1` → `tests/unit/test_briefing_evaluation.py::test_uncertain_charge_is_retained_and_cannot_retry_or_continue` (HOSTED_MODULE_PASS_INFERENCE) |

**Prohibited behavior:** All new and inherited definitions also include a separate `prohibited` condition in the JSON. A "passed" representative selector verifies only its own assertions, not every variant of the expected and prohibited behavior.

## Evidence meaning

**EXACT_CASE_RECEIPT** — selected native cases from the original [Phase 2 execution import](reports/pilot-evidence-v1.json), mapped by an existing `MAP-` ID; original execution identities and status remain in that report. Where one selector was parameterized, the map may contain multiple executed exact node IDs; don't multiply those into new test executions.

**HOSTED_MODULE_PASS_INFERENCE** — the corresponding Python unit/integration module or Vitest file was included in [Foundation CI run 39125380783](https://github.com/suyog19/personalized-information-brief/actions/runs/39125380783) and the entire job passed with zero Python skips (1,661 Python FAST, 446 integration, 131 frontend). Individual Python node-level JUnit was not separately imported here. The tested merge commit `568fae52aa661cf0db8513fb40fbd8b43de5e5d7` and the baseline merge commit `ff762a4401eb5b5111eb2a7fb452b6fc19efde90` share Git tree `00c32cc86e1bc736c9abeba5f9785aff8d099337`.

**UNMAPPED** — a necessary behavior does not yet have a suitable reviewed executable mapping. This is NOT_RUN/GAP, not a failing execution.

Existing registry mapping `MAP-014` is **COMPONENT_ONLY**, with no reviewed scenario/behavior edge. This remains unchanged and is not counted as a scenario pass. `MAP-008` and `MAP-015` were not part of Phase 2's selected receipts; they have only hosted-module inference in this pilot.

## What must happen before scaling to 78

1. Review the 14 proposed behavior definitions for completeness, real product semantics, expected/prohibited outcomes and traceability to original source contracts. The 12 original registered behaviors retain their definitions unchanged.
2. Check the 14 proposed native selectors as appropriate test contributions; tag any behavior needing additional negative, semantic, longitudinal, integration or cross-user cases. Do not equate one passing unit test to complete capability adequacy.
3. Confirm approved `Behavior ID → Scenario ID → Test Case ID` naming and mapping conventions before promoting into the authoritative registry. Extend existing registry and its schema **in place** with reviewed mapping versions and file digests; don't create a second permanent test registry.
4. Connect the ten corresponding **existing GitHub Project draft items** to this source document and reflect gaps/ownership when an authorized Projects v2 writer is available. Do not create one Issue per behavior/test.
5. Scale the same approach through all **78 capability IDs**, followed by 11 NFR families. Preserve `TO_DEFINE` as a spec maturity label, not an implementation status.

**Out of scope:** extra real-model calls, new test cases or test harnesses, changing workbook statuses, altering Cluster 5 PR #90, acting on Codex's separate Issue #101 work, hosted CI/push/PR/merge beyond this documentation branch. No formal owner acceptance or new full-capability PASS is claimed.
