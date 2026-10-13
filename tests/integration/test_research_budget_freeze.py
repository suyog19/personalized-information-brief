"""Actual PostgreSQL tariff freeze and source-bearing technical-copy retention."""

import asyncio
import os
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
from psycopg.types.json import Jsonb

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.research import PostgresResearchRetention
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.adapters.research_tools.http import ExaSearchAdapter
from pib.application.research import ResearchOperationGate
from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import ErrorCategory, PortError
from pib.runtime.models import RunSnapshot
from pib.runtime.policy import fail, fingerprint
from pib.runtime.records import AgentRunRecord, RuntimeOperationRecord
from pib.runtime.tool import RuntimeTool
from pib.tools.models import ToolPolicy, ToolRequest
from pib.tools.research import DiscoveryRightsGrant, SearchRequest
from tests.integration.test_integrated_research_storage import integrated_fixture, program
from tests.integration.test_research_storage import RetentionPolicy, run

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="PIB_TEST_POSTGRES_DSN required"
)


def test_reported_tariff_overrun_freezes_new_programme_operations_across_owners():
    async def exercise():
        approved = program()
        left, sessions, launch, _, _ = await integrated_fixture(approved)
        right, other_sessions, other_launch, _, _ = await integrated_fixture(approved)
        db, owner = left[:2]
        await sessions.reserve(owner, launch, "unexpected-tariff", 1, "request-1")
        with pytest.raises(PortError, match="TARIFF_EXCEEDED"):
            await sessions.settle(owner, launch, "unexpected-tariff", 1.1)
        # This operation is well below the remaining aggregate budget. A tariff
        # breach freezes the whole programme, rather than becoming a price update.
        for session, principal, admitted in (
            (sessions, owner, launch),
            (other_sessions, right[1], other_launch),
        ):
            with pytest.raises(PortError, match="PROGRAM_TARIFF_FROZEN"):
                await session.reserve(principal, admitted, "new-dispatch", 0.01, "request-2")
        # An earlier reservation may have crashed before actual provider dispatch,
        # so even its admission is blocked; ledger reads still permit reconciliation.
        with pytest.raises(PortError, match="PROGRAM_TARIFF_FROZEN"):
            await sessions.reserve(owner, launch, "unexpected-tariff", 1, "request-1")
        async with db.transaction() as cx:
            rows = await (
                await cx.execute(
                    "SELECT operation_ref,reserved_usd,actual_usd "
                    "FROM pii.research_budget_operations "
                    "WHERE program_ref=%s",
                    (approved.program_ref,),
                )
            ).fetchall()
        assert len(rows) == 1 and float(rows[0]["actual_usd"]) == 1.1
        unrelated, isolated, isolated_launch, _, _ = await integrated_fixture()
        await isolated.reserve(unrelated[1], isolated_launch, "independent", 0.01, "request-3")

    run(exercise())


def test_settlement_within_reservation_releases_exposure_without_freeze():
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        await sessions.reserve(values[1], launch, "normal", 1, "request-1")
        await sessions.settle(values[1], launch, "normal", 0.7)
        await sessions.reserve(values[1], launch, "next", 0.5, "request-2")

    run(exercise())


def test_database_charge_and_programme_identities_cannot_erase_or_replenish_spend():
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        db, owner = values[:2]
        await sessions.reserve(owner, launch, "immutable-charge", 2, "immutable-request")
        await sessions.settle(owner, launch, "immutable-charge", 1)
        await sessions.settle(owner, launch, "immutable-charge", 1)
        scope = owner_scope(owner)
        denied = (
            (
                "DELETE FROM pii.research_budget_operations WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "UPDATE pii.research_budget_operations SET reserved_usd=0 WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "UPDATE pii.research_budget_operations SET fingerprint='replaced' "
                "WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "UPDATE pii.research_budget_operations SET actual_usd=NULL WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "UPDATE pii.research_budget_operations SET actual_usd=0.2 WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "UPDATE pii.research_programs SET body='{}' WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "UPDATE pii.research_programs SET fingerprint='replaced' WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "DELETE FROM pii.research_programs WHERE program_ref=%s",
                (launch.program.program_ref,),
            ),
            (
                "INSERT INTO pii.research_budget_operations(program_ref,owner_scope,run_ref,"
                "operation_ref,fingerprint,reserved_usd,actual_usd) VALUES(%s,%s,%s,"
                "'without-reservation','request',2,1)",
                (launch.program.program_ref, scope, launch.admission.run_ref),
            ),
        )
        for sql, params in denied:
            with pytest.raises(PortError, match="postgres_unavailable"):
                async with db.transaction() as cx:
                    await cx.execute(sql, params)
        # The permitted technical lock counter does not replace approval/budget.
        async with db.transaction() as cx:
            await cx.execute(
                "UPDATE pii.research_programs SET lock_revision=lock_revision+1 "
                "WHERE program_ref=%s",
                (launch.program.program_ref,),
            )
            charge = await (
                await cx.execute(
                    "SELECT reserved_usd,actual_usd,fingerprint "
                    "FROM pii.research_budget_operations "
                    "WHERE program_ref=%s",
                    (launch.program.program_ref,),
                )
            ).fetchone()
            approved = await (
                await cx.execute(
                    "SELECT body,fingerprint,lock_revision FROM pii.research_programs "
                    "WHERE program_ref=%s",
                    (launch.program.program_ref,),
                )
            ).fetchone()
        assert float(charge["reserved_usd"]) == 2 and float(charge["actual_usd"]) == 1
        assert charge["fingerprint"] == "immutable-request"
        assert approved["body"] == launch.program.model_dump(mode="json")
        assert approved["fingerprint"] == fingerprint(approved["body"])
        assert approved["lock_revision"] == 1
        assert await sessions.program_ready(launch.program)

    run(exercise())


@pytest.mark.parametrize("settlement_failure", [False, True])
def test_real_runtime_tool_retains_known_exa_charge_and_freezes_without_content_or_retry(
    monkeypatch, settlement_failure
):
    async def exercise():
        values, sessions, launch, _, _ = await integrated_fixture()
        db, owner, _, _, _, admission, *_ = values
        now = datetime.now(UTC)
        record = AgentRunRecord(
            snapshot=RunSnapshot(
                agent_run_id=admission.runtime_run_ref,
                status="RUNNING",
                revision=0,
                versions=launch.start.versions,
                usage={},
            ),
            principal=owner,
            conversation_id="fixture-research-charge",
            agent_definition=launch.start.agent_definition,
            limits=launch.start.limits,
            working_state={},
            created_at=now,
            updated_at=now,
        )
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,record,"
                "workflow_id) VALUES(%s,%s,%s,0,'RUNNING',%s,%s)",
                (
                    admission.runtime_run_ref,
                    owner_scope(owner),
                    record.conversation_id,
                    Jsonb(record.model_dump(mode="json")),
                    "fixture-workflow:" + admission.run_ref,
                ),
            )
        grant = DiscoveryRightsGrant(
            rights_ref="fixture-discovery-rights",
            expires_at=now + timedelta(days=1),
            retention_until=now + timedelta(days=1),
            allow_query_submission=True,
            allow_metadata_retention=True,
            allow_metadata_display=True,
        )
        calls = []

        def provider_response(request):
            calls.append(request)
            return httpx.Response(
                200,
                json={
                    "costDollars": {"total": 1},
                    "results": [{"url": "https://source.example/doc", "title": "Not retained"}],
                },
            )

        adapter = ExaSearchAdapter(
            "fixture-only",
            lambda: grant,
            transport=httpx.MockTransport(provider_response),
        )

        class Provider:
            async def execute(self, request):
                return await adapter.search(SearchRequest.model_validate(request.arguments))

        policy = RetentionPolicy()
        gate = ResearchOperationGate(
            sessions.artifacts,
            policy,
            owner,
            admission.run_ref,
            admission.runtime_run_ref,
        )
        repository = PostgresRuntimeRepository(db, launch.start.versions)
        tool = RuntimeTool(
            provider=Provider(),
            repository=ResearchBudgetOperations(repository, sessions, launch, gate),
            authorization=policy,
            gate=gate,
            principal=owner,
            agent_run_id=admission.runtime_run_ref,
            versions=launch.start.versions,
            policy=ToolPolicy(max_cost_usd=0.007, timeout_seconds=20),
            telemetry=SimpleNamespace(emit=lambda _: None),
        )
        request = ToolRequest(
            operation_ref="tool:known-exa-charge",
            tool_name="research.search",
            tool_version="v0.1",
            arguments={"query": "public fixture need"},
        )

        async def failed_settlement(*args):
            raise fail(ErrorCategory.PERSISTENCE_UNAVAILABLE, "INJECTED_SETTLEMENT_FAILURE")

        with monkeypatch.context() as patch:
            if settlement_failure:
                patch.setattr(sessions, "settle", failed_settlement)
            expected_error = (
                "INJECTED_SETTLEMENT_FAILURE" if settlement_failure else "RESEARCH_TARIFF_EXCEEDED"
            )
            with pytest.raises(PortError, match=expected_error):
                await tool.execute(request)
        with pytest.raises(PortError, match="PROGRAM_TARIFF_FROZEN"):
            await tool.execute(request)
        with pytest.raises(PortError, match="PROGRAM_TARIFF_FROZEN"):
            await sessions.reserve(owner, launch, "new-dispatch", 0.007, "new-request")
        assert len(calls) == 1
        async with db.transaction() as cx:
            saved = await (
                await cx.execute(
                    "SELECT record FROM pii.operations WHERE run_id=%s AND operation_ref=%s",
                    (admission.runtime_run_ref, request.operation_ref),
                )
            ).fetchone()
            charge = await (
                await cx.execute(
                    "SELECT actual_usd,reserved_usd FROM pii.research_budget_operations "
                    "WHERE program_ref=%s AND operation_ref=%s",
                    (launch.program.program_ref, request.operation_ref),
                )
            ).fetchone()
            runtime = await (
                await cx.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s",
                    (admission.runtime_run_ref,),
                )
            ).fetchone()
        assert saved["record"]["status"] == "FAILED"
        assert saved["record"]["result"] is None
        assert saved["record"]["error_code"] == "TOOL_TARIFF_EXCEEDED"
        assert saved["record"]["usage"]["cost_usd"] == 1
        if settlement_failure:
            # No aggregate settlement was committed; the immutable Runtime
            # receipt still supplies effective actual cost to every admission.
            assert charge["actual_usd"] is None
            assert float(charge["reserved_usd"]) == 0.007
        else:
            assert float(charge["actual_usd"]) == 1 > float(charge["reserved_usd"])
        assert runtime["record"]["snapshot"]["usage"]["cost_usd"] == 1
        assert "Not retained" not in str(saved["record"])

    run(exercise())


def test_rights_expiry_purges_runtime_source_copies_and_preserves_revocation_identity():
    async def exercise():
        values, sessions, launch, _, permit = await integrated_fixture()
        db, owner, _, _, _, admission, _, observation, _ = values
        deadline = datetime.now(UTC) + timedelta(seconds=1)
        await sessions.store_source(
            owner,
            admission.run_ref,
            observation,
            permit.model_copy(update={"expires_at": deadline}),
        )
        await sessions.reserve(
            owner, launch, "fixture-inspect", 0.007, fingerprint("fixture-inspect")
        )
        now = datetime.now(UTC)
        snapshot = RunSnapshot(
            agent_run_id=admission.runtime_run_ref,
            status="COMPLETED",
            revision=1,
            versions=launch.start.versions,
            usage={},
            result_ref="fixture-result",
        )
        record = AgentRunRecord(
            snapshot=snapshot,
            principal=owner,
            conversation_id="fixture-research",
            agent_definition=launch.start.agent_definition,
            limits=launch.start.limits,
            working_state={"source": observation.model_dump(mode="json")},
            created_at=now,
            updated_at=now,
        )
        operation = RuntimeOperationRecord(
            agent_run_id=admission.runtime_run_ref,
            operation_ref="fixture-inspect",
            kind="TOOL",
            request_fingerprint=fingerprint("fixture-inspect"),
            status="SUCCEEDED",
            result={"source": observation.model_dump(mode="json")},
            usage={"cost_usd": 1},
        )
        scope = owner_scope(owner)
        async with db.transaction() as cx:
            await cx.execute(
                "INSERT INTO pii.runs(run_id,owner_scope,conversation_id,revision,status,record,"
                "workflow_id) VALUES(%s,%s,%s,1,'COMPLETED',%s,%s)",
                (
                    admission.runtime_run_ref,
                    scope,
                    record.conversation_id,
                    Jsonb(record.model_dump(mode="json")),
                    "fixture-workflow:" + admission.run_ref,
                ),
            )
            await cx.execute(
                "INSERT INTO pii.operations VALUES(%s,%s,%s,%s)",
                (
                    operation.agent_run_id,
                    operation.operation_ref,
                    operation.request_fingerprint,
                    Jsonb(operation.model_dump(mode="json")),
                ),
            )
            await cx.execute(
                "INSERT INTO pii.commands VALUES(%s,'START',%s,'fixture-command',%s,%s,%s)",
                (
                    scope,
                    admission.runtime_run_ref,
                    admission.runtime_run_ref,
                    fingerprint("command"),
                    Jsonb({"source": observation.model_dump(mode="json")}),
                ),
            )
        await asyncio.sleep(max(0, (deadline - datetime.now(UTC)).total_seconds()) + 0.1)
        retention = PostgresResearchRetention(db, RetentionPolicy())
        receipt = await retention.expire(owner, "technical-copy-purge")
        assert receipt[0] >= 2 and receipt[1] == 0
        assert await retention.expire(owner, "technical-copy-purge") == receipt
        async with db.transaction() as cx:
            assert not await (
                await cx.execute(
                    "SELECT 1 FROM pii.operations WHERE run_id=%s",
                    (admission.runtime_run_ref,),
                )
            ).fetchone()
            runtime = await (
                await cx.execute(
                    "SELECT record FROM pii.runs WHERE run_id=%s",
                    (admission.runtime_run_ref,),
                )
            ).fetchone()
            assert runtime["record"]["working_state"] == {}
            command = await (
                await cx.execute(
                    "SELECT outcome FROM pii.commands WHERE run_id=%s",
                    (admission.runtime_run_ref,),
                )
            ).fetchone()
            assert command["outcome"] == runtime["record"]["snapshot"]
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.retention_run_revocations "
                    "WHERE owner_scope=%s AND run_id=%s",
                    (scope, admission.runtime_run_ref),
                )
            ).fetchone()
            charge = await (
                await cx.execute(
                    "SELECT actual_usd,reserved_usd FROM pii.research_budget_operations "
                    "WHERE program_ref=%s AND operation_ref='fixture-inspect'",
                    (launch.program.program_ref,),
                )
            ).fetchone()
            assert float(charge["actual_usd"]) == 1 > float(charge["reserved_usd"])
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.research_runs WHERE owner_scope=%s AND run_ref=%s "
                    "AND revoked_at IS NOT NULL",
                    (scope, admission.run_ref),
                )
            ).fetchone()
        # The source-bearing Runtime receipt is gone, but its known monetary
        # exposure must survive and keep the shared programme frozen.
        other, other_sessions, other_launch, _, _ = await integrated_fixture(launch.program)
        with pytest.raises(PortError, match="PROGRAM_TARIFF_FROZEN"):
            await other_sessions.reserve(other[1], other_launch, "after-purge", 0.01, "request")

    run(exercise())
