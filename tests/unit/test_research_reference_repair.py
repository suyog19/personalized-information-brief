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


@pytest.mark.parametrize("enabled", [False, True])
def test_quote_source_span_is_pinned_on_both_synthesis_calls(enabled):
    _, valid, observations = proposal_fixture()
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["supporting_excerpt"] = "Not in source"
    model = ScriptedModel([invalid, valid.model_dump(mode="json")])
    result = asyncio.run(
        ResearchAgent(
            model=model,
            reference_repair=True,
            quote_reference_repair=True,
            quote_source_span=enabled,
        ).propose(context(observations=observations), operation_ref="quote:propose")
    )
    assert result == valid
    assert len(model.requests) == 2
    for request in model.requests:
        assert ("-quote-source-span-v0.1" in request.prompt_version) == enabled
        assert (
            "including spaces and line breaks on blank lines" in request.instructions
        ) == enabled
        assert (
            "preserve contradictory evidence and limitations" in request.instructions
        ) == enabled


@pytest.mark.parametrize(
    "source_text,producer_quote",
    [
        ("Alpha\n \nBeta", "Alpha \n \nBeta"),
        ("Alpha\n \n \n \nBeta", "Alpha\n \n \nBeta"),
    ],
)
def test_whitespace_reconciles_to_exact_source_without_extra_call(source_text, producer_quote):
    _, valid, observations = proposal_fixture()
    source = observations[0].model_copy(update={"excerpt": source_text})
    original = valid.model_dump(mode="json")
    original["assessments"][0]["supporting_excerpt"] = producer_quote
    model = ScriptedModel([original])
    agent = ResearchAgent(
        model=model,
        reference_repair=True,
        quote_reference_repair=True,
        quote_source_span=True,
    )
    result = asyncio.run(
        agent.propose(context(observations=(source,)), operation_ref="quote:propose")
    )
    assert result.assessments[0].supporting_excerpt == source.excerpt
    assert agent.quote_reconciliations[0]["producer_quote"] == producer_quote
    assert agent.quote_reconciliations[0]["exact_source_span"] == source.excerpt
    assert len(model.requests) == 1


def test_independent_review_receives_both_quote_versions_and_can_veto():
    from pib.agents.research.agent import ResearchReviewer
    from pib.core.research_review import validate_publication_review

    intent, valid, observations = proposal_fixture()
    source = observations[0].model_copy(update={"excerpt": "Alpha\n \nBeta"})
    original = valid.model_dump(mode="json")
    original["assessments"][0]["supporting_excerpt"] = "Alpha \n \nBeta"
    producer = ScriptedModel([original])
    agent = ResearchAgent(model=producer, quote_reference_repair=True, quote_source_span=True)
    result = asyncio.run(
        agent.propose(context(observations=(source,)), operation_ref="quote:propose")
    )
    evaluator = ScriptedModel(
        [{"verdict": "REJECT", "summary": "Fixture veto", "issues": [], "caveats": []}]
    )
    review = asyncio.run(
        ResearchReviewer(model=evaluator).review(
            intent,
            result,
            (source,),
            operation_ref="quote:review",
            assessed_at=result.outcome.evaluated_at,
            quote_reconciliations=tuple(agent.quote_reconciliations),
        )
    )
    payload = json.loads(evaluator.requests[0].input_json)
    assert payload["quote_reconciliations"] == agent.quote_reconciliations
    assert "-quote-reconciliation-v0.1" in evaluator.requests[0].prompt_version
    assert review.publication_disposition == "WITHHELD"
    assert review.quote_reconciliation_fingerprint is not None
    tampered = review.model_copy(update={"quote_reconciliation_fingerprint": "0" * 64})
    with pytest.raises(ValueError, match="stale or mismatched"):
        validate_publication_review(intent, result, (source,), tampered)


def test_second_invalid_quote_remains_rejected_even_with_suggestion():
    _, valid, observations = proposal_fixture()
    source = observations[0].model_copy(update={"excerpt": "Alpha\n \nBeta"})
    invalid = valid.model_dump(mode="json")
    invalid["assessments"][0]["supporting_excerpt"] = "Alpha \n \nGamma"
    model = ScriptedModel([invalid, invalid])
    with pytest.raises(ValueError, match="supporting excerpts"):
        asyncio.run(
            ResearchAgent(
                model=model,
                reference_repair=True,
                quote_reference_repair=True,
                quote_source_span=True,
            ).propose(context(observations=(source,)), operation_ref="quote:propose")
        )
    assert len(model.requests) == 2


def test_correction_cannot_introduce_new_mismatch_on_another_observation():
    _, valid, observations = proposal_fixture()
    first = observations[0].model_copy(update={"excerpt": "First\n \nsource"})
    second = first.model_copy(
        update={"observation_ref": "source:other", "excerpt": "Second\n \nsource"}
    )
    initial = valid.model_dump(mode="json")
    initial["assessments"][0]["supporting_excerpt"] = "First unknown source"
    fixed_first = valid.model_dump(mode="json")
    fixed_first["assessments"][0]["supporting_excerpt"] = first.excerpt
    fixed_first["assessments"].append(
        {
            **fixed_first["assessments"][0],
            "assessment_ref": "assessment:other",
            "observation_ref": "source:other",
            "supporting_excerpt": "Second unknown source",
        }
    )
    model = ScriptedModel([initial, fixed_first])
    with pytest.raises(ValueError, match="supporting excerpts"):
        asyncio.run(
            ResearchAgent(
                model=model,
                reference_repair=True,
                quote_reference_repair=True,
                quote_source_span=True,
            ).propose(context(observations=(first, second)), operation_ref="quote:propose")
        )
    assert len(model.requests) == 2
    objection = json.loads(model.requests[1].input_json)["reference_correction"]
    assert objection["supporting_excerpt_objections"][0]["observation_ref"] == first.observation_ref


def test_qualified_correction_retains_counterevidence_for_independent_review():
    from pib.agents.research.agent import ResearchReviewer

    intent, valid, observations = proposal_fixture()
    source = observations[0].model_copy(update={"excerpt": "Measured\n \n42 units."})
    contrary = source.model_copy(
        update={"observation_ref": "source:contrary", "excerpt": "A later sample differed."}
    )
    initial = valid.model_dump(mode="json")
    initial["assessments"][0]["supporting_excerpt"] = "Unknown measurement"
    corrected = valid.model_dump(mode="json")
    corrected["assessments"][0]["supporting_excerpt"] = source.excerpt
    corrected["assessments"].append(
        {
            **corrected["assessments"][0],
            "assessment_ref": "assessment:contrary",
            "observation_ref": "source:contrary",
            "supporting_excerpt": contrary.excerpt,
            "support": "DISPUTED",
        }
    )
    corrected["outcome"]["findings"][0]["assessment_refs"].append("assessment:contrary")
    corrected["outcome"]["assessment"] = "PARTIAL"
    corrected["outcome"]["stop_reason"] = "EVIDENCE_INSUFFICIENT"
    corrected["outcome"]["unmet_requirements"] = ["A later sample differed."]
    corrected["briefing"]["limitations"] = ["A later sample differed."]
    producer = ScriptedModel([initial, corrected])
    result = asyncio.run(
        ResearchAgent(
            model=producer,
            reference_repair=True,
            quote_reference_repair=True,
            quote_source_span=True,
        ).propose(context(observations=(source, contrary)), operation_ref="quote:propose")
    )
    evaluator = ScriptedModel(
        [{"verdict": "QUALIFY", "summary": "Fixture review", "issues": [], "caveats": []}]
    )
    review = asyncio.run(
        ResearchReviewer(model=evaluator).review(
            intent,
            result,
            (source, contrary),
            operation_ref="quote:review",
            assessed_at=result.outcome.evaluated_at,
        )
    )
    assert review.publication_disposition == "QUALIFIED"
    review_input = json.loads(evaluator.requests[0].input_json)
    assert review_input["proposal"]["assessments"][1]["support"] == "DISPUTED"
    assert review_input["proposal"]["outcome"]["unmet_requirements"] == ["A later sample differed."]
    assert len(producer.requests) == 2 and len(evaluator.requests) == 1


def test_shared_assessment_is_not_pruned_from_multiple_findings():
    _, valid, observations = proposal_fixture()
    source = observations[0].model_copy(update={"excerpt": "Measured\n \n42 units."})
    initial = valid.model_dump(mode="json")
    initial["assessments"][0]["supporting_excerpt"] = "Measured \n \n42 units."
    initial["outcome"]["findings"].append(
        {**initial["outcome"]["findings"][0], "finding_ref": "finding:another"}
    )
    initial["briefing"]["findings"].append(
        {**initial["briefing"]["findings"][0], "finding_ref": "finding:another"}
    )
    model = ScriptedModel([initial])
    result = asyncio.run(
        ResearchAgent(
            model=model,
            reference_repair=True,
            quote_reference_repair=True,
            quote_source_span=True,
        ).propose(context(observations=(source,)), operation_ref="shared:propose")
    )
    assert len(result.outcome.findings) == len(result.briefing.findings) == 2
    assert all(f.assessment_refs == ("assessment:1",) for f in result.outcome.findings)
    assert len(model.requests) == 1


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
