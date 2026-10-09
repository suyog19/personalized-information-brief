"""Deterministic boundary tests for research contracts (no paid calls)."""

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from pib.core.research import (
    Briefing,
    BriefingFinding,
    CanonicalIntentLink,
    EvidenceAssessment,
    Finding,
    ResearchAssessment,
    ResearchOutcome,
    ResearchRun,
    ResearchState,
    RetrievalStatus,
    SourceObservation,
    StopReason,
    SupportStatus,
    validate_briefing_references,
)


def fixture_objects():
    now = datetime.now(UTC)
    intent = CanonicalIntentLink(canonical_ref="intent:a", canonical_version=1)
    observation = SourceObservation(
        observation_ref="source:1", source_url="https://example.org/study",
        retrieved_at=now, retrieval_status=RetrievalStatus.RETRIEVED,
        tool_operation_ref="operation:1", content_sha256="a" * 64,
        excerpt="The study reports a bounded empirical result.",
    )
    assessment = EvidenceAssessment(
        assessment_ref="assessment:1", observation_ref="source:1",
        claim="A study reports a bounded empirical result.",
        supporting_excerpt=observation.excerpt, support=SupportStatus.SUPPORTED,
    )
    finding = Finding(
        finding_ref="finding:1", claim=assessment.claim,
        assessment_refs=("assessment:1",),
    )
    outcome = ResearchOutcome(
        outcome_ref="outcome:1", run_ref="research:1", intent=intent,
        assessment=ResearchAssessment.SUFFICIENT,
        stop_reason=StopReason.EVIDENCE_SUFFICIENT,
        findings=(finding,), evaluated_at=now,
    )
    briefing = Briefing(
        briefing_ref="briefing:1", outcome_ref="outcome:1",
        run_ref="research:1", intent=intent, title="Research update",
        summary="One supported finding.", observed_through=now,
        findings=(BriefingFinding(
            finding_ref="finding:1", text=finding.claim,
            citation_observation_refs=("source:1",),
        ),),
    )
    return observation, assessment, outcome, briefing


def test_briefing_reference_closure():
    observation, assessment, outcome, briefing = fixture_objects()
    validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_fabricated_source_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    bad = briefing.model_copy(update={"findings": (
        briefing.findings[0].model_copy(
            update={"citation_observation_refs": ("source:invented",)}
        ),
    )})
    with pytest.raises(ValueError, match="unsupported or unknown"):
        validate_briefing_references(bad, outcome, (assessment,), (observation,))


def test_unsupported_claim_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    disputed = assessment.model_copy(update={"support": SupportStatus.DISPUTED})
    with pytest.raises(ValueError, match="no supported evidence"):
        validate_briefing_references(briefing, outcome, (disputed,), (observation,))


def test_stale_intent_version_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    old = briefing.model_copy(update={
        "intent": CanonicalIntentLink(canonical_ref="intent:a", canonical_version=2)
    })
    with pytest.raises(ValueError, match="lineage"):
        validate_briefing_references(old, outcome, (assessment,), (observation,))


def test_missing_observation_rejected():
    _, assessment, outcome, briefing = fixture_objects()
    with pytest.raises(ValueError, match="missing source"):
        validate_briefing_references(briefing, outcome, (assessment,), ())


def test_strict_extra_fields():
    observation, _, _, _ = fixture_objects()
    with pytest.raises(ValidationError):
        SourceObservation.model_validate({
            **observation.model_dump(mode="json"), "untrusted_extra": "x"
        })


def test_url_must_be_http_and_excerpt_requires_hash():
    observation, _, _, _ = fixture_objects()
    with pytest.raises(ValidationError):
        SourceObservation.model_validate({
            **observation.model_dump(mode="json"), "source_url": "file:///etc/passwd"
        })
    with pytest.raises(ValidationError):
        SourceObservation.model_validate({
            **observation.model_dump(mode="json"), "content_sha256": None
        })


def test_terminal_state_consistency():
    now = datetime.now(UTC)
    with pytest.raises(ValidationError):
        ResearchRun(
            run_ref="research:1", tracking_ref="tracking:1",
            owner_scope="owner:1", intent=CanonicalIntentLink(
                canonical_ref="intent:1", canonical_version=1
            ), state=ResearchState.COMPLETED, started_at=now,
        )


def test_inconclusive_cannot_assert_findings():
    _, _, outcome, _ = fixture_objects()
    with pytest.raises(ValidationError):
        ResearchOutcome.model_validate({
            **outcome.model_dump(mode="json"),
            "assessment": "INCONCLUSIVE",
        })


def test_sufficiency_cannot_hide_unmet_requirements():
    _, _, outcome, _ = fixture_objects()
    with pytest.raises(ValidationError):
        ResearchOutcome.model_validate({
            **outcome.model_dump(mode="json"),
            "unmet_requirements": ["Required source not found"],
        })
