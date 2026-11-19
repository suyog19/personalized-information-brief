"""Real Dapr and PostgreSQL receipts for the scripted ordinary denial route."""

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.database import Database
from tests.capability_support import set_capabilities
from tests.runtime.test_integrated_research_workflow import DSN, exercise, run
from tests.runtime.test_integrated_research_workflow import pytestmark as pytestmark
from tests.runtime.test_integrated_research_workflow import research_worker as research_worker


def test_denied_inspection_switches_candidate_through_dapr_and_postgres(research_worker):
    mode = "inspection-denial-guard"
    research_worker(mode)

    async def exercise_and_verify():
        database = Database(DSN)
        # A preceding composition journey can leave these shared TEST controls enabled.
        research_only = {
            "enable_brief_composition": False,
            "enable_recurring_monitoring": False,
            "enable_attention_intelligence": False,
            "enable_world_knowledge": False,
        }
        settings = await PostgresCapabilities(database).current()
        retained = {name: getattr(settings, name) for name in research_only}
        await set_capabilities(database, **research_only)
        try:
            await exercise(mode)
        finally:
            await set_capabilities(database, **retained)
        async with database.transaction() as cx:
            launch = await (
                await cx.execute(
                    "SELECT r.owner_scope,r.run_ref,r.runtime_run_ref FROM pii.research_runs r "
                    "JOIN pii.research_launches l USING (owner_scope,run_ref) "
                    "WHERE l.program_ref=%s ORDER BY r.created_at DESC LIMIT 1",
                    ("synthetic-integrated-" + mode,),
                )
            ).fetchone()
            events = await (
                await cx.execute(
                    "SELECT event_ref,body FROM pii.research_events "
                    "WHERE owner_scope=%s AND run_ref=%s ORDER BY sequence",
                    (launch["owner_scope"], launch["run_ref"]),
                )
            ).fetchall()
            operations = await (
                await cx.execute(
                    "SELECT record->>'status' AS operation, "
                    "record#>>'{result,content,status}' AS acquisition "
                    "FROM pii.operations WHERE run_id=%s "
                    "AND record->'attribution'->>'tool'='research.inspect'",
                    (launch["runtime_run_ref"],),
                )
            ).fetchall()
        (decline,) = [
            e["body"] for e in events if e["body"]["kind"] == "research.inspection.declined"
        ]
        inspections = [e for e in events if e["body"]["kind"] == "research.inspect"]
        assert [e["body"]["data"]["status"] for e in inspections] == ["DENIED", "OK"]
        assert decline["data"]["same_request"] is False
        assert decline["data"]["prior_action_ref"] == inspections[0]["event_ref"].removesuffix(
            ":tool"
        )
        assert sorted((r["operation"], r["acquisition"]) for r in operations) == [
            ("SUCCEEDED", "DENIED"),
            ("SUCCEEDED", "OK"),
        ]

    run(exercise_and_verify())
