"""Offline Phase 3A tests: no provider or network calls."""

import asyncio

import pytest

from pib.identity.models import Principal
from pib.memory.user_knowledge import (
    InMemoryUserKnowledgeRepository,
    KnowledgeConflict,
    KnowledgeDenied,
)


def test_consent_off_by_default_and_independent_use_toggle():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="u", tenant_id="t")
        controls = await repo.controls(p)
        assert not controls.learning_enabled and not controls.personalization_enabled
        with pytest.raises(KnowledgeDenied):
            await repo.commit(
                p,
                narrative_id="n1",
                prose="Likes astronomy",
                expected_version=None,
                idempotency_key="e1",
            )
        await repo.set_controls(p, learning=True, personalization=False)
        await repo.commit(
            p,
            narrative_id="n1",
            prose="Likes astronomy",
            expected_version=None,
            idempotency_key="e1",
        )
        assert len(await repo.list_active(p)) == 1
        assert await repo.list_active(p, for_personalization=True) == ()
        await repo.set_controls(p, learning=False, personalization=True)
        assert len(await repo.list_active(p, for_personalization=True)) == 1
        with pytest.raises(KnowledgeDenied):
            await repo.commit(
                p,
                narrative_id="n2",
                prose="Likes running",
                expected_version=None,
                idempotency_key="e2",
            )

    asyncio.run(exercise())


def test_cross_user_and_tenant_isolation():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        a = Principal(user_id="same", tenant_id="tenant-a")
        b = Principal(user_id="same", tenant_id="tenant-b")
        c = Principal(user_id="other", tenant_id="tenant-a")
        await repo.set_controls(a, learning=True, personalization=True)
        await repo.commit(
            a,
            narrative_id="n1",
            prose="Likes astronomy",
            expected_version=None,
            idempotency_key="e1",
        )
        for outsider in (b, c):
            assert await repo.list_active(outsider) == ()
            assert not await repo.delete(outsider, "n1")
            assert await repo.list_active(outsider) == ()
        assert len(await repo.list_active(a)) == 1

    asyncio.run(exercise())


def test_version_fencing_and_idempotency():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="u")
        await repo.set_controls(p, learning=True, personalization=True)
        generation = await repo.generation(p)
        one = await repo.commit(
            p,
            narrative_id="n",
            prose="Interested in AI",
            expected_version=None,
            idempotency_key="e1",
            expected_generation=generation,
        )
        assert one.version == 1
        replay = await repo.commit(
            p,
            narrative_id="n",
            prose="Interested in AI",
            expected_version=None,
            idempotency_key="e1",
            expected_generation=generation,
        )
        assert replay == one
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Other",
                expected_version=None,
                idempotency_key="e1",
                expected_generation=generation,
            )
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Second",
                expected_version=None,
                idempotency_key="e2",
            )
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Second",
                expected_version=1,
                idempotency_key="e2",
                expected_generation=generation,
            )
        two = await repo.commit(
            p,
            narrative_id="n",
            prose="Second",
            expected_version=1,
            idempotency_key="e2",
            expected_generation=await repo.generation(p),
        )
        assert two.version == 2

    asyncio.run(exercise())


def test_delete_and_clear_fence_stale_background_updates():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="u")
        await repo.set_controls(p, learning=True, personalization=True)
        generation = await repo.generation(p)
        await repo.commit(
            p,
            narrative_id="n",
            prose="Plans a move",
            expected_version=None,
            idempotency_key="e1",
            expected_generation=generation,
        )
        before_delete = await repo.generation(p)
        assert await repo.delete(p, "n")
        assert await repo.list_active(p) == ()
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Plans a move",
                expected_version=None,
                idempotency_key="queued",
                expected_generation=before_delete,
            )
        await repo.clear_all(p)
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Plans a move",
                expected_version=None,
                idempotency_key="stale",
                expected_generation=before_delete,
            )

    asyncio.run(exercise())


def test_consent_change_fences_queued_write():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="u")
        await repo.set_controls(p, learning=True, personalization=True)
        generation = await repo.generation(p)
        await repo.set_controls(p, learning=False, personalization=True)
        await repo.set_controls(p, learning=True, personalization=True)
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Past preference",
                expected_version=None,
                idempotency_key="e",
                expected_generation=generation,
            )

    asyncio.run(exercise())


def test_delete_purges_replay_receipt_and_consent_blocks_replay():
    async def exercise():
        repo = InMemoryUserKnowledgeRepository()
        p = Principal(user_id="u")
        await repo.set_controls(p, learning=True, personalization=True)
        original = await repo.commit(
            p,
            narrative_id="n",
            prose="Sensitive prior plan",
            expected_version=None,
            idempotency_key="original",
        )
        assert original.prose == "Sensitive prior plan"
        await repo.delete(p, "n")
        # A historical receipt must never return deleted prose on replay.
        with pytest.raises(KnowledgeConflict):
            await repo.commit(
                p,
                narrative_id="n",
                prose="Sensitive prior plan",
                expected_version=None,
                idempotency_key="original",
                expected_generation=1,
            )
        # A paused learning setting must also deny a previously successful replay.
        await repo.commit(
            p,
            narrative_id="n2",
            prose="Interest",
            expected_version=None,
            idempotency_key="second",
        )
        await repo.set_controls(p, learning=False, personalization=True)
        with pytest.raises(KnowledgeDenied):
            await repo.commit(
                p,
                narrative_id="n2",
                prose="Interest",
                expected_version=None,
                idempotency_key="second",
            )

    asyncio.run(exercise())
