"""Actual receipt/settlement evidence for explicit failed-run retest admission."""

import os
from datetime import UTC, datetime

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import Principal
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fingerprint
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from tests.integration.test_integrated_research_storage import integrated_fixture, program
from tests.integration.test_research_storage import run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="PIB_TEST_POSTGRES_DSN required"
)


@pytest.mark.parametrize(
    "case",
    [
        "settled",
        "unknown",
        "known_unsettled",
        "fingerprint",
        "extra_reservation",
        "overrun",
        "float_storage",
        "wrong_fee",
        "tiny_overrun",
        "extra_program",
    ],
)
def test_financial_proof_requires_exact_successful_settled_receipts(case):
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        db, owner, _, _, _, admission, *_ = values
        now = datetime.now(UTC)
        record = AgentRunRecord(
            snapshot=RunSnapshot(
                agent_run_id=admission.runtime_run_ref,
                status="FAILED",
                revision=0,
                versions=launch.start.versions,
                usage={},
                error=ControlError(
                    category=ErrorCategory.INVALID_STRUCTURED_OUTPUT, code="RESEARCH_OUTPUT_INVALID"
                ),
            ),
            principal=owner,
            conversation_id="fixture-financial-proof",
            agent_definition=launch.start.agent_definition,
            limits=launch.start.limits,
            working_state={},
            created_at=now,
            updated_at=now,
        )
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,record,"
                "workflow_id) VALUES(%s,%s,%s,0,'FAILED',%s,%s)",
                (
                    admission.runtime_run_ref,
                    owner_scope(owner),
                    record.conversation_id,
                    Jsonb(record.model_dump(mode="json")),
                    "financial-proof:" + admission.run_ref,
                ),
            )
        operation_ref = "financial-proof:model"
        digest = fingerprint({"fixture": "financial-proof"})
        await sessions.reserve(
            owner, launch, operation_ref, 1 if case == "tiny_overrun" else 0.1, digest
        )
        cost = (
            1
            if case == "overrun"
            else 1.0000000000000002
            if case == "tiny_overrun"
            else 0.0060799999999999995
            if case == "float_storage"
            else 0.02
        )
        operation = RuntimeOperationRecord(
            agent_run_id=admission.runtime_run_ref,
            operation_ref=operation_ref,
            kind="MODEL",
            request_fingerprint=fingerprint({"wrong": "identity"})
            if case == "fingerprint"
            else digest,
            status="FAILED" if case == "unknown" else "SUCCEEDED",
            result=None if case == "unknown" else {"synthetic": "receipt"},
            usage={} if case == "unknown" else {"cost_usd": cost},
        )
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.operations VALUES(%s,%s,%s,%s)",
                (
                    operation.agent_run_id,
                    operation.operation_ref,
                    operation.request_fingerprint,
                    Jsonb(operation.model_dump(mode="json")),
                ),
            )
        if case in {"overrun", "tiny_overrun"}:
            with pytest.raises(PortError, match="RESEARCH_TARIFF_EXCEEDED"):
                await sessions.settle(owner, launch, operation_ref, cost)
        elif case not in {"unknown", "known_unsettled"}:
            await sessions.settle(
                owner, launch, operation_ref, 0.020001 if case == "wrong_fee" else cost
            )
        if case == "extra_reservation":
            await sessions.reserve(
                owner, launch, "financial-proof:unresolved", 0.2, "extra-fixture"
            )
        if case == "extra_program":
            other = program()
            async with db.transaction() as cx:
                await cx.execute(
                    "INSERT INTO pii.research_programs(program_ref,fingerprint,body) "
                    "VALUES(%s,%s,%s)",
                    (
                        other.program_ref,
                        fingerprint(other.model_dump(mode="json")),
                        Jsonb(other.model_dump(mode="json")),
                    ),
                )
                await cx.execute(
                    "INSERT INTO pii.research_budget_operations(program_ref,owner_scope,run_ref,"
                    "operation_ref,fingerprint,reserved_usd) VALUES(%s,%s,%s,%s,%s,0.2)",
                    (
                        other.program_ref,
                        owner_scope(owner),
                        admission.run_ref,
                        "foreign-program-fixture",
                        "foreign-fixture",
                    ),
                )
        financial = await sessions.financial_status(owner, admission.run_ref)
        assert financial.operation_count == 1
        assert financial.exact_settlement_complete is (case in {"settled", "float_storage"})
        if case == "unknown":
            assert not financial.all_operations_succeeded
            assert financial.unresolved_cost_usd == 0.1
            assert financial.unsettled_operation_count == 1
            assert financial.actual_cost_usd == 0
        elif case == "known_unsettled":
            assert financial.unresolved_cost_usd == 0.1
            assert financial.unsettled_operation_count == 1
            assert financial.actual_cost_usd == 0
        elif case in {"extra_reservation", "extra_program"}:
            assert financial.unresolved_cost_usd == 0.2
        elif case == "float_storage":
            assert financial.actual_cost_usd == 0.00608
        elif case == "tiny_overrun":
            assert financial.actual_cost_usd == 1
        elif case == "wrong_fee":
            assert financial.actual_cost_usd == 0.020001
        else:
            assert financial.actual_cost_usd == cost
        with pytest.raises(PortError, match="RESEARCH_FINANCE_UNAVAILABLE"):
            await sessions.financial_status(Principal(user_id="foreign-fixture"), admission.run_ref)
        async with db.transaction() as cx:
            retained = await (
                await cx.execute(
                    "SELECT record->'snapshot'->>'status' AS status FROM pii.runs WHERE run_id=%s",
                    (admission.runtime_run_ref,),
                )
            ).fetchone()
            assert retained["status"] == "FAILED"

    run(exercise())
