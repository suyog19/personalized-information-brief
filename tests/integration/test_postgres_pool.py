"""Real PostgreSQL tests: run only against the manifest-owned isolated TEST database."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.pool import PoolSettings
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated TEST DSN required")


def run(coro):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coro)


def unavailable(error):
    assert error.value.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
    assert error.value.error.code == "postgres_unavailable"


def test_commit_rollback_reset_and_owner_isolation():
    async def exercise():
        db = Database(DSN, pool_settings=PoolSettings(enabled=True, max_size=1))
        await db.open()
        try:
            await db.migrate_all(Path("migrations"))
            repo = PostgresTrackingRepository(db)
            owner = Principal(user_id="pool-test:" + uuid4().hex)
            record = ApplicationOrchestrator(None, deployed_versions("test", "test")).create_record(
                owner, "pool isolation fixture"
            )
            with pytest.raises(ValueError):
                async with db.transaction() as cx:
                    await cx.execute("CREATE TEMP TABLE rollback_witness (n int)")
                    raise ValueError("rollback")
            async with db.transaction() as cx:
                assert (
                    await (
                        await cx.execute("SELECT to_regclass('pg_temp.rollback_witness') AS t")
                    ).fetchone()
                )["t"] is None
                pid = cx.info.backend_pid
                await cx.execute("CREATE TEMP TABLE pool_dirty (n int)")
                await cx.execute("SET search_path = pg_catalog")
                await cx.execute("SET statement_timeout = '2s'")
                await cx.execute("LISTEN pool_channel")
                await cx.execute("PREPARE pool_prepared AS SELECT 1")
                await cx.execute("SELECT pg_advisory_lock(991003)")
            # Driver defaults also need resetting, outside a running transaction.
            cx = await db._pool.getconn()
            await cx.set_isolation_level(psycopg.IsolationLevel.SERIALIZABLE)
            await cx.set_read_only(True)
            await cx.set_deferrable(True)
            await db._pool.putconn(cx)
            async with db.transaction() as cx:
                assert cx.info.backend_pid == pid
                assert cx.isolation_level is None and cx.read_only is None and cx.deferrable is None
                assert cx.prepare_threshold is None
                assert (await (await cx.execute("SHOW statement_timeout")).fetchone())[
                    "statement_timeout"
                ] == "15s"
                assert (await (await cx.execute("SHOW search_path")).fetchone())[
                    "search_path"
                ] == '"$user", public'
                assert (
                    await (
                        await cx.execute("SELECT to_regclass('pg_temp.pool_dirty') AS t")
                    ).fetchone()
                )["t"] is None
                assert not await (
                    await cx.execute("SELECT * FROM pg_prepared_statements")
                ).fetchall()
                assert not await (
                    await cx.execute("SELECT * FROM pg_listening_channels()")
                ).fetchall()
                assert not await (
                    await cx.execute(
                        "SELECT 1 FROM pg_locks WHERE pid=pg_backend_pid() AND locktype='advisory'"
                    )
                ).fetchall()
            for _ in range(12):
                async with db.transaction() as cx:
                    assert (await (await cx.execute("SELECT 1 AS n")).fetchone())["n"] == 1
            await repo.create(record)
            assert await repo.get(owner, record.id) == record
            assert await repo.get(Principal(user_id="other"), record.id) is None
            assert (
                await repo.get(owner.model_copy(update={"tenant_id": "other"}), record.id) is None
            )
            assert await repo.get(owner, record.id) == record
            with pytest.raises(PortError) as error:
                async with db.transaction() as cx:
                    await cx.execute("SELECT * FROM pii.deliberately_missing_pool_table")
            unavailable(error)
            assert await repo.get(owner, record.id) == record
        finally:
            await db.close()
        assert db._pool.closed
        with pytest.raises(PortError) as error:
            async with db.transaction():
                pass
        unavailable(error)

    run(exercise())


def test_concurrency_timeout_queue_bound_and_acquisition_cancellation():
    async def exercise():
        db = Database(
            DSN,
            pool_settings=PoolSettings(
                enabled=True, max_size=1, max_waiting=2, acquire_timeout_seconds=0.2
            ),
        )
        await db.open()
        try:

            async def query():
                async with db.transaction() as cx:
                    await cx.execute("SELECT 1")

            async def idle():
                # Reset is asynchronous; timed-out/cancelled queue entries are
                # removed when the clean connection is offered back to waiters.
                async with asyncio.timeout(1):
                    while (
                        db.pool_stats().get("pool_available", 0) != 1
                        or db.pool_stats().get("requests_waiting", 0) != 0
                    ):
                        await asyncio.sleep(0.001)

            # All admitted concurrent operations must succeed; no generic exception allowance.
            await asyncio.gather(query(), query())
            async with db.transaction():
                waiter = asyncio.create_task(query())
                async with asyncio.timeout(1):
                    while db.pool_stats().get("requests_waiting", 0) < 1:
                        await asyncio.sleep(0.001)
                waiter.cancel()
                with pytest.raises(asyncio.CancelledError):
                    await waiter
            await idle()
            await query()
            async with db.transaction():
                waiters = [asyncio.create_task(query()) for _ in range(2)]
                async with asyncio.timeout(1):
                    while db.pool_stats().get("requests_waiting", 0) < 2:
                        await asyncio.sleep(0.001)
                with pytest.raises(PortError) as rejected:
                    await query()
                unavailable(rejected)
                results = await asyncio.gather(*waiters, return_exceptions=True)
                assert all(isinstance(result, PortError) for result in results)
                for result in results:
                    assert result.error.category == ErrorCategory.PERSISTENCE_UNAVAILABLE
            await idle()
            await query()
        finally:
            await db.close()

    run(exercise())


def test_transaction_cancellation_disconnect_recovery_and_foreign_activity_loop():
    async def exercise():
        db = Database(DSN, pool_settings=PoolSettings(enabled=True, max_size=1))
        await db.open()
        try:
            started = asyncio.Event()

            async def slow():
                async with db.transaction() as cx:
                    await cx.execute("CREATE TABLE pii.pool_cancel_witness (n int)")
                    started.set()
                    await cx.execute("SELECT pg_sleep(10)")

            task = asyncio.create_task(slow())
            await asyncio.wait_for(started.wait(), 5)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            async with db.transaction() as cx:
                assert (
                    await (
                        await cx.execute("SELECT to_regclass('pii.pool_cancel_witness') AS t")
                    ).fetchone()
                )["t"] is None
                pid = cx.info.backend_pid
            before = db.pool_stats()["requests_num"]

            def activity():
                async def work():
                    async with db.transaction() as cx:
                        assert cx.info.backend_pid != pid
                    with pytest.raises(RuntimeError):
                        await db.open()
                    with pytest.raises(RuntimeError):
                        await db.close()

                run(work())

            await asyncio.to_thread(activity)
            assert db.pool_stats()["requests_num"] == before
            async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
                await admin.execute("SELECT pg_terminate_backend(%s)", (pid,))
            async with db.transaction() as cx:
                assert cx.info.backend_pid != pid
                await cx.execute("SELECT 1")
            # A disconnect inside an active transaction must fail, never replay its body.
            with pytest.raises(PortError) as error:
                async with db.transaction() as cx:
                    async with await psycopg.AsyncConnection.connect(DSN, autocommit=True) as admin:
                        await admin.execute(
                            "SELECT pg_terminate_backend(%s)", (cx.info.backend_pid,)
                        )
                    await cx.execute("SELECT 1")
            unavailable(error)
            async with db.transaction() as cx:
                await cx.execute("SELECT 1")
        finally:
            await db.close()

    run(exercise())


def test_unavailable_startup_closes_pool():
    async def exercise():
        # Deliberately unreachable port within the TEST network; no external database access.
        db = Database(
            "host=127.0.0.1 port=1 dbname=unreachable", pool_settings=PoolSettings(enabled=True)
        )
        try:
            with pytest.raises(Exception) as error:
                await db.open()
            from psycopg_pool import PoolTimeout

            assert isinstance(error.value, PoolTimeout)
            assert db._pool.closed
        finally:
            await db.close()

    run(exercise())
