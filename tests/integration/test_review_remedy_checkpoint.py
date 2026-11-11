"""Actual PostgreSQL/Runtime and model receipts, synthetic semantic/financial ports."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.runtime.execution import RuntimeService
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunStatus
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from tests.integration.test_postgres_runtime import DSN, run
from tests.integration.test_postgres_runtime import database as database
from tests.review_remedy_support import remedy_fixture

pytestmark = pytest.mark.skipif(not DSN, reason="isolated PostgreSQL required")


async def persisted_remedy(database, monkeypatch, *, missing):
    execution, _, sessions, model, tools = await remedy_fixture(monkeypatch, missing=missing)
    launch = sessions.value
    # Sufficient synthetic request capacity for the real byte-bound gateway.
    # This changes no application default or funded programme.
    launch = launch.model_copy(
        update={
            "program": launch.program.model_copy(
                update={
                    "limits": launch.program.limits.model_copy(update={"max_total_tokens": 500000}),
                }
            )
        }
    )
    root = research_versions(launch.program)
    start = launch.start.model_copy(update={"versions": root, "limits": launch.program.limits})
    sessions.value = launch.model_copy(update={"start": start})
    # Real gateway/per-run receipts and reservations; no programme ledger or
    # provider involved. This fixture does not establish #169 affordability.
    sessions.reserve = AsyncMock()
    sessions.settle = AsyncMock()
    original_event = sessions.event

    async def event(principal, run_ref, value):
        retained = await sessions.recorded_event(principal, run_ref, value.event_ref)
        return retained if retained is not None else await original_event(principal, run_ref, value)

    sessions.event = event  # Mirror the production event store's immutable identity.
    execution.telemetry = SimpleNamespace(emit=lambda event: None)
    monkeypatch.setattr("pib.bootstrap.research_execution.DurableModelGateway", DurableModelGateway)
    original_generate = model.generate

    async def generate(request, output_type):
        response = await original_generate(request, output_type)
        return response.model_copy(update={"provider": "fixture", "model": "fixture"})

    model.generate = generate
    intake = await execution.prepare_start(start)
    repo = PostgresRuntimeRepository(database, root)
    await repo.create(
        start,
        intake.conversation_id,
        intake.evidence,
        {
            **intake.working_state,
            "observation_refs": [o.observation_ref for o in sessions.sources],
        },
    )
    return execution, sessions, model, tools, start, repo


def test_crash_after_review_before_route_checkpoint_reuses_exact_receipts(database, monkeypatch):
    async def exercise():
        execution, sessions, model, tools, start, repo = await persisted_remedy(
            database,
            monkeypatch,
            missing=True,
        )
        execution.operations = repo

        class Interrupted:
            step_identity = execution.step_identity

            async def step(self, record):
                result = await execution.step(record)
                assert result.working_state["review_remedy"]
                # Receipts exist; the route checkpoint is not yet committed.
                raise asyncio.CancelledError()

        runtime = RuntimeService(
            repository=repo,
            execution=Interrupted(),
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        with pytest.raises(asyncio.CancelledError):
            await runtime.advance(start.agent_run_id)
        interrupted = await repo.get(start.principal, start.agent_run_id)
        assert "review_remedy" not in interrupted.working_state
        assert interrupted.snapshot.usage.model_calls == 3
        calls = len(model.calls)
        receipts = [
            await repo.operation(start.principal, start.agent_run_id, r.operation_ref)
            for r in model.calls
        ]
        current = PostgresRuntimeRepository(database, start.versions)
        execution.operations = current
        runtime = RuntimeService(
            repository=current,
            execution=execution,
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        outcome = await runtime.advance(start.agent_run_id)
        assert outcome["status"] == "RUNNING", (
            await current.get(start.principal, start.agent_run_id)
        ).snapshot.error
        assert len(model.calls) == calls
        checkpoint = await current.get(start.principal, start.agent_run_id)
        assert checkpoint.snapshot.usage == interrupted.snapshot.usage
        assert (
            checkpoint.working_state["review_remedy"]["decision"]["route"]
            == "ACQUISITION_CANDIDATE"
        )
        for request, receipt in zip(model.calls, receipts, strict=True):
            assert (
                await current.operation(start.principal, start.agent_run_id, request.operation_ref)
                == receipt
            )
        assert (await runtime.advance(start.agent_run_id))["status"] == "COMPLETED"
        assert sessions.finished.disposition == "WITHHELD" and not tools

    run(exercise())


@pytest.mark.parametrize(
    "pending", [None, "tokens", "cost", "zero_cost_tool", "tool_before_classification"]
)
def test_inert_route_finishes_inside_last_admitted_step(database, monkeypatch, pending):
    async def exercise():
        execution, sessions, model, tools, start, repo = await persisted_remedy(
            database,
            monkeypatch,
            missing=True,
        )
        record = await repo.get(start.principal, start.agent_run_id)
        # Reserve all but the final allowed step in the synthetic run. The
        # Runtime owns admission of that last step, exactly as in normal use.
        await repo.checkpoint(
            record.model_copy(
                update={
                    "snapshot": record.snapshot.model_copy(
                        update={
                            "revision": record.snapshot.revision + 1,
                            "usage": record.snapshot.usage.model_copy(
                                update={"steps": record.limits.max_steps - 1}
                            ),
                        }
                    )
                }
            ),
            record.snapshot.revision,
        )
        execution.operations = repo
        original_event = sessions.event
        injected = []
        settled = []

        async def event(principal, run_ref, value):
            # Inject through the actual ledger before or after classification's
            # counter snapshot; neither path may finalize uncertain work.
            boundary = (
                "evaluation.completed"
                if pending == "tool_before_classification"
                else "research.remedy.classified"
            )
            if pending and value.kind == boundary and not injected:
                settled.extend(
                    [
                        (
                            request.operation_ref,
                            await repo.operation(
                                start.principal,
                                start.agent_run_id,
                                request.operation_ref,
                            ),
                        )
                        for request in model.calls
                    ]
                )
                assert settled and all(
                    receipt.status == OperationStatus.SUCCEEDED for _, receipt in settled
                )
                operation = RuntimeOperationRecord(
                    agent_run_id=start.agent_run_id,
                    operation_ref="last-step:pending:" + pending,
                    kind=OperationKind.TOOL if "tool" in pending else OperationKind.MODEL,
                    status=OperationStatus.STARTED,
                    request_fingerprint="synthetic-last-step-unknown",
                    attribution={
                        "token_reservation": 128 if pending == "tokens" else 0,
                        "cost_reservation": 0.01 if pending == "cost" else 0,
                    },
                )
                injected.append(await repo.begin_operation(start.principal, operation))
            return await original_event(principal, run_ref, value)

        sessions.event = event
        runtime = RuntimeService(
            repository=repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        result = await runtime.advance(start.agent_run_id)
        final = await repo.get(start.principal, start.agent_run_id)
        if pending:
            assert result["status"] == "FAILED"
            assert final.snapshot.error.code == "RESEARCH_REMEDY_CLOSURE_UNSAFE"
            assert sessions.finished is None
            assert (
                await repo.operation(start.principal, start.agent_run_id, injected[0].operation_ref)
                == injected[0]
            )
            assert final.snapshot.usage.reserved_tokens == (128 if pending == "tokens" else 0)
            assert final.snapshot.usage.reserved_cost_usd == (0.01 if pending == "cost" else 0)
            for operation_ref, receipt in settled:
                assert (
                    await repo.operation(start.principal, start.agent_run_id, operation_ref)
                    == receipt
                )
            assert any(
                e.kind == "evaluation.completed" and e.data["disposition"] == "WITHHELD"
                for e in sessions.events
            )
        else:
            assert result["status"] == "COMPLETED", final.snapshot.error
            assert sessions.finished.disposition == "WITHHELD"
            assert (
                final.working_state["review_remedy"]["decision"]["route"] == "ACQUISITION_CANDIDATE"
            )
        assert final.snapshot.usage.steps == final.limits.max_steps
        assert not tools and model.reviews == 1

    run(exercise())


@pytest.mark.parametrize("missing", [False, True])
def test_remedy_checkpoint_survives_cold_repository_reload(database, monkeypatch, missing):
    async def exercise():
        execution, sessions, model, tools, start, repo = await persisted_remedy(
            database,
            monkeypatch,
            missing=missing,
        )
        execution.operations = repo
        runtime = RuntimeService(
            repository=repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        assert (await runtime.advance(start.agent_run_id))["status"] == "RUNNING"
        checkpoint = await repo.get(start.principal, start.agent_run_id)
        assert checkpoint.working_state["review_remedy"]["decision"]["route"] == (
            "ACQUISITION_CANDIDATE" if missing else "RETAINED_ONLY"
        )
        original = checkpoint.working_state["review_remedy"]
        before_calls = len(model.calls)
        first_receipts = [
            await repo.operation(start.principal, start.agent_run_id, r.operation_ref)
            for r in model.calls
        ]
        assert all(r and r.status == OperationStatus.SUCCEEDED for r in first_receipts)
        # New repository instance reads the actual persisted route/counters.
        current = PostgresRuntimeRepository(database, start.versions)
        execution.operations = current
        runtime = RuntimeService(
            repository=current,
            execution=execution,
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        outcome = await runtime.advance(start.agent_run_id)
        final = await current.get(start.principal, start.agent_run_id)
        assert outcome["status"] == "COMPLETED", final.snapshot.error
        assert sessions.finished.disposition == ("WITHHELD" if missing else "QUALIFIED")
        assert final.working_state["review_remedy"] == original
        assert len(model.calls) == before_calls + (0 if missing else 2)
        assert not tools and final.snapshot.usage.tool_calls == 0
        assert final.snapshot.usage.reserved_tokens == 0
        assert final.snapshot.usage.reserved_cost_usd == 0
        assert final.snapshot.usage.model_calls == (3 if missing else 5)
        for request, prior in zip(model.calls[:before_calls], first_receipts, strict=True):
            assert (
                await current.operation(start.principal, start.agent_run_id, request.operation_ref)
                == prior
            )
        with pytest.raises(PortError):
            await current.get(Principal(user_id="foreign-owner"), start.agent_run_id)
        await runtime.advance(start.agent_run_id)
        assert len(model.calls) == before_calls + (0 if missing else 2)

    run(exercise())


@pytest.mark.parametrize("kind", ["started", "succeeded", "zero_cost_tool"])
def test_inert_checkpoint_cannot_discard_a_fresh_operation_receipt(database, monkeypatch, kind):
    async def exercise():
        execution, sessions, model, tools, start, repo = await persisted_remedy(
            database,
            monkeypatch,
            missing=True,
        )
        execution.operations = repo
        runtime = RuntimeService(
            repository=repo,
            execution=execution,
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        assert (await runtime.advance(start.agent_run_id))["status"] == "RUNNING"
        record = await repo.get(start.principal, start.agent_run_id)
        operation = RuntimeOperationRecord(
            agent_run_id=start.agent_run_id,
            operation_ref=(
                "tool:synthetic-zero-cost"
                if kind == "zero_cost_tool"
                else "research:1:" + execution.step_identity(record) + ":propose"
            ),
            kind=OperationKind.TOOL if kind == "zero_cost_tool" else OperationKind.MODEL,
            status=OperationStatus.STARTED,
            request_fingerprint="synthetic-interrupted-operation",
        )
        claimed = await repo.begin_operation(start.principal, operation)
        if kind == "succeeded":
            await repo.finish_operation(
                start.principal,
                claimed.model_copy(
                    update={
                        "status": OperationStatus.SUCCEEDED,
                        "result": {"synthetic": "retained"},
                    }
                ),
            )
        receipt = await repo.operation(start.principal, start.agent_run_id, operation.operation_ref)
        calls = len(model.calls)
        current = PostgresRuntimeRepository(database, start.versions)
        execution.operations = current
        runtime = RuntimeService(
            repository=current,
            execution=execution,
            authorization=execution.authorization,
            telemetry=execution.telemetry,
        )
        outcome = await runtime.advance(start.agent_run_id)
        final = await current.get(start.principal, start.agent_run_id)
        assert outcome["status"] == RunStatus.FAILED.value
        assert final.snapshot.error.code == "RESEARCH_REMEDY_CLOSURE_UNSAFE"
        assert (
            await current.operation(start.principal, start.agent_run_id, operation.operation_ref)
            == receipt
        )
        assert sessions.finished is None and len(model.calls) == calls and not tools

    run(exercise())
