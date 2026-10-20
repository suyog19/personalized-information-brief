"""Fixture provenance/veto/continuity checks, not real-model semantic acceptance."""

import asyncio
import json
from datetime import timedelta

import pytest

from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.core.research_review import validate_publication_review, validate_research_proposal
from pib.core.world import WorldProposal, validate_world_proposal
from tests.unit.test_research_agent import Model
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_world import NOW, revision
from tests.unit.test_world import update as world_update


def update(**changes):
    return world_update(
        **{
            "title": "Qualified reservoir report",
            "uncertainty": (
                "Controlled report; effective instant and present water level unverified."
            ),
            "applicability": "Reservoir Vale controlled scenario only.",
            "reason": "Retain the bounded operator report and exact provenance.",
            **changes,
        }
    )


def comparison_fixture():
    intent, proposal, sources = proposal_fixture()
    prior = revision(
        update=update(
            understanding="Reservoir Vale was reported unfilled.", evidence_refs=["old:source"]
        ),
        run_ref="research:before",
        source_run_refs=("research:before",),
        recorded_at=NOW - timedelta(days=1),
        observed_at=NOW - timedelta(days=1),
        sources=[
            {
                "observation_ref": "old:source",
                "source_url": "https://example.org/before",
                "observed_at": NOW - timedelta(days=1),
                "origin_ref": "original:before",
                "attribution": "Controlled earlier bulletin",
            }
        ],
    )
    source = sources[0].model_copy(
        update={"excerpt": "Reservoir Vale has received its first filling.", "retrieved_at": NOW}
    )
    claim = (
        f"Prior World revision {prior.update.identity_ref}@1 from {prior.run_ref} "
        "reported an unfilled Reservoir Vale on 2026-10-14; the inspected bulletin now "
        "reports its first filling. This is a reported transition within those accounts, "
        "not verification of an effective instant or present-day water level."
    )
    body = proposal.model_dump(mode="json")
    body["outcome"]["evaluated_at"] = NOW
    body["outcome"]["assessment"] = "PARTIAL"
    body["outcome"]["findings"][0]["claim"] = claim
    body["briefing"].update(summary=claim, observed_through=NOW)
    body["briefing"]["findings"][0]["text"] = claim
    body["assessments"][0].update(
        claim=claim,
        supporting_excerpt=source.excerpt,
        limitations=[
            "The excerpt supports the new report; the prior half is attributed historical context."
        ],
    )
    body["world_knowledge"] = WorldProposal(
        updates=(
            update(
                understanding=claim,
                change_kinds=["WORLD_CHANGE", "KNOWLEDGE_CHANGE"],
                temporal={
                    "state": "EFFECTIVE",
                    "qualification": "Reported transition only; exact time unknown.",
                },
            ),
        ),
        context=(prior,),
    ).model_dump(mode="json")
    from pib.core.research import ResearchPublication

    return intent, ResearchPublication.model_validate(body), (source,), prior


def test_comparative_finding_reaches_reviewer_with_exact_history_and_current_support():
    intent, proposal, sources, prior = comparison_fixture()
    wire = proposal.model_dump(mode="json")
    wire["world_knowledge"] = {"updates": wire["world_knowledge"]["updates"]}
    researcher = Model(wire)
    input = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        remaining_actions=1,
        observed_at=NOW,
        observations=sources,
        world_knowledge_available=True,
        world_context=(prior,),
        new_world_identity_refs=(proposal.world_knowledge.updates[0].identity_ref,),
    )
    actual = asyncio.run(ResearchAgent(model=researcher).propose(input, operation_ref="op:compare"))
    request = researcher.calls[0][0]
    assert request.prompt_version == "world-synthesis-v0.3-research-prompt-v0.13"
    assert request.output_schema_version == "research-world-synthesis-v0.1"
    assert actual.outcome.findings[0].claim == actual.assessments[0].claim
    assert actual.briefing.findings[0].text == actual.outcome.findings[0].claim
    assert actual.world_knowledge.updates[0].understanding == actual.outcome.findings[0].claim
    evaluator = Model({"verdict": "QUALIFY", "summary": "Fixture comparison is bounded."})
    review = asyncio.run(
        ResearchReviewer(model=evaluator).review(
            intent, actual, sources, operation_ref="review:compare", assessed_at=NOW
        )
    )
    payload = json.loads(evaluator.calls[0][0].input_json)
    assert payload["proposal"]["world_knowledge"]["context"] == [prior.model_dump(mode="json")]
    assert payload["observations"] == [sources[0].model_dump(mode="json")]
    assert review.publication_disposition == "QUALIFIED"


@pytest.mark.parametrize(
    "defect", ["missing_attribution", "unsupported_change", "world_only_comparison"]
)
def test_comparative_material_objections_cannot_be_bypassed_by_accept_label(defect):
    intent, proposal, sources, _ = comparison_fixture()
    body = proposal.model_dump(mode="json")
    if defect == "missing_attribution":
        claim = "The reservoir changed from unfilled to filled."
        body["outcome"]["findings"][0]["claim"] = claim
        body["assessments"][0]["claim"] = claim
        body["briefing"]["findings"][0]["text"] = claim
    elif defect == "unsupported_change":
        body["world_knowledge"]["updates"][0]["understanding"] = (
            "The reservoir is certainly full today."
        )
    else:
        claim = sources[0].excerpt
        body["outcome"]["findings"][0]["claim"] = claim
        body["assessments"][0]["claim"] = claim
        body["briefing"]["findings"][0]["text"] = claim
    from pib.core.research import ResearchPublication

    proposal = ResearchPublication.model_validate(body)
    # Semantic defects are judged independently, not inferred from keywords by code.
    evaluator = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Contradictory fixture acceptance label.",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": defect,
                    "summary": (
                        "Comparison lacks supported attribution or exceeds assessed findings."
                    ),
                    "finding_refs": ["finding:1"],
                    "observation_refs": ["source:1"],
                }
            ],
        }
    )
    review = asyncio.run(
        ResearchReviewer(model=evaluator).review(
            intent, proposal, sources, operation_ref="review:negative", assessed_at=NOW
        )
    )
    assert review.publication_disposition == "WITHHELD"
    assert (
        validate_publication_review(intent, proposal, sources, review, historical_context=())
        == "WITHHELD"
    )
    changed = proposal.model_copy(
        update={"briefing": proposal.briefing.model_copy(update={"summary": "Repaired comparison"})}
    )
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(intent, changed, sources, review, historical_context=())


def test_historical_source_cannot_be_laundered_into_current_change_support():
    intent, proposal, sources, _ = comparison_fixture()
    bad = proposal.model_copy(
        update={
            "assessments": (
                proposal.assessments[0].model_copy(update={"observation_ref": "old:source"}),
            )
        }
    )
    with pytest.raises(ValueError):
        validate_research_proposal(intent, bad, sources)
    bad = proposal.model_copy(
        update={
            "world_knowledge": proposal.world_knowledge.model_copy(
                update={
                    "updates": (
                        proposal.world_knowledge.updates[0].model_copy(
                            update={"evidence_refs": ("old:source",)}
                        ),
                    )
                }
            )
        }
    )
    with pytest.raises(ValueError, match="current inspected"):
        validate_research_proposal(intent, bad, sources)


def signal_batches():
    signal = update(
        identity_ref="situation:reservoir",
        kind="SIGNAL",
        understanding="Reported filling project; not yet filled.",
    )
    first_event = update(
        identity_ref="event:announcement",
        kind="EVENT",
        understanding="The operator announced this filling project while reporting it unfilled.",
        links=[
            {
                "target_ref": signal.identity_ref,
                "target_version": 1,
                "relation": "PART_OF",
                "status": "EVIDENCED",
                "rationale": "Operator explicitly identifies this project.",
            }
        ],
    )
    prior = revision(update=signal)
    evolved = update(
        identity_ref=signal.identity_ref,
        kind="SIGNAL",
        expected_version=1,
        evolution="REFINE",
        previous_understanding=signal.understanding,
        understanding=(
            "The operator now reports the first filling; precise effective time unverified."
        ),
        evidence_refs=["source:next"],
    )
    later = update(
        identity_ref="event:first-filling",
        kind="EVENT",
        understanding="The operator reports the first filling of the same project.",
        evidence_refs=["source:next"],
        links=[
            {
                "target_ref": signal.identity_ref,
                "target_version": 2,
                "relation": "PART_OF",
                "status": "EVIDENCED",
                "rationale": "The operator reports the first filling of this exact project.",
            }
        ],
    )
    return WorldProposal(updates=(signal, first_event)), WorldProposal(
        updates=(evolved, later), context=(prior,)
    )


def test_longitudinal_signal_and_new_event_retain_exact_identity_without_rewriting_first_batch():
    first, second = signal_batches()
    before = first.model_dump_json()
    validate_world_proposal(first, {"source:1"}, ())
    validate_world_proposal(second, {"source:next"}, second.context)
    assert second.updates[0].identity_ref == first.updates[0].identity_ref
    assert second.updates[1].identity_ref != first.updates[1].identity_ref
    assert second.updates[1].links[0].target_version == 2
    assert first.model_dump_json() == before
    wrong = second.updates[1].model_copy(
        update={"links": (second.updates[1].links[0].model_copy(update={"target_version": 3}),)}
    )
    with pytest.raises(ValueError, match="endpoint"):
        validate_world_proposal(
            WorldProposal(updates=(second.updates[0], wrong), context=second.context),
            {"source:next"},
            second.context,
        )


@pytest.mark.parametrize("selection", [False, True])
def test_review_attention_boundary_is_versioned_without_changing_research_schema(selection):
    intent, proposal, sources = proposal_fixture()
    model = Model({"verdict": "ACCEPT", "summary": "Fixture", "issues": [], "checkpoints": []})
    asyncio.run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            sources,
            operation_ref="review:boundary",
            assessed_at=NOW,
            attention_selection_available=selection,
        )
    )
    request = model.calls[0][0]
    assert request.prompt_version.endswith("-attention-boundary-v0.1") == selection
    assert ("INTERMEDIATE complete candidate set" in request.instructions) == selection
    assert ("attention_selection_available" in json.loads(request.input_json)) == selection
    assert "attention-boundary" not in request.output_schema_version
