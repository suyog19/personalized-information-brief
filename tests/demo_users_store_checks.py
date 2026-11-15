"""TEST-only real-store checks, executed inside the isolated demo container.

No raw knowledge writes or provider calls. All mutations use existing repositories
or the reviewed import. The ordinary demo entrypoint never loads this module.
"""

import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.user_knowledge import PostgresUserKnowledgeRepository
from pib.bootstrap.demo_users import ReviewedDemoUsers, profiles, run
from pib.memory.knowledge_changes import KnowledgeChange
from pib.memory.user_knowledge import KnowledgeConflict, KnowledgeDenied, Narrative
from pib.runtime.policy import fingerprint


async def checks():
    attempt = uuid4().hex
    database = Database(os.environ["PIB_POSTGRES_DSN"])
    service = ReviewedDemoUsers(database, Path("/demo"), os.environ["PIB_DEV_INSTANCE"])
    repo = PostgresUserKnowledgeRepository(database)
    identity = service.identity
    outsider = identity.email_principal("unseeded-store-" + uuid4().hex + "@demo.test")
    await repo.set_controls(outsider, learning=False, personalization=True)
    await repo.commit_batch(
        outsider,
        changes=(
            KnowledgeChange(
                "CREATE", proposed=(Narrative("outside-fixture", 1, "I enjoy astronomy."),)
            ),
        ),
        expected_generation=await repo.generation(outsider),
        idempotency_key="test-unrelated-owner",
        explicit_authority=True,
    )
    outsider_before = (
        await repo.generation(outsider),
        await repo.controls(outsider),
        await repo.list_active(outsider),
    )

    async def protected():
        async with database.transaction() as cx:
            active = await (
                await cx.execute(
                    "SELECT 1 FROM pii.runs WHERE "
                    "status NOT IN ('COMPLETED','FAILED','CANCELLED') LIMIT 1"
                )
            ).fetchone()
            assert not active, "Combined research must finish before preservation comparison"
            rows = await (
                await cx.execute(
                    "SELECT tablename FROM pg_tables WHERE schemaname='pii' AND "
                    "tablename NOT LIKE 'user_knowledge_%' AND tablename NOT LIKE 'learning_%' "
                    "AND tablename NOT IN ('reviewed_demo_fixture_imports','llm_trace_erasure') "
                    "ORDER BY tablename"
                )
            ).fetchall()
            from psycopg import sql

            snapshots = {}
            for row in rows:
                records = await (
                    await cx.execute(
                        sql.SQL("SELECT to_jsonb(t) AS body FROM pii.{} t").format(
                            sql.Identifier(row["tablename"])
                        )
                    )
                ).fetchall()
                snapshots[row["tablename"]] = sorted(fingerprint(r["body"]) for r in records)
            return snapshots

    async def erasure_epochs():
        async with database.transaction() as cx:
            rows = await (await cx.execute("SELECT * FROM pii.llm_trace_erasure")).fetchall()
            return {r["owner_scope"]: r["epoch"] for r in rows}

    await protected()  # Assert that the preceding combined Research is idle.
    ledger = Path("/demo/accounting/model-ledger.json").read_bytes()
    witness = {
        p.name: p.read_bytes() for p in Path("/source-policy-witness").iterdir() if p.is_file()
    }
    receipts = []
    # Restore/privacy authority denial must fail before a write, not produce a
    # fabricated acceptance. Normal privacy review remains absent on this seam.
    from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority

    restore_verify = LocalRestoreAuthority.verify

    async def denied_restore(self):
        return False

    LocalRestoreAuthority.verify = denied_restore
    try:
        try:
            await service.operate("user1", "seed")
        except KnowledgeDenied:
            pass
        else:
            raise AssertionError("Denied restore authority accepted")
    finally:
        LocalRestoreAuthority.verify = restore_verify
    for user in profiles():
        saved = await service.operate(user.id, "verify")
        replay = await service.operate(user.id, "seed")
        assert replay["status"] == "UNCHANGED" and replay["generation"] == saved["generation"]
        receipts.append(saved)

    # Separately inspect actual Research task consumption and durable owner-bound
    # context fingerprints, rather than equating stored rows with consumption.
    from pib.adapters.postgres.database import owner_scope
    from pib.adapters.postgres.tracking import PostgresTrackingRepository
    from pib.application.knowledge_capability import KnowledgeContextRequest, TrackingTaskScope
    from pib.memory.personalization import AdvisoryContext

    research_contexts = []
    for email in ("user4@demo.test", "user6@demo.test"):
        owner = identity.email_principal(email)
        async with database.transaction() as cx:
            bindings = await (
                await cx.execute(
                    "SELECT * FROM pii.personal_research_bindings WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchall()
        assert len(bindings) >= 3
        capability = service.capability(database)
        capability.task_scope = TrackingTaskScope(PostgresTrackingRepository(database))
        for binding in bindings:
            context = await capability.retrieve(
                owner, KnowledgeContextRequest(binding["tracking_ref"], "research")
            )
            assert len(context.narratives) == 5 and context.outcome == "AVAILABLE"
            async with database.transaction() as cx:
                imported = await (
                    await cx.execute(
                        "SELECT incarnation FROM pii.reviewed_demo_fixture_imports "
                        "WHERE owner_scope=%s AND generation=%s",
                        (owner_scope(owner), binding["generation"]),
                    )
                ).fetchone()
            assert imported is not None
            profile = next(u for u in profiles() if u.email == email)
            expected = profile.narratives(imported["incarnation"])
            stored = {n.id: n for n in (*await repo.history(owner), *await repo.list_active(owner))}
            admitted = tuple(stored[n.id] for n in expected)
            assert admitted == expected
            advisory = AdvisoryContext(
                binding["tracking_ref"],
                "research",
                context.outcome,
                admitted,
                binding["generation"],
                binding["snapshot_ref"],
            )
            assert fingerprint(advisory.model_payload()) == binding["context_fingerprint"]
            foreign = identity.email_principal(
                "user6@demo.test" if email.startswith("user4") else "user4@demo.test"
            )
            assert (
                await capability.retrieve(
                    foreign, KnowledgeContextRequest(binding["tracking_ref"], "research")
                )
            ).outcome == "UNAVAILABLE"
        research_contexts.append(email)

    principal = identity.email_principal("user1@demo.test")
    generation = await repo.generation(principal)
    try:
        await service.operate("user1", "reset", expected_generation=generation - 1)
    except KnowledgeConflict:
        pass
    else:
        raise AssertionError("Stale generation accepted")
    original = await repo.list_active(principal)
    # Normal owner deletion: tombstone one reviewed identity, then recover baseline.
    await repo.delete(
        principal,
        original[0].id,
        expected_generation=generation,
        idempotency_key="store-delete-" + attempt,
    )
    # Ordinary deletion intentionally enqueues trace erasure; measure the import
    # and reset separately from those established owner-deletion side effects.
    before = await protected()
    erasures_before = await erasure_epochs()
    await repo.set_controls(
        principal,
        learning=True,
        personalization=False,
        expected_generation=await repo.generation(principal),
        idempotency_key="test-control-drift-" + attempt,
    )
    try:
        await service.operate("user1", "verify")
    except KnowledgeConflict:
        pass
    else:
        raise AssertionError("Drift reported as verified")

    # Fail after the ordinary batch mutation, before controls/receipt: whole owner
    # transaction must roll back. Earlier completed owners remain valid.
    ordinary = PostgresUserKnowledgeRepository.set_controls

    async def interrupted(self, principal, **kwargs):
        if principal == identity.email_principal("user6@demo.test"):
            raise RuntimeError("deliberately interrupted before import receipt")
        return await ordinary(self, principal, **kwargs)

    PostgresUserKnowledgeRepository.set_controls = interrupted
    sixth = identity.email_principal("user6@demo.test")
    prior = (await repo.generation(sixth), await repo.list_active(sixth))
    try:
        assert await run("reset", "primary") == 1
    finally:
        PostgresUserKnowledgeRepository.set_controls = ordinary
    assert (await repo.generation(sixth), await repo.list_active(sixth)) == prior
    for user in profiles():
        await service.operate(user.id, "reset")
        await service.operate(user.id, "verify")
    assert not ({n.id for n in original} & {n.id for n in await repo.list_active(principal)})
    async with database.transaction() as cx:
        from pib.adapters.postgres.database import owner_scope

        tombstones = await (
            await cx.execute(
                "SELECT narrative_id FROM pii.user_knowledge_deleted WHERE owner_scope=%s",
                (owner_scope(principal),),
            )
        ).fetchall()
        assert {n.id for n in original} <= {r["narrative_id"] for r in tombstones}
    # Ordinary correction/learning paths have not gained the exact-byte admission.
    try:
        await service.capability(database).correct(
            principal,
            statement="I prefer new content.",
            expected_generation=await repo.generation(principal),
            idempotency_key="not-import",
        )
    except KnowledgeDenied:
        pass
    else:
        raise AssertionError("General semantic management bypassed")

    for cohort in ("user2-off", "user2-on", "user2-maintenance"):
        for user in profiles(cohort):
            if (
                cohort == "user2-off"
                and await repo.generation(identity.email_principal(user.email)) == 0
            ):

                async def interrupted_seed(self, principal, **kwargs):
                    raise RuntimeError("deliberately interrupted first seed")

                PostgresUserKnowledgeRepository.set_controls = interrupted_seed
                try:
                    try:
                        await service.operate(user.id, "seed", cohort=cohort)
                    except RuntimeError:
                        pass
                    else:
                        raise AssertionError("First seed failure not surfaced")
                finally:
                    PostgresUserKnowledgeRepository.set_controls = ordinary
                experimental_owner = identity.email_principal(user.email)
                assert await repo.generation(experimental_owner) == 0
                assert await repo.list_active(experimental_owner) == ()
            await service.operate(user.id, "seed", cohort=cohort)
            await service.operate(user.id, "verify", cohort=cohort)

    # An unrecognized narrative causes a safe refusal. Preserve it: no cleanup SQL.
    neutral = identity.email_principal("user10@demo.test")
    extra_id = "ordinary-extra-" + attempt
    await repo.commit_batch(
        neutral,
        changes=(
            KnowledgeChange("CREATE", proposed=(Narrative(extra_id, 1, "I prefer astronomy."),)),
        ),
        expected_generation=await repo.generation(neutral),
        idempotency_key="test-explicit-extra-" + attempt,
        explicit_authority=True,
    )
    try:
        await service.operate("user10", "reset")
    except KnowledgeConflict as error:
        assert "non-fixture" in str(error)
    else:
        raise AssertionError("Unknown narrative silently overwritten")
    # A deliberately partial cohort is reported PARTIAL, with earlier no-ops.
    assert await run("seed", "primary") == 1
    assert (await repo.list_active(neutral))[0].id == extra_id
    after = await protected()
    assert after == before, [name for name in before if before[name] != after[name]]
    # Migration 0055 MUST advance the privacy erasure epoch for the two explicit
    # consent withdrawals above. All other owners' epochs must stay unchanged.
    erasures_before[owner_scope(principal)] = erasures_before.get(owner_scope(principal), 0) + 2
    assert await erasure_epochs() == erasures_before
    await repo.delete(
        neutral,
        extra_id,
        expected_generation=await repo.generation(neutral),
        idempotency_key="remove-test-created-extra-" + attempt,
    )
    before = await protected()
    await service.operate("user10", "reset")
    assert await run("verify", "primary") == 0
    assert (
        await repo.generation(outsider),
        await repo.controls(outsider),
        await repo.list_active(outsider),
    ) == outsider_before
    after = await protected()
    assert after == before, [name for name in before if before[name] != after[name]]
    assert Path("/demo/accounting/model-ledger.json").read_bytes() == ledger
    assert {
        p.name: p.read_bytes() for p in Path("/source-policy-witness").iterdir() if p.is_file()
    } == witness
    print(
        json.dumps(
            {
                "store_checks": "PASS",
                "verified": receipts,
                "research_consumption_verified": research_contexts,
                "negative_state": "unknown narrative preserved on refusal; "
                "test owner subsequently deleted its test-created narrative and reset",
            }
        )
    )


if __name__ == "__main__":
    asyncio.run(checks())
