"""Publication veto/lineage regressions; no real semantic evaluation claimed."""

from datetime import UTC, datetime, timedelta

import pytest

from pib.core.research import (
    Briefing,
    BriefingFinding,
    CanonicalIntentLink,
    EvidenceAssessment,
    Finding,
    ResearchOutcome,
    SourceObservation,
)
from pib.core.research_review import (
    IndependentResearchReview,
    ResearchReviewResponse,
    review_disposition,
    review_fingerprint,
    validate_publication_review,
    validate_research_proposal,
)
from pib.persistence.research import ResearchPublication
from tests.presentation_support import canonical


def proposal_fixture():
    intent = canonical()
    now = datetime(2026, 10, 13, tzinfo=UTC)
    link = CanonicalIntentLink(canonical_ref=intent.canonical_ref, canonical_version=intent.version)
    observation = SourceObservation(
        observation_ref="source:1",
        source_url="https://example.org/study",
        retrieved_at=now,
        retrieval_status="RETRIEVED",
        tool_operation_ref="inspect:1",
        content_sha256="a" * 64,
        excerpt="The measured value was 42 in this sample.",
    )
    assessment = EvidenceAssessment(
        assessment_ref="assessment:1",
        observation_ref="source:1",
        claim="The measured value was 42 in this sample.",
        supporting_excerpt=observation.excerpt,
        support="SUPPORTED",
    )
    finding = Finding(
        finding_ref="finding:1", claim=assessment.claim, assessment_refs=("assessment:1",)
    )
    outcome = ResearchOutcome(
        outcome_ref="outcome:1",
        run_ref="research:1",
        intent=link,
        assessment="SUFFICIENT",
        stop_reason="EVIDENCE_SUFFICIENT",
        findings=(finding,),
        evaluated_at=now,
    )
    briefing = Briefing(
        briefing_ref="briefing:1",
        outcome_ref="outcome:1",
        run_ref="research:1",
        intent=link,
        title="Bounded finding",
        summary=finding.claim,
        observed_through=now,
        findings=(
            BriefingFinding(
                finding_ref="finding:1", text=finding.claim, citation_observation_refs=("source:1",)
            ),
        ),
    )
    return (
        intent,
        ResearchPublication(outcome=outcome, briefing=briefing, assessments=(assessment,)),
        (observation,),
    )


def review_fixture(intent, proposal, observations, **changes):
    output = ResearchReviewResponse(verdict="ACCEPT", summary="Verified exact passage", **changes)
    return IndependentResearchReview(
        **output.model_dump(),
        assessment_ref="review:1",
        assessment_version="independent-research-review-v0.1",
        input_fingerprint=review_fingerprint(intent, proposal, observations),
        assessed_at=proposal.outcome.evaluated_at,
        publication_disposition=review_disposition(proposal, output),
    )


@pytest.mark.parametrize("severity", ["MATERIAL", "CRITICAL"])
def test_material_objection_overrides_false_acceptance_label(severity):
    intent, proposal, observations = proposal_fixture()
    review = review_fixture(
        intent,
        proposal,
        observations,
        issues=[
            {
                "severity": severity,
                "category": "coverage",
                "summary": "Mandatory source missing",
                "finding_refs": ["finding:1"],
                "observation_refs": ["source:1"],
            }
        ],
    )
    assert review.verdict == "ACCEPT"
    assert validate_publication_review(intent, proposal, observations, review) == "WITHHELD"


def test_corrected_claim_requires_fresh_review():
    intent, proposal, observations = proposal_fixture()
    review = review_fixture(intent, proposal, observations)
    changed = ResearchPublication.model_validate(
        {
            **proposal.model_dump(),
            "briefing": {
                **proposal.briefing.model_dump(),
                "summary": "A corrected bounded summary",
            },
        }
    )
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(intent, changed, observations, review)


def test_sources_and_intent_are_part_of_review_binding():
    intent, proposal, observations = proposal_fixture()
    review = review_fixture(intent, proposal, observations)
    changed = SourceObservation.model_validate(
        {**observations[0].model_dump(), "content_sha256": "b" * 64}
    )
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(intent, proposal, (changed,), review)
    with pytest.raises(ValueError, match="accepted intent"):
        validate_publication_review(canonical(version=2), proposal, observations, review)


@pytest.mark.parametrize("assessment", ["PARTIAL", "INCONCLUSIVE"])
def test_honest_insufficiency_is_qualified_outcome(assessment):
    intent, proposal, observations = proposal_fixture()
    data = proposal.model_dump()
    data["outcome"].update(
        assessment=assessment,
        unmet_requirements=("Required source unavailable",),
        stop_reason="SOURCES_UNAVAILABLE",
    )
    data["briefing"]["limitations"] = ("Required source unavailable",)
    if assessment == "INCONCLUSIVE":
        data["outcome"]["findings"] = ()
        data["briefing"]["findings"] = ()
    proposal = ResearchPublication.model_validate(data)
    review = review_fixture(intent, proposal, observations)
    assert validate_publication_review(intent, proposal, observations, review) == "QUALIFIED"


def test_withheld_disposition_cannot_be_overridden():
    intent, proposal, observations = proposal_fixture()
    review = review_fixture(
        intent,
        proposal,
        observations,
        issues=[
            {
                "severity": "MATERIAL",
                "category": "support",
                "summary": "Unsupported claim",
            }
        ],
    )
    altered = IndependentResearchReview.model_validate(
        {**review.model_dump(), "publication_disposition": "SUPPORTED"}
    )
    with pytest.raises(ValueError, match="deterministic gate"):
        validate_publication_review(intent, proposal, observations, altered)


@pytest.mark.parametrize("change", ["claim", "finding", "limitations"])
def test_proposal_preserves_claims_and_qualifications(change):
    intent, proposal, observations = proposal_fixture()
    data = proposal.model_dump()
    if change == "claim":
        data["assessments"][0]["claim"] = "A different claim"
    elif change == "finding":
        data["briefing"]["findings"][0]["text"] = "Strengthened finding"
    else:
        data["outcome"]["limitations"] = ("Limited sample",)
    with pytest.raises(ValueError):
        validate_research_proposal(intent, ResearchPublication.model_validate(data), observations)


def test_reviewer_cannot_invent_evidence_refs_or_precede_proposal():
    intent, proposal, observations = proposal_fixture()
    review = review_fixture(
        intent,
        proposal,
        observations,
        issues=[
            {
                "severity": "MINOR",
                "category": "citation",
                "summary": "Caveat",
                "observation_refs": ["source:invented"],
            }
        ],
    )
    with pytest.raises(ValueError, match="unknown evidence"):
        validate_publication_review(intent, proposal, observations, review)
    review = review_fixture(intent, proposal, observations)
    old = IndependentResearchReview.model_validate(
        {**review.model_dump(), "assessed_at": proposal.outcome.evaluated_at - timedelta(seconds=1)}
    )
    with pytest.raises(ValueError, match="predates"):
        validate_publication_review(intent, proposal, observations, old)
