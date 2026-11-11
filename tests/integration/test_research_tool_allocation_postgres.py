"""Actual PostgreSQL phase claims, independent review and publication; fixture providers."""

import os
from uuid import uuid4

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.persistence.research_execution import ResearchToolAllocation
from pib.runtime.feasibility import RemainingSequence, sequence_scope
from pib.runtime.policy import fingerprint
from pib.runtime.records import RuntimeOperationRecord
from tests.capability_support import set_capabilities
from tests.integration.test_postgres_runtime import evidence
from tests.integration.test_research_storage import run, setup
from tests.review_acquisition_support import acquisition_application
from tests.runtime.integrated_research_support import install

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


@pytest.mark.parametrize(
    "scenario,cold",
    [("accept", False), ("reject", False), ("composition", False), ("accept", True)],
)
def test_initial_quota_preserves_admitted_recovery_and_whole_fresh_review(tmp_path, scenario, cold):
    async def exercise():
        restore = cold
        owner = Principal(user_id="runtime-test:" + uuid4().hex)
        stored = (await setup(principal=owner))[4]
        app, research, program, service, calls, _ = acquisition_application(
            DSN,
            tmp_path / "research.json",
            scenario,
            tool_allocation=ResearchToolAllocation(initial_tool_calls=2, recovery_tool_calls=1),
        )
        await install(app, program)
        await set_capabilities(
            app.database,
            allow_fetch_all_public=True,
            allow_inspect_all_public=True,
            allow_store_all_public=True,
            enable_brief_composition=scenario == "composition",
            enable_attention_intelligence=False,
            enable_world_knowledge=False,
        )
        await PostgresRuntimeRepository(app.database, stored.start.versions).create(
            stored.start,
            str(stored.start.input["conversation_id"]),
            evidence(
                str(stored.start.input["conversation_id"]),
                "turn:current",
                "Synthetic owned information need",
            ),
            {},
        )
        view = await research.start(owner, stored.id, stored.edit_token)
        launch = await research.sessions.launch(owner, view["run_id"])
        original = None
        checked_quota = False
        for _ in range(12):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            if current.snapshot.usage.tool_calls == 2 and not checked_quota:
                ref = "synthetic-over-initial-quota"
                plan = RemainingSequence(
                    scope_fingerprint=sequence_scope(
                        owner,
                        launch.start.agent_run_id,
                        launch.start.limits,
                        launch.start.versions.model_dump(mode="json"),
                    ),
                    plan_fingerprint="synthetic-phase-probe",
                    funding_fingerprint=fingerprint(program.model_dump(mode="json")),
                    operation_ref=ref,
                    tail_tokens=0,
                    tail_cost_usd=0,
                    tail_model_calls=0,
                    tail_tool_calls=1,
                )
                probe = RuntimeOperationRecord(
                    agent_run_id=launch.start.agent_run_id,
                    operation_ref=ref,
                    request_fingerprint=ref,
                    kind="TOOL",
                    status="STARTED",
                    attribution={
                        "remaining_sequence": plan.model_dump(mode="json"),
                        "cost_reservation": 0,
                        "token_reservation": 0,
                    },
                )
                with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOOL_CALLS"):
                    await service.repository.begin_operation(owner, probe)
                assert (
                    await service.repository.operation(owner, launch.start.agent_run_id, ref)
                    is None
                )
                checked_quota = True
            if current.working_state.get("correction_original"):
                original = current.working_state["correction_original"]
            if restore and current.working_state.get("review_acquisition"):
                app, research, _, service, _, _ = acquisition_application(
                    DSN, tmp_path / "research.json", scenario, retained_program=program
                )
                restore = False
            if current.snapshot.status in {"FAILED", "COMPLETED"}:
                break
            await service.advance(launch.start.agent_run_id)
        final = await service.repository.get(owner, launch.start.agent_run_id)
        assert final.snapshot.status == "COMPLETED", (
            final.snapshot.error,
            service.fixture_failures,
        )
        assert original is not None and final.working_state["review_acquisition_limit"] == 1
        assert checked_quota
        assert final.snapshot.usage.tool_calls == 3
        completion = await research.sessions.completion(owner, launch.admission.run_ref)
        assert completion.review.assessment_ref != original["review"]["assessment_ref"]
        assert completion.disposition == ("WITHHELD" if scenario == "reject" else "SUPPORTED")
        assert (
            await research.sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete
        async with app.database.transaction() as cx:
            receipts = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND record->>'kind'='TOOL' ORDER BY operation_ref",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        assert len(receipts) == 3
        initial = [
            r["record"]
            for r in receipts
            if r["record"]["attribution"]["remaining_sequence"]["tail_model_calls"] == 0
        ]
        assert len(initial) == 2 and all(
            r["attribution"]["remaining_sequence"]["tail_tool_calls"] == 1 for r in initial
        )
        # The original negative review remains retained; a fresh rejection cannot restart recovery.
        assert final.working_state["correction_original"] == original
        if scenario == "composition":
            events = await research.sessions.events(owner, launch.admission.run_ref)
            assert any(
                e["kind"] == "brief.publication.completed"
                and e["data"]["disposition"] == "PUBLISHED"
                for e in events
            )

    run(exercise())
