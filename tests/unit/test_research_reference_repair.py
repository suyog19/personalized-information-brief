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


@pytest.mark.parametrize("defect", ["absent", "horizontal_whitespace", "spliced"])
def test_quote_provenance_objection_uses_same_single_producer_allowance(defect):
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    source = observations[0].excerpt
    invalid["assessments"][0]["supporting_excerpt"] = {
        "absent": "Not present in the inspected original.",
        "horizontal_whitespace": source.replace(" ", "  "),
        "spliced": source + " manufactured ending",
    }[defect]
    model = ScriptedModel([invalid, valid.model_dump(mode="json")])
    proposal = asyncio.run(
        ResearchAgent(model=model, reference_repair=True, quote_reference_repair=True).propose(
            context(observations=observations), operation_ref="quote:propose"
        )
    )
    assert proposal == valid
    assert len(model.requests) == 2
    objection = json.loads(model.requests[1].input_json)["reference_correction"]
    assert objection["invalid_supporting_excerpt_assessment_refs"] == [
        valid.assessments[0].assessment_ref
    ]
    assert objection["objection_code"] == "SUPPORTING_EXCERPT_NOT_IN_OBSERVATION"
    assert model.requests[1].operation_ref == "quote:propose:reference-repair:1"
    assert model.requests[1].prompt_version.endswith("reference-correction-v0.2")


def test_quote_correction_failure_cannot_spend_a_second_allowance():
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["supporting_excerpt"] = "Not in source"
    model = ScriptedModel([invalid, invalid])
    with pytest.raises(ValueError, match="supporting excerpts"):
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True, quote_reference_repair=True).propose(
                context(observations=observations), operation_ref="quote:propose"
            )
        )
    assert len(model.requests) == 2


def test_legacy_quote_membership_failure_remains_fail_closed_without_new_optin():
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["supporting_excerpt"] = "Not in source"
    model = ScriptedModel([invalid])
    with pytest.raises(ValueError, match="excerpt absent"):
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True).propose(
                context(observations=observations), operation_ref="legacy:propose"
            )
        )
    assert len(model.requests) == 1


def test_quote_repair_cannot_substitute_another_admitted_source():
    _, valid, observations = proposal_fixture()
    extra = observations[0].model_copy(update={"observation_ref": "another-valid-source"})
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["supporting_excerpt"] = "Not in original"
    substituted = valid.model_dump(mode="json")
    substituted["assessments"][0]["observation_ref"] = extra.observation_ref
    model = ScriptedModel([invalid, substituted])
    with pytest.raises(ValueError, match="cannot change.*observation binding"):
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True, quote_reference_repair=True).propose(
                context(observations=(*observations, extra)), operation_ref="quote:propose"
            )
        )
    assert len(model.requests) == 2


def test_ids_and_quotes_share_one_repair_not_separate_allowances():
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    invalid["briefing"]["findings"][0]["citation_observation_refs"] = ["unknown-id"]
    invalid["assessments"][0]["supporting_excerpt"] = "Not present"
    model = ScriptedModel([invalid, valid.model_dump(mode="json")])
    assert (
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True, quote_reference_repair=True).propose(
                context(observations=observations), operation_ref="shared:propose"
            )
        )
        == valid
    )
    assert len(model.requests) == 2
    objection = json.loads(model.requests[1].input_json)["reference_correction"]
    assert objection["invalid_refs"] == ["unknown-id"]
    assert objection["supporting_excerpt_objections"] == [
        {
            "assessment_ref": valid.assessments[0].assessment_ref,
            "observation_ref": valid.assessments[0].observation_ref,
        }
    ]


@pytest.mark.parametrize("verdict,expected", [("ACCEPT", "SUPPORTED"), ("REJECT", "WITHHELD")])
def test_repaired_proposal_still_requires_fresh_independent_judgment(verdict, expected):
    from pib.agents.research.agent import ResearchReviewer

    intent, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["supporting_excerpt"] = "Not in source"
    producer = ScriptedModel([invalid, valid.model_dump(mode="json")])
    corrected = asyncio.run(
        ResearchAgent(model=producer, reference_repair=True, quote_reference_repair=True).propose(
            context(observations=observations), operation_ref="quote:propose"
        )
    )
    evaluator = ScriptedModel(
        [
            {
                "verdict": verdict,
                "summary": "Independent fixture judgment",
                "issues": [],
                "caveats": [],
                "checkpoints": [],
            }
        ]
    )
    review = asyncio.run(
        ResearchReviewer(model=evaluator).review(
            intent,
            corrected,
            observations,
            operation_ref="quote:fresh-review",
            assessed_at=corrected.outcome.evaluated_at,
        )
    )
    assert review.publication_disposition == expected
    assert len(producer.requests) == 2 and len(evaluator.requests) == 1
    assert evaluator.requests[0].operation_ref == "quote:fresh-review"
    assert "independent" in evaluator.requests[0].instructions.lower()


def test_valid_quote_uses_no_repair_call_in_new_mode():
    _, valid, observations = proposal_fixture()
    model = ScriptedModel([valid.model_dump(mode="json")])
    assert (
        asyncio.run(
            ResearchAgent(model=model, reference_repair=True, quote_reference_repair=True).propose(
                context(observations=observations), operation_ref="valid:propose"
            )
        )
        == valid
    )
    assert len(model.requests) == 1
