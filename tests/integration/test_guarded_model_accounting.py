"""Real PostgreSQL receipts and campaign reservations; synthetic model/IAM only."""

import asyncio
import os
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import ErrorCategory, ModelFailureDiagnostics, PortError, ProviderHTTPFailure
from pib.model.models import ModelUsage
from pib.runtime.execution import RuntimeService
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunSnapshot, RunStatus
from pib.runtime.policy import fail
from pib.runtime.records import AgentRunRecord
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.integration.test_research_storage import run
from tests.unit.test_guarded_model_accounting import Answer, build

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


@pytest.mark.parametrize(
    "case",
    [
        "before",
        "after",
        "unknown",
        "unknown_fee",
        "recovery",
        "deadline",
        "quota",
        "throttle",
        "incomplete",
    ],
)
def test_guarded_receipt_and_reservation_integrity_in_postgres(case):
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        db, owner = values[:2]
        provider_error = fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
        if case == "incomplete":
            provider_error = PortError(
                fail(
                    ErrorCategory.INVALID_STRUCTURED_OUTPUT, "provider_incomplete"
                ).error.model_copy(
                    update={
                        "diagnostics": ModelFailureDiagnostics(
                            operation_fingerprint="a" * 64,
                            model_fingerprint="b" * 64,
                            completion_status="incomplete",
                            incomplete_reason="max_output_tokens",
                            input_tokens=10,
                            output_tokens=100,
                            max_output_tokens=100,
                            latency_ms=1,
                        )
                    }
                )
            )
        if case in {"quota", "throttle"}:
            provider_error = PortError(
                fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_429").error.model_copy(
                    update={
                        "diagnostics": ModelFailureDiagnostics(
                            operation_fingerprint="a" * 64,
                            model_fingerprint="b" * 64,
                            completion_status="unknown",
                            max_output_tokens=100,
                            latency_ms=1,
                            financial_exposure="UNCONFIRMED",
                            http_failure=ProviderHTTPFailure(
                                status=429,
                                request_id="req_fixture123",
                                error_code="insufficient_quota"
                                if case == "quota"
                                else "rate_limit_exceeded",
                                recovery_condition="RESTORE_PROVIDER_CAPACITY"
                                if case == "quota"
                                else "WAIT_FOR_PROVIDER",
                            ),
                        )
                    }
                )
            )
        model, request, provider, _, _ = build(
            pre_fail=case == "before",
            post_fail=case in {"after", "unknown_fee", "recovery"},
            provider_error=provider_error
            if case in {"unknown", "quota", "throttle", "incomplete"}
            else None,
            usage=ModelUsage()
            if case == "unknown_fee"
            else ModelUsage(input_tokens=10, output_tokens=5, cost_usd=0.00003),
        )
        now = datetime.now(UTC)
        record = AgentRunRecord(
            snapshot=RunSnapshot(
                agent_run_id=launch.start.agent_run_id,
                status="RUNNING",
                revision=0,
                versions=launch.start.versions,
                usage={},
            ),
            principal=owner,
            conversation_id="synthetic-accounting",
            limits=launch.start.limits,
            agent_definition=launch.start.agent_definition,
            working_state={},
            created_at=now,
            updated_at=now,
        )
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,record,"
                "workflow_id) VALUES(%s,%s,%s,0,'RUNNING',%s,%s)",
                (
                    launch.start.agent_run_id,
                    owner_scope(owner),
                    record.conversation_id,
                    Jsonb(record.model_dump(mode="json")),
                    "fixture:" + launch.admission.run_ref,
                ),
            )
        operations = PostgresRuntimeRepository(db, launch.start.versions)
        real_settle = sessions.settle
        interrupted = False

        async def settle(*args):
            nonlocal interrupted
            if case == "recovery" and not interrupted:
                interrupted = True
                raise RuntimeError("synthetic accounting interruption after durable receipt")
            await real_settle(*args)

        sessions.settle = settle
        budget = ResearchBudgetOperations(operations, sessions, launch, model.repository.gate)
        gateway = DurableModelGateway(
            provider=model.provider,
            repository=budget,
            principal=owner,
            agent_run_id=launch.start.agent_run_id,
            conversation_id=record.conversation_id,
            versions=launch.start.versions,
            telemetry=model.telemetry,
            input_token_price_usd=launch.program.input_token_price_usd,
            output_token_price_usd=launch.program.output_token_price_usd,
        )
        if case == "deadline":

            async def delayed(*args):
                await asyncio.sleep(1)
                return provider.generate.return_value

            provider.generate.side_effect = delayed
            gateway.timeout_seconds = 0.001
        if case == "recovery":
            with pytest.raises(RuntimeError, match="synthetic accounting"):
                await gateway.generate(request, Answer)
        for _ in range(2):
            with pytest.raises(PortError):
                await gateway.generate(request, Answer)
        assert provider.generate.await_count == (0 if case == "before" else 1)
        financial = await sessions.financial_status(owner, launch.admission.run_ref)
        current = await operations.get(owner, launch.start.agent_run_id)
        assert financial.operation_count == 1
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                    (launch.start.agent_run_id, request.operation_ref),
                )
            ).fetchone()
        assert row["record"]["result"] is None
        assert "private fixture output" not in str(row["record"])
        if case in {"quota", "throttle"}:
            assert (
                row["record"]["error"]["diagnostics"]["http_failure"]["request_id"]
                == "req_fixture123"
            )
            assert row["record"]["error"]["diagnostics"]["http_failure"]["recovery_condition"] == (
                "RESTORE_PROVIDER_CAPACITY" if case == "quota" else "WAIT_FOR_PROVIDER"
            )
        if case in {"unknown", "unknown_fee", "deadline", "quota", "throttle", "incomplete"}:
            assert financial.unresolved_operation_count == 1
            assert financial.unresolved_cost_usd > 0
            assert current.snapshot.usage.reserved_cost_usd == financial.unresolved_cost_usd
            with pytest.raises(PortError, match="UNRESOLVED_EXTERNAL_OPERATION"):
                await gateway.generate(
                    request.model_copy(update={"operation_ref": "new-id"}), Answer
                )
            assert provider.generate.await_count == 1
        else:
            assert financial.unresolved_operation_count == 0
            assert financial.actual_cost_usd == (0 if case == "before" else 0.00003)
            assert current.snapshot.usage.reserved_cost_usd == 0
            assert current.snapshot.usage.cost_usd == financial.actual_cost_usd
        assert not financial.all_operations_succeeded  # No publication/retest approval fabricated.
        if case == "incomplete":
            # Persist a terminal parent, then simulate a fresh worker/repository after
            # process replacement. Diagnostic token counts are not settlement authority.
            assert row["record"]["error"]["model_execution"]["cost_usd"] is None
            assert row["record"]["error"]["diagnostics"]["output_tokens"] == 100
            # The negative new-id admission above reserves before Runtime refuses;
            # preserve that conservative obligation too in the restart witness.
            financial_before_restart = await sessions.financial_status(
                owner, launch.admission.run_ref
            )
            terminal = current.model_copy(
                update={
                    "snapshot": current.snapshot.model_copy(
                        update={"status": RunStatus.FAILED, "error": provider_error.error}
                    )
                }
            )
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.runs SET status='FAILED',record=%s WHERE run_id=%s",
                    (Jsonb(terminal.model_dump(mode="json")), launch.start.agent_run_id),
                )
            restarted = PostgresRuntimeRepository(db, launch.start.versions)
            for _ in range(2):
                assert await RuntimeService._advance(
                    SimpleNamespace(repository=restarted), launch.start.agent_run_id
                ) == {"status": "FAILED"}
            after = await restarted.get(owner, launch.start.agent_run_id)
            assert after.snapshot.usage == current.snapshot.usage
            assert (
                await sessions.financial_status(owner, launch.admission.run_ref)
                == financial_before_restart
            )
            async with db.transaction() as cx:
                retained = await (
                    await cx.execute(
                        "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                        (launch.start.agent_run_id, request.operation_ref),
                    )
                ).fetchone()
            assert retained == row
            assert provider.generate.await_count == 1

    run(exercise())
