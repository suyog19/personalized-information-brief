import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from pib.application.knowledge_capability import (
    AuthorizedKnowledgeCapability,
    KnowledgeContextRequest,
)
from pib.application.user_knowledge_learning import NarrativeProposal
from pib.application.user_understanding import UserUnderstandingService
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.knowledge_changes import KnowledgeChange, NarrativeRef
from pib.memory.user_knowledge import (
    InMemoryUserKnowledgeRepository,
    KnowledgeConflict,
    KnowledgeDenied,
    Narrative,
)
from tests.knowledge_support import exercise_batches


class Permit:
    async def permit_narrative(self, principal, prose):
        return True

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.resource_ref != "other-task", policy_version="mock", reason_code="MOCK"
        )

    async def verify(self):
        return True

    async def permitted(self, principal, task_ref):
        return task_ref != "foreign-task"


def test_batch_atomic_versions_history_replay_and_deletion():
    asyncio.run(exercise_batches(InMemoryUserKnowledgeRepository(), Principal(user_id="synthetic")))


@pytest.mark.parametrize(
    "operation,affected,outputs",
    [
        ("CREATE", (NarrativeRef("a", 1),), (Narrative("b", 1, "B"),)),
        ("MERGE", (NarrativeRef("a", 1),), (Narrative("b", 1, "B"),)),
        ("SPLIT", (NarrativeRef("a", 1),), (Narrative("b", 1, "B"),)),
        ("REFINE", (NarrativeRef("a", 1),), (Narrative("b", 1, "B"),)),
        ("RETIRE", (NarrativeRef("a", 1),), (Narrative("b", 1, "B"),)),
    ],
)
def test_structurally_invalid_operations_leave_everything_unchanged(operation, affected, outputs):
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="synthetic")
        await repo.set_controls(p, learning=True, personalization=True)
        await repo.commit(
            p, narrative_id="a", prose="A", expected_version=None, idempotency_key="a"
        )
        before = await repo.list_active(p)
        gen = await repo.generation(p)
        with pytest.raises(ValueError):
            await repo.commit_batch(
                p,
                changes=(KnowledgeChange(operation, affected, outputs),),
                expected_generation=gen,
                idempotency_key="bad",
            )
        assert await repo.list_active(p) == before
        assert await repo.generation(p) == gen

    asyncio.run(exercise())


def test_deletion_revokes_evidence_even_for_new_identity():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="synthetic")
        await repo.set_controls(p, learning=True, personalization=True)
        await repo.admit_evidence(p, "source", datetime.now(UTC) + timedelta(days=30))
        await repo.delete(p, "old")
        with pytest.raises(KnowledgeDenied):
            await repo.admit_evidence(
                p, "new-id-for-old-source", datetime.now(UTC) + timedelta(days=30)
            )
        with pytest.raises(KnowledgeDenied):
            await repo.commit_batch(
                p,
                changes=(
                    KnowledgeChange(
                        "CREATE",
                        proposed=(Narrative("new", 1, "Prior detail", evidence_refs=("source",)),),
                    ),
                ),
                expected_generation=await repo.generation(p),
                idempotency_key="relearn",
            )

    asyncio.run(exercise())


def test_authorized_task_context_budget_revocation_and_independent_controls():
    async def exercise():
        p = Principal(user_id="synthetic")
        repo = InMemoryUserKnowledgeRepository()
        await repo.set_controls(p, learning=True, personalization=True)
        await repo.commit(
            p,
            narrative_id="a",
            prose="Original qualified narrative",
            basis="INFERRED",
            expected_version=None,
            idempotency_key="a",
        )
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo, Permit()), Permit(), Permit(), Permit()
        )
        request = KnowledgeContextRequest("task", "intent_formation", ("a",))
        result = await capability.retrieve(p, request)
        assert result.narratives[0].basis == "INFERRED"
        assert result.narratives[0].prose == "Original qualified narrative"
        assert await capability.revalidate(p, "task", result.generation, result.snapshot_ref)
        assert not await capability.revalidate(
            Principal(user_id="other"), "task", result.generation, result.snapshot_ref
        )
        assert (
            await capability.retrieve(
                p, KnowledgeContextRequest("foreign-task", "research", ("a",))
            )
        ).outcome == "UNAVAILABLE"
        assert (
            await capability.retrieve(p, KnowledgeContextRequest("other-task", "research", ("a",)))
        ).outcome == "UNAVAILABLE"
        assert (
            await capability.retrieve(
                p, KnowledgeContextRequest("task", "research", ("a",), max_chars=1)
            )
        ).outcome == "UNAVAILABLE"
        await repo.set_controls(p, learning=False, personalization=True)
        assert (await capability.retrieve(p, request)).outcome == "AVAILABLE"
        deletion = await capability.delete(p, "a")
        assert deletion.logically_revoked and deletion.backup_purge == "UNVERIFIED"
        assert not await capability.revalidate(p, "task", result.generation, result.snapshot_ref)
        assert (await capability.retrieve(p, request)).outcome == "EMPTY"

    asyncio.run(exercise())


def test_explicit_management_works_with_learning_off_and_replays_without_reinterpretation():
    class Semantics:
        calls = 0

        async def evaluate(self, principal, signal):
            self.calls += 1
            assert signal.mode == "CORRECTION"
            return (
                NarrativeProposal("n", "Prefers primary sources", None, fidelity_accepted=True),
            )

    async def exercise():
        p = Principal(user_id="synthetic")
        repo, semantics = InMemoryUserKnowledgeRepository(), Semantics()
        capability = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo, Permit()), Permit(), Permit(), Permit(), semantics
        )
        assert not (await repo.controls(p)).learning_enabled
        result = await capability.correct(
            p,
            statement="Please remember my source preference",
            expected_generation=0,
            idempotency_key="manage",
        )
        assert result[0].basis == "EXPLICIT"
        assert (
            await capability.correct(
                p,
                statement="Please remember my source preference",
                expected_generation=0,
                idempotency_key="manage",
            )
            == result
        )
        assert semantics.calls == 1
        await capability.delete(p, "n")
        with pytest.raises(KnowledgeConflict):
            await capability.correct(
                p,
                statement="Please remember my source preference",
                expected_generation=0,
                idempotency_key="manage",
            )
        assert semantics.calls == 1

    asyncio.run(exercise())
