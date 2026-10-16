"""Scripted no-update/reconciliation controls, not real-model semantic acceptance."""

import asyncio

import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.core.research_review import validate_publication_review
from pib.core.world import WorldProposal
from tests.unit.test_research_agent import Model
from tests.unit.test_world import NOW, revision, update
from tests.unit.test_world_historical_duplicates import fixture


def values(*, relationship="absent", material=False, category="missing_reconciliation"):
    intent, proposal, observations, wire = fixture()
    context = proposal.world_knowledge.context
    original, duplicate = context[:2]
    relationship_update = update(
        kind="RELATIONSHIP",
        identity_ref="relationship:qualified-common-situation",
        understanding="The two retained identities concern one situation, with qualified scope.",
        links=[
            {
                "target_ref": r.update.identity_ref,
                "target_version": r.revision,
                "relation": "RELATED",
                "status": "EVIDENCED",
                "rationale": "Exact endpoint for the qualified relationship narrative.",
            }
            for r in (original, duplicate)
        ],
    )
    updates = ()
    if relationship == "retained":
        context += (revision(update=relationship_update),)
    elif relationship == "proposed":
        updates = (relationship_update,)
    proposal = proposal.model_copy(
        update={
            "world_knowledge": WorldProposal(
                context=context,
                updates=updates,
            )
        }
    )
    for check in wire["continuity_checks"]:
        check.update(judgment="NO_UPDATE_NEEDED", proposed_signal_refs=[])
    if material:
        wire["issues"] = [
            {
                "severity": "MATERIAL",
                "category": category,
                "summary": "A supported relationship needed for the accepted need is missing.",
                "observation_refs": [observations[0].observation_ref],
            }
        ]
    return intent, proposal, observations, wire


def review(items, version="v0.7"):
    intent, proposal, observations, wire = items
    model = Model(wire)
    result = asyncio.run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            observations,
            operation_ref="review:no-update",
            assessed_at=NOW,
            continuity_review=True,
            continuity_review_version=version,
        )
    )
    assert (
        validate_publication_review(
            intent,
            proposal,
            observations,
            result,
            continuity_review=True,
            continuity_review_version=version,
        )
        == result.publication_disposition
    )
    return result, model.calls[0][0]


@pytest.mark.parametrize("relationship", ["retained", "absent"])
def test_no_update_is_valid_for_represented_information_or_no_material_reconciliation_need(
    relationship,
):
    # The independent scripted judgment finds no material missing relationship.
    result, request = review(values(relationship=relationship))
    assert result.publication_disposition == "SUPPORTED"
    assert "No-update semantics (review v0.7)" in request.instructions
    assert "not proof of global absence" in request.instructions
    assert "already represented, unnecessary" in request.instructions


def test_needed_relationship_can_be_proposed_without_signal_revision_or_new_event():
    items = values(relationship="proposed")
    result, _ = review(items)
    assert result.publication_disposition == "SUPPORTED"
    assert [u.kind for u in items[1].world_knowledge.updates] == ["RELATIONSHIP"]
    assert all(r.revision == 1 for r in items[1].world_knowledge.context)


@pytest.mark.parametrize(
    "category", ["missing_reconciliation", "missing_factual_change", "false_equivalence"]
)
def test_independently_judged_material_omission_or_false_equivalence_withholds(category):
    result, _ = review(values(material=True, category=category))
    assert result.publication_disposition == "WITHHELD"


@pytest.mark.parametrize("defect", ["foreign_endpoint", "missing_current_evidence"])
def test_relationship_only_update_keeps_exact_endpoint_and_current_evidence_controls(defect):
    intent, proposal, observations, wire = values(relationship="proposed")
    relation = proposal.world_knowledge.updates[0]
    if defect == "foreign_endpoint":
        relation = relation.model_copy(
            update={
                "links": (
                    relation.links[0].model_copy(update={"target_version": 99}),
                    relation.links[1],
                )
            }
        )
    else:
        relation = relation.model_copy(update={"evidence_refs": ("uninspected:source",)})
    proposal = proposal.model_copy(
        update={
            "world_knowledge": proposal.world_knowledge.model_copy(update={"updates": (relation,)})
        }
    )
    with pytest.raises(ValueError):
        review((intent, proposal, observations, wire))


def test_v06_replay_unchanged_and_v07_review_cannot_be_downgraded():
    items = values()
    legacy, request = review(items, version="v0.6")
    assert "No-update semantics (review v0.7)" not in request.instructions
    result, _ = review(items)
    assert legacy.input_fingerprint != result.input_fingerprint
    with pytest.raises(ValueError, match="independent continuity review"):
        validate_publication_review(
            *items[:3], legacy, continuity_review=True, continuity_review_version="v0.7"
        )
