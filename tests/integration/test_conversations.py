"""Disposable PostgreSQL foundation checks with synthetic owners; no provider calls."""

import asyncio
import os
from datetime import timedelta
from uuid import uuid4

import pytest

from pib.adapters.postgres.conversations import PostgresConversations
from pib.adapters.postgres.database import owner_scope
from pib.application.models import ProductError
from pib.core.conversation import ConversationFence
from pib.core.errors import PortError
from pib.identity.models import Principal
from tests.integration.test_final_briefs import prepared
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


async def fixture(*, public_research=False):
    values, sessions, intent, completion, composition, briefs = await prepared(
        public_research=public_research
    )
    db, owner, _, _, record, admission, _, _, _ = values
    await sessions.finish(owner, admission.run_ref, intent, completion, composition)
    brief = (await briefs.list(owner, record.id))[0]
    fence = ConversationFence(
        owner_scope=owner_scope(owner),
        tracking_ref=record.id,
        brief_ref=brief.brief_ref,
        parent_intent=brief.intent,
        current_intent=brief.intent,
        edit_token=record.edit_token,
    )
    return db, owner, PostgresConversations(db), fence, briefs


def test_thread_and_turn_duplicate_concurrency_replay_and_close():
    async def exercise():
        db, owner, repository, fence, _ = await fixture()
        left, right = await asyncio.gather(
            repository.create(owner, fence, "open"),
            repository.create(owner, fence, "open"),
        )
        assert left == right and left.expires_at > left.created_at
        assert left.expires_at <= left.created_at + timedelta(days=30)
        args = (
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            left.thread_ref,
            "submit",
            0,
            "Why did these findings differ?",
        )
        a, b = await asyncio.gather(repository.append(*args), repository.append(*args))
        assert a == b and a.state == "FAILED" and a.response_code == "UNAVAILABLE"
        with pytest.raises(ProductError, match="CONFLICT"):
            await repository.append(*args[:-1], "Changed expression")
        view, turns = await repository.read(
            owner, fence.tracking_ref, fence.brief_ref, left.thread_ref
        )
        assert view.revision == 1 and turns == (a,)
        # Re-instantiation/restart returns the same admission and original expression.
        restored = await PostgresConversations(db).read(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            left.thread_ref,
        )
        assert restored == (view, turns)
        await repository.close(owner, fence.tracking_ref, fence.brief_ref, left.thread_ref, 1)
        with pytest.raises(ProductError, match="CONFLICT"):
            await repository.append(*args[:4], "new-key", 2, "Another question")
        # Close preserves duplicate receipt; it does not repeat an operation.
        assert await repository.append(*args) == a

    run(exercise())


def test_cross_owner_masking_and_changed_tracking_fence():
    async def exercise():
        db, owner, repository, fence, _ = await fixture()
        value = await repository.create(owner, fence, "open")
        for foreign in (
            Principal(user_id="foreign"),
            Principal(user_id=owner.user_id, tenant_id="foreign-tenant"),
        ):
            with pytest.raises(ProductError, match="NOT_FOUND"):
                await repository.read(
                    foreign, fence.tracking_ref, fence.brief_ref, value.thread_ref
                )
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.tracking SET record=jsonb_set(record,'{edit_token}','\"changed\"') "
                "WHERE owner_scope=%s AND id=%s",
                (owner_scope(owner), fence.tracking_ref),
            )
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await repository.read(owner, fence.tracking_ref, fence.brief_ref, value.thread_ref)
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await repository.append(
                owner,
                fence.tracking_ref,
                fence.brief_ref,
                value.thread_ref,
                "new-key",
                0,
                "No stale execution",
            )

    run(exercise())


def test_concurrent_distinct_submissions_only_one_revision_is_admitted():
    async def exercise():
        _, owner, repository, fence, _ = await fixture()
        value = await repository.create(owner, fence, "open")
        results = await asyncio.gather(
            *(
                repository.append(
                    owner,
                    fence.tracking_ref,
                    fence.brief_ref,
                    value.thread_ref,
                    key,
                    0,
                    "Original question " + key,
                )
                for key in ("a", "b")
            ),
            return_exceptions=True,
        )
        assert sum(isinstance(item, ProductError) for item in results) == 1
        assert [item.code for item in results if isinstance(item, ProductError)] == ["CONFLICT"]
        saved, turns = await repository.read(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            value.thread_ref,
        )
        assert saved.revision == 1 and len(turns) == 1

    run(exercise())


def test_revocation_denies_replay_privileged_purge_preserves_receipts_and_no_resurrection():
    async def exercise():
        db, owner, repository, fence, briefs = await fixture()
        value = await repository.create(owner, fence, "open")
        args = (
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            value.thread_ref,
            "submit",
            0,
            "Synthetic original question",
        )
        submitted = await repository.append(*args)
        await briefs.revoke(owner, fence.brief_ref)
        with pytest.raises(ProductError, match="NOT_FOUND"):
            await repository.append(*args)
        operation = "c6-purge:" + uuid4().hex
        async with db.transaction() as cx:
            result = await (
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s) AS n", (owner_scope(owner), operation)
                )
            ).fetchone()
        async with db.transaction() as cx:
            replay = await (
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s) AS n", (owner_scope(owner), operation)
                )
            ).fetchone()
            count = await (
                await cx.execute(
                    "SELECT (SELECT count(*) FROM pii.conversation_expressions "
                    "WHERE owner_scope=%s) "
                    "AS prose,(SELECT count(*) FROM pii.conversation_turns WHERE owner_scope=%s) "
                    "AS receipts",
                    (owner_scope(owner), owner_scope(owner)),
                )
            ).fetchone()
        assert result == replay and count == {"prose": 0, "receipts": 1}
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.conversation_expressions VALUES(%s,%s,%s)",
                    (owner_scope(owner), submitted.turn_ref, "Late copied content"),
                )

    run(exercise())


def test_ordinary_application_role_cannot_remove_replay_barriers_or_invoke_old_purge():
    async def exercise():
        db, owner, repository, fence, _ = await fixture()
        value = await repository.create(owner, fence, "empty")
        # Mimic the existing packaged local provisioning, including its broad table
        # DML grant; immutable triggers must still protect empty thread barriers.
        async with db.transaction() as cx:
            await cx.execute(
                "DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM pg_roles "
                "WHERE rolname='pii_app') THEN CREATE ROLE pii_app NOLOGIN; "
                "END IF; END $$"
            )
            await cx.execute("GRANT USAGE ON SCHEMA pii TO pii_app")
            await cx.execute(
                "GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA pii TO pii_app"
            )
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pii_app")
                await cx.execute(
                    "DELETE FROM pii.conversation_threads WHERE owner_scope=%s AND thread_ref=%s",
                    (owner_scope(owner), value.thread_ref),
                )
        with pytest.raises(PortError):
            async with db.transaction() as cx:
                await cx.execute("SET LOCAL ROLE pii_app")
                await cx.execute(
                    "SELECT pii.purge_expired_evidence_v35(%s,%s)",
                    (owner_scope(owner), "unauthorized"),
                )
        async with db.transaction() as cx:
            public = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pg_proc p CROSS JOIN LATERAL "
                    "aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a "
                    "WHERE p.oid='pii.purge_expired_evidence(text,text)'::regprocedure "
                    "AND a.grantee=0 AND a.privilege_type='EXECUTE'",
                )
            ).fetchone()
            assert public == {"n": 0}

    run(exercise())


def test_concurrent_late_expression_writer_waits_for_purge_and_cannot_resurrect_content():
    async def exercise():
        db, owner, repository, fence, briefs = await fixture()
        value = await repository.create(owner, fence, "open")
        submitted = await repository.append(
            owner,
            fence.tracking_ref,
            fence.brief_ref,
            value.thread_ref,
            "submit",
            0,
            "Synthetic original question",
        )
        await briefs.revoke(owner, fence.brief_ref)
        purged, release = asyncio.Event(), asyncio.Event()
        application_name = "c6-late-" + uuid4().hex

        async def purge():
            async with db.transaction() as cx:
                await cx.execute(
                    "SELECT pii.purge_expired_evidence(%s,%s)",
                    (owner_scope(owner), application_name),
                )
                purged.set()
                await release.wait()

        async def insert():
            await purged.wait()
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(
                        "SELECT set_config('application_name',%s,true)", (application_name,)
                    )
                    await cx.execute(
                        "INSERT INTO pii.conversation_expressions VALUES(%s,%s,%s)",
                        (owner_scope(owner), submitted.turn_ref, "Late protected copy"),
                    )

        purge_task = asyncio.create_task(purge())
        late_task = asyncio.create_task(insert())
        try:
            await asyncio.wait_for(purged.wait(), 10)
            blocked = False
            for _ in range(200):
                async with db.transaction() as cx:
                    row = await (
                        await cx.execute(
                            "SELECT 1 AS waiting FROM pg_stat_activity WHERE application_name=%s "
                            "AND wait_event='advisory'",
                            (application_name,),
                        )
                    ).fetchone()
                if row:
                    blocked = True
                    break
                await asyncio.sleep(0.01)
            assert blocked, "late expression guard did not serialize with purge"
        finally:
            release.set()
            await asyncio.gather(purge_task, late_task)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.conversation_expressions WHERE owner_scope=%s",
                    (owner_scope(owner),),
                )
            ).fetchone()
        assert row == {"n": 0}

    run(exercise())
