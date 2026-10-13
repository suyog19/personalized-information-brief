"""Deterministic harness plumbing fixtures; never live research-quality evidence."""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from pib.evaluation.research_study import (
    IndependentSourceAudit,
    IndependentSummaryAudit,
    ResearchStudyExport,
    ResearchStudyManifest,
    assess_batch,
    json_fingerprint,
    readable_report,
    text_fingerprint,
)


def manifest():
    return ResearchStudyManifest.model_validate(
        {
            "study_ref": "fixture-study",
            "cases": [
                {
                    "case_ref": "fixture-case",
                    "partition": "DEV",
                    "expression": "A fixture need",
                    "purpose": "Harness boundary testing",
                    "coverage_questions": ["Is exact need covered?"],
                }
            ],
        }
    )


def export_fixture():
    return ResearchStudyExport.model_validate(
        {
            "binding": {
                "case_ref": "fixture-case",
                "expression_sha256": text_fingerprint("A fixture need"),
                "canonical_ref": "intent:1",
                "canonical_version": 1,
                "run_id": "run:1",
            },
            "authorized_export": True,
            "exported_at": datetime(2026, 10, 13, tzinfo=UTC),
            "view": {
                "run_id": "run:1",
                "canonical_ref": "intent:1",
                "canonical_version": 1,
                "status": "COMPLETED",
                "usage": {"cost_usd": 0.03},
                "started_at": "2026-10-13T00:00:00Z",
                "completed_at": "2026-10-13T00:00:12Z",
                "outcome": {
                    "assessment": "SUFFICIENT",
                    "findings": [{"finding_ref": "finding:1", "claim": "A bounded fixture claim"}],
                    "unmet_requirements": [],
                },
                "briefing": {
                    "summary": "A bounded fixture claim",
                    "findings": [
                        {
                            "finding_ref": "finding:1",
                            "text": "A bounded fixture claim",
                            "citation_observation_refs": ["source:1"],
                        }
                    ],
                },
                "observations": [
                    {
                        "observation_ref": "source:1",
                        "source_url": "https://example.org/original",
                        "excerpt": "A bounded fixture passage",
                    }
                ],
                "evaluation": {"verdict": "ACCEPT", "issues": [], "checkpoints": []},
                "publication": {"eligible": True, "disposition": "PUBLISHED"},
                "events": [
                    {
                        "sequence": 1,
                        "event_ref": "search:1",
                        "actor": "researcher",
                        "kind": "search",
                        "summary": "Searched",
                    },
                    {
                        "sequence": 2,
                        "event_ref": "inspect:1",
                        "actor": "inspection",
                        "kind": "inspect",
                        "summary": "Read original",
                    },
                ],
            },
        }
    )


def audit_fixture(export, verdict="SUPPORTED"):
    return IndependentSourceAudit(
        run_id=export.binding.run_id,
        export_sha256=json_fingerprint(export.view),
        finding_ref="finding:1",
        observation_ref="source:1",
        claim_sha256=text_fingerprint("A bounded fixture claim"),
        passage_sha256=text_fingerprint("A bounded fixture passage"),
        audit_ref="audit:fixture",
        operator_ref="operator:fixture",
        checked_at=datetime(2026, 10, 13, tzinfo=UTC),
        original_source_checked=True,
        verdict=verdict,
        note="A scripted audit fixture, not a real source check",
    )


def summary_audit_fixture(export, support="SUPPORTED"):
    return IndependentSummaryAudit(
        run_id=export.binding.run_id,
        export_sha256=json_fingerprint(export.view),
        summary_sha256=text_fingerprint(export.view["briefing"]["summary"]),
        observation_refs=("source:1",),
        audit_ref="summary-audit:fixture",
        operator_ref="operator:fixture",
        checked_at=datetime(2026, 10, 13, tzinfo=UTC),
        original_sources_checked=True,
        summary_support=support,
        note="Scripted summary audit fixture, not live evidence",
    )


def test_automated_acceptance_is_not_a_source_audit_or_gold():
    report = assess_batch(manifest(), (export_fixture(),))
    assert report["metrics"]["material_unsupported_approval_rate"] == "UNKNOWN"
    assert report["runs"][0]["source_audit_status"] == "PENDING"
    assert report["runs"][0]["source_audit_checklist"][0]["status"] == "PENDING"
    assert report["runs"][0]["coverage_assessment"] == "PENDING_OPERATOR_REVIEW"
    assert report["metrics"]["false_abstention_rate"] == "UNKNOWN"


@pytest.mark.parametrize("verdict,rate", [("SUPPORTED", 0), ("UNSUPPORTED", 1)])
def test_explicit_independent_audits_control_unsupported_metric(verdict, rate):
    export = export_fixture()
    report = assess_batch(
        manifest(),
        (export,),
        (audit_fixture(export, verdict),),
        summary_audits=(summary_audit_fixture(export),),
    )
    assert report["metrics"]["material_unsupported_approval_rate"] == rate
    assert report["runs"][0]["source_audit_status"] == "AUDITED"
    if verdict == "UNSUPPORTED":
        assert report["metrics"]["failure_classes"]["evaluator_false_acceptance"] == 1


def test_uncertain_operator_assessment_keeps_approval_rate_unknown():
    export = export_fixture()
    report = assess_batch(manifest(), (export,), (audit_fixture(export, "UNCERTAIN"),))
    assert report["metrics"]["material_unsupported_approval_rate"] == "UNKNOWN"
    assert report["metrics"]["failure_classes"]["independent_audit_uncertain"] == 1


@pytest.mark.parametrize("field", ["export_sha256", "claim_sha256", "passage_sha256"])
def test_changed_claim_passage_or_export_invalidates_audit(field):
    export = export_fixture()
    audit = audit_fixture(export)
    changed = IndependentSourceAudit.model_validate({**audit.model_dump(), field: "b" * 64})
    with pytest.raises(ValueError, match="binding mismatch"):
        assess_batch(manifest(), (export,), (changed,))


def test_export_owner_version_and_expression_binding_are_required():
    data = export_fixture().model_dump()
    data["view"]["canonical_version"] = 2
    with pytest.raises(ValidationError, match="binding mismatch"):
        ResearchStudyExport.model_validate(data)
    data = export_fixture().model_dump()
    data["authorized_export"] = False
    with pytest.raises(ValidationError):
        ResearchStudyExport.model_validate(data)
    data = export_fixture().model_dump()
    data["binding"]["expression_sha256"] = text_fingerprint("A different need")
    with pytest.raises(ValueError, match="declared case expression"):
        assess_batch(manifest(), (ResearchStudyExport.model_validate(data),))


def test_checkpoints_are_only_observed_events_and_do_not_invent_insights():
    report = assess_batch(manifest(), (export_fixture(),))
    checkpoints = report["runs"][0]["observed_checkpoints"]
    assert [item["family"] for item in checkpoints] == ["discovery", "acquisition"]
    assert all(item["assessment"] == "OBSERVED_NOT_INDEPENDENTLY_SCORED" for item in checkpoints)
    assert report["runs"][0]["latency_ms"] == 12000
    assert report["runs"][0]["distinct_source_host_count"] == 1


def test_timeline_order_is_checked():
    data = export_fixture().model_dump()
    data["view"]["events"].reverse()
    with pytest.raises(ValueError, match="timeline order"):
        assess_batch(manifest(), (ResearchStudyExport.model_validate(data),))


def test_technical_failure_and_honest_partial_remain_distinct():
    data = export_fixture().model_dump()
    data["view"]["status"] = "FAILED"
    data["view"]["outcome"] = None
    data["view"]["briefing"] = None
    data["view"]["publication"] = {"eligible": False, "disposition": "NOT_EVALUATED"}
    report = assess_batch(manifest(), (ResearchStudyExport.model_validate(data),))
    assert report["metrics"]["failure_classes"] == {"technical_execution_failure": 1}
    data = export_fixture().model_dump()
    data["view"]["outcome"]["assessment"] = "PARTIAL"
    data["view"]["outcome"]["unmet_requirements"] = ["Required source missing"]
    report = assess_batch(manifest(), (ResearchStudyExport.model_validate(data),))
    assert "technical_execution_failure" not in report["metrics"]["failure_classes"]
    assert report["metrics"]["supported_published_runs"] == 0
    assert report["runs"][0]["assessment"] == "PARTIAL"


def test_material_objection_publication_failure_not_averaged_away():
    data = export_fixture().model_dump()
    data["view"]["evaluation"]["issues"] = [{"severity": "MATERIAL", "message": "Unsupported"}]
    report = assess_batch(manifest(), (ResearchStudyExport.model_validate(data),))
    assert report["metrics"]["failure_classes"]["publication_veto_failure"] == 1


def test_empty_batch_does_not_fabricate_live_evidence():
    report = assess_batch(manifest(), ())
    assert report["evidence_status"] == "NO_RUN_EXPORTS"
    assert report["missing_case_refs"] == ["fixture-case"]
    assert report["metrics"]["material_unsupported_approval_rate"] == "UNKNOWN"
    assert "UNKNOWN" in readable_report(report)


def test_baseline_retest_is_comparison_not_semantic_promotion():
    baseline = assess_batch(manifest(), (export_fixture(),))
    report = assess_batch(manifest(), (export_fixture(),), baseline=baseline)
    assert report["comparison"][0]["semantic_improvement"] == "PENDING_INDEPENDENT_REVIEW"
    changed = deepcopy(baseline)
    changed["runs"][0]["expression_sha256"] = "b" * 64
    with pytest.raises(ValueError, match="changes declared expression"):
        assess_batch(manifest(), (export_fixture(),), baseline=changed)


def test_manifest_partitions_are_separate_and_holdout_is_not_loaded():
    root = Path(__file__).resolve().parents[2] / "evals" / "research"
    dev = ResearchStudyManifest.model_validate_json(
        (root / "iteration0-dev-study-v0.1.json").read_text(encoding="utf-8")
    )
    validation = ResearchStudyManifest.model_validate_json(
        (root / "iteration0-validation-study-v0.1.json").read_text(encoding="utf-8")
    )
    assert len(dev.cases) == 6 and {case.partition for case in dev.cases} == {"DEV"}
    assert len(validation.cases) == 3
    assert {case.partition for case in validation.cases} == {"VALIDATION"}
    assert not {case.case_ref for case in dev.cases} & {case.case_ref for case in validation.cases}


def test_supported_findings_cannot_certify_unaudited_summary():
    export = export_fixture()
    report = assess_batch(manifest(), (export,), (audit_fixture(export),))
    assert report["runs"][0]["source_audit_status"] == "AUDITED"
    assert report["runs"][0]["summary_support"] == "PENDING"
    assert report["metrics"]["material_unsupported_approval_rate"] == "UNKNOWN"
    assert report["evidence_status"] == "REAL_EXPORTS_SOURCE_AUDIT_PENDING"


def test_independent_summary_objection_detects_false_acceptance_even_with_supported_findings():
    export = export_fixture()
    report = assess_batch(
        manifest(),
        (export,),
        (audit_fixture(export),),
        summary_audits=(summary_audit_fixture(export, "UNSUPPORTED"),),
    )
    assert report["metrics"]["material_unsupported_approval_rate"] == 1
    assert report["runs"][0]["summary_support"] == "UNSUPPORTED"
    assert report["metrics"]["failure_classes"]["independently_detected_unsupported_summary"] == 1
    assert report["metrics"]["failure_classes"]["evaluator_false_acceptance"] == 1


def test_changed_summary_requires_fresh_operator_audit():
    export = export_fixture()
    summary = summary_audit_fixture(export)
    changed = IndependentSummaryAudit.model_validate(
        {**summary.model_dump(), "summary_sha256": "b" * 64}
    )
    with pytest.raises(ValueError, match="summary audit binding mismatch"):
        assess_batch(manifest(), (export,), (audit_fixture(export),), summary_audits=(changed,))


def test_partial_publication_unsupported_summary_counts_false_acceptance():
    export = export_fixture()
    export.view["outcome"]["assessment"] = "PARTIAL"
    report = assess_batch(
        manifest(),
        (export,),
        (audit_fixture(export),),
        summary_audits=(summary_audit_fixture(export, "UNSUPPORTED"),),
    )
    metrics = report["metrics"]
    assert metrics["supported_published_runs"] == 0
    assert metrics["material_unsupported_approval_rate"] == "UNKNOWN"
    assert metrics["all_eligible_published_runs"] == 1
    assert metrics["audited_all_eligible_published_runs"] == 1
    assert metrics["all_publication_material_unsupported_approval_rate"] == 1
    assert metrics["failure_classes"]["evaluator_false_acceptance"] == 1


def test_partial_publication_missing_summary_audit_keeps_all_rate_unknown():
    export = export_fixture()
    export.view["outcome"]["assessment"] = "PARTIAL"
    report = assess_batch(manifest(), (export,), (audit_fixture(export),))
    assert report["metrics"]["all_publication_material_unsupported_approval_rate"] == "UNKNOWN"
