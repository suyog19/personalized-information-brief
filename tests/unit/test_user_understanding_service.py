"""No-provider application seam tests."""

import asyncio
from datetime import UTC, datetime, timedelta

from pib.application.user_knowledge_learning import (
    LearningCoordinator,
    LearningSignal,
    NarrativeProposal,
)
from pib.application.user_understanding import PrivacyReviewUnavailable, UserUnderstandingService
from pib.identity.models import Principal
from pib.memory.user_knowledge import InMemoryUserKnowledgeRepository


class PermitAll:
    async def permit_narrative(self, principal, prose):
        return True


class DenyAll:
    async def permit_narrative(self, principal, prose):
        return False


class FixedLearning:
    def __init__(self, proposal):
        self.proposal = proposal
        self.calls = 0

    async def evaluate(self, principal, signal):
        self.calls += 1
        return (self.proposal,)


def test_service_privacy_gate_fails_closed():
    async def run():
        p = Principal(user_id="a")
        repository = InMemoryUserKnowledgeRepository()
        await repository.set_controls(p, learning=True, personalization=True)
        service = UserUnderstandingService(repository)
        try:
            await service.accept_proposal(
                p,
                narrative_id="n1",
                prose="A",
                expected_version=None,
                expected_generation=await repository.generation(p),
                idempotency_key="k",
            )
            raise AssertionError("Missing reviewer must fail closed")
        except PrivacyReviewUnavailable:
            pass
        assert await repository.list_active(p) == ()

    asyncio.run(run())


def test_learning_mock_success_and_context_toggle():
    async def run():
        p = Principal(user_id="a", tenant_id="t")
        repository = InMemoryUserKnowledgeRepository()
        await repository.set_controls(p, learning=True, personalization=True)
        service = UserUnderstandingService(repository, PermitAll())
        mock = FixedLearning(
            NarrativeProposal("n1", "Likes astronomy", None, fidelity_accepted=True)
        )
        coordinator = LearningCoordinator(service, mock)
        await repository.admit_evidence(p, "ev-ref-1", datetime.now(UTC) + timedelta(days=30))
        signal = LearningSignal("evt-1", ("ev-ref-1",), "IMMEDIATE", await repository.generation(p))
        assert await coordinator.execute(p, signal) == "COMMITTED"
        result = await service.retrieve(p)
        assert result.outcome == "AVAILABLE"
        assert result.narratives[0].prose == "Likes astronomy"
        assert await service.context_still_current(p, result.generation)
        await repository.set_controls(p, learning=True, personalization=False)
        assert (await service.retrieve(p)).outcome == "DISABLED"
        assert not await service.context_still_current(p, result.generation)
        assert mock.calls == 1

    asyncio.run(run())


def test_stale_learning_does_not_invoke_model():
    async def run():
        p = Principal(user_id="a")
        repository = InMemoryUserKnowledgeRepository()
        await repository.set_controls(p, learning=True, personalization=True)
        gen = await repository.generation(p)
        await repository.delete(p, "anything")
        service = UserUnderstandingService(repository, PermitAll())
        mock = FixedLearning(
            NarrativeProposal("n", "Should not learn", None, fidelity_accepted=True)
        )
        result = await LearningCoordinator(service, mock).execute(
            p, LearningSignal("evt", ("ref",), "REFLECTIVE", gen)
        )
        assert result == "STALE"
        assert mock.calls == 0

    asyncio.run(run())


def test_unreviewed_or_multi_change_proposal_cannot_partially_commit():
    async def run():
        p = Principal(user_id="a")
        repository = InMemoryUserKnowledgeRepository()
        await repository.set_controls(p, learning=True, personalization=True)
        service = UserUnderstandingService(repository, PermitAll())
        mock = FixedLearning(NarrativeProposal("n", "Unreviewed", None))
        coordinator = LearningCoordinator(service, mock)
        gen = await repository.generation(p)
        assert (
            await coordinator.execute(p, LearningSignal("e", ("r",), "IMMEDIATE", gen))
            == "FIDELITY_REJECTED"
        )
        assert await repository.list_active(p) == ()

    asyncio.run(run())
