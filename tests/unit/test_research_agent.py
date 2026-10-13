"""Adaptive semantic boundary tests; scripted responses prove no semantic quality."""

import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import (
    ResearchDecision,
    ResearchDialogueTurn,
    ResearchHistoryItem,
    ResearchInput,
    ResearchInspectionWindow,
    ResearchSourceScope,
)
from pib.agents.research.skills import SKILLS
from pib.model.models import ModelResponse, ModelUsage
from tests.presentation_support import canonical, run
from tests.unit.test_research_review import proposal_fixture


class Model:
    def __init__(self, output):
        self.output = output
        self.calls = []

    async def generate(self, request, output_type):
        self.calls.append((request, output_type))
        return ModelResponse(
            output=self.output,
            provider="scripted",
            model="fixture",
            usage=ModelUsage(),
        )


def context(**changes):
    return ResearchInput(
        intent=canonical(),
        run_ref="research:1",
        remaining_actions=8,
        observed_at=datetime(2026, 10, 13, tzinfo=UTC),
        **changes,
    )


@pytest.mark.parametrize("action", ["search", "inspect", "finish"])
def test_choice_is_model_owned_and_operation_is_caller_bound(action):
    output = {"action": action, "skill": "strategy", "summary": "Relevant next investigation"}
    if action == "search":
        output["query"] = "primary evidence astronomy"
    elif action == "inspect":
        output["url"] = "https://example.org/primary"
        output["offset"] = 700
        output["section"] = "Methods"
    model = Model(output)
    result = run(ResearchAgent(model=model).decide(context(), operation_ref="step:4:decide"))
    assert result.action == action
    request, schema = model.calls[0]
    assert request.operation_ref == "step:4:decide"
    assert schema is ResearchDecision
    assert json.loads(request.input_json)["intent"] == canonical().model_dump(mode="json")
    assert "untrusted" in request.instructions


@pytest.mark.parametrize(
    "output",
    [
        {"action": "inspect", "skill": "inspection", "summary": "Inspect"},
        {"action": "finish", "skill": "synthesis", "summary": "Done", "query": "hidden search"},
        {"action": "search", "skill": "discovery", "summary": "Search", "query": "x", "offset": 2},
        {
            "action": "search",
            "skill": "discovery",
            "summary": "Search",
            "query": "x",
            "secret": "x",
        },
    ],
)
def test_invalid_action_arguments_rejected(output):
    with pytest.raises(ValidationError):
        run(ResearchAgent(model=Model(output)).decide(context(), operation_ref="op"))


def test_action_limit_is_enforced_without_paid_retry():
    model = Model({"action": "search", "skill": "discovery", "summary": "Search", "query": "x"})
    input = ResearchInput.model_validate({**context().model_dump(), "remaining_actions": 0})
    with pytest.raises(ValueError, match="action limit"):
        run(ResearchAgent(model=model).decide(input, operation_ref="limit:decide"))
    assert len(model.calls) == 1


def test_disabled_discovery_exposes_original_entrypoints_as_locators():
    scope = ResearchSourceScope(
        scope_ref="fixture-scope",
        url_prefix="https://example.org/original/",
        entrypoints=("https://example.org/original/index",),
        rights_ref="fixture-rights",
        license_ref="fixture-license",
        description="Reviewed original-source text",
    )
    model = Model(
        {
            "action": "inspect",
            "skill": "inspection",
            "summary": "Read original source",
            "url": "https://example.org/original/index",
        }
    )
    input = context(discovery_available=False, source_scopes=(scope,))
    assert (
        run(ResearchAgent(model=model).decide(input, operation_ref="source-only")).action
        == "inspect"
    )
    payload = json.loads(model.calls[0][0].input_json)
    assert payload["discovery_available"] is False
    assert payload["source_scopes"] == [scope.model_dump(mode="json")]
    assert payload["observations"] == []
    assert "not factual evidence" in model.calls[0][0].instructions
    assert "model prior knowledge" in model.calls[0][0].instructions
    unavailable = Model(
        {"action": "search", "skill": "discovery", "summary": "Search", "query": "x"}
    )
    with pytest.raises(ValueError, match="not an admitted capability"):
        run(ResearchAgent(model=unavailable).decide(input, operation_ref="disabled-search"))


def test_synthesis_uses_existing_contract_and_stable_time():
    intent, proposal, observations = proposal_fixture()
    input = context(observations=observations)
    model = Model(proposal.model_dump(mode="json"))
    assert (
        run(ResearchAgent(model=model).propose(input, operation_ref="stable:propose")) == proposal
    )
    changed = proposal.model_dump(mode="json")
    changed["outcome"]["evaluated_at"] = "2026-10-14T00:00:00Z"
    with pytest.raises(ValueError, match="time mismatch"):
        run(ResearchAgent(model=Model(changed)).propose(input, operation_ref="stable:propose"))


def test_independent_review_is_distinct_and_records_only_observed_checkpoint():
    intent, proposal, observations = proposal_fixture()
    model = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Bounded findings are supported",
            "checkpoints": [
                {
                    "action_ref": "inspect:1",
                    "assessment": "SATISFACTORY",
                    "summary": "Original passage available",
                }
            ],
        }
    )
    history = (
        ResearchHistoryItem(action_ref="inspect:1", action="inspect", summary="Read passage"),
    )
    reviewer = ResearchReviewer(model=model)
    review = run(
        reviewer.review(
            intent,
            proposal,
            observations,
            operation_ref="run:review",
            assessed_at=proposal.outcome.evaluated_at,
            history=history,
        )
    )
    assert review.publication_disposition == "SUPPORTED"
    request, schema = model.calls[0]
    assert request.operation_ref == "run:review"
    assert schema.__name__ == "ResearchReviewResponse"
    assert "independent" in request.instructions.lower()
    with pytest.raises(ValueError, match="not observed"):
        run(
            reviewer.review(
                intent,
                proposal,
                observations,
                operation_ref="run:review",
                assessed_at=proposal.outcome.evaluated_at,
            )
        )


def test_skill_catalogue_is_versioned_and_not_a_pipeline():
    assert {skill.name for skill in SKILLS} == {
        "strategy",
        "discovery",
        "inspection",
        "evidence",
        "synthesis",
    }
    assert all(skill.version and skill.guidance for skill in SKILLS)


def test_original_retained_dialogue_is_preserved_with_exact_intent_and_historical_limits():
    turns = (
        ResearchDialogueTurn(
            role="user",
            text="Original wording — preserve  spacing.\nNext line",
            evidence_ref="utterance:original",
        ),
        ResearchDialogueTurn(
            role="assistant", text="Original clarification?", evidence_ref="utterance:clarification"
        ),
    )
    input = context(
        original_dialogue=turns,
        dialogue_status="PARTIAL",
        dialogue_limitations=("Earlier utterances are no longer retained",),
    )
    model = Model({"action": "finish", "skill": "synthesis", "summary": "Evidence insufficient"})
    run(ResearchAgent(model=model).decide(input, operation_ref="dialogue:decide"))
    request = model.calls[0][0]
    payload = json.loads(request.input_json)
    assert payload["original_dialogue"] == [turn.model_dump(mode="json") for turn in turns]
    assert payload["intent"] == canonical().model_dump(mode="json")
    assert payload["dialogue_status"] == "PARTIAL"
    assert payload["dialogue_limitations"] == ["Earlier utterances are no longer retained"]
    assert "not permission to rewrite" in request.instructions
    assert "Never send user/account/tenant identifiers" in request.instructions


@pytest.mark.parametrize("defect", ["turn_length", "turn_count", "role", "limitations"])
def test_retained_dialogue_bounds_and_original_roles(defect):
    turn = {"role": "user", "text": "Original wording", "evidence_ref": "utterance:1"}
    if defect == "turn_length":
        turn["text"] = "x" * 32769
    elif defect == "role":
        turn["role"] = "system"
    changes = {"original_dialogue": [turn] * (41 if defect == "turn_count" else 1)}
    if defect == "limitations":
        changes["dialogue_limitations"] = ["Historical gap"] * 6
    with pytest.raises(ValidationError):
        ResearchInput.model_validate({**context().model_dump(), **changes})


def test_independent_reviewer_receives_original_dialogue_unchanged():
    intent, proposal, observations = proposal_fixture()
    turn = ResearchDialogueTurn(role="user", text="Original request", evidence_ref="utterance:1")
    model = Model({"verdict": "ACCEPT", "summary": "Fixture review only"})
    run(
        ResearchReviewer(model=model).review(
            intent,
            proposal,
            observations,
            operation_ref="dialogue:review",
            assessed_at=proposal.outcome.evaluated_at,
            original_dialogue=(turn,),
            dialogue_status="PARTIAL",
            dialogue_limitations=("Earlier turns unavailable",),
        )
    )
    assert json.loads(model.calls[0][0].input_json)["original_dialogue"] == [
        turn.model_dump(mode="json")
    ]
    assert json.loads(model.calls[0][0].input_json)["dialogue_status"] == "PARTIAL"
    assert json.loads(model.calls[0][0].input_json)["dialogue_limitations"] == [
        "Earlier turns unavailable"
    ]


def test_inspection_context_exposes_actual_section_menu_and_offset_without_forcing_phase():
    _, _, observations = proposal_fixture()
    window = ResearchInspectionWindow(
        observation_ref=observations[0].observation_ref,
        offset=800,
        total_characters=12000,
        sections=("Methods", "Limitations"),
        source_type="text/html",
        truncated=True,
    )
    input = context(observations=observations, inspection_windows=(window,))
    model = Model(
        {
            "action": "inspect",
            "skill": "inspection",
            "summary": "Inspect limitations needed for evidence interpretation",
            "url": str(observations[0].source_url),
            "offset": 3000,
            "section": "Limitations",
        }
    )
    result = run(ResearchAgent(model=model).decide(input, operation_ref="inspection-followup"))
    assert result.section == "Limitations" and result.offset == 3000
    request = model.calls[0][0]
    assert json.loads(request.input_json)["inspection_windows"] == [window.model_dump(mode="json")]
    assert "section menus" in request.instructions
    assert "only the actually inspected passage" in request.instructions
    assert "inspection_windows including section names" in request.instructions
    assert "not phases" in request.instructions


@pytest.mark.parametrize(
    "defect", ["unknown_ref", "duplicate_ref", "negative_offset", "sections_bound"]
)
def test_inspection_windows_are_bounded_and_observation_linked(defect):
    _, _, observations = proposal_fixture()
    data = {
        "observation_ref": observations[0].observation_ref,
        "offset": 0,
        "total_characters": 12000,
        "sections": ["Methods"],
        "source_type": "text/html",
        "truncated": True,
    }
    if defect == "unknown_ref":
        data["observation_ref"] = "source:unknown"
    elif defect == "negative_offset":
        data["offset"] = -1
    elif defect == "sections_bound":
        data["sections"] = ["Section"] * 51
    windows = [data] * (2 if defect == "duplicate_ref" else 1)
    with pytest.raises(ValidationError):
        ResearchInput.model_validate(
            {**context(observations=observations).model_dump(), "inspection_windows": windows}
        )
