"""Scripted contradiction controls; assertions do not establish semantic reliability."""

import hashlib
import json

import pytest

from pib.agents.research.agent import ResearchAgent, project_declared_publication
from pib.agents.research.contradictions import (
    RESEARCH_CONTRADICTION_GUIDANCE,
    REVIEW_CONTRADICTION_GUIDANCE,
)
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_review import validate_publication_review
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_research_sufficiency import audit_fixture, reviewed


def comparison_fixture(*, resolved=False, scoped=False, qualified=False):
    """Two independently authored passages and a declared, scripted adjudication."""
    _, original, sources = proposal_fixture()
    first_text = "Trial R reports accuracy 80% for adult participants in 2025."
    if scoped:
        second_text = "Trial S reports accuracy 60% for child participants in 2025."
        claim = "Trial R reports 80% for adults; trial S reports 60% for children."
    elif resolved:
        second_text = (
            "Trial R correction: adult accuracy in 2025 is 60%; the earlier 80% was a typo."
        )
        claim = "Trial R corrected its 2025 adult accuracy from 80% to 60%."
    else:
        second_text = "An independent audit reports accuracy 60% for the same adults in trial R."
        claim = "Trial R reports 80%; an independent audit reports 60% for the same adults."
    observations = tuple(
        SourceObservation.model_validate(
            {
                **sources[0].model_dump(),
                "observation_ref": f"source:{index}",
                "source_url": f"https://example.org/report/{index}",
                "tool_operation_ref": f"inspect:{index}",
                "excerpt": text,
                "content_sha256": hashlib.sha256(text.encode()).hexdigest(),
            }
        )
        for index, text in enumerate((first_text, second_text), start=1)
    )
    data = original.model_dump()
    data["assessments"] = [
        {
            **original.assessments[0].model_dump(),
            "assessment_ref": f"assessment:{index}",
            "observation_ref": observation.observation_ref,
            "claim": claim,
            "supporting_excerpt": observation.excerpt,
            "competing_observation_refs": [observations[2 - index].observation_ref],
            "limitations": ["Retain the original account alongside this comparison."],
        }
        for index, observation in enumerate(observations, start=1)
    ]
    data["outcome"]["findings"][0].update(
        claim=claim, assessment_refs=["assessment:1", "assessment:2"]
    )
    data["briefing"]["findings"][0].update(
        text=claim, citation_observation_refs=["source:1", "source:2"]
    )
    data["briefing"]["summary"] = claim
    if qualified:
        gap = "The actual accuracy for trial R remains unresolved."
        data["outcome"].update(
            assessment="PARTIAL", stop_reason="EVIDENCE_INSUFFICIENT", unmet_requirements=[gap]
        )
        data["briefing"]["limitations"] = [gap]
    return ResearchPublication.model_validate(data), observations


@pytest.mark.parametrize("action", ["inspect", "search", "finish"])
def test_res07_adaptive_choice_receives_comparison_guidance(action):
    output = {"action": action, "skill": "evidence", "summary": "Compare original accounts"}
    if action == "inspect":
        output["url"] = "https://example.org/report/2"
    if action == "search":
        output["query"] = "trial R original correction methodology"
    model = Model(output)
    result = run(ResearchAgent(model=model).decide(context(), operation_ref="contradiction:choose"))
    assert result.action == action
    assert RESEARCH_CONTRADICTION_GUIDANCE in model.calls[0][0].instructions


@pytest.mark.parametrize("kind", ["apparent", "corrected", "unresolved"])
def test_res07_synthesis_retains_both_accounts_and_independent_review(kind):
    proposal, observations = comparison_fixture(
        scoped=kind == "apparent", resolved=kind == "corrected", qualified=kind == "unresolved"
    )
    model = Model(proposal.model_dump(mode="json"))
    result = run(
        ResearchAgent(model=model).propose(
            context(observations=observations), operation_ref="contradiction:propose"
        )
    )
    assert RESEARCH_CONTRADICTION_GUIDANCE in model.calls[0][0].instructions
    assert result == proposal
    projected = project_declared_publication(result, observations)
    assert projected.briefing.findings[0].citation_observation_refs == ("source:1", "source:2")
    audit = audit_fixture(result, observations)
    audit["target"] = "Compare the original accounts with their exact populations and corrections."
    if kind == "unresolved":
        audit["requirements"][0].update(status="CONFLICTED", reported_faithfully=True)
        audit["stopping"] = "LIMITED"
    intent, _, _, review, _, reviewer_model = reviewed(
        proposal=result, observations=observations, audit=audit
    )
    assert REVIEW_CONTRADICTION_GUIDANCE in reviewer_model.calls[0][0].instructions
    assert review.publication_disposition == ("QUALIFIED" if kind == "unresolved" else "SUPPORTED")
    assert validate_publication_review(intent, result, observations, review) == (
        review.publication_disposition
    )
    supplied = json.loads(reviewer_model.calls[0][0].input_json)
    assert supplied["observations"] == [source.model_dump(mode="json") for source in observations]


def test_res07_unsupported_certainty_cannot_override_independent_material_conflict():
    proposal, observations = comparison_fixture()
    audit = audit_fixture(proposal, observations)
    audit["requirements"][0].update(
        status="CONFLICTED",
        reported_faithfully=False,
        explanation="Reporting both values does not establish the requested actual accuracy.",
    )
    _, _, _, review, _, _ = reviewed(proposal=proposal, observations=observations, audit=audit)
    assert review.verdict == "ACCEPT"
    assert review.publication_disposition == "WITHHELD"
    assert any(issue.severity == "MATERIAL" for issue in review.issues)
