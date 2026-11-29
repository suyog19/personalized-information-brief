"""Actual PostgreSQL claims: a refused page read borrows the declined recovery quota."""

import asyncio
import faulthandler
import json
import os
import sys
import time
from uuid import uuid4

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.research.inspection_retry import (
    FAILED_INSPECTIONS,
    INSPECTION_RETRY,
    INSPECTION_RETRY_VERSION,
)
from pib.agents.research.models import ResearchDecision
from pib.application.research_capabilities import research_capability_snapshot
from pib.identity.models import Principal
from pib.model.capacity import OutputCapacityPolicy
from pib.persistence.research_execution import ResearchToolAllocation
from tests.capability_support import set_capabilities
from tests.integration.test_postgres_runtime import evidence
from tests.integration.test_research_storage import run, setup
from tests.runtime.integrated_research_support import ResearchModel, application, install

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


class AllowanceHonouringModel(ResearchModel):
    """Scripted P3 shape: search, a refused page, then another page if allowed."""

    async def generate(self, request, output_type):
        response = await super().generate(request, output_type)
        if not (isinstance(output_type, type) and issubclass(output_type, ResearchDecision)):
            return response
        value = json.loads(request.input_json)
        if value.get("remaining_actions") == 0:
            output = {"action": "finish", "skill": "synthesis", "summary": "Stop honestly"}
        elif value.get("inspection_denials") and not value.get("observations"):
            # Choose an eligible alternative instead of the refused page.
            output = {
                "action": "inspect",
                "skill": "inspection",
                "summary": "Read a different original page",
                "url": "https://source.example/measurement",
                "offset": 0,
            }
        else:
            return response
        return response.model_copy(update={"output": {**response.output, **output}})


@pytest.mark.parametrize("retry", [False, True])
def test_refused_read_no_longer_ends_the_ordinary_investigation(retry, capfd):
    def mark(step):
        # Uncaptured, so a stalled CI shard still shows how far this test got.
        print(f"[retry-itest {retry}] {time.strftime('%H:%M:%S')} {step}", flush=True)

    async def exercise():
        owner = Principal(user_id="runtime-test:" + uuid4().hex)
        stored = (await setup(principal=owner))[4]
        # Scripted route: one search, a robots-refused page, then a readable page.
        app, research, program = application(
            DSN,
            "inspection-denial-guard",
            model_factory=AllowanceHonouringModel,
            tool_allocation=ResearchToolAllocation(initial_tool_calls=2, recovery_tool_calls=1),
        )
        program = program.model_copy(
            update={
                "program_ref": "inspection-retry-test:" + uuid4().hex,
                "limits": program.limits.model_copy(
                    update={"output_capacity_policy": OutputCapacityPolicy()}
                ),
            }
        )
        research.program = program
        snapshot = research_capability_snapshot(inspection_denial_guard=True)
        # The Academic Demo correction profile: ordinary gap recovery is declined.
        snapshot["versions"]["research-sequence-feasibility"] = "v0.1"
        snapshot["versions"]["research-correction-privacy"] = "v0.1"
        if retry:
            snapshot["versions"][INSPECTION_RETRY] = INSPECTION_RETRY_VERSION
        research.research_capabilities = snapshot
        await install(app, program)
        await set_capabilities(
            app.database,
            allow_fetch_all_public=True,
            allow_inspect_all_public=True,
            allow_store_all_public=True,
            enable_brief_composition=False,
            enable_recurring_monitoring=False,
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
        mark("start")
        view = await research.start(owner, stored.id, stored.edit_token)
        mark("started")
        launch = await research.sessions.launch(owner, view["run_id"])
        service = app.runtime.execution_services[research.versions.agent_definition]
        for _ in range(16):
            current = await service.repository.get(owner, launch.start.agent_run_id)
            iteration = current.working_state.get("iteration")
            mark(f"status={current.snapshot.status} iteration={iteration}")
            if current.snapshot.status in {"FAILED", "COMPLETED"}:
                break
            await service.advance(launch.start.agent_run_id)
        mark("advanced")
        final = await service.repository.get(owner, launch.start.agent_run_id)
        events = await research.sessions.events(owner, launch.admission.run_ref)
        allowances = [
            e["data"]["remaining_actions"] for e in events if e["kind"] == "execution.allowance"
        ]
        statuses = [e["data"]["status"] for e in events if e["kind"] == "research.inspect"]
        observations = await research.sessions.observations(owner, launch.admission.run_ref)
        async with app.database.transaction() as cx:
            receipts = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s "
                    "AND record->>'kind'='TOOL' ORDER BY operation_ref",
                    (launch.start.agent_run_id,),
                )
            ).fetchall()
        tails = sorted(
            r["record"]["attribution"]["remaining_sequence"]["tail_tool_calls"] for r in receipts
        )
        assert final.snapshot.usage.tool_calls <= final.limits.max_tool_calls == 3
        if retry:
            # The refusal moved to the recovery quota, so the readable page was reached
            # within the unchanged global limit of three tool calls, then reviewed.
            assert allowances == [2, 1, 1, 0]
            assert statuses == ["DENIED", "OK"]
            assert len(observations) == 1
            assert final.snapshot.usage.tool_calls == 3
            assert final.working_state[FAILED_INSPECTIONS] == 1
            assert tails == [0, 1, 1]
            assert final.snapshot.status == "COMPLETED", final.snapshot.error
            assert any(
                e["kind"] == "publication.decision" and e["data"]["disposition"] == "SUPPORTED"
                for e in events
            )
            assert (
                await research.sessions.financial_status(owner, launch.admission.run_ref)
            ).exact_settlement_complete
        else:
            # Today: search plus the refused read exhaust the ordinary quota, so the
            # investigation ends with no evidence. (The scripted reviewer does not
            # model an empty-evidence review, so only the investigation is asserted.)
            assert allowances[:3] == [2, 1, 0]
            assert statuses == ["DENIED"]
            assert observations == ()
            assert final.snapshot.usage.tool_calls == 2
            assert FAILED_INSPECTIONS not in final.working_state
            assert tails == [1, 1]

    # Bounded so a stuck run fails with a traceback instead of hanging the CI shard;
    # a blocking (non-awaiting) stall still dumps every thread's stack.
    with capfd.disabled():
        faulthandler.dump_traceback_later(330, exit=False, file=sys.stderr)
        try:
            run(asyncio.wait_for(exercise(), timeout=300))
        finally:
            faulthandler.cancel_dump_traceback_later()
            mark("done")
