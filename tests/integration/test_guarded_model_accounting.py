"""Real PostgreSQL receipts and campaign reservations; synthetic model/IAM only."""

import asyncio
import os
from datetime import UTC, datetime

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import ErrorCategory, PortError
from pib.model.models import ModelUsage
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fail
from pib.runtime.records import AgentRunRecord
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.integration.test_research_storage import run
from tests.unit.test_guarded_model_accounting import Answer, build

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="disposable PostgreSQL required"
)


@pytest.mark.parametrize(
    "case", ["before", "after", "unknown", "unknown_fee", "recovery", "deadline"]
)
def test_guarded_receipt_and_reservation_integrity_in_postgres(case):
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        db, owner = values[:2]
        model, request, provider, _, _ = build(
            pre_fail=case == "before",
            post_fail=case in {"after", "unknown_fee", "recovery"},
            provider_error=fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
            if case == "unknown"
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
        if case in {"unknown", "unknown_fee", "deadline"}:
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

    run(exercise())
