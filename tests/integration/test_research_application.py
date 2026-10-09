"""Actual PostgreSQL application/lifecycle contracts with unpaid execution fixtures."""

import asyncio
import os

import httpx
import pytest

from pib.adapters.dapr.runtime import DaprAgentRuntimeAdapter
from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.api.product_api import ProductAPI
from pib.application.models import ProductError
from pib.application.research import ResearchApplicationService
from pib.application.research_models import StartResearch
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.research import ResearchExecutionBoundary, compose_research_application
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import Intake, RuntimeService, StepResult
from pib.runtime.models import ResourceLimits, RunRequest, RunStatus
from pib.runtime.policy import fail
from tests.integration.test_research_runtime import Policy, Telemetry
from tests.integration.test_research_storage import DSN, run, setup

pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


class FixtureExecution:
    async def prepare_start(self, request):
        return Intake(
            conversation_id=request.input["conversation_id"],
            evidence=ConversationEvidence(
                evidence_ref=request.agent_run_id + ":command",
                conversation_id=request.input["conversation_id"],
                role="user",
                original_expression="Explicit on-demand research command",
            ),
            working_state={"research_run_ref": request.input["research_run_ref"]},
        )

    async def prepare_resume(self, *args):
        raise AssertionError("research has no human resume in this increment")

    def step_identity(self, record):
        return record.snapshot.agent_run_id + ":fixture"

    async def step(self, record):
        # No model, provider or fabricated briefing. Terminal plumbing only.
        return StepResult(working_state=record.working_state, semantic_terminal=True)


async def application(policy=None):
    values = await setup()
    db, p, tracking, _, record, _, repo, _, _ = values
    policy = policy or Policy()
    versions = deployed_versions("test", "test").model_copy(
        update={"agent_definition": "research-fixture-v0.1", "prompt": "research-fixture-v0.1"}
    )
    ledger = PostgresRuntimeRepository(db, versions)
    runtime = RuntimeService(
        repository=ledger,
        execution=ResearchExecutionBoundary(FixtureExecution(), repo, policy),
        authorization=policy,
        telemetry=Telemetry(),
    )
    service = ResearchApplicationService(
        repo,
        tracking,
        PostgresCanonicalIntentRepository(db),
        policy,
        runtime,
        versions,
        ResourceLimits(max_tool_calls=3, max_cost_usd=0.021),
    )
    command = StartResearch(idempotency_key="start-one", expected_edit_token=record.edit_token)
    return values, service, runtime, ledger, policy, command


def test_concurrent_admission_and_reload_keep_exact_start_and_budget():
    async def exercise():
        values, service, runtime, ledger, _, command = await application()
        db, p, _, _, record, _, repo, _, _ = values
        views = await asyncio.gather(*(service.start(p, record.id, command) for _ in range(3)))
        assert views[0] == views[1] == views[2] and views[0].state == "queued"
        stored = await repo.start_command(p, views[0].id)
        assert stored.input["intent"]["canonical_version"] == record.canonical_version
        assert stored.limits.max_cost_usd == 0.021
        assert "runtime_run_ref" not in views[0].model_dump_json()
        changed = ResearchApplicationService(
            repo,
            service.tracking,
            service.canonical,
            service.authorization,
            runtime,
            service.versions,
            ResourceLimits(max_cost_usd=9),
        )
        assert (await changed.start(p, record.id, command)).id == views[0].id
        assert await repo.start_command(p, views[0].id) == stored
        assert (await ledger.get(p, stored.agent_run_id)).limits.max_cost_usd == 0.021
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await repo.save_start(p, stored.model_copy(update={"limits": ResourceLimits()}))
        async with db.transaction() as cx:
            count = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.research_runs "
                    "WHERE owner_scope=(SELECT owner_scope FROM pii.tracking WHERE id=%s)",
                    (record.id,),
                )
            ).fetchone()
            assert count["n"] == 1

    run(exercise())


@pytest.mark.parametrize("denied,outage", [("pii.research.execute", False), (None, True)])
def test_denial_and_outage_admit_nothing(denied, outage):
    async def exercise():
        values, service, _, _, _, command = await application(Policy(denied, outage))
        db, p, _, _, record, *_ = values
        with pytest.raises((ProductError, PortError)):
            await service.start(p, record.id, command)
        async with db.transaction() as cx:
            row = await (
                await cx.execute(
                    "SELECT count(*) AS n FROM pii.research_runs WHERE tracking_ref=%s",
                    (record.id,),
                )
            ).fetchone()
            assert row["n"] == 0

    run(exercise())


def test_lost_ack_replays_exact_command_without_new_run():
    async def exercise():
        values, service, runtime, ledger, _, command = await application()
        _, p, _, _, record, _, repo, _, _ = values

        class LostAck:
            calls = []

            async def start(self, request):
                self.calls.append(request)
                await runtime.start(request)
                raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "LOST_ACK")

            async def status(self, request):
                return await runtime.status(request)

        wrapper = LostAck()
        service.runtime = wrapper
        first = await service.start(p, record.id, command)
        second = await service.start(p, record.id, command)
        assert first.id == second.id and wrapper.calls[0] == wrapper.calls[1]
        stored = await repo.start_command(p, first.id)
        assert (await ledger.get(p, stored.agent_run_id)).snapshot.revision == 0

    run(exercise())


@pytest.mark.parametrize("mutation", ["edit", "delete", "cancel"])
def test_lifecycle_fences_admission_publication_and_read(mutation):
    async def exercise():
        values, service, runtime, _, policy, command = await application()
        db, p, tracking, _, record, _, repo, _, _ = values
        view = await service.start(p, record.id, command)
        stored = await repo.start_command(p, view.id)
        if mutation == "edit":
            async with db.transaction() as cx:
                await cx.execute(
                    "UPDATE pii.tracking SET record="
                    "jsonb_set(record,'{edit_token}','\"changed\"'::jsonb) WHERE id=%s",
                    (record.id,),
                )
        elif mutation == "delete":
            await tracking.remove(p, record.id)
        else:
            assert (await service.cancel(p, record.id, view.id)).state == "cancelled"
            assert (await service.start(p, record.id, command)).state == "cancelled"
        with pytest.raises(PortError):
            await runtime.start(stored)
        assert await repo.get(p, view.id) is None
        if mutation == "delete":
            with pytest.raises(ProductError, match="NOT_FOUND"):
                await service.read(p, record.id, view.id)
        else:
            assert (await service.read(p, record.id, view.id)).state == {
                "edit": "superseded",
                "cancel": "cancelled",
            }[mutation]
        await PostgresResearchLifecycle(db, runtime, policy).reconcile()
        assert (
            (await service.repository.record(p, view.id)) is None if mutation == "delete" else True
        )

    run(exercise())


def test_cancel_before_runtime_admission_fences_late_dispatch_and_purges_command():
    async def exercise():
        values, service, runtime, _, policy, command = await application()
        db, p, _, _, record, _, repo, _, _ = values

        class NotAdmitted:
            async def start(self, request):
                raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "BEFORE_ADMISSION")

            async def status(self, request):
                raise fail(ErrorCategory.INVALID_OPERATION, "RUN_UNAVAILABLE")

        service.runtime = NotAdmitted()
        view = await service.start(p, record.id, command)
        stored = await repo.start_command(p, view.id)
        await service.cancel(p, record.id, view.id)
        with pytest.raises(PortError):
            await runtime.start(stored)
        result = await PostgresResearchLifecycle(db, runtime, policy).expire(p, "purge-unadmitted")
        assert result.purged_records == 1 and result.active_runs_remaining == 0
        async with db.transaction() as cx:
            assert (
                await (
                    await cx.execute(
                        "SELECT 1 FROM pii.research_start_commands WHERE run_ref=%s", (view.id,)
                    )
                ).fetchone()
                is None
            )

    run(exercise())


def test_authenticated_api_owner_isolation_invalid_controls_and_terminal_truth():
    async def exercise():
        values, service, runtime, _, _, command = await application()
        _, p, _, _, record, _, repo, _, _ = values

        class Authentication:
            async def authenticate(self, token):
                return p if token == "owner" else Principal(user_id="foreign")

        api = ProductAPI(None, Authentication(), research=service)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as cx:
            path = "/api/v1/tracking/" + record.id + "/research"
            headers = {"Authorization": "Bearer owner"}
            assert (await cx.post(path, json=command.model_dump())).status_code == 401
            assert (
                await cx.post(
                    path, headers=headers, json={**command.model_dump(), "max_cost_usd": 9}
                )
            ).status_code == 400
            launched = await cx.post(path, headers=headers, json=command.model_dump())
            assert launched.status_code == 202
            ref = launched.json()["id"]
            assert (
                await cx.get(path + "/" + ref, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            stored = await repo.start_command(p, ref)
            await runtime.advance(stored.agent_run_id)
            result = await cx.get(path + "/" + ref, headers=headers)
            assert result.json()["state"] == "failed" and "briefing" not in result.json()
            assert "agent_run_id" not in result.text

    run(exercise())


@pytest.mark.skipif(os.environ.get("PIB_TEST_DAPR") != "1", reason="real Dapr required")
def test_registered_research_routes_start_and_executes_on_shared_dapr_worker():
    async def exercise():
        values, _, default, _, policy, command = await application()
        db, p, _, _, record, *_ = values
        # Default service cannot accept the distinct research version; registration
        # must route both admission and worker advance to the new execution service.
        runtime = DaprAgentRuntimeAdapter(service=default, deliveries=default.repository)
        versions = default.repository.deployed_versions.model_copy(
            update={"agent_definition": "research-dapr-fixture"}
        )
        service = compose_research_application(
            database=db,
            runtime=runtime,
            execution=FixtureExecution(),
            authorization=policy,
            telemetry=Telemetry(),
            versions=versions,
            limits=ResourceLimits(max_cost_usd=0.021),
        )
        runtime.start_worker()
        try:
            await asyncio.to_thread(runtime.worker.wait_for_worker_ready, timeout=20)
            view = await service.start(p, record.id, command)
            stored = await service.repository.start_command(p, view.id)
            async with asyncio.timeout(30):
                while True:
                    await runtime.reconcile()
                    snapshot = await runtime.status(
                        RunRequest(principal=p, agent_run_id=stored.agent_run_id)
                    )
                    if snapshot.status == RunStatus.COMPLETED:
                        break
                    assert snapshot.status != RunStatus.FAILED
                    await asyncio.sleep(0.2)
            assert (await service.read(p, record.id, view.id)).state == "failed"
        finally:
            await asyncio.to_thread(runtime.stop_worker)

    run(exercise())
