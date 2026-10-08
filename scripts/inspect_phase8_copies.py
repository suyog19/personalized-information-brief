"""Unpaid inspection of existing local evidence. Counts do not certify erasure."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from pib.adapters.postgres.database import Database, owner_scope
from pib.identity.models import Principal
from scripts.run_phase8_acceptance import inspect_copies
from scripts.run_product_integration_demo import save


async def execute(output):
    principal = Principal.model_validate(
        json.loads((output / "journey.json").read_text())["principal"]
    )
    db = Database(os.environ["PIB_TEST_POSTGRES_DSN"])
    counts = await inspect_copies(db, principal)
    async with db.transaction() as cx:
        workflows = await (
            await cx.execute(
                "SELECT workflow_id FROM pii.runs WHERE owner_scope=%s",
                (owner_scope(principal),),
            )
        ).fetchall()
        row = await (
            await cx.execute(
                "SELECT count(*) AS count FROM pii.learning_evidence_admission "
                "WHERE owner_scope=%s AND NOT revoked",
                (owner_scope(principal),),
            )
        ).fetchone()
        counts["unrevoked_learning_admissions"] = row["count"]
    dapr_db = Database(os.environ.get("PIB_PHASE8_DAPR_STORE_DSN", db.dsn))
    async with dapr_db.transaction() as cx:
        count = await (
            await cx.execute(
                "SELECT count(*) AS count FROM public.dapr_workflow_state "
                "WHERE EXISTS(SELECT 1 FROM unnest(%s::text[]) AS w(id) "
                "WHERE position(w.id in key)>0)",
                ([r["workflow_id"] for r in workflows],),
            )
        ).fetchone()
        counts["dapr_workflow_records"] = count["count"]
    save(
        output / "local-copies.json",
        {
            "counts": counts,
            "inspection": "Owned application rows and linked Runtime records; Dapr workflow keys.",
            "limits": "Dapr binary payloads, WAL, vacuumed pages, snapshots, backups and provider "
            "retention are not certified erased. "
            "Synthetic ledger/screenshots intentionally remain.",
        },
    )
    print(json.dumps(counts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(execute(args.output))


if __name__ == "__main__":
    main()
