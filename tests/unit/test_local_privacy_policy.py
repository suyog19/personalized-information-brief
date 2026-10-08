"""Deterministic adapter plumbing only; not real privacy/semantic acceptance."""

import asyncio
import json

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.models import ModelResponse, ModelUsage
from pib.persistence.models import ConversationEvidence


class Provider:
    def __init__(self, output=None, failing=False):
        self.output = output or {"decision": "PERMIT", "minimized_excerpt": ""}
        self.requests = []
        self.failing = failing

    async def generate(self, request, output_type):
        self.requests.append(request)
        if self.failing:
            raise RuntimeError("unavailable")
        return ModelResponse(output=self.output, provider="unit", model="unit", usage=ModelUsage())


def test_technical_secret_rejection_never_calls_provider():
    async def exercise():
        model = Provider()
        policy = LocalKnowledgePrivacy(model)
        assert not await policy.permit_narrative(Principal(user_id="a"), "password=secret-value")
        assert model.requests == []

    asyncio.run(exercise())


def test_narrative_screen_is_owner_scoped_and_does_not_rewrite():
    async def exercise():
        model = Provider()
        policy = LocalKnowledgePrivacy(model)
        assert await policy.permit_narrative(Principal(user_id="a"), "Prefers brief explanations.")
        assert await policy.permit_narrative(Principal(user_id="a"), "Prefers brief explanations.")
        assert await policy.permit_narrative(Principal(user_id="b"), "Prefers brief explanations.")
        assert len(model.requests) == 2
        policy = LocalKnowledgePrivacy(
            Provider({"decision": "PERMIT", "minimized_excerpt": "rewrite"})
        )
        with pytest.raises(KnowledgeDenied):
            await policy.permit_narrative(Principal(user_id="a"), "Input")

    asyncio.run(exercise())


def test_minimized_source_only_and_no_raw_fallback_or_assistant_admission():
    async def exercise():
        model = Provider(
            {"decision": "PERMIT", "minimized_excerpt": "Permitted minimized context."}
        )
        policy = LocalKnowledgePrivacy(model)
        evidence = ConversationEvidence(
            evidence_ref="ref",
            conversation_id="conversation",
            original_expression="Mixed source",
            role="user",
        )
        principal = Principal(user_id="a")
        assert await policy.sanitize(principal, evidence) == "Permitted minimized context."
        assert await policy.sanitize(principal, evidence) == "Permitted minimized context."
        assert (
            await policy.sanitize(principal, evidence.model_copy(update={"role": "assistant"}))
            is None
        )
        assert len(model.requests) == 1
        policy = LocalKnowledgePrivacy(Provider({"decision": "DENY", "minimized_excerpt": ""}))
        assert await policy.sanitize(principal, evidence) is None
        policy = LocalKnowledgePrivacy(Provider(failing=True))
        with pytest.raises(KnowledgeDenied):
            await policy.sanitize(principal, evidence)

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "output",
    [
        {"decision": "DENY", "minimized_excerpt": "leak"},
        {"decision": "PERMIT", "minimized_excerpt": "api_key=leak"},
        {"decision": "UNKNOWN", "minimized_excerpt": ""},
    ],
)
def test_invalid_or_technical_unsafe_decision_fails_closed(output):
    async def exercise():
        policy = LocalKnowledgePrivacy(Provider(output))
        with pytest.raises(KnowledgeDenied):
            await policy.permit_narrative(Principal(user_id="a"), "Input")

    asyncio.run(exercise())


def test_correction_envelope_does_not_exempt_or_strip_replacement_content():
    async def exercise():
        statement = (
            "Correct narrative knowledge:opaque at version 1. My correction: private health data"
        )
        model = Provider({"decision": "DENY", "minimized_excerpt": ""})
        policy = LocalKnowledgePrivacy(model)
        assert not await policy.permit_narrative(Principal(user_id="a"), statement)
        assert json.loads(model.requests[0].input_json) == {
            "mode": "NARRATIVE",
            "text": statement,
        }
        assert not await policy.permit_narrative(
            Principal(user_id="a"),
            "Correct narrative knowledge:opaque at version 1. My correction: password=secret-value",
        )
        assert len(model.requests) == 1

    asyncio.run(exercise())
