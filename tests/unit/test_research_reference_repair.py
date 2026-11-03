"""An explicit new producer operation may fix IDs; code never maps them to sources."""

import asyncio
import json

import pytest

from pib.agents.research.agent import ResearchAgent
from tests.unit.test_final_brief import ScriptedModel
from tests.unit.test_research_agent import context
from tests.unit.test_research_review import proposal_fixture


@pytest.mark.parametrize("field", ["assessment", "competing", "citation", "finding"])
def test_precise_reference_objection_gets_one_producer_correction(field):
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    if field == "assessment":
        invalid["assessments"][0]["observation_ref"] = "unauthorized"
    elif field == "competing":
        invalid["assessments"][0]["competing_observation_refs"] = ["unauthorized"]
    elif field == "citation":
        invalid["briefing"]["findings"][0]["citation_observation_refs"] = ["unauthorized"]
    else:
        invalid["outcome"]["findings"][0]["assessment_refs"] = ["unauthorized"]
    model = ScriptedModel([invalid, valid.model_dump(mode="json")])
    result = asyncio.run(
        ResearchAgent(model=model, reference_repair=True).propose(
            context(observations=observations),
            operation_ref="investigation:propose",
        )
    )
    assert result == valid
    assert [r.operation_ref for r in model.requests] == [
        "investigation:propose",
        "investigation:propose:reference-repair:1",
    ]
    objection = json.loads(model.requests[1].input_json)["reference_correction"]
    assert objection["invalid_refs"] == ["unauthorized"]
    assert objection["authorized_observation_refs"] == sorted(
        o.observation_ref for o in observations
    )
    assert objection["prior_proposal"] == invalid


def test_invalid_second_proposal_is_rejected_without_third_paid_operation():
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["observation_ref"] = "unauthorized"
    model = ScriptedModel([invalid, invalid])
    with pytest.raises(ValueError, match="unauthorized evidence"):
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True).propose(
                context(observations=observations),
                operation_ref="bounded:propose",
            )
        )
    assert len(model.requests) == 2


@pytest.mark.parametrize(
    "synthesis_done,primary,completed,expected",
    [
        (False, True, 0, 8),
        (True, True, 0, 7),
        (True, True, 1, 6),
        (True, True, 2, 5),
        (True, False, 0, 8),
    ],
)
def test_each_planned_finishing_call_is_counted_once(synthesis_done, primary, completed, expected):
    from pib.bootstrap.research_execution import correction_request_headroom, finishing_model_calls

    finishing = finishing_model_calls(
        composition=True, attention=False, reference_repair=True, audit_repair=True
    )
    assert finishing == 8
    assert (
        correction_request_headroom(
            finishing=finishing,
            selectors_before=0,
            selectors_pending=0,
            synthesis_done=synthesis_done,
            primary=primary,
            selector=False,
            completed_repairs=completed,
        )
        == expected
    )


def test_unknown_provider_outcome_is_not_replayed():
    class Unavailable:
        calls = 0

        async def generate(self, request, output_type):
            self.calls += 1
            raise RuntimeError("unknown paid outcome")

    model = Unavailable()
    with pytest.raises(RuntimeError, match="unknown paid"):
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True).propose(context(), operation_ref="op")
        )
    assert model.calls == 1
