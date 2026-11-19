"""Inspection feedback survives a real Runtime checkpoint; no paid operation replay."""

from types import SimpleNamespace

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.agents.research.models import ResearchHistoryItem
from pib.bootstrap.research_execution import inspection_feedback
from pib.core.errors import PortError
from pib.identity.models import AuthorizationDecision, Principal
from pib.runtime.models import RunStatus
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from pib.runtime.tool import RuntimeTool
from pib.tools.models import ToolPolicy, ToolRequest
from pib.tools.research import InspectionResult, InspectRequest, ToolDispatchAmbiguous
from tests.integration.test_postgres_runtime import DSN, admitted, run, versions
from tests.integration.test_postgres_runtime import database as database
from tests.integration.test_postgres_runtime import principal as principal

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


def test_attempt_checkpoint_restart_and_ambiguous_operation_fence(database, principal):
    async def exercise():
        repo, start, snapshot = await admitted(database, principal)
        record = await repo.get(principal, start.agent_run_id)
        request = InspectRequest(url="https://source.example/doc", section="Missing")
        response = InspectionResult(
            status="UNAVAILABLE",
            reason="Requested section unavailable",
            failure_category="SECTION_UNAVAILABLE",
            sections=("Results",),
        )
        key, attempt = inspection_feedback(request, response, ())
        item = ResearchHistoryItem(
            action_ref="research:action:1",
            action="inspect",
            summary="No evidence acquired",
            tool_status="UNAVAILABLE",
            request_fingerprint=key,
            inspection=attempt,
        )
        await repo.checkpoint(
            record.model_copy(
                update={
                    "snapshot": snapshot.model_copy(
                        update={"revision": 1, "status": RunStatus.RUNNING}
                    ),
                    "working_state": {"history": [item.model_dump(mode="json")]},
                }
            ),
            0,
        )
        operation = RuntimeOperationRecord(
            agent_run_id=start.agent_run_id,
            operation_ref="research:next-decision",
            kind=OperationKind.MODEL,
            status=OperationStatus.STARTED,
            request_fingerprint="same-request",
        )
        await repo.begin_operation(principal, operation)
        restarted = PostgresRuntimeRepository(database, versions())
        saved = await restarted.get(principal, start.agent_run_id)
        history = tuple(
            ResearchHistoryItem.model_validate(h) for h in saved.working_state["history"]
        )
        assert history == (item,)
        assert history[0].observation_refs == ()
        _, repeated = inspection_feedback(request, response, history)
        assert repeated.duplicate_ref == item.action_ref
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await restarted.begin_operation(principal, operation)
        with pytest.raises(PortError):
            await restarted.get(Principal(user_id="another-owner"), start.agent_run_id)

    run(exercise())


def test_interrupted_inspection_recheck_retains_operation_and_cannot_redispatch(
    database, principal
):
    async def exercise():
        repo, start, snapshot = await admitted(database, principal)
        record = await repo.get(principal, start.agent_run_id)
        await repo.checkpoint(
            record.model_copy(
                update={
                    "snapshot": snapshot.model_copy(
                        update={"revision": 1, "status": RunStatus.RUNNING}
                    ),
                }
            ),
            0,
        )
        request = ToolRequest(
            operation_ref="research:guard:recheck",
            tool_name="research.inspect",
            tool_version="v0.1",
            arguments={"url": "https://source.example/doc", "denial_scope_version": "v0.1"},
        )
        calls = []

        async def dispatch(req):
            calls.append(req)
            raise ToolDispatchAmbiguous("Simulated interruption after dispatch")

        async def authorize(_):
            return AuthorizationDecision(
                allowed=True, policy_version="fixture", reason_code="FIXTURE"
            )

        async def check():
            return None

        def tool(repository):
            return RuntimeTool(
                provider=SimpleNamespace(execute=dispatch),
                repository=repository,
                authorization=SimpleNamespace(authorize=authorize),
                gate=SimpleNamespace(check=check),
                principal=principal,
                agent_run_id=start.agent_run_id,
                versions=start.versions,
                policy=ToolPolicy(max_cost_usd=0, timeout_seconds=5),
                telemetry=SimpleNamespace(emit=lambda _: None),
            )

        with pytest.raises(PortError, match="TOOL_AMBIGUOUS"):
            await tool(repo).execute(request)
        restarted = PostgresRuntimeRepository(database, versions())
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await tool(restarted).execute(request)
        receipt = await restarted.operation(principal, start.agent_run_id, request.operation_ref)
        assert receipt.status == OperationStatus.STARTED
        assert (await restarted.get(principal, start.agent_run_id)).snapshot.usage.tool_calls == 1
        assert calls == [request]

    run(exercise())
