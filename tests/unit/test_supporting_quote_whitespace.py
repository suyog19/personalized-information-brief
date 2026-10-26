"""Quote provenance tolerates only ASCII layout whitespace, preserving originals."""

import pytest

from pib.core.research import validate_briefing_references
from tests.unit.test_research_contracts import fixture_objects


@pytest.mark.parametrize(
    "source_gap,quote_gap",
    [
        (" ", " "),
        ("\r\n", "\n"),
        ("\n\n", "\n\n"),
        (" " + "\n" * 17, " " + "\n" * 13),
        ("\n\n\n\n", "\n\n"),
    ],
)
def test_layout_whitespace_is_verifiable_without_rewriting_evidence(source_gap, quote_gap):
    source, assessment, outcome, briefing = fixture_objects()
    source = source.model_copy(update={"excerpt": "Before" + source_gap + "after."})
    assessment = assessment.model_copy(
        update={"supporting_excerpt": "Before" + quote_gap + "after."}
    )
    before = (source.model_dump_json(), assessment.model_dump_json())
    validate_briefing_references(briefing, outcome, (assessment,), (source,))
    assert before == (source.model_dump_json(), assessment.model_dump_json())


@pytest.mark.parametrize(
    "quote",
    [
        "The study reports an unbounded empirical result.",
        "The studyreports a bounded empirical result.",
        "The study reports a bounded empirical result!",
        "The study reports a bounded…empirical result.",
        "The study\u00a0reports a bounded empirical result.",
        "The Study reports a bounded empirical result.",
    ],
)
def test_substantive_or_unapproved_transformations_remain_rejected(quote):
    source, assessment, outcome, briefing = fixture_objects()
    assessment = assessment.model_copy(update={"supporting_excerpt": quote})
    with pytest.raises(ValueError, match="excerpt absent"):
        validate_briefing_references(briefing, outcome, (assessment,), (source,))


def test_missing_source_cannot_be_repaired_by_whitespace():
    source, assessment, outcome, briefing = fixture_objects()
    with pytest.raises(ValueError, match="missing source"):
        validate_briefing_references(briefing, outcome, (assessment,), ())


@pytest.mark.parametrize(
    "source_text,quote",
    [
        (
            "if authorized:\n    publish()\nwithhold()",
            "if authorized:\n    publish()\n    withhold()",
        ),
        ("value\tunit", "value unit"),
        ("first\nsecond", "first second"),
        ("first\nsecond", "first\n\nsecond"),
        ("first\n\nsecond", "first\nsecond"),
        ("alpha  beta", "alpha beta"),
    ],
)
def test_structural_whitespace_remains_exact(source_text, quote):
    source, assessment, outcome, briefing = fixture_objects()
    source = source.model_copy(update={"excerpt": source_text})
    assessment = assessment.model_copy(update={"supporting_excerpt": quote})
    with pytest.raises(ValueError, match="excerpt absent"):
        validate_briefing_references(briefing, outcome, (assessment,), (source,))


@pytest.mark.parametrize("enabled", [False, True])
def test_layout_review_guidance_is_versioned_and_preserves_originals(enabled):
    import asyncio
    import json

    from pib.agents.research.agent import ResearchReviewer
    from pib.model.models import ModelResponse, ModelUsage
    from tests.unit.test_research_review import proposal_fixture

    intent, proposal, observations = proposal_fixture()
    # A whitespace-sensitive literal is deliberately not semantically equivalent.
    source = observations[0].model_copy(update={"excerpt": '"""first\n\n\nsecond"""'})
    quote = '"""first\n\nsecond"""'
    proposal = proposal.model_copy(
        update={
            "assessments": (
                proposal.assessments[0].model_copy(update={"supporting_excerpt": quote}),
            )
        }
    )
    requests = []

    class Model:
        async def generate(self, request, output_type):
            requests.append(request)
            return ModelResponse(
                output={
                    "verdict": "ACCEPT",
                    "summary": "Authored veto fixture.",
                    "issues": [
                        {
                            "severity": "MATERIAL",
                            "category": "unsupported_inference",
                            "summary": "Literal newline count differs from original source.",
                            "finding_refs": ["finding:1"],
                            "observation_refs": ["source:1"],
                        }
                    ],
                },
                provider="fixture",
                model="unpaid",
                usage=ModelUsage(),
            )

    review = asyncio.run(
        ResearchReviewer(model=Model(), quote_layout=enabled).review(
            intent,
            proposal,
            (source,),
            operation_ref="layout-review",
            assessed_at=proposal.outcome.evaluated_at,
        )
    )
    assert review.publication_disposition == "WITHHELD"
    request = requests[0]
    assert ("-quote-layout-v0.2" in request.prompt_version) == enabled
    assert ("Examine the ORIGINAL source and quote" in request.instructions) == enabled
    payload = json.loads(request.input_json)
    assert payload["observations"][0]["excerpt"] == source.excerpt
    assert payload["proposal"]["assessments"][0]["supporting_excerpt"] == quote
