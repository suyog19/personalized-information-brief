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
from pib.agents.research.skills import AGENT_VERSION, PROMPT_VERSION, SKILLS
from pib.model.models import ModelResponse, ModelUsage
from tests.presentation_support import canonical, run
from tests.unit.test_research_dialogue_execution import fixture_discovery_catalog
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
        discovery_capabilities=fixture_discovery_catalog(),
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


def test_versioned_general_strategy_exposes_observed_gap_closure_and_stagnation_guidance():
    strategy = next(skill for skill in SKILLS if skill.name == "strategy")
    assert AGENT_VERSION == "research-agent-v0.14"
    assert PROMPT_VERSION == "research-prompt-v0.14"
    assert "actual gap closure" in strategy.guidance
    assert "specific new question" in strategy.guidance
    assert "another relevant admitted tactic" in strategy.guidance
    assert "uncertainty explicitly qualified" in strategy.guidance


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
    result = run(ResearchAgent(model=model).decide(input, operation_ref="limit:decide"))
    assert result.action == "finish"
    assert model.calls == []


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


def test_declared_qualification_projection_preserves_exact_semantics_and_order():
    _, proposal, observations = proposal_fixture()
    output = proposal.model_dump(mode="json")
    output["outcome"].update(
        assessment="PARTIAL",
        limitations=["Scope remains bounded", "Shared qualification"],
        unmet_requirements=["A required measurement is unavailable", "Shared qualification"],
    )
    output["outcome"]["findings"][0]["uncertainty"] = "Population applicability uncertain"
    output["briefing"]["limitations"] = ["Shared qualification"]
    result = run(
        ResearchAgent(model=Model(output)).propose(
            context(observations=observations), operation_ref="projection:propose"
        )
    )
    assert result.briefing.limitations == (
        "Shared qualification",
        "Scope remains bounded",
        "A required measurement is unavailable",
        "Population applicability uncertain",
    )
    assert result.outcome.model_dump(mode="json") == output["outcome"]
    assert result.briefing.summary == proposal.briefing.summary
    assert result.briefing.findings[0].text == proposal.briefing.findings[0].text


def test_declared_qualification_overflow_fails_closed_without_truncation():
    _, proposal, observations = proposal_fixture()
    output = proposal.model_dump(mode="json")
    output["outcome"]["limitations"] = [f"Declared limit {i}" for i in range(20)]
    output["briefing"]["limitations"] = ["Another exact qualification"]
    with pytest.raises(ValueError, match="limitations exceed"):
        run(
            ResearchAgent(model=Model(output)).propose(
                context(observations=observations), operation_ref="overflow:propose"
            )
        )


def test_display_citations_project_from_only_linked_supported_exact_claim_assessments():
    _, proposal, observations = proposal_fixture()
    other = observations[0].model_copy(update={"observation_ref": "source:2"})
    output = proposal.model_dump(mode="json")
    output["briefing"]["findings"][0]["citation_observation_refs"] = ["source:2"]
    output["assessments"].append(
        {
            **output["assessments"][0],
            "assessment_ref": "assessment:2",
            "observation_ref": "source:2",
            "support": "INSUFFICIENT",
            "supporting_excerpt": None,
        }
    )
    output["outcome"]["findings"][0]["assessment_refs"] = ["assessment:1", "assessment:2"]
    result = run(
        ResearchAgent(model=Model(output)).propose(
            context(observations=(*observations, other)), operation_ref="citations:propose"
        )
    )
    assert result.briefing.findings[0].citation_observation_refs == ("source:1",)
    assert result.assessments[0] == proposal.assessments[0]
    assert result.assessments[1].support == "INSUFFICIENT"


@pytest.mark.parametrize("defect", ["foreign_citation", "claim", "assessment", "passage"])
def test_projection_cannot_repair_foreign_lineage_claims_or_fabricated_passages(defect):
    _, proposal, observations = proposal_fixture()
    output = proposal.model_dump(mode="json")
    if defect == "foreign_citation":
        output["briefing"]["findings"][0]["citation_observation_refs"] = ["source:foreign"]
    elif defect == "claim":
        output["briefing"]["findings"][0]["text"] = "An altered claim"
    elif defect == "assessment":
        output["assessments"][0]["claim"] = "A different assessment claim"
    else:
        output["assessments"][0]["supporting_excerpt"] = "Fabricated supporting passage"
    with pytest.raises(ValueError):
        run(
            ResearchAgent(model=Model(output)).propose(
                context(observations=observations), operation_ref="unrepairable:propose"
            )
        )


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
        "knowledge",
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
            text="Original wording â€” preserve  spacing.\nNext line",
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


@pytest.mark.parametrize("count", [1, 12])
@pytest.mark.parametrize("updates", [None, {"updates": []}])
def test_world_synthesis_application_binds_all_trusted_revisions(count, updates):
    from pib.agents.research.models import WorldResearchSynthesis
    from tests.unit.test_world_review_remediation import record

    _, proposal, observations = proposal_fixture()
    consulted = tuple(record(i) for i in range(count))
    output = proposal.model_dump(mode="json")
    output["world_knowledge"] = updates
    model = Model(output)
    result = run(
        ResearchAgent(model=model).propose(
            context(
                observations=observations, world_knowledge_available=True, world_context=consulted
            ),
            operation_ref="world:propose",
        )
    )
    assert result.world_knowledge.context == consulted
    assert result.world_knowledge.updates == ()
    request, schema = model.calls[0]
    assert schema is WorldResearchSynthesis
    assert "Preserve the exact world_context as proposal.context." not in request.instructions
    assert "application binds every exact consulted revision" in request.instructions
    assert request.output_schema_version == "research-world-synthesis-v0.1"
    assert json.loads(request.input_json)["world_context"] == [
        item.model_dump(mode="json") for item in consulted
    ]
    wire_schema = json.dumps(schema.model_json_schema())
    assert '"context"' not in wire_schema
    assert "WorldRevision" not in wire_schema


def test_world_synthesis_cannot_supply_or_replace_trusted_context():
    from pib.agents.research.models import WorldResearchSynthesis

    _, proposal, _ = proposal_fixture()
    output = proposal.model_dump(mode="json")
    output["world_knowledge"] = {"updates": [], "context": []}
    with pytest.raises(ValidationError, match="extra_forbidden"):
        WorldResearchSynthesis.model_validate(output)
