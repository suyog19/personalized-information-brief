"""Actual PostgreSQL operator bootstrap, isolated from product and shared test DB."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from pib.adapters.postgres.database import Database
from pib.adapters.postgres.local_restore_authority import LocalRestoreAuthority
from pib.bootstrap.local_knowledge_setup import initialize
from pib.core.errors import PortError

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="Privileged disposable PostgreSQL required")


def test_first_initialization_never_recertifies_existing_or_restored_knowledge(tmp_path):
    assert DSN
    name = "pib_local_authority_" + uuid4().hex
    parameters = conninfo_to_dict(DSN)
    with psycopg.connect(DSN, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name + "_fresh")))
    parameters["dbname"] = name
    database = Database(make_conninfo(**parameters))
    fresh_database = Database(make_conninfo(**{**parameters, "dbname": name + "_fresh"}))
    path = tmp_path / "authority.json"

    async def exercise():
        await database.migrate_all(Path("migrations"))
        async with database.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.user_knowledge_controls "
                "VALUES('','unit-owner',false,false,1,now())"
            )
        with pytest.raises(ValueError, match="Existing knowledge"):
            await initialize(database, path)
        assert not path.exists()
        # Erasure identity is a retained tombstone, never a shortcut to recertify
        # an existing instance. Test first initialization on a genuinely fresh DB.
        with pytest.raises(PortError):
            async with database.transaction() as cx:
                await cx.execute("DELETE FROM pii.user_knowledge_controls")
        await fresh_database.migrate_all(Path("migrations"))
        await initialize(fresh_database, path)
        import json

        authority = json.loads(path.read_text())
        fence = LocalRestoreAuthority(fresh_database, authority["epoch"], path)
        assert await fence.verify()
        with pytest.raises(ValueError, match="already exists"):
            await initialize(fresh_database, path)
        # Even if an operator loses the external file, the DB gate prevents
        # certifying an old instance as first initialization.
        with pytest.raises(ValueError, match="Existing knowledge"):
            await initialize(fresh_database, tmp_path / "other-authority.json")
        authority["status"] = "INVALIDATED"
        path.write_text(json.dumps(authority))
        assert not await fence.verify()

    try:
        with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
            runner.run(exercise())
    finally:
        with psycopg.connect(DSN, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name + "_fresh")))
