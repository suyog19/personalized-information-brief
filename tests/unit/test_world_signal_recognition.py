"""Trusted omission-review routing and veto tests, not model recognition evidence."""

import asyncio
import json

import pytest

from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.core.research_review import validate_publication_review
from pib.core.world import WorldProposal
from tests.presentation_support import canonical, meaning
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_world import NOW, update


def monitored_fixture():
    _, proposal, sources = proposal_fixture()
    intent = canonical(
        goal=meaning("Monitor the Vale reservoir filling project and its developments.")
    )
    claim = "The operator reports project Vale is underway and the reservoir remains unfilled."
    sources = (sources[0].model_copy(update={"excerpt": claim}),)
    proposal = proposal.model_copy(
        update={
            "outcome": proposal.outcome.model_copy(
                update={
                    "findings": (proposal.outcome.findings[0].model_copy(update={"claim": claim}),),
                }
            ),
            "assessments": (
                proposal.assessments[0].model_copy(
                    update={
                        "claim": claim,
                        "supporting_excerpt": claim,
                    }
                ),
            ),
            "briefing": proposal.briefing.model_copy(
                update={
                    "summary": claim,
                    "findings": (proposal.briefing.findings[0].model_copy(update={"text": claim}),),
                }
            ),
        }
    )
    return intent, proposal, sources


def reviewed(intent, proposal, sources, output, *, admitted=True):
    model = Model(output)
    review = asyncio.run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            sources,
            operation_ref="review:signal",
            assessed_at=NOW,
            world_knowledge_available=admitted,
        )
    )
    return review, model.calls[0][0]


@pytest.mark.parametrize("representation", ["null", "empty", "knowledge"])
def test_missed_recognition_cannot_opt_out_of_independent_omission_review(representation):
    intent, proposal, sources = monitored_fixture()
    if representation != "null":
        proposal = proposal.model_copy(
            update={
                "world_knowledge": WorldProposal(
                    updates=()
                    if representation == "empty"
                    else (update(understanding=sources[0].excerpt),)
                )
            }
        )
    # A scripted semantic judgment verifies routing/veto, not real-model judgment quality.
    review, request = reviewed(
        intent,
        proposal,
        sources,
        {
            "verdict": "ACCEPT",
            "summary": "Fixture identifies a material omission.",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": "missed_signal",
                    "summary": "The supported ongoing Vale project is materially omitted.",
                    "observation_refs": ["source:1"],
                }
            ],
        },
    )
    assert request.prompt_version == "independent-research-review-v0.4-contradiction-v0.1"
    assert json.loads(request.input_json)["world_knowledge_available"] is True
    assert "even when world_knowledge is null" in request.instructions
    assert review.publication_disposition == "WITHHELD"
    assert (
        validate_publication_review(
            intent, proposal, sources, review, world_knowledge_available=True
        )
        == "WITHHELD"
    )


def test_evidence_justified_creation_remains_researcher_owned():
    intent, proposal, sources = monitored_fixture()
    signal = update(kind="SIGNAL", understanding=sources[0].excerpt)
    proposal = proposal.model_copy(update={"world_knowledge": WorldProposal(updates=(signal,))})
    wire = proposal.model_dump(mode="json")
    wire["world_knowledge"] = {"updates": wire["world_knowledge"]["updates"]}
    proposal = asyncio.run(
        ResearchAgent(model=Model(wire)).propose(
            ResearchInput(
                intent=intent,
                run_ref=proposal.outcome.run_ref,
                observed_at=proposal.outcome.evaluated_at,
                observations=sources,
                remaining_actions=1,
                world_knowledge_available=True,
                new_world_identity_refs=(signal.identity_ref,),
            ),
            operation_ref="synthesis:signal",
        )
    )
    review, _ = reviewed(
        intent,
        proposal,
        sources,
        {
            "verdict": "ACCEPT",
            "summary": "Qualified ongoing project warrants this Signal.",
        },
    )
    assert (
        validate_publication_review(
            intent, proposal, sources, review, world_knowledge_available=True
        )
        == "SUPPORTED"
    )
    assert proposal.world_knowledge.updates == (signal,)


def test_justified_non_creation_is_allowed_without_fabricated_signal():
    intent, proposal, sources = proposal_fixture()  # One-off sample measurement.
    review, request = reviewed(
        intent,
        proposal,
        sources,
        {
            "verdict": "ACCEPT",
            "summary": "One sample establishes no continuing situation or development.",
        },
    )
    assert review.publication_disposition == "SUPPORTED"
    assert proposal.world_knowledge is None
    assert "Do not require a Signal for every investigation" in request.instructions


def test_legacy_review_cannot_satisfy_admitted_omission_review_or_be_relabelled():
    intent, proposal, sources = monitored_fixture()
    old, _ = reviewed(
        intent, proposal, sources, {"verdict": "ACCEPT", "summary": "Legacy"}, admitted=False
    )
    assert old.assessment_version == "independent-research-review-v0.2"
    assert validate_publication_review(intent, proposal, sources, old) == "SUPPORTED"
    with pytest.raises(ValueError, match="omission review"):
        validate_publication_review(intent, proposal, sources, old, world_knowledge_available=True)
    forged = old.model_copy(update={"assessment_version": "independent-research-review-v0.4"})
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(
            intent, proposal, sources, forged, world_knowledge_available=True
        )


def test_new_review_cannot_be_downgraded_to_remove_capability_binding():
    intent, proposal, sources = monitored_fixture()
    review, _ = reviewed(intent, proposal, sources, {"verdict": "ACCEPT", "summary": "Fixture"})
    forged = review.model_copy(update={"assessment_version": "independent-research-review-v0.2"})
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(intent, proposal, sources, forged)
