"""Deterministic boundary tests for research contracts (no paid calls)."""

from datetime import UTC, datetime, timedelta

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


def fixture_objects() -> tuple[SourceObservation, EvidenceAssessment, ResearchOutcome, Briefing]:
    now = datetime(2026, 10, 9, tzinfo=UTC)
    intent = CanonicalIntentLink(canonical_ref="intent:a", canonical_version=1)
    observation = SourceObservation(
        observation_ref="source:1",
        source_url="https://example.org/study",
        retrieved_at=now,
        retrieval_status=RetrievalStatus.RETRIEVED,
        tool_operation_ref="operation:1",
        content_sha256="a" * 64,
        excerpt="The study reports a bounded empirical result.",
    )
    assessment = EvidenceAssessment(
        assessment_ref="assessment:1",
        observation_ref="source:1",
        claim="A study reports a bounded empirical result.",
        supporting_excerpt=observation.excerpt,
        support=SupportStatus.SUPPORTED,
    )
    finding = Finding(
        finding_ref="finding:1",
        claim=assessment.claim,
        assessment_refs=("assessment:1",),
    )
    outcome = ResearchOutcome(
        outcome_ref="outcome:1",
        run_ref="research:1",
        intent=intent,
        assessment=ResearchAssessment.SUFFICIENT,
        stop_reason=StopReason.EVIDENCE_SUFFICIENT,
        findings=(finding,),
        evaluated_at=now,
    )
    briefing = Briefing(
        briefing_ref="briefing:1",
        outcome_ref="outcome:1",
        run_ref="research:1",
        intent=intent,
        title="Research update",
        summary="One supported finding.",
        observed_through=now,
        findings=(
            BriefingFinding(
                finding_ref="finding:1",
                text=finding.claim,
                citation_observation_refs=("source:1",),
            ),
        ),
    )
    return observation, assessment, outcome, briefing


def test_briefing_reference_closure():
    observation, assessment, outcome, briefing = fixture_objects()
    validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_fabricated_source_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    bad = briefing.model_copy(
        update={
            "findings": (
                briefing.findings[0].model_copy(
                    update={"citation_observation_refs": ("source:invented",)}
                ),
            )
        }
    )
    with pytest.raises(ValueError, match="unsupported or unknown"):
        validate_briefing_references(bad, outcome, (assessment,), (observation,))


def test_unsupported_claim_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    disputed = assessment.model_copy(update={"support": SupportStatus.DISPUTED})
    with pytest.raises(ValueError, match="no supported evidence"):
        validate_briefing_references(briefing, outcome, (disputed,), (observation,))


def test_stale_intent_version_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    old = briefing.model_copy(
        update={"intent": CanonicalIntentLink(canonical_ref="intent:a", canonical_version=2)}
    )
    with pytest.raises(ValueError, match="lineage"):
        validate_briefing_references(old, outcome, (assessment,), (observation,))


def test_missing_observation_rejected():
    _, assessment, outcome, briefing = fixture_objects()
    with pytest.raises(ValueError, match="missing source"):
        validate_briefing_references(briefing, outcome, (assessment,), ())


def test_strict_extra_fields():
    observation, _, _, _ = fixture_objects()
    with pytest.raises(ValidationError):
        SourceObservation.model_validate(
            {**observation.model_dump(mode="json"), "untrusted_extra": "x"}
        )


def test_url_must_be_http_and_excerpt_requires_hash():
    observation, _, _, _ = fixture_objects()
    with pytest.raises(ValidationError):
        SourceObservation.model_validate(
            {**observation.model_dump(mode="json"), "source_url": "file:///etc/passwd"}
        )
    with pytest.raises(ValidationError):
        SourceObservation.model_validate(
            {**observation.model_dump(mode="json"), "content_sha256": None}
        )


def test_terminal_state_consistency():
    now = datetime.now(UTC)
    with pytest.raises(ValidationError):
        ResearchRun(
            run_ref="research:1",
            tracking_ref="tracking:1",
            owner_scope="owner:1",
            intent=CanonicalIntentLink(canonical_ref="intent:1", canonical_version=1),
            state=ResearchState.COMPLETED,
            started_at=now,
        )


def test_inconclusive_cannot_assert_findings():
    _, _, outcome, _ = fixture_objects()
    with pytest.raises(ValidationError):
        ResearchOutcome.model_validate(
            {
                **outcome.model_dump(mode="json"),
                "assessment": "INCONCLUSIVE",
            }
        )


def test_sufficiency_cannot_hide_unmet_requirements():
    _, _, outcome, _ = fixture_objects()
    with pytest.raises(ValidationError):
        ResearchOutcome.model_validate(
            {
                **outcome.model_dump(mode="json"),
                "unmet_requirements": ["Required source not found"],
            }
        )


@pytest.mark.parametrize("field", ["outcome_ref", "run_ref"])
def test_cross_run_or_outcome_lineage_rejected(field):
    observation, assessment, outcome, briefing = fixture_objects()
    other = Briefing.model_validate({**briefing.model_dump(), field: "other:ref"})
    with pytest.raises(ValueError, match="lineage"):
        validate_briefing_references(other, outcome, (assessment,), (observation,))


def test_different_canonical_identity_rejected():
    observation, assessment, outcome, briefing = fixture_objects()
    other = Briefing.model_validate(
        {
            **briefing.model_dump(),
            "intent": {"canonical_ref": "intent:other", "canonical_version": 1},
        }
    )
    with pytest.raises(ValueError, match="lineage"):
        validate_briefing_references(other, outcome, (assessment,), (observation,))


@pytest.mark.parametrize("duplicate", ["observation", "assessment", "outcome", "briefing"])
def test_duplicate_artifact_identities_rejected(duplicate):
    observation, assessment, outcome, briefing = fixture_objects()
    observations = (observation,) * (2 if duplicate == "observation" else 1)
    assessments = (assessment,) * (2 if duplicate == "assessment" else 1)
    if duplicate == "outcome":
        outcome = ResearchOutcome.model_validate(
            {**outcome.model_dump(), "findings": outcome.findings * 2}
        )
    if duplicate == "briefing":
        briefing = Briefing.model_validate(
            {**briefing.model_dump(), "findings": briefing.findings * 2}
        )
    with pytest.raises(ValueError, match="duplicate"):
        validate_briefing_references(briefing, outcome, assessments, observations)


def test_briefing_cannot_invent_finding_identity():
    observation, assessment, outcome, briefing = fixture_objects()
    invented = BriefingFinding.model_validate(
        {**briefing.findings[0].model_dump(), "finding_ref": "finding:invented"}
    )
    briefing = Briefing.model_validate({**briefing.model_dump(), "findings": (invented,)})
    with pytest.raises(ValueError, match="absent from outcome"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_undisplayed_outcome_finding_still_requires_real_assessment():
    observation, assessment, outcome, briefing = fixture_objects()
    hidden = Finding(
        finding_ref="finding:hidden",
        claim="A second finding omitted from presentation.",
        assessment_refs=("assessment:invented",),
    )
    outcome = ResearchOutcome.model_validate(
        {**outcome.model_dump(), "findings": (*outcome.findings, hidden)}
    )
    with pytest.raises(ValueError, match="lacks evidence assessment"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_competing_observation_must_exist():
    observation, assessment, outcome, briefing = fixture_objects()
    assessment = EvidenceAssessment.model_validate(
        {**assessment.model_dump(), "competing_observation_refs": ("source:invented",)}
    )
    with pytest.raises(ValueError, match="missing competing source"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation,))


@pytest.mark.parametrize("retrieval_status", list(RetrievalStatus))
def test_support_cannot_be_fabricated_for_contentless_observation(retrieval_status):
    observation, assessment, outcome, briefing = fixture_objects()
    observation = SourceObservation.model_validate(
        {
            **observation.model_dump(),
            "retrieval_status": retrieval_status,
            "content_sha256": None,
            "excerpt": None,
        }
    )
    with pytest.raises(ValueError, match="excerpt absent"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_supporting_passage_must_come_from_its_observation():
    observation, assessment, outcome, briefing = fixture_objects()
    assessment = EvidenceAssessment.model_validate(
        {**assessment.model_dump(), "supporting_excerpt": "An invented supporting passage."}
    )
    with pytest.raises(ValueError, match="excerpt absent"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_exact_subpassage_and_partial_retrieval_are_valid_provenance():
    observation, assessment, outcome, briefing = fixture_objects()
    observation = SourceObservation.model_validate(
        {**observation.model_dump(), "retrieval_status": RetrievalStatus.PARTIAL}
    )
    assessment = EvidenceAssessment.model_validate(
        {**assessment.model_dump(), "supporting_excerpt": "bounded empirical result"}
    )
    validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_existing_but_unrelated_source_is_not_a_valid_citation():
    observation, assessment, outcome, briefing = fixture_objects()
    unrelated = SourceObservation.model_validate(
        {**observation.model_dump(), "observation_ref": "source:unrelated"}
    )
    displayed = BriefingFinding.model_validate(
        {**briefing.findings[0].model_dump(), "citation_observation_refs": ("source:unrelated",)}
    )
    briefing = Briefing.model_validate({**briefing.model_dump(), "findings": (displayed,)})
    with pytest.raises(ValueError, match="unsupported or unknown"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation, unrelated))


@pytest.mark.parametrize("support", [SupportStatus.DISPUTED, SupportStatus.INSUFFICIENT])
def test_unresolved_evidence_cannot_be_displayed_as_supported(support):
    observation, assessment, outcome, briefing = fixture_objects()
    assessment = EvidenceAssessment.model_validate({**assessment.model_dump(), "support": support})
    with pytest.raises(ValueError, match="no supported evidence"):
        validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_assessment_requires_passage_and_cannot_compete_with_itself():
    _, assessment, _, _ = fixture_objects()
    with pytest.raises(ValidationError, match="requires source-grounded excerpt"):
        EvidenceAssessment.model_validate({**assessment.model_dump(), "supporting_excerpt": None})
    with pytest.raises(ValidationError, match="compete with itself"):
        EvidenceAssessment.model_validate(
            {**assessment.model_dump(), "competing_observation_refs": (assessment.observation_ref,)}
        )


@pytest.mark.parametrize("field,value", [("excerpt", "text"), ("content_sha256", "a" * 64)])
def test_unavailable_observation_cannot_carry_content(field, value):
    observation, _, _, _ = fixture_objects()
    payload = {
        **observation.model_dump(),
        "retrieval_status": RetrievalStatus.UNAVAILABLE,
        "excerpt": None,
        "content_sha256": None,
        field: value,
    }
    with pytest.raises(ValidationError, match="unavailable source"):
        SourceObservation.model_validate(payload)


@pytest.mark.parametrize("value", ["PRIVATE", "PUBLIC_OTHER"])
def test_nonpublic_information_boundary_rejected(value):
    observation, _, _, _ = fixture_objects()
    with pytest.raises(ValidationError):
        SourceObservation.model_validate(
            {**observation.model_dump(), "information_boundary": value}
        )


@pytest.mark.parametrize("digest", ["a" * 63, "g" * 64, "a" * 64 + "\n"])
def test_malformed_content_fingerprint_rejected(digest):
    observation, _, _, _ = fixture_objects()
    with pytest.raises(ValidationError):
        SourceObservation.model_validate({**observation.model_dump(), "content_sha256": digest})


@pytest.mark.parametrize(
    "model,field",
    [
        ("observation", "excerpt"),
        ("assessment", "claim"),
        ("outcome", "unmet_requirements"),
        ("briefing", "summary"),
    ],
)
def test_required_text_cannot_be_whitespace(model, field):
    objects = dict(
        zip(("observation", "assessment", "outcome", "briefing"), fixture_objects(), strict=True)
    )
    artifact = objects[model]
    value = [" \n\t"] if field == "unmet_requirements" else " \n\t"
    with pytest.raises(ValidationError):
        type(artifact).model_validate({**artifact.model_dump(), field: value})


@pytest.mark.parametrize(
    "index,field", [(0, "retrieved_at"), (2, "evaluated_at"), (3, "observed_through")]
)
def test_observation_and_result_times_require_timezone(index, field):
    artifact = fixture_objects()[index]
    with pytest.raises(ValidationError, match="timezone"):
        type(artifact).model_validate({**artifact.model_dump(), field: datetime(2026, 10, 9)})


def test_research_run_completion_and_time_order():
    now = datetime(2026, 10, 9, tzinfo=UTC)
    payload = {
        "run_ref": "research:1",
        "tracking_ref": "tracking:1",
        "owner_scope": "owner:1",
        "intent": {"canonical_ref": "intent:a", "canonical_version": 1},
        "state": ResearchState.COMPLETED,
        "started_at": now,
        "completed_at": now,
        "outcome_ref": "outcome:1",
    }
    assert ResearchRun.model_validate(payload).outcome_ref == "outcome:1"
    for changes, message in [
        ({"outcome_ref": None}, "requires an outcome"),
        ({"completed_at": now - timedelta(seconds=1)}, "precedes start"),
        ({"started_at": now.replace(tzinfo=None)}, "timezone"),
        ({"completed_at": now.replace(tzinfo=None)}, "timezone"),
        ({"state": ResearchState.RUNNING}, "completion time"),
        ({"state": ResearchState.FAILED}, "only completed"),
    ]:
        with pytest.raises(ValidationError, match=message):
            ResearchRun.model_validate({**payload, **changes})


def test_inconclusive_result_can_close_without_invented_findings():
    observation, assessment, outcome, briefing = fixture_objects()
    outcome = ResearchOutcome.model_validate(
        {
            **outcome.model_dump(),
            "assessment": ResearchAssessment.INCONCLUSIVE,
            "stop_reason": StopReason.EVIDENCE_INSUFFICIENT,
            "findings": (),
            "limitations": ("Evidence did not establish an answer.",),
        }
    )
    briefing = Briefing.model_validate(
        {
            **briefing.model_dump(),
            "findings": (),
            "summary": "No supported conclusion.",
            "limitations": outcome.limitations,
        }
    )
    validate_briefing_references(briefing, outcome, (assessment,), (observation,))


def test_contracts_round_trip_without_provider_calls():
    for artifact in fixture_objects():
        assert type(artifact).model_validate_json(artifact.model_dump_json()) == artifact
