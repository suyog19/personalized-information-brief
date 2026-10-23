"""Control-path fixtures, not semantic recognition or personalization benefit evidence."""

import asyncio
import json
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from pib.agents.knowledge_learning.feedback import understand_feedback
from pib.agents.knowledge_learning.independent import IndependentlyReviewedLearning
from pib.application.feedback import project_effects
from pib.core.attention import AttentionFeedback, fingerprint
from pib.core.feedback import FeedbackInterpretation, FeedbackReview, ReviewedFeedback
from pib.identity.models import Principal
from pib.memory.learning import LearningSignal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.models import ModelResponse, ModelUsage
from tests.unit.test_knowledge_learning_agent import output


def observation():
    return AttentionFeedback(
        feedback_ref="atf_test",
        brief_ref="brf_test",
        kind="USEFULNESS",
        scope="INTENT",
        expression="For future reports on this subject, I prefer primary studies.",
        recorded_at=datetime.now(UTC),
    )


def interpretation(kinds=("USER_LEARNING",)):
    return FeedbackInterpretation(
        meanings=("PREFERENCE",),
        summary="Scoped explicit future preference.",
        effects=[
            {
                "kind": kind,
                "scope": "This subject, future investigations",
                "rationale": "Synthetic authority fixture",
                "uncertainty": None,
                "depends_on": [],
            }
            for kind in kinds
        ],
    )


def reviewed(kinds=("USER_LEARNING",)):
    feedback, meaning = observation(), interpretation(kinds)
    digest = fingerprint(
        [
            feedback.model_dump(mode="json"),
            meaning.model_dump(mode="json"),
            "feedback-understanding-v0.1",
        ]
    )
    return ReviewedFeedback(
        feedback=feedback,
        interpretation=meaning,
        review=FeedbackReview(verdict="ACCEPT", input_fingerprint=digest, objections=()),
    )


class WireModel:
    def __init__(self, *, verdict="ACCEPT", objection=False, foreign=False, mutation=None):
        self.calls = []
        self.verdict, self.objection, self.foreign = verdict, objection, foreign
        self.mutation = mutation

    async def generate(self, request, output_type):
        self.calls.append(request)
        data = json.loads(request.input_json)
        if output_type is FeedbackInterpretation:
            result = interpretation().model_dump(mode="json")
        elif output_type is FeedbackReview:
            refs = (
                ["foreign"]
                if self.foreign
                else [
                    data["feedback"]["feedback_ref"] if "feedback" in data else "e",
                ]
            )
            result = {
                "verdict": self.verdict,
                "input_fingerprint": data["input_fingerprint"],
                "objections": [
                    {"severity": "MATERIAL", "explanation": "Fixture defect", "basis_refs": refs}
                ]
                if self.objection or self.foreign
                else [],
            }
        else:
            result = output()
        if self.mutation:
            await self.mutation()
        return ModelResponse(
            output=result,
            provider="fixture",
            model="unpaid",
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0),
        )


def test_feedback_author_and_independent_evaluator_can_use_distinct_admitted_models():
    author, evaluator = WireModel(), WireModel()

    async def check():
        return None

    result = asyncio.run(
        understand_feedback(
            author,
            observation(),
            operation_ref="feedback:separate-roles",
            revalidate=check,
            reviewer_model=evaluator,
        )
    )
    assert result.accepted()
    assert [call.operation_ref for call in author.calls] == ["feedback:separate-roles:interpret"]
    assert [call.operation_ref for call in evaluator.calls] == ["feedback:separate-roles:review"]


def test_learning_author_and_independent_critic_can_use_distinct_admitted_models():
    author, evaluator = WireModel(), WireModel()

    async def check():
        return None

    signal = LearningSignal("event:separate-roles", ("e",), "IMMEDIATE", 0, ("Likes astronomy",))
    result = asyncio.run(
        IndependentlyReviewedLearning(
            author,
            check,
            critic_model=evaluator,
        ).evaluate(Principal(user_id="user"), signal)
    )
    assert result
    assert len(author.calls) == len(evaluator.calls) == 1
    assert author.calls[0].operation_ref == "learning:event:separate-roles"
    assert evaluator.calls[0].operation_ref.endswith(":independent-review")
    assert "Independently review" in evaluator.calls[0].instructions


@pytest.mark.parametrize("dependencies", [[0], [1], [-1], [0, 0]])
def test_dependency_cycles_forward_foreign_and_duplicate_references_rejected(dependencies):
    value = interpretation(("USER_LEARNING", "FACT_CHECK")).model_dump()
    value["effects"][0]["depends_on"] = dependencies
    with pytest.raises(ValidationError):
        FeedbackInterpretation.model_validate(value)


@pytest.mark.parametrize(
    "kind",
    [
        "PRESENTATION",
        "FACT_CHECK",
        "INTENT_REVISION",
        "SCHEDULE_REVISION",
        "COMMUNICATION",
        "PLATFORM_QUALITY",
        "CLARIFICATION",
    ],
)
def test_other_owners_receive_truthful_unexecuted_outcomes(kind):
    class NoLearning:
        async def consider(self, *args):
            raise AssertionError("No learning effect")

    result = asyncio.run(
        project_effects(Principal(user_id="test"), reviewed((kind,)), NoLearning())
    )
    assert result[0].status == (
        "CLARIFICATION_REQUIRED" if kind == "CLARIFICATION" else "UNSUPPORTED"
    )


def test_learning_denial_does_not_erase_independent_sibling_or_fabricate_success():
    class Denied:
        async def consider(self, *args):
            raise KnowledgeDenied("Synthetic refusal")

    result = asyncio.run(
        project_effects(
            Principal(user_id="test"),
            reviewed(("USER_LEARNING", "FACT_CHECK", "PRESENTATION")),
            Denied(),
        )
    )
    assert [r.status for r in result] == ["DENIED", "UNSUPPORTED", "UNSUPPORTED"]


@pytest.mark.parametrize(
    "verdict,material,expected",
    [
        ("ACCEPT", False, True),
        ("ACCEPT", True, False),
        ("REJECT", False, False),
        ("REVISE", False, False),
    ],
)
def test_separate_interpretation_review_and_material_veto(verdict, material, expected):
    model, checks = WireModel(verdict=verdict, objection=material), []

    async def check():
        checks.append(True)

    result = asyncio.run(
        understand_feedback(
            model,
            observation(),
            operation_ref="feedback:test",
            revalidate=check,
        )
    )
    assert result.accepted() is expected
    assert len(model.calls) == 2 and len(checks) == 3
    assert model.calls[0].operation_ref != model.calls[1].operation_ref


def test_foreign_review_reference_is_not_authority():
    async def check():
        pass

    with pytest.raises(ValueError, match="attribution"):
        asyncio.run(
            understand_feedback(
                WireModel(foreign=True),
                observation(),
                operation_ref="f",
                revalidate=check,
            )
        )


@pytest.mark.parametrize(
    "verdict,material,accepted",
    [
        ("ACCEPT", False, True),
        ("ACCEPT", True, False),
        ("REJECT", False, False),
    ],
)
def test_actual_learning_proposal_is_independently_reviewed(verdict, material, accepted):
    async def check():
        pass

    model = WireModel(verdict=verdict, objection=material)
    signal = LearningSignal("event", ("e",), "IMMEDIATE", 1, ("Synthetic preference",))
    result = asyncio.run(
        IndependentlyReviewedLearning(model, check).evaluate(
            Principal(user_id="test"),
            signal,
        )
    )
    assert result[0].fidelity_accepted is accepted
    assert len(model.calls) == 2
    assert json.loads(model.calls[1].input_json)["proposal"]["changes"]


def test_revocation_after_interpretation_prevents_reviewer_dispatch():
    revoked = False

    async def revoke():
        nonlocal revoked
        revoked = True

    async def check():
        if revoked:
            raise KnowledgeDenied("Revoked in flight")

    model = WireModel(mutation=revoke)
    with pytest.raises(KnowledgeDenied):
        asyncio.run(
            understand_feedback(
                model,
                observation(),
                operation_ref="f",
                revalidate=check,
            )
        )
    assert len(model.calls) == 1


def test_revocation_during_privacy_screen_prevents_releasing_raw_result():
    from pib.model.guarded import RevalidatingModel
    from pib.model.models import ModelRequest

    revoked = False

    async def check():
        if revoked:
            raise KnowledgeDenied("Source revoked during independent privacy review")

    async def screen(response):
        nonlocal revoked
        revoked = True

    model = WireModel()
    request = ModelRequest(
        operation_ref="screen-race",
        instructions="Synthetic request",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=100,
    )
    with pytest.raises(KnowledgeDenied, match="privacy review"):
        asyncio.run(
            RevalidatingModel(model, check, screen).generate(request, FeedbackInterpretation)
        )
    assert len(model.calls) == 1
