"""Disposable PostgreSQL execution control, not live semantic-quality evidence."""

import asyncio
import os
import time
from datetime import datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import BaseModel

from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.core.errors import AuthorizationFailureDiagnostics, ControlError, ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision
from pib.model.guarded import RevalidatingModel
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.execution import RuntimeService, StepResult
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import CancelRequest, ResourceLimits, RunStatus, StartRequest
from tests.integration.test_postgres_runtime import DSN, evidence, run, versions
from tests.integration.test_postgres_runtime import database as database
from tests.integration.test_postgres_runtime import principal as principal

pytestmark = pytest.mark.skipif(not DSN, reason="Disposable PostgreSQL required")


class Answer(BaseModel):
    text: str


def unavailable(kind="TRANSIENT", phase=None):
    return PortError(
        ControlError(
            category=ErrorCategory.AUTHORIZATION_DENIED,
            code="PLATFORM_AUTHORIZATION_UNAVAILABLE",
            authorization=AuthorizationFailureDiagnostics(
                action="pii.context.read",
                stage="http",
                correlation_id="a" * 32,
                attempt=3,
                http_status=429,
                response_kind=kind,
            ),
        )
    )


class Clock(datetime):
    offset = 0

    @classmethod
    def now(cls, tz=None):
        return datetime.now(tz) + timedelta(seconds=cls.offset)


async def setup(database, principal, monkeypatch, failures=1):
    monkeypatch.setattr("pib.runtime.execution.datetime", Clock)
    monkeypatch.setattr("pib.runtime.policy.datetime", Clock)
    monkeypatch.setattr("pib.adapters.postgres.runtime.datetime", Clock)
    Clock.offset = 0
    version = versions().model_copy(update={"capability_versions": {"platform-iam": "v0.3"}})
    repo = PostgresRuntimeRepository(database, version)
    req = StartRequest(
        agent_run_id="iam-test:" + uuid4().hex,
        principal=principal,
        agent_definition="semantic-v0.4",
        idempotency_key="start",
        input={},
        versions=version,
        limits=ResourceLimits(max_model_calls=1, max_attempts=1, max_output_tokens=500),
    )
    await repo.create(req, "conversation:1", evidence(), {"preserved": "valid prior checkpoint"})
    state = {"checks": 0, "dispatches": 0, "failures": failures, "deny": False, "kind": "TRANSIENT"}

    async def check():
        state["checks"] += 1
        if state["deny"]:
            raise PortError(
                ControlError(
                    category=ErrorCategory.AUTHORIZATION_DENIED, code="SOURCE_OR_CONTEXT_REVOKED"
                )
            )
        if state.get("post_fail") and state["checks"] == 2:
            raise unavailable()
        if state["checks"] <= state["failures"]:
            raise unavailable(state["kind"])

    async def generate(request, output_type):
        state["dispatches"] += 1
        return ModelResponse(
            output={"text": "fixture"},
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=5, cost_usd=0.001),
        )

    audit = SimpleNamespace(emit=lambda event: None)
    gateway = DurableModelGateway(
        provider=RevalidatingModel(
            SimpleNamespace(generate=generate), check, preserve_receipt=True
        ),
        repository=repo,
        principal=principal,
        agent_run_id=req.agent_run_id,
        conversation_id="conversation:1",
        versions=version,
        telemetry=audit,
        input_token_price_usd=0.000001,
        output_token_price_usd=0.000001,
    )
    model_request = ModelRequest(
        operation_ref="operation:1",
        instructions="Return fixture",
        input_json="{}",
        prompt_version="fixture-v1",
        output_schema_version="fixture-v1",
        max_output_tokens=500,
    )

    class Execution:
        def step_identity(self, record):
            return "stable-step:1"

        async def step(self, record):
            await gateway.generate(model_request, Answer)
            return StepResult(
                working_state={**record.working_state, "done": True}, result_ref="fixture:result"
            )

    async def authorize(request):
        return AuthorizationDecision(allowed=True, policy_version="fixture", reason_code="fixture")

    service = RuntimeService(
        repository=repo,
        execution=Execution(),
        authorization=SimpleNamespace(authorize=authorize),
        telemetry=audit,
    )
    return repo, req, state, service, gateway, model_request


def test_restart_continues_exact_deferred_claim_at_inclusive_call_limit(
    database, principal, monkeypatch
):
    async def exercise():
        repo, req, state, service, gateway, model_request = await setup(
            database, principal, monkeypatch
        )
        assert await service.advance(req.agent_run_id) == {"status": "RECOVER"}
        before = await repo.get(principal, req.agent_run_id)
        assert before.snapshot.status == RunStatus.RUNNING
        assert before.working_state["preserved"] == "valid prior checkpoint"
        assert before.snapshot.usage.authority_waits == 1
        assert before.snapshot.usage.model_calls == before.snapshot.usage.attempts == 1
        assert before.snapshot.usage.reserved_cost_usd > 0 and state["dispatches"] == 0
        # An early worker wake performs no new provider/authority action.
        assert await service.advance(req.agent_run_id) == {"status": "RECOVER"}
        assert state["checks"] == 1
        # Recreate service/repository: state and allowance belong to PostgreSQL.
        service.repository = PostgresRuntimeRepository(database, req.versions)
        Clock.offset = 20
        assert (await service.advance(req.agent_run_id))["status"] == "COMPLETED"
        final = await repo.get(principal, req.agent_run_id)
        assert state["dispatches"] == 1
        assert final.snapshot.usage.model_calls == final.snapshot.usage.attempts == 1
        assert final.snapshot.usage.authority_waits == 1
        assert final.snapshot.usage.reserved_cost_usd == 0
        assert final.snapshot.usage.cost_usd == 0.001
        assert final.snapshot.dependency_wait is None
        assert await service.advance(req.agent_run_id) == {"status": RunStatus.COMPLETED}
        assert state["dispatches"] == 1

    run(exercise())


@pytest.mark.parametrize(
    "mode", ["denial", "unknown429", "quota", "cancel", "version", "exhaustion", "deadline"]
)
def test_wait_never_overrides_denial_or_terminal_fences(database, principal, monkeypatch, mode):
    async def exercise():
        repo, req, state, service, gateway, model_request = await setup(
            database, principal, monkeypatch, failures=20
        )
        if mode in {"unknown429", "quota"}:
            state["kind"] = "UNKNOWN" if mode == "unknown429" else "QUOTA"
        first = await service.advance(req.agent_run_id)
        if mode in {"unknown429", "quota"}:
            assert first == {"status": "FAILED"}
            assert state["dispatches"] == 0
            return
        before = await repo.get(principal, req.agent_run_id)
        held = before.snapshot.usage.reserved_cost_usd
        if mode == "cancel":
            await repo.cancel(
                CancelRequest(
                    principal=principal,
                    agent_run_id=req.agent_run_id,
                    idempotency_key="cancel",
                    expected_revision=before.snapshot.revision,
                )
            )
        elif mode == "denial":
            state["deny"] = True
        elif mode == "version":
            service.repository.deployed_versions = req.versions.model_copy(
                update={"runtime_configuration": "changed"}
            )
        elif mode == "deadline":
            Clock.offset = 301
        else:
            Clock.offset = 20
        if mode == "exhaustion":
            for offset in [20, 60, 130]:
                Clock.offset = offset
                result = await service.advance(req.agent_run_id)
        else:
            if mode != "deadline":
                Clock.offset = 20
            result = await service.advance(req.agent_run_id)
        assert result["status"] in {"FAILED", "CANCELLED"}
        final = await repo.get(principal, req.agent_run_id)
        assert final.snapshot.usage.authority_waits <= 3
        assert final.snapshot.usage.reserved_cost_usd <= held
        assert state["dispatches"] == 0
        assert final.snapshot.dependency_wait is None
        assert (await service.advance(req.agent_run_id))["status"] == result["status"]

    run(exercise())


def test_crash_after_atomic_deferral_does_not_reset_wait_allowance(
    database, principal, monkeypatch
):
    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)

        def crash(event):
            if event.name == "model.failure_diagnostics":
                raise RuntimeError("synthetic crash after durable deferral")

        gateway.telemetry = SimpleNamespace(emit=crash)
        with pytest.raises(RuntimeError):
            await service.advance(req.agent_run_id)
        saved = await repo.get(principal, req.agent_run_id)
        assert saved.snapshot.usage.authority_waits == 1
        assert saved.snapshot.dependency_wait is not None
        assert state["dispatches"] == 0
        gateway.telemetry = SimpleNamespace(emit=lambda event: None)
        service.repository = PostgresRuntimeRepository(database, req.versions)
        Clock.offset = 20
        assert (await service.advance(req.agent_run_id))["status"] == "COMPLETED"
        assert state["dispatches"] == 1

    run(exercise())


def test_duplicate_workers_cannot_duplicate_paid_dispatch(database, principal, monkeypatch):
    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)
        await asyncio.gather(service.advance(req.agent_run_id), service.advance(req.agent_run_id))
        assert state["dispatches"] == 0
        Clock.offset = 20
        await asyncio.gather(service.advance(req.agent_run_id), service.advance(req.agent_run_id))
        assert state["dispatches"] == 1
        saved = await repo.get(principal, req.agent_run_id)
        assert saved.snapshot.status == RunStatus.COMPLETED
        assert saved.snapshot.usage.model_calls == 1

    run(exercise())


@pytest.mark.skipif(
    os.environ.get("PIB_TEST_DAPR") != "1", reason="Actual Dapr explicitly required"
)
def test_dapr_timer_continues_deferred_operation(database, principal, monkeypatch):
    from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter

    repo, req, state, service, gateway, request = run(setup(database, principal, monkeypatch))
    adapter = DaprAgentRuntimeAdapter(service=service, deliveries=repo)
    adapter.start_worker()
    try:
        run(adapter._deliver(req.agent_run_id, "START", {}))
        deadline = time.monotonic() + 90
        saw_wait = False
        while time.monotonic() < deadline:
            saved = run(repo.get(principal, req.agent_run_id))
            saw_wait = saw_wait or saved.snapshot.dependency_wait is not None
            if saved.snapshot.status in {RunStatus.COMPLETED, RunStatus.FAILED}:
                break
            time.sleep(0.3)
        assert saw_wait
        assert saved.snapshot.status == RunStatus.COMPLETED
        assert state["dispatches"] == 1
        assert saved.snapshot.usage.authority_waits == 1
        assert saved.snapshot.usage.model_calls == 1
    finally:
        adapter.stop_worker()


def test_programme_wrapper_keeps_reservation_and_avoids_completion_event_until_dispatch(
    database, principal, monkeypatch
):
    from pib.bootstrap.research_execution import ResearchBudgetOperations
    from tests.unit.test_guarded_model_accounting import Sessions

    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)
        sessions = Sessions()

        async def gate():
            pass

        gateway.repository = ResearchBudgetOperations(
            repo,
            sessions,
            SimpleNamespace(
                start=SimpleNamespace(input={}), admission=SimpleNamespace(run_ref=req.agent_run_id)
            ),
            SimpleNamespace(check=gate),
        )
        assert (await service.advance(req.agent_run_id))["status"] == "RECOVER"
        assert sessions.reservations and not sessions.settlements and not sessions.events
        before = await repo.get(principal, req.agent_run_id)
        Clock.offset = 20
        assert (await service.advance(req.agent_run_id))["status"] == "COMPLETED"
        assert state["dispatches"] == 1
        assert sessions.settlements == {request.operation_ref: 0.001}
        assert len(sessions.reservations) == len(sessions.events) == 1
        assert (
            await repo.get(principal, req.agent_run_id)
        ).snapshot.usage.model_calls == before.snapshot.usage.model_calls

    run(exercise())


def test_deferred_claim_blocks_changed_fingerprint_identity_and_foreign_owner(
    database, principal, monkeypatch
):
    from pib.identity.models import Principal

    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)
        await service.advance(req.agent_run_id)
        retained = await repo.operation(principal, req.agent_run_id, request.operation_ref)
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repo.begin_operation(
                principal, retained.model_copy(update={"request_fingerprint": "changed"})
            )
        with pytest.raises(PortError, match="UNRESOLVED_EXTERNAL_OPERATION"):
            await repo.begin_operation(
                principal, retained.model_copy(update={"operation_ref": "different-operation"})
            )
        with pytest.raises(PortError):
            await repo.begin_operation(Principal(user_id="foreign-owner"), retained)
        Clock.offset = 301
        with pytest.raises(PortError, match="INVALID_DEFERRED_OPERATION"):
            await repo.begin_operation(principal, retained)
        assert state["dispatches"] == 0

    run(exercise())


def test_crash_before_deferral_commit_stays_ambiguous_not_replayed(
    database, principal, monkeypatch
):
    from pib.runtime.policy import fail

    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)
        original = repo.finish_operation

        async def unavailable_write(*args, **kwargs):
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "SYNTHETIC_WRITE_UNAVAILABLE")

        repo.finish_operation = unavailable_write
        assert (await service.advance(req.agent_run_id))["status"] == "RECOVER"
        repo.finish_operation = original
        assert (await service.advance(req.agent_run_id))["status"] == "FAILED"
        saved = await repo.operation(principal, req.agent_run_id, request.operation_ref)
        assert saved.status == "STARTED"
        assert state["dispatches"] == 0

    run(exercise())


def test_post_dispatch_iam_failure_preserves_charge_without_continuation(
    database, principal, monkeypatch
):
    async def exercise():
        repo, req, state, service, gateway, request = await setup(
            database, principal, monkeypatch, failures=0
        )
        state["post_fail"] = True
        assert (await service.advance(req.agent_run_id))["status"] == "FAILED"
        saved = await repo.get(principal, req.agent_run_id)
        assert saved.snapshot.error.model_execution.phase == "AFTER_RESPONSE"
        assert saved.snapshot.usage.cost_usd == 0.001
        assert state["dispatches"] == 1 and saved.snapshot.dependency_wait is None
        assert (await service.advance(req.agent_run_id))["status"] == "FAILED"
        assert state["dispatches"] == 1

    run(exercise())


@pytest.mark.parametrize("after_model_deferred", [False, True])
def test_due_wait_can_rearm_on_runtime_authority_outage(
    database, principal, monkeypatch, after_model_deferred
):
    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)
        original = service.authorization.authorize
        attempts = 0

        async def outage(request):
            nonlocal attempts
            attempts += 1
            if attempts <= 2:
                raise unavailable()
            return await original(request)

        if after_model_deferred:
            await service.advance(req.agent_run_id)
            Clock.offset = 20
            service.authorization.authorize = outage
        else:
            state["failures"] = 0
            service.authorization.authorize = outage
        assert (await service.advance(req.agent_run_id))["status"] == "RECOVER"
        first = await repo.get(principal, req.agent_run_id)
        Clock.offset = 60
        assert (await service.advance(req.agent_run_id))["status"] == "RECOVER"
        second = await repo.get(principal, req.agent_run_id)
        assert second.snapshot.authority_wait_deadline == first.snapshot.authority_wait_deadline
        assert second.snapshot.usage.authority_waits == first.snapshot.usage.authority_waits + 1
        Clock.offset = 140
        assert (await service.advance(req.agent_run_id))["status"] == "COMPLETED"
        assert state["dispatches"] == 1

    run(exercise())


def test_cancel_during_guard_preserves_proof_without_arming_wait(database, principal, monkeypatch):
    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)

        async def cancel_then_outage():
            saved = await repo.get(principal, req.agent_run_id)
            await repo.cancel(
                CancelRequest(
                    principal=principal,
                    agent_run_id=req.agent_run_id,
                    idempotency_key="cancel-race",
                    expected_revision=saved.snapshot.revision,
                )
            )
            raise unavailable()

        gateway.provider.check = cancel_then_outage
        assert (await service.advance(req.agent_run_id))["status"] == "CANCELLED"
        saved = await repo.get(principal, req.agent_run_id)
        op = await repo.operation(principal, req.agent_run_id, request.operation_ref)
        assert saved.snapshot.dependency_wait is None
        assert op.status == "DEFERRED" and op.error.model_execution.phase == "BEFORE_DISPATCH"
        assert state["dispatches"] == 0
        assert saved.snapshot.usage.reserved_cost_usd > 0

    run(exercise())


def test_ambiguous_started_receipt_cannot_gain_new_before_dispatch_proof(
    database, principal, monkeypatch
):
    from pib.runtime.policy import fail

    async def exercise():
        repo, req, state, service, gateway, request = await setup(database, principal, monkeypatch)
        original = repo.finish_operation

        async def unavailable_write(*args, **kwargs):
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "CRASH")

        repo.finish_operation = unavailable_write
        await service.advance(req.agent_run_id)
        repo.finish_operation = original

        async def context_outage(request):
            raise unavailable()

        service.authorization.authorize = context_outage
        assert (await service.advance(req.agent_run_id))["status"] == "FAILED"
        saved = await repo.operation(principal, req.agent_run_id, request.operation_ref)
        assert saved.status == "STARTED"
        assert state["dispatches"] == 0

    run(exercise())
