"""v0.6 representation and veto controls; scripted judgments are not semantic evidence."""

import asyncio
import copy
import json

import pytest
from pydantic import ValidationError

from pib.agents.research.agent import ResearchReviewer
from pib.core.research_review import (
    IndependentResearchReview,
    WorldResearchReviewResponse,
    WorldResearchReviewResponseV06,
    validate_publication_review,
)
from pib.core.world import WorldProposal
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_world import NOW, revision, update


def fixture():
    intent, proposal, observations = proposal_fixture()
    original = revision(update=update(kind="SIGNAL", identity_ref="situation:original"))
    duplicate = revision(update=update(kind="SIGNAL", identity_ref="situation:duplicate"))
    event = revision(
        update=update(
            kind="EVENT",
            identity_ref="development:retained",
            links=[
                {
                    "target_ref": duplicate.update.identity_ref,
                    "target_version": 1,
                    "relation": "PART_OF",
                    "status": "EVIDENCED",
                    "rationale": "Historical attribution.",
                }
            ],
        )
    )
    continuing = original.update.model_copy(
        update={
            "expected_version": 1,
            "previous_understanding": original.update.understanding,
            "evolution": "CORROBORATE",
        }
    )
    proposal = proposal.model_copy(
        update={
            "world_knowledge": WorldProposal(
                updates=(continuing,),
                context=(original, duplicate, event),
            )
        }
    )
    checks = [
        {
            "candidate_ref": candidate.update.identity_ref,
            "candidate_version": 1,
            "judgment": judgment,
            "proposed_signal_refs": [original.update.identity_ref],
            "rationale": "Scripted comparison using exact retained scope and source lineage.",
        }
        for candidate, judgment in [(original, "CONTINUES"), (duplicate, "ACKNOWLEDGED_DUPLICATE")]
    ]
    wire = {
        "verdict": "ACCEPT",
        "summary": "Qualified continuation; no identity merge.",
        "continuity_checks": checks,
        "historical_duplicates": [
            {
                "duplicate_ref": duplicate.update.identity_ref,
                "duplicate_version": 1,
                "original_ref": original.update.identity_ref,
                "original_version": 1,
                "rationale": "Shared origin and scope supported by retained lineage (scripted).",
            }
        ],
    }
    return intent, proposal, observations, wire


def review(values):
    intent, proposal, observations, wire = values
    model = Model(wire)
    result = asyncio.run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            observations,
            operation_ref="review:historical-duplicates",
            assessed_at=NOW,
            world_knowledge_available=True,
            continuity_review=True,
            continuity_review_version="v0.6",
        )
    )
    request, response_type = model.calls[0]
    assert response_type is WorldResearchReviewResponseV06
    assert request.output_schema_version == "independent-research-review-v0.6"
    assert json.loads(request.input_json)["proposal"]["world_knowledge"]["context"] == [
        c.model_dump(mode="json") for c in proposal.world_knowledge.context
    ]
    assert (
        validate_publication_review(
            intent,
            proposal,
            observations,
            result,
            world_knowledge_available=True,
            continuity_review=True,
            continuity_review_version="v0.6",
        )
        == result.publication_disposition
    )
    return result


def test_original_continues_with_independent_retained_duplicate_and_unchanged_event_lineage():
    values = fixture()
    before = values[1].model_dump_json()
    result = review(values)
    assert result.publication_disposition == "SUPPORTED"
    assert (
        result.historical_duplicates[0].original_ref
        == values[1].world_knowledge.updates[0].identity_ref
    )
    assert values[1].model_dump_json() == before
    assert IndependentResearchReview.model_validate_json(result.model_dump_json()) == result


@pytest.mark.parametrize(
    "defect",
    [
        "missing_relation",
        "foreign_revision",
        "new_identity",
        "self_relation",
        "cycle",
        "repeated_relation",
        "wrong_original",
        "false_continues",
        "contradictory_distinct",
        "omitted_candidate",
        "non_signal_endpoint",
    ],
)
def test_invalid_or_false_identity_structure_cannot_publish(defect):
    values = fixture()
    wire = values[3]
    relation = wire["historical_duplicates"][0]
    if defect == "missing_relation":
        wire["historical_duplicates"] = []
    elif defect == "foreign_revision":
        relation["duplicate_version"] = 2
    elif defect == "new_identity":
        relation["duplicate_ref"] = update(identity_ref="new:uncommitted").identity_ref
    elif defect == "self_relation":
        relation["duplicate_ref"] = relation["original_ref"]
    elif defect == "cycle":
        wire["historical_duplicates"].append(
            {
                **relation,
                "original_ref": relation["duplicate_ref"],
                "duplicate_ref": relation["original_ref"],
            }
        )
    elif defect == "repeated_relation":
        wire["historical_duplicates"].append(copy.deepcopy(relation))
    elif defect == "wrong_original":
        wire["continuity_checks"][0]["judgment"] = "DISTINCT"
    elif defect == "false_continues":
        wire["continuity_checks"][1]["judgment"] = "CONTINUES"
    elif defect == "contradictory_distinct":
        wire["continuity_checks"][1]["judgment"] = "DISTINCT"
    elif defect == "omitted_candidate":
        wire["continuity_checks"].pop()
    elif defect == "non_signal_endpoint":
        relation["duplicate_ref"] = values[1].world_knowledge.context[2].update.identity_ref
    with pytest.raises(ValueError):
        review(values)


@pytest.mark.parametrize("judgment", ["DUPLICATE", "UNRESOLVED"])
def test_historical_relationship_does_not_override_identity_veto(judgment):
    values = fixture()
    values[3]["continuity_checks"][1]["judgment"] = judgment
    assert review(values).publication_disposition == "WITHHELD"


@pytest.mark.parametrize("category", ["FALSE_MERGE", "UNSUPPORTED_EQUIVALENCE"])
def test_independent_material_objection_vetoes_structurally_valid_acknowledgment(category):
    values = fixture()
    values[3]["issues"] = [
        {
            "severity": "MATERIAL",
            "category": category,
            "summary": "Scope or origin conflicts with the asserted equivalence.",
            "observation_refs": [values[2][0].observation_ref],
        }
    ]
    assert review(values).publication_disposition == "WITHHELD"


@pytest.mark.parametrize(
    "judgment,expected", [("DISTINCT", "SUPPORTED"), ("DUPLICATE", "WITHHELD")]
)
def test_genuinely_distinct_new_signal_and_new_duplicate_are_separately_reviewed(
    judgment, expected
):
    intent, proposal, observations, wire = fixture()
    new = update(kind="SIGNAL", identity_ref="situation:new")
    proposal = proposal.model_copy(
        update={
            "world_knowledge": proposal.world_knowledge.model_copy(
                update={"updates": (*proposal.world_knowledge.updates, new)}
            )
        }
    )
    for check in list(wire["continuity_checks"]):
        wire["continuity_checks"].append(
            {
                **check,
                "judgment": judgment,
                "proposed_signal_refs": [new.identity_ref],
                "rationale": "Separate scope is assessed independently (scripted).",
            }
        )
    assert review((intent, proposal, observations, wire)).publication_disposition == expected


def test_v06_requires_relationship_field_and_cannot_downgrade_to_legacy_review():
    values = fixture()
    result = review(values)
    with pytest.raises(ValueError, match="needs independent continuity review"):
        validate_publication_review(*values[:3], result, continuity_review=True)
    wire = values[3]
    with pytest.raises(ValidationError):
        WorldResearchReviewResponse.model_validate(wire)
    del wire["historical_duplicates"]
    with pytest.raises(ValidationError):
        WorldResearchReviewResponseV06.model_validate(wire)
    old = result.model_dump(mode="json")
    old["assessment_version"] = "independent-research-review-v0.5"
    del old["historical_duplicates"]
    with pytest.raises(ValueError, match="legacy review"):
        IndependentResearchReview.model_validate(old)


def test_historical_relationship_is_independent_of_whether_any_signal_needs_an_update():
    intent, proposal, observations, wire = fixture()
    proposal = proposal.model_copy(
        update={"world_knowledge": proposal.world_knowledge.model_copy(update={"updates": ()})}
    )
    for check in wire["continuity_checks"]:
        check.update(judgment="NO_UPDATE_NEEDED", proposed_signal_refs=[])
    assert review((intent, proposal, observations, wire)).publication_disposition == "SUPPORTED"
