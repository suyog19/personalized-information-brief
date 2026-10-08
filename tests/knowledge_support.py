"""Shared deterministic invariants for both knowledge repository adapters."""

import pytest

from pib.identity.models import Principal
from pib.memory.knowledge_changes import KnowledgeChange, NarrativeRef
from pib.memory.user_knowledge import KnowledgeConflict, Narrative


async def exercise_batches(repo, principal):
    await repo.set_controls(principal, learning=True, personalization=True)
    initial = (
        KnowledgeChange("CREATE", proposed=(Narrative("a", 1, "Likes astronomy"),)),
        KnowledgeChange(
            "CREATE", proposed=(Narrative("b", 1, "Prefers primary sources", "INFERRED"),)
        ),
    )
    generation = await repo.generation(principal)
    saved = await repo.commit_batch(
        principal, changes=initial, expected_generation=generation, idempotency_key="create"
    )
    assert len(saved) == 2
    assert (
        await repo.commit_batch(
            principal, changes=initial, expected_generation=generation, idempotency_key="create"
        )
        == saved
    )
    before = await repo.list_active(principal)
    invalid = (
        KnowledgeChange(
            "REFINE", (NarrativeRef("a", 1),), (Narrative("a", 1, "Likes space research"),)
        ),
        KnowledgeChange("RETIRE", (NarrativeRef("b", 999),)),
    )
    with pytest.raises(KnowledgeConflict):
        await repo.commit_batch(
            principal,
            changes=invalid,
            expected_generation=await repo.generation(principal),
            idempotency_key="invalid",
        )
    assert await repo.list_active(principal) == before
    assert await repo.history(principal) == ()
    merged = (
        KnowledgeChange(
            "MERGE",
            (NarrativeRef("a", 1), NarrativeRef("b", 1)),
            (Narrative("c", 1, "Likes astronomy and may prefer primary sources", "MIXED"),),
        ),
    )
    await repo.commit_batch(
        principal,
        changes=merged,
        expected_generation=await repo.generation(principal),
        idempotency_key="merge",
    )
    assert {n.id for n in await repo.list_active(principal)} == {"c"}
    assert len(await repo.history(principal)) == 2
    split = (
        KnowledgeChange(
            "SPLIT",
            (NarrativeRef("c", 1),),
            (
                Narrative("d", 1, "Likes astronomy"),
                Narrative("e", 1, "May prefer primary sources", "INFERRED"),
            ),
        ),
    )
    await repo.commit_batch(
        principal,
        changes=split,
        expected_generation=await repo.generation(principal),
        idempotency_key="split",
    )
    refined = (
        KnowledgeChange(
            "REFINE", (NarrativeRef("d", 1),), (Narrative("d", 1, "Likes observational astronomy"),)
        ),
    )
    out = await repo.commit_batch(
        principal,
        changes=refined,
        expected_generation=await repo.generation(principal),
        idempotency_key="refine",
    )
    assert out[0].version == 2
    retire = (KnowledgeChange("RETIRE", (NarrativeRef("e", 1),)),)
    await repo.commit_batch(
        principal,
        changes=retire,
        expected_generation=await repo.generation(principal),
        idempotency_key="retire",
    )
    assert {n.id for n in await repo.list_active(principal)} == {"d"}
    gen = await repo.generation(principal)
    assert (
        await repo.commit_batch(
            principal, changes=(), expected_generation=gen, idempotency_key="nochange"
        )
        == ()
    )
    assert await repo.generation(principal) == gen
    assert await repo.batch_status(principal, "nochange") == "NO_CHANGE"
    outsider = Principal(user_id=principal.user_id, tenant_id="other-tenant")
    assert await repo.list_active(outsider) == ()
    assert await repo.history(outsider) == ()
    await repo.delete(principal, "d")
    assert all(n.id != "d" for n in await repo.history(principal))
    with pytest.raises(KnowledgeConflict):
        await repo.commit_batch(
            principal,
            changes=(KnowledgeChange("CREATE", proposed=(Narrative("d", 1, "Recreated"),)),),
            expected_generation=await repo.generation(principal),
            idempotency_key="resurrection",
        )
    with pytest.raises(KnowledgeConflict):
        await repo.commit_batch(
            principal, changes=refined, expected_generation=gen, idempotency_key="refine"
        )
    await repo.clear_all(principal)
    assert await repo.history(principal) == ()
    assert await repo.list_active(principal) == ()
    generation = await repo.generation(principal)
    reservation = await repo.register_management(principal, "explicit", "digest", generation)
    assert reservation == generation + 1
    assert (
        await repo.register_management(principal, "explicit", "digest", generation) == reservation
    )
    with pytest.raises(KnowledgeConflict):
        await repo.commit_batch(
            principal, changes=(), expected_generation=generation, idempotency_key="older-learner"
        )
    with pytest.raises(KnowledgeConflict):
        await repo.register_management(principal, "explicit", "different", generation)
