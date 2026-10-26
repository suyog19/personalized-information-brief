"""Application-allocated IDs reach independent review; allocation never establishes truth."""

import json

import pytest

from pib.agents.research.agent import (
    ResearchAgent,
    ResearchReviewer,
    research_input_json,
    research_investigation_binding,
)
from pib.agents.research.world_authority import world_authority_context
from pib.core.world import allocated_world_refs
from tests.presentation_support import run
from tests.unit.test_research_agent import Model, context
from tests.unit.test_world import proposal_fixture, update


def values():
    intent, proposal, sources = proposal_fixture()
    refs = allocated_world_refs(proposal.outcome.run_ref)
    from pib.core.world import WorldProposal

    world = WorldProposal(
        updates=(update(identity_ref=refs[0], evidence_refs=(sources[0].observation_ref,)),)
    )
    proposal = proposal.model_copy(update={"world_knowledge": world})
    input = context().model_copy(
        update={
            "intent": intent,
            "run_ref": proposal.outcome.run_ref,
            "observed_at": proposal.outcome.evaluated_at,
            "observations": sources,
            "world_knowledge_available": True,
            "new_world_identity_refs": refs,
            "world_authority_version": "v0.1",
            "world_context": world.context,
        }
    )
    return input, proposal


def reviewed(input, proposal, model):
    return run(
        ResearchReviewer(model=model).review(
            input.intent,
            proposal,
            input.observations,
            operation_ref="authority:review",
            assessed_at=input.observed_at,
            world_knowledge_available=input.world_knowledge_available,
            history=input.history,
            historical_context=input.historical_context,
            original_dialogue=input.original_dialogue,
            dialogue_status=input.dialogue_status,
            dialogue_limitations=input.dialogue_limitations,
            investigation=input,
        )
    )


def test_synthesis_and_review_share_exact_application_allocation_and_versioned_guidance():
    input, proposal = values()
    data = proposal.model_dump(mode="json")
    data["world_knowledge"] = {"updates": data["world_knowledge"]["updates"]}
    synth = Model(data)
    result = run(ResearchAgent(model=synth).propose(input, operation_ref="authority:propose"))
    review = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Scripted allocation plumbing; no semantic-quality claim.",
            "caveats": [],
        }
    )
    reviewed(input, result, review)
    authored = json.loads(synth.calls[0][0].input_json)
    assessed = json.loads(review.calls[0][0].input_json)
    assert (
        assessed["world_authorization"]["new_world_identity_refs"]
        == authored["new_world_identity_refs"]
    )
    assert (
        result.world_knowledge.updates[0].identity_ref
        in assessed["world_authorization"]["new_world_identity_refs"]
    )
    assert assessed["world_authorization"]["run_ref"] == input.run_ref
    assert synth.calls[0][0].prompt_version.endswith("-world-authority-v0.1")
    assert "-world-authority-v0.1" in review.calls[0][0].prompt_version
    assert "time/timezone" in synth.calls[0][0].instructions
    assert "not evidence" in review.calls[0][0].instructions
    assert "Date-only" in review.calls[0][0].instructions


@pytest.mark.parametrize(
    "defect",
    [
        "foreign_pool",
        "duplicate_pool",
        "unallocated_proposal",
        "missing_pool",
        "disabled",
        "run",
        "context",
    ],
)
def test_invalid_authority_or_context_cannot_dispatch_independent_review(defect):
    input, proposal = values()
    foreign = allocated_world_refs("another-run")[0]
    if defect == "foreign_pool":
        input = input.model_copy(update={"new_world_identity_refs": (foreign,)})
    if defect == "duplicate_pool":
        input = input.model_copy(
            update={"new_world_identity_refs": (input.new_world_identity_refs[0],) * 2}
        )
    if defect == "missing_pool":
        input = input.model_copy(update={"new_world_identity_refs": ()})
    if defect == "disabled":
        input = input.model_copy(update={"world_knowledge_available": False})
    if defect == "run":
        input = input.model_copy(update={"run_ref": "different-run"})
    if defect == "context":
        from tests.unit.test_world import revision

        input = input.model_copy(update={"world_context": (revision(),)})
    if defect == "unallocated_proposal":
        world = proposal.world_knowledge.model_copy(
            update={
                "updates": (
                    proposal.world_knowledge.updates[0].model_copy(
                        update={"identity_ref": foreign}
                    ),
                )
            }
        )
        proposal = proposal.model_copy(update={"world_knowledge": world})
    model = Model({})
    with pytest.raises(ValueError):
        reviewed(input, proposal, model)
    assert not model.calls


def test_allocation_context_is_bound_into_digest_and_legacy_wire_is_unchanged():
    input, proposal = values()
    body, digest = research_investigation_binding(input)
    assert body["world_authorization"] == world_authority_context(input)
    changed = input.model_copy(
        update={"new_world_identity_refs": input.new_world_identity_refs[:1]}
    )
    assert research_investigation_binding(changed)[1] != digest
    legacy = input.model_copy(update={"world_authority_version": None})
    assert "world_authority_version" not in json.loads(research_input_json(legacy))
    assert "world_authorization" not in research_investigation_binding(legacy)[0]
    model = Model({"verdict": "ACCEPT", "summary": "Historical fixture."})
    reviewed(legacy, proposal, model)
    assert "world_authorization" not in json.loads(model.calls[0][0].input_json)
    assert "-world-authority-" not in model.calls[0][0].prompt_version


def test_allocation_context_does_not_override_independent_authorization_veto():
    input, proposal = values()
    model = Model(
        {
            "verdict": "REJECT",
            "summary": "Independent semantic veto retained.",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": "authorization",
                    "summary": "Synthetic independent objection.",
                }
            ],
        }
    )
    result = reviewed(input, proposal, model)
    assert result.publication_disposition == "WITHHELD"
    from pib.core.research_correction import research_correction_eligible

    assert not research_correction_eligible(result, revisions=0)


def test_authority_pool_is_bound_to_sufficiency_review_and_stale_context_is_rejected():
    from pib.core.research_review import validate_publication_review
    from tests.unit.test_research_sufficiency import audit_fixture

    input, proposal = values()
    model = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Scripted bound-review control.",
            "sufficiency": audit_fixture(proposal, input.observations),
        }
    )
    review = run(
        ResearchReviewer(model=model, sufficiency_review=True).review(
            input.intent,
            proposal,
            input.observations,
            operation_ref="authority:bound-review",
            assessed_at=input.observed_at,
            world_knowledge_available=True,
            investigation=input,
        )
    )
    payload = json.loads(model.calls[0][0].input_json)
    assert payload["world_authorization"] == payload["investigation"]["world_authorization"]
    assert review.investigation_fingerprint == research_investigation_binding(input)[1]
    changed = input.model_copy(
        update={"new_world_identity_refs": input.new_world_identity_refs[:1]}
    )
    with pytest.raises(ValueError):
        validate_publication_review(
            input.intent,
            proposal,
            input.observations,
            review,
            investigation_fingerprint=research_investigation_binding(changed)[1],
        )


def test_world_availability_argument_cannot_disagree_with_bound_context():
    input, proposal = values()
    model = Model({})
    with pytest.raises(ValueError, match="availability"):
        run(
            ResearchReviewer(model=model).review(
                input.intent,
                proposal,
                input.observations,
                operation_ref="authority:wrong-availability",
                assessed_at=input.observed_at,
                world_knowledge_available=False,
                investigation=input,
            )
        )
    assert not model.calls
