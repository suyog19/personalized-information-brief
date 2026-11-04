"""C6 crosses real Runtime advancement/checkpoints and durable model receipts."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.bootstrap.research_execution import _OptionalCorrectionModel
from pib.core.errors import PortError
from pib.core.research_review import ResearchReviewResponse
from pib.model.models import ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunStatus
from tests.integration.test_model_capacity_runtime import prepared
from tests.integration.test_openai_adapter import request
from tests.integration.test_postgres_runtime import DSN, run
from tests.integration.test_postgres_runtime import database as database
from tests.integration.test_postgres_runtime import principal as principal
from tests.unit.test_research_correction_context import pinned

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


@pytest.mark.parametrize("legacy", [True, False])
def test_actual_runtime_checkpoint_correction_and_receipt_reuse(database, monkeypatch, legacy):
    async def exercise():
        execution, fixture, sessions, model = await pinned(monkeypatch, legacy=legacy)
        monkeypatch.setattr(
            "pib.bootstrap.research_execution.DurableModelGateway", DurableModelGateway
        )
        start = sessions.value.start.model_copy(
            update={
                "agent_run_id": "c6:" + uuid4().hex,
                "idempotency_key": uuid4().hex,
                "limits": sessions.value.start.limits.model_copy(
                    update={"max_total_tokens": 2000000, "max_cost_usd": 10}
                ),
            }
        )
        sessions.value = sessions.value.model_copy(update={"start": start})
        execution.world_knowledge.assemble_continuity = AsyncMock(return_value=((), 0))
        # Aggregate programme is controlled here; Runtime reservations/receipts are real.
        # Full aggregate accounting is covered separately by the Dapr product suite.
        sessions.reserve = AsyncMock()
        sessions.settle = AsyncMock()
        execution.telemetry = SimpleNamespace(emit=lambda e: None)
        repo = PostgresRuntimeRepository(database, start.versions)
        intake = await execution.prepare_start(start)
        await repo.create(start, intake.conversation_id, intake.evidence, fixture.working_state)
        saved = await repo.get(start.principal, start.agent_run_id)
        await repo.checkpoint(
            saved.model_copy(
                update={
                    "snapshot": saved.snapshot.model_copy(
                        update={"status": RunStatus.RUNNING, "revision": 1}
                    )
                }
            ),
            0,
        )
        execution.operations = repo
        runtime = RuntimeService(
            repository=repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=SimpleNamespace(emit=lambda e: None),
        )
        assert (await runtime.advance(start.agent_run_id))["status"] == "RUNNING"
        saved = await repo.get(start.principal, start.agent_run_id)
        original = saved.working_state["correction_original"]
        # A fresh repository/Runtime uses exactly the retained launch and checkpoint.
        restarted = PostgresRuntimeRepository(database, start.versions)
        execution.operations = restarted
        runtime = RuntimeService(
            repository=restarted,
            execution=execution,
            authorization=execution.authorization,
            telemetry=SimpleNamespace(emit=lambda e: None),
        )
        assert (await runtime.advance(start.agent_run_id))["status"] == "COMPLETED"
        assert sessions.finished.disposition == "SUPPORTED"
        corrected = next((r, t, p) for r, t, p in model.calls if p.get("correction_feedback"))
        request, output_type, body = corrected
        assert ("correction_context" in body) is not legacy
        retained = await restarted.operation(
            start.principal, start.agent_run_id, request.operation_ref
        )
        assert retained.status.value == "SUCCEEDED"
        calls = len(model.calls)
        gateway = DurableModelGateway(
            provider=model,
            repository=restarted,
            principal=start.principal,
            agent_run_id=start.agent_run_id,
            conversation_id=saved.conversation_id,
            versions=start.versions,
            telemetry=SimpleNamespace(emit=lambda e: None),
        )
        # A terminal run must not redispatch even a succeeded operation.
        with pytest.raises(PortError, match="RUN_NOT_RUNNING"):
            await gateway.generate(request, output_type)
        assert len(model.calls) == calls
        final = await restarted.get(start.principal, start.agent_run_id)
        assert final.working_state["correction_original"] == original
        assert final.snapshot.versions == start.versions
        assert final.snapshot.usage.reserved_tokens == 0
        assert final.snapshot.usage.reserved_cost_usd == 0
        from pib.identity.models import Principal

        with pytest.raises(PortError):
            await restarted.get(Principal(user_id="foreign-correction-owner"), start.agent_run_id)
        assert json.loads(request.input_json) == body

    run(exercise())


@pytest.mark.parametrize("state", ["unclaimed", "succeeded", "ambiguous"])
def test_actual_capacity_gateway_refusal_never_relabels_paid_receipts(database, principal, state):
    class Provider:
        calls = 0

        async def generate(self, req, output_type):
            self.calls += 1
            if state == "ambiguous":
                raise TimeoutError()
            return ModelResponse(
                output={"verdict": "ACCEPT", "summary": "Scoped fixture"},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=20, output_tokens=20),
            )

    async def exercise():
        provider = Provider()
        repo, start, gateway = await prepared(database, principal, provider)
        if state == "succeeded":
            await gateway.generate(request(), ResearchReviewResponse)
        elif state == "ambiguous":
            with pytest.raises(PortError, match="MODEL_TIMEOUT"):
                await gateway.generate(request(), ResearchReviewResponse)
        before = await repo.operation(principal, start.agent_run_id, request().operation_ref)
        usage = (await repo.get(principal, start.agent_run_id)).snapshot.usage
        wrapped = _OptionalCorrectionModel(gateway, repo, principal, start.agent_run_id)
        oversized = request().model_copy(
            update={"input_json": json.dumps({"context": "x" * 50000})}
        )
        with pytest.raises(
            PortError,
            match="CORRECTION_CAPACITY_INPUT_BOUND"
            if state == "unclaimed"
            else "MODEL_INPUT_CAPACITY",
        ):
            await wrapped.generate(oversized, ResearchReviewResponse)
        assert (
            await repo.operation(principal, start.agent_run_id, request().operation_ref) == before
        )
        assert (await repo.get(principal, start.agent_run_id)).snapshot.usage == usage
        assert provider.calls == (0 if state == "unclaimed" else 1)
        if state == "ambiguous":
            assert usage.reserved_tokens > 0 and usage.reserved_cost_usd > 0

    run(exercise())
