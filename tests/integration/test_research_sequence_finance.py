"""Real programme and Runtime accounting, synthetic provider and TEST authority."""

import asyncio
import os
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.research import ResearchOperationGate
from pib.application.research_sequence import ResearchSequence
from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import ErrorCategory, PortError
from pib.model.capacity import OutputCapacityPolicy
from pib.model.models import ModelResponse, ModelUsage
from pib.model.reservation import quote_model_request
from pib.runtime.feasibility import sequence_scope
from pib.runtime.model import DurableModelGateway
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord
from tests.integration.test_integrated_research_storage import integrated_fixture, program
from tests.integration.test_research_storage import RetentionPolicy, run
from tests.unit.test_research_sequence import Output, request

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


async def financed(*, tokens=500000, consumed=0):
    approved = program()
    approved = approved.model_copy(
        update={
            "limits": approved.limits.model_copy(
                update={
                    "max_total_tokens": tokens,
                    "output_capacity_policy": OutputCapacityPolicy(),
                }
            )
        }
    )
    values, sessions, launch, *_ = await integrated_fixture(approved)
    db, owner = values[:2]
    now = datetime.now(UTC)
    record = AgentRunRecord(
        snapshot=RunSnapshot(
            agent_run_id=launch.start.agent_run_id,
            status="RUNNING",
            revision=0,
            versions=launch.start.versions,
            usage={"input_tokens": consumed},
        ),
        principal=owner,
        conversation_id="sequence-fixture:" + uuid4().hex,
        agent_definition=launch.start.agent_definition,
        limits=launch.start.limits,
        working_state={},
        created_at=now,
        updated_at=now,
    )
    async with db.transaction() as cx:
        await cx.execute(
            "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,"
            "revision,status,record,workflow_id) "
            "VALUES(%s,%s,%s,0,'RUNNING',%s,%s)",
            (
                record.snapshot.agent_run_id,
                owner_scope(owner),
                record.conversation_id,
                Jsonb(record.model_dump(mode="json")),
                "sequence-fixture:" + uuid4().hex,
            ),
        )
    repository = PostgresRuntimeRepository(db, launch.start.versions)
    policy = RetentionPolicy()
    gate = ResearchOperationGate(
        sessions.artifacts, policy, owner, launch.admission.run_ref, launch.start.agent_run_id
    )
    budget = ResearchSequence(
        {"general": 2},
        launch.start.limits.output_capacity_policy,
        provider=launch.start.versions.model_provider,
        input_price=launch.program.input_token_price_usd,
        output_price=launch.program.output_token_price_usd,
        scope=sequence_scope(
            owner,
            launch.start.agent_run_id,
            launch.start.limits,
            launch.start.versions.model_dump(mode="json"),
        ),
        funding=fingerprint(launch.program.model_dump(mode="json")),
        context="synthetic-context",
    )
    calls = []

    class Provider:
        async def generate(self, req, output_type):
            calls.append(req)
            return ModelResponse(
                output={"value": "corrected"},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=20, output_tokens=10),
            )

    async def admission(req, output_type):
        if await repository.operation(owner, launch.start.agent_run_id, req.operation_ref):
            return None
        return budget.demand(req, output_type)

    gateway = DurableModelGateway(
        provider=Provider(),
        repository=ResearchBudgetOperations(repository, sessions, launch, gate),
        principal=owner,
        agent_run_id=launch.start.agent_run_id,
        conversation_id=record.conversation_id,
        versions=launch.start.versions,
        telemetry=SimpleNamespace(emit=lambda _: None),
        output_capacity_policy=launch.start.limits.output_capacity_policy,
        input_token_price_usd=launch.program.input_token_price_usd,
        output_token_price_usd=launch.program.output_token_price_usd,
        admission_check=admission,
    )
    return db, owner, sessions, launch, repository, gate, budget, gateway, calls


def test_affordable_pair_reserves_only_current_work_then_exact_replays_after_other_spend():
    async def exercise():
        db, owner, sessions, launch, repo, _, budget, gateway, calls = await financed()
        model = budget.wrap(gateway)
        first = await model.generate(request(), Output)
        await model.generate(request("review"), Output)
        assert len(calls) == 2
        receipt = await repo.operation(owner, launch.start.agent_run_id, "correction")
        prepared = launch.start.limits.output_capacity_policy.prepare(request(), Output)
        quote = quote_model_request(
            prepared,
            Output,
            launch.start.versions.model_provider,
            launch.program.input_token_price_usd,
            launch.program.output_token_price_usd,
        )
        assert receipt.attribution["token_reservation"] == quote.tokens
        assert receipt.attribution["cost_reservation"] == quote.cost_usd
        assert receipt.attribution["remaining_sequence"]["tail_tokens"] > 0
        assert not (await repo.get(owner, launch.start.agent_run_id)).snapshot.usage.reserved_tokens
        # A separate actual reservation consumes programme headroom. No tail was held.
        await sessions.reserve(owner, launch, "other-work", 7.8, "synthetic-other-request")
        await sessions.settle(owner, launch, "other-work", 7.8)
        assert await gateway.generate(request(), Output) == first
        assert len(calls) == 2
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") == receipt
        status = await sessions.financial_status(owner, launch.admission.run_ref)
        assert status.actual_cost_usd >= 7.8
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT reserved_usd,actual_usd FROM pii.research_budget_operations "
                    "WHERE run_ref=%s",
                    (launch.admission.run_ref,),
                )
            ).fetchall()
        assert len(rows) == 3  # Two real operations and the explicit other reservation; no escrow.

    run(exercise())


def test_current_request_fits_but_atomic_runtime_tail_check_refuses_without_dispatch():
    async def exercise():
        _, owner, sessions, launch, repo, _, _, gateway, calls = await financed(consumed=470000)
        with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
            await gateway.generate(request(), Output)
        assert not calls
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") is None
        # Programme reserve precedes Runtime claim. Retain the exact orphan reservation.
        before = await sessions.financial_status(owner, launch.admission.run_ref)
        assert before.unresolved_operation_count == 1
        with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
            await gateway.generate(request(), Output)
        assert await sessions.financial_status(owner, launch.admission.run_ref) == before

    run(exercise())


def test_atomic_programme_tail_check_sees_concurrent_spender_before_claim():
    async def exercise():
        _, owner, sessions, launch, repo, _, _, gateway, calls = await financed()
        # There is enough USD for this concrete request, but not its full tail.
        await sessions.reserve(owner, launch, "intervening-spender", 7.97, "other-request")
        await sessions.settle(owner, launch, "intervening-spender", 7.97)
        with pytest.raises(PortError, match="RESEARCH_PROJECT_BUDGET_LIMIT"):
            await gateway.generate(request(), Output)
        assert not calls
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") is None
        assert (
            await sessions.financial_status(owner, launch.admission.run_ref)
        ).operation_count == 0

    run(exercise())


def test_receipt_before_programme_settlement_recovers_without_second_provider_call(monkeypatch):
    async def exercise():
        _, owner, sessions, launch, repo, _, _, gateway, calls = await financed()
        original = sessions.settle

        async def crash(*args):
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "SYNTHETIC_CRASH_AFTER_RECEIPT")

        monkeypatch.setattr(sessions, "settle", crash)
        with pytest.raises(PortError, match="SYNTHETIC_CRASH_AFTER_RECEIPT"):
            await gateway.generate(request(), Output)
        receipt = await repo.operation(owner, launch.start.agent_run_id, "correction")
        assert receipt.status == "SUCCEEDED" and len(calls) == 1
        monkeypatch.setattr(sessions, "settle", original)
        await gateway.generate(request(), Output)
        assert len(calls) == 1
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") == receipt
        assert (
            await sessions.financial_status(owner, launch.admission.run_ref)
        ).exact_settlement_complete

    run(exercise())


def test_crash_after_runtime_claim_retains_ambiguous_operation_and_reservations(monkeypatch):
    async def exercise():
        _, owner, sessions, launch, repo, _, _, gateway, calls = await financed()
        original = repo.begin_operation

        async def interrupted(principal, operation):
            await original(principal, operation)
            raise asyncio.CancelledError()

        monkeypatch.setattr(repo, "begin_operation", interrupted)
        with pytest.raises(asyncio.CancelledError):
            await gateway.generate(request(), Output)
        receipt = await repo.operation(owner, launch.start.agent_run_id, "correction")
        assert receipt.status == "STARTED" and not calls
        before = await repo.get(owner, launch.start.agent_run_id)
        monkeypatch.setattr(repo, "begin_operation", original)
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await gateway.generate(request(), Output)
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") == receipt
        assert (
            await repo.get(owner, launch.start.agent_run_id)
        ).snapshot.usage == before.snapshot.usage
        assert (
            await sessions.financial_status(owner, launch.admission.run_ref)
        ).unresolved_operation_count == 1

    run(exercise())


def test_revoked_authority_refuses_before_any_programme_reservation():
    async def exercise():
        _, owner, sessions, launch, repo, gate, _, gateway, calls = await financed()
        gate.authorization.allowed = False
        with pytest.raises(PortError):
            await gateway.generate(request(), Output)
        assert not calls
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") is None
        assert (
            await sessions.financial_status(owner, launch.admission.run_ref)
        ).unresolved_operation_count == 0

    run(exercise())


def test_unknown_charge_retains_failed_receipt_and_never_free_retries():
    from pib.model.execution import execution_failure

    async def exercise():
        _, owner, sessions, launch, repo, _, _, gateway, calls = await financed()

        class UnknownProvider:
            async def generate(self, req, output_type):
                calls.append(req)
                raise execution_failure(
                    fail(ErrorCategory.TIMEOUT, "MODEL_TIMEOUT"), req, "DISPATCH"
                )

        gateway.provider = UnknownProvider()
        with pytest.raises(PortError, match="MODEL_TIMEOUT"):
            await gateway.generate(request(), Output)
        receipt = await repo.operation(owner, launch.start.agent_run_id, "correction")
        assert receipt.attribution["financial_outcome"] == "UNRESOLVED"
        before = (await repo.get(owner, launch.start.agent_run_id)).snapshot.usage
        assert before.reserved_tokens > 0 and before.reserved_cost_usd > 0
        with pytest.raises(PortError, match="MODEL_TIMEOUT"):
            await gateway.generate(request(), Output)
        assert len(calls) == 1
        assert (await repo.get(owner, launch.start.agent_run_id)).snapshot.usage == before
        assert await repo.operation(owner, launch.start.agent_run_id, "correction") == receipt
        assert (
            await sessions.financial_status(owner, launch.admission.run_ref)
        ).unresolved_operation_count == 1

    run(exercise())


def test_concurrent_programme_reserves_validate_tail_under_the_existing_lock():
    from pib.runtime.feasibility import RemainingSequence

    async def exercise():
        _, owner, sessions, launch, _, _, _, _, _ = await financed()
        other_values, other_sessions, other_launch, *_ = await integrated_fixture(launch.program)
        other_owner = other_values[1]

        async def reserve(session, principal, admitted, ref):
            plan = RemainingSequence(
                scope_fingerprint=sequence_scope(
                    principal,
                    admitted.start.agent_run_id,
                    admitted.start.limits,
                    admitted.start.versions.model_dump(mode="json"),
                ),
                funding_fingerprint=fingerprint(admitted.program.model_dump(mode="json")),
                plan_fingerprint=fingerprint("bounded synthetic remaining work"),
                operation_ref=ref,
                tail_tokens=1000,
                tail_model_calls=1,
                tail_cost_usd=3,
            )
            await session.reserve(
                principal, admitted, ref, 3, "synthetic-request:" + ref, sequence=plan
            )

        results = await asyncio.gather(
            reserve(sessions, owner, launch, "left-current-work"),
            reserve(other_sessions, other_owner, other_launch, "right-current-work"),
            return_exceptions=True,
        )
        assert sum(r is None for r in results) == 1
        errors = [r for r in results if isinstance(r, PortError)]
        assert len(errors) == 1 and errors[0].error.code == "RESEARCH_PROJECT_BUDGET_LIMIT"
        # One current USD3 reservation remains, not USD6 current+tail escrow.
        assert await sessions.remaining_budget(owner, launch) == 5

    run(exercise())
