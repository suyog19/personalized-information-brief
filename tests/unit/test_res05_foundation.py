"""RES-05 deterministic contributions; no sufficiency or omission-detection oracle.

TC links live in the checkpoint traceability record pending the detailed owner cases.
Scripted objections test veto plumbing, never reviewer intelligence.
"""

import hashlib
import json
from datetime import timedelta

import httpx
import pytest

from pib.agents.research.agent import ResearchReviewer
from pib.core.conversation import FocusedInvestigationScope
from pib.core.research import ResearchPublication, SourceObservation
from pib.core.research_review import validate_publication_review, validate_research_proposal
from pib.tools.research import InspectRequest
from tests.presentation_support import run
from tests.unit.test_conversation import context_fixture
from tests.unit.test_research_agent import Model
from tests.unit.test_research_historical_review import historical
from tests.unit.test_research_review import proposal_fixture, review_fixture
from tests.unit.test_research_source_tools import inspector


def focused_scope(intent, proposal):
    _, context = context_fixture()
    link = proposal.outcome.intent
    return FocusedInvestigationScope(
        child_ref=proposal.outcome.run_ref,
        thread_ref=context.manifest.thread_ref,
        turn_ref=context.manifest.turn_ref,
        fence=context.manifest.fence.model_copy(
            update={"parent_intent": link, "current_intent": link}
        ),
        original_expression="Investigate the historical sample measurement.",
        exact_question="What was measured in this sample?",
        objective="Establish the bounded sample measurement.",
        time_scope="HISTORICAL",
        as_of=proposal.outcome.evaluated_at,
        inherited_constraints=tuple(
            r.model_dump_json()
            for r in (
                *intent.semantic_payload.requirements,
                *intent.semantic_payload.source_requirements,
            )
        ),
        permitted_differences=("Only the exact child question",),
        interpretation_basis_refs=(context.manifest.turn_ref,),
        authorization_mode="EXPLICIT_HISTORICAL_BRIEF",
        context_fingerprint=context.manifest.digest,
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_url", "https://example.org/replaced"),
        ("retrieved_at", historical().observed_at),
        ("tool_operation_ref", "inspect:replacement"),
        ("source_title", "Corrected attribution"),
        ("retrieval_status", "PARTIAL"),
    ],
    ids=["url", "age", "operation", "attribution", "retrieval-status"],
)
def test_review_binds_source_metadata_even_when_passage_is_unchanged(field, value):
    intent, proposal, observations = proposal_fixture()
    review = review_fixture(intent, proposal, observations)
    changed = SourceObservation.model_validate({**observations[0].model_dump(), field: value})
    validate_research_proposal(intent, proposal, (changed,))
    with pytest.raises(ValueError, match="review is stale"):
        validate_publication_review(intent, proposal, (changed,), review)


def test_uncited_competing_observation_change_requires_fresh_review():
    intent, proposal, observations = proposal_fixture()
    opposing = observations[0].model_copy(
        update={
            "observation_ref": "source:opposing",
            "excerpt": "A second sample measured 7; calibration remains disputed.",
            "content_sha256": "b" * 64,
        }
    )
    proposal = proposal.model_copy(
        update={
            "assessments": (
                proposal.assessments[0].model_copy(
                    update={"competing_observation_refs": (opposing.observation_ref,)}
                ),
            )
        }
    )
    sources = (*observations, opposing)
    validate_research_proposal(intent, proposal, sources)
    review = review_fixture(intent, proposal, sources)
    assert validate_publication_review(intent, proposal, sources, review) == "SUPPORTED"
    changed = opposing.model_copy(update={"content_sha256": "c" * 64})
    with pytest.raises(ValueError, match="review is stale"):
        validate_publication_review(intent, proposal, (*observations, changed), review)


@pytest.mark.parametrize("boundary", ["before-window", "after-window"])
def test_uninspected_adjacent_passage_cannot_be_used_as_support(boundary):
    intent, proposal, _ = proposal_fixture()
    passage = proposal.assessments[0].supporting_excerpt
    visible = "Only this unrelated window was inspected. " * 4
    raw = passage + visible if boundary == "before-window" else visible + passage
    offset = len(passage) if boundary == "before-window" else 0
    source = inspector(
        lambda req: httpx.Response(
            404 if req.url.path == "/robots.txt" else 200,
            headers={"content-type": "text/plain"},
            text=raw,
        )
    )
    result = run(
        source.inspect(
            InspectRequest(
                url="https://source.example/doc", offset=offset, max_characters=len(visible)
            ),
            "inspect:window",
        )
    )
    assert result.status == "OK" and result.observation is not None
    observed = result.observation
    assert observed.excerpt == visible
    assert observed.content_sha256 == hashlib.sha256(visible.encode()).hexdigest()
    assert passage not in observed.excerpt
    data = proposal.model_dump()
    data["assessments"][0]["observation_ref"] = observed.observation_ref
    data["briefing"]["findings"][0]["citation_observation_refs"] = (observed.observation_ref,)
    with pytest.raises(ValueError, match="excerpt absent from source observation"):
        validate_research_proposal(intent, ResearchPublication.model_validate(data), (observed,))


@pytest.mark.parametrize(
    "field",
    ["exact_question", "objective", "as_of", "inherited_constraints", "permitted_differences"],
)
def test_child_review_cannot_follow_changed_sufficiency_target(field):
    intent, proposal, observations = proposal_fixture()
    scope = focused_scope(intent, proposal)
    model = Model({"verdict": "ACCEPT", "summary": "Scripted binding control only"})
    review = run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            observations,
            operation_ref="review:child",
            assessed_at=proposal.outcome.evaluated_at,
            focused_scope=scope,
        )
    )
    assert (
        validate_publication_review(intent, proposal, observations, review, focused_scope=scope)
        == "SUPPORTED"
    )
    value = getattr(scope, field)
    replacement = (
        value + timedelta(days=1)
        if field == "as_of"
        else (*value, "Additional binding restriction")
        if isinstance(value, tuple)
        else value + " (revised)"
    )
    changed = FocusedInvestigationScope.model_validate({**scope.model_dump(), field: replacement})
    with pytest.raises(ValueError, match="focused research scope/authority differs"):
        validate_publication_review(intent, proposal, observations, review, focused_scope=changed)
    # Changing only the declared scope digest must not repair the input binding.
    forged = review.model_copy(update={"focused_scope_fingerprint": changed.evaluator_fingerprint})
    with pytest.raises(ValueError, match="review is stale"):
        validate_publication_review(intent, proposal, observations, forged, focused_scope=changed)


@pytest.mark.parametrize("child", [False, True], ids=["parent", "focused-child"])
def test_undeclared_gap_review_receives_full_target_and_material_veto_is_enforced(child):
    intent, proposal, observations = proposal_fixture()
    scope = focused_scope(intent, proposal) if child else None
    original_intent = intent.model_dump_json()
    assert proposal.outcome.unmet_requirements == ()
    model = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Deliberately contradictory fixture label",
            "issues": [
                {
                    "severity": "MATERIAL",
                    "category": "coverage",
                    "summary": "Fixture reviewer reports an undeclared material omission.",
                }
            ],
        }
    )
    review = run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            observations,
            operation_ref="review:undeclared-gap",
            assessed_at=proposal.outcome.evaluated_at,
            historical_context=(historical(),),
            focused_scope=scope,
        )
    )
    supplied = json.loads(model.calls[0][0].input_json)
    assert supplied["intent"] == intent.model_dump(mode="json")
    assert supplied["proposal"] == proposal.model_dump(mode="json")
    assert supplied["observations"] == [o.model_dump(mode="json") for o in observations]
    assert supplied["historical_context"] == [historical().model_dump(mode="json")]
    if child:
        assert supplied["focused_scope"] == scope.model_dump(mode="json")
        assert review.focused_scope_fingerprint == scope.evaluator_fingerprint
        with pytest.raises(ValueError, match="child review cannot approve parent"):
            validate_publication_review(intent, proposal, observations, review)
    else:
        assert "focused_scope" not in supplied
        assert review.focused_scope_fingerprint is None
        with pytest.raises(ValueError, match="focused research scope/authority differs"):
            validate_publication_review(
                intent,
                proposal,
                observations,
                review,
                focused_scope=focused_scope(intent, proposal),
            )
    assert (
        validate_publication_review(
            intent,
            proposal,
            observations,
            review,
            historical_context=(historical(),),
            focused_scope=scope,
        )
        == "WITHHELD"
    )
    assert intent.model_dump_json() == original_intent


@pytest.mark.parametrize("child", [False, True], ids=["parent", "focused-child"])
def test_changed_history_invalidates_parent_and_child_review(child):
    intent, proposal, observations = proposal_fixture()
    scope = focused_scope(intent, proposal) if child else None
    review = run(
        ResearchReviewer(model=Model({"verdict": "ACCEPT", "summary": "Fixture only"})).review(
            intent,
            proposal,
            observations,
            operation_ref="review:history",
            assessed_at=proposal.outcome.evaluated_at,
            historical_context=(historical(),),
            focused_scope=scope,
        )
    )
    assert (
        validate_publication_review(
            intent,
            proposal,
            observations,
            review,
            historical_context=(historical(),),
            focused_scope=scope,
        )
        == "SUPPORTED"
    )
    changed = historical().model_copy(update={"unresolved_questions": ("Calibration corrected?",)})
    with pytest.raises(ValueError, match="historical review context is stale"):
        validate_publication_review(
            intent,
            proposal,
            observations,
            review,
            historical_context=(changed,),
            focused_scope=scope,
        )


@pytest.mark.parametrize("qualification", ["limitations", "unmet_requirements", "uncertainty"])
def test_publication_cannot_drop_individual_material_qualification(qualification):
    intent, proposal, observations = proposal_fixture()
    data = proposal.model_dump()
    data["outcome"].update(assessment="PARTIAL", stop_reason="EVIDENCE_INSUFFICIENT")
    required = "The bounded sample cannot establish the required full-period comparison."
    if qualification == "uncertainty":
        data["outcome"]["findings"][0]["uncertainty"] = required
    else:
        data["outcome"][qualification] = (required,)
    data["briefing"]["limitations"] = (required, "A different retained qualification.")
    qualified = ResearchPublication.model_validate(data)
    validate_research_proposal(intent, qualified, observations)
    # Keep another qualification: this guards individual loss, not just empty lists.
    data["briefing"]["limitations"] = ("A different retained qualification.",)
    lost = ResearchPublication.model_validate(data)
    with pytest.raises(ValueError, match="omits material outcome limitations"):
        validate_research_proposal(intent, lost, observations)
