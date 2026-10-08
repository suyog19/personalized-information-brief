"""Offline technical guard and service enforcement checks."""

import asyncio

import pytest

from pib.application.user_understanding import UserUnderstandingService
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import InMemoryUserKnowledgeRepository, KnowledgeDenied


class Approve:
    async def permit_narrative(self, principal, prose):
        return True


@pytest.mark.parametrize(
    "value",
    [
        "Card 4111 1111 1111 1111",
        "password=super-secret",
        "api_key: test-value",
        "-----BEGIN PRIVATE KEY-----",
        "OTP: 456123",
    ],
)
def test_known_secret_patterns_denied(value):
    assert contains_obvious_secret_or_payment_data(value)


@pytest.mark.parametrize(
    "value",
    [
        "User is interested in AI.",
        "User is 43 years old.",
        "Lives in Pune.",
        "User tracks 100 research papers.",
    ],
)
def test_ordinary_narratives_not_flagged_as_secrets(value):
    assert not contains_obvious_secret_or_payment_data(value)


def test_service_rejects_payment_even_when_semantic_reviewer_permits():
    async def run():
        repo = InMemoryUserKnowledgeRepository()
        user = Principal(user_id="test")
        await repo.set_controls(user, learning=True, personalization=True)
        service = UserUnderstandingService(repo, Approve())
        with pytest.raises(KnowledgeDenied):
            await service.accept_proposal(
                user,
                narrative_id="n1",
                prose="Card 4111 1111 1111 1111",
                expected_version=None,
                expected_generation=await repo.generation(user),
                idempotency_key="evt1",
            )
        assert await repo.list_active(user) == ()

    asyncio.run(run())
