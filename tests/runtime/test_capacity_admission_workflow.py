"""Optional capacity and reference pins cross real application/Dapr admission."""

from pib.application.research_capabilities import component_versions
from pib.runtime.models import StartRequest
from tests.runtime import test_integrated_research_workflow as journey

research_worker = journey.research_worker
pytestmark = journey.pytestmark


def test_new_optional_contracts_survive_real_dapr_admission_and_readback(
    research_worker, monkeypatch
):
    research_worker("partial-gap-v2")
    original = journey.application
    captured = []
    initial_app, _, initial_program = original(journey.DSN, "partial-gap-v2")

    async def existing_refs():
        async with initial_app.database.transaction() as cx:
            return {
                row["run_ref"]
                for row in await (
                    await cx.execute(
                        "SELECT run_ref FROM pii.research_launches WHERE program_ref=%s",
                        (initial_program.program_ref,),
                    )
                ).fetchall()
            }

    before = journey.run(existing_refs())

    def application(dsn, mode):
        result = original(dsn, "partial-gap-v2")
        captured.append(result)
        return result

    monkeypatch.setattr(journey, "application", application)
    journey.run(journey.exercise("partial"))

    async def check():
        app, _, program = captured[0]
        async with app.database.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT body FROM pii.research_launches WHERE program_ref=%s",
                    (program.program_ref,),
                )
            ).fetchall()
        rows = [row for row in rows if row["body"]["admission"]["run_ref"] not in before]
        assert len(rows) == 1
        start = StartRequest.model_validate(rows[0]["body"]["start"])
        root = start.versions.capability_versions
        assert root["research-finishing-capacity"] == "v0.1"
        assert root["research-evidence-gap-recovery"] == "v0.1"
        effective = component_versions(start)
        assert effective["research-finishing-capacity"] == "v0.2"
        assert effective["research-evidence-gap-recovery"] == "v0.2"
        assert effective["research-correction-context"] == "v0.1"
        assert "research-correction-context" not in root

    journey.run(check())
