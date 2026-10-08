"""Explicit local-only first initialization; populated restore is never certified.

This is an operator command, not application startup. Local recovery is a new
disposable knowledge state, not restore/reconciliation of populated backups.
Before any storage restore, invalidate the independent authority. A populated
restore then stays quarantined. PostgreSQL app cannot write the epoch gate.
"""

import argparse
import asyncio
import json
import os
from pathlib import Path
from uuid import uuid4

from pib.adapters.postgres.database import Database

AUTHORITY_PATH = Path("/local-knowledge/authority.json")


async def initialize(database: Database, path: Path = AUTHORITY_PATH) -> None:
    if path.exists():
        raise ValueError("Independent local authority already exists; no recertification")
    async with database.transaction() as cx:
        await cx.execute("SELECT pg_advisory_xact_lock(710012)")
        tables = await (
            await cx.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname='pii' AND "
                "(tablename LIKE 'user_knowledge_%' OR tablename LIKE 'learning_%' "
                "OR tablename IN ('knowledge_restore_gate','conversation_learning_dispatches'))"
            )
        ).fetchall()
        # Fixed schema identifiers from pg_catalog, quoted; never user input.
        from psycopg import sql

        for table in tables:
            row = await (
                await cx.execute(
                    sql.SQL("SELECT count(*) AS count FROM pii.{}").format(
                        sql.Identifier(table["tablename"])
                    )
                )
            ).fetchone()
            if row and row["count"]:
                raise ValueError("Existing knowledge state requires independent reconciliation")
        runs = await (
            await cx.execute(
                "SELECT count(*) AS count FROM pii.runs WHERE "
                "record->'request'->>'agent_definition'="
                "'knowledge-learning-v0.1' OR record->>'agent_definition'='knowledge-learning-v0.1'"
            )
        ).fetchone()
        if runs and runs["count"]:
            raise ValueError("Prior knowledge runs prevent first initialization")
        identity = await (
            await cx.execute("SELECT system_identifier::text AS identity FROM pg_control_system()")
        ).fetchone()
        assert identity is not None
        epoch = "local-first-initialization:" + uuid4().hex
        authority = {
            "version": 1,
            "epoch": epoch,
            "status": "INITIALIZED",
            "postgres_system_identifier": identity["identity"],
            "recovery_policy": "INVALIDATE_BEFORE_RESTORE_NO_POPULATED_RESTORE",
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        # Write independent authority first. Failure/rollback leaves mismatched
        # state and refuses automatic recertification, rather than serving.
        with path.open("x", encoding="utf-8") as output:
            json.dump(authority, output)
            output.flush()
            os.fsync(output.fileno())
        await cx.execute("INSERT INTO pii.knowledge_restore_gate VALUES(true,%s)", (epoch,))
    print(
        "Empty local knowledge initialized; external authority retained; "
        "no populated restore certified."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("initialize", "invalidate"))
    args = parser.parse_args()
    if args.command == "initialize":
        asyncio.run(initialize(Database(os.environ["PIB_POSTGRES_DSN"])))
    else:
        authority = json.loads(AUTHORITY_PATH.read_text())
        authority["status"] = "INVALIDATED"
        authority["epoch"] = "invalidated:" + uuid4().hex
        temporary = AUTHORITY_PATH.with_suffix(".pending")
        temporary.write_text(json.dumps(authority), encoding="utf-8")
        os.replace(temporary, AUTHORITY_PATH)
        print("Local knowledge invalidated independently. Populated restore remains blocked.")


if __name__ == "__main__":
    main()
