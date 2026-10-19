"""Bounded funded profile, real ledger, fixed provider; no semantic quality claim."""

import asyncio
import json

import pytest

from pib.agents.knowledge_learning.models import LearningResponse
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.core.conversation import ConversationProposal
from pib.core.errors import PortError
from pib.core.feedback import FeedbackInterpretation
from pib.model.guarded import RevalidatingModel
from pib.model.models import ModelResponse, ModelUsage
from tests.unit.test_conversation import context_fixture, outcome_fixture
from tests.unit.test_conversation_budget import Output, request, scoped, setup
from tests.unit.test_knowledge_learning_agent import output


def test_bounded_full_chain_and_unchanged_legacy_binding_shape():
    limits = ConversationOperatingLimits()
    assert limits.call_bounds(8, 8, 2, 2) == (8, 44, 43)
    assert limits.call_bounds(8, 8, None) == (8, 44, 8)


@pytest.mark.parametrize(
    "kind", ["outcomes", "handoffs", "learning-effects", "changes", "narratives"]
)
def test_excess_semantics_denied_before_paid_screen_with_charge_and_identity_preserved(
    tmp_path, kind
):
    limits = ConversationOperatingLimits()
    allowance, model, provider, owner, path = setup(tmp_path, operating_limits=limits)
    if kind in {"outcomes", "handoffs"}:
        _, context = context_fixture()
        data = {
            "context_fingerprint": context.manifest.digest,
            "outcomes": [],
            "handoffs": [],
        }
        if kind == "outcomes":
            data["outcomes"] = [
                outcome_fixture()
                .model_copy(update={"outcome_ref": f"answer:{i}"})
                .model_dump(mode="json")
                for i in range(3)
            ]
        else:
            data["handoffs"] = [
                {
                    "proposal_ref": f"effect:{i}",
                    "capability": "FEEDBACK",
                    "original_turn_ref": context.manifest.turn_ref,
                    "objective": "A preference",
                    "uncertainty": None,
                    "depends_on": [],
                }
                for i in range(2)
            ]
        schema = ConversationProposal
    elif kind == "learning-effects":
        data = {
            "meanings": ["PREFERENCE"],
            "summary": "A preference",
            "effects": [
                {
                    "kind": "USER_LEARNING",
                    "scope": "subject",
                    "rationale": "Explicit preference",
                    "uncertainty": None,
                    "depends_on": [],
                }
                for _ in range(2)
            ],
        }
        schema = FeedbackInterpretation
    else:
        data = output()
        if kind == "changes":
            data["changes"] *= 2
        else:
            data["changes"][0]["proposed_narratives"] *= 2
        schema = LearningResponse
    schema.model_validate(data)  # Valid generic contracts; only funded bounds deny.

    async def generate(command, output_type):
        provider.calls += 1
        return ModelResponse(
            output=data,
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=10),
        )

    provider.generate = generate
    screens = []

    async def check():
        pass

    async def screen(response):
        screens.append(response)

    async def exercise():
        await allowance.admit(owner, "turn-a", "QUESTION")
        await allowance.check(owner, "turn-a")
        guarded = RevalidatingModel(model, check, screen)
        with pytest.raises(PortError, match="CONVERSATION_OPERATING_LIMIT"):
            await guarded.generate(request(), schema)
        assert not screens and provider.calls == 1
        saved = json.loads(path.read_text())["calls"]
        assert saved[0]["status"] == "COMPLETED" and saved[0]["charged_usd"] > 0
        with pytest.raises(PortError, match="RETRY_DENIED"):
            await guarded.generate(request(), schema)
        assert provider.calls == 1

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()


@pytest.mark.parametrize("violation", ["missing-limiter", "input", "output", "activity-calls"])
def test_raw_bound_denials_before_provider_dispatch(tmp_path, violation):
    allowance, model, provider, owner, path = setup(
        tmp_path, operating_limits=ConversationOperatingLimits()
    )

    async def exercise():
        await allowance.admit(owner, "turn-a", "QUESTION")
        await allowance.check(owner, "turn-a")
        command = request()
        if violation == "missing-limiter":
            model._conversation_output_check = None
        elif violation == "input":
            command = command.model_copy(update={"input_json": "x" * 16000})
        elif violation == "output":
            command = command.model_copy(update={"max_output_tokens": 801})
        else:
            for i in range(28):
                await model.generate(request(f"operation:{i}"), Output)
        count = provider.calls
        with pytest.raises(PortError):
            await model.generate(command, Output)
        assert provider.calls == count

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()
