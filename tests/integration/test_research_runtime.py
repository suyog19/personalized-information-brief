"""Synthetic research authority and failure injection on real PostgreSQL/Runtime."""

import asyncio
import json
from uuid import uuid4

import pytest

from pib.adapters.postgres.database import owner_scope
from pib.adapters.postgres.research_lifecycle import PostgresResearchLifecycle
from pib.adapters.postgres.runtime import PostgresRuntimeRepository
from pib.application.research import ResearchOperationGate
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import AuthorizationDecision
from pib.persistence.models import ConversationEvidence
from pib.runtime.execution import RuntimeService
from pib.runtime.models import ResourceLimits, RunStatus
from pib.runtime.policy import fail
from pib.runtime.records import OperationStatus
from pib.runtime.tool import RuntimeTool, tool_operation_ref
from pib.tools.models import ToolPolicy, ToolRequest, ToolResponse
from tests.integration.test_research_storage import DSN, run, setup

pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


class Policy:
    def __init__(self, denied=None, outage=False):
        self.denied, self.outage, self.calls = denied, outage, []

    async def authorize(self, request):
        self.calls.append(request.action)
        if self.outage:
            raise fail(ErrorCategory.TIMEOUT, "IAM_OUTAGE")
        return AuthorizationDecision(
            allowed=request.action != self.denied, policy_version="test", reason_code="DENIED"
        )


class Telemetry:
    def __init__(self, crash=None):
        self.crash, self.events = crash, []

    def emit(self, event):
        self.events.append(event)
        if event.name == self.crash:
            self.crash = None
            raise RuntimeError("synthetic process failure")


class Provider:
    def __init__(self, mode="success"):
        self.calls, self.mode = 0, mode
        self.started, self.release = asyncio.Event(), asyncio.Event()

    async def execute(self, request):
        self.calls += 1
        self.started.set()
        if self.mode == "wait":
            await self.release.wait()
        if self.mode == "timeout":
            await asyncio.sleep(1)
        if self.mode == "ambiguous":
            raise fail(ErrorCategory.MODEL_UNAVAILABLE, "provider_http_503")
        if self.mode == "unexpected":
            raise RuntimeError("private provider payload must not escape")
        return ToolResponse(content={"synthetic_source": "bounded"}, cost_usd=0.01)


async def prepared(limits=None):
    values = await setup()
    db, p, _, _, record, cmd, research, _, _ = values
    await research.admit(p, cmd)
    versions = deployed_versions("test", "test")
    repository = PostgresRuntimeRepository(db, versions)
    start = record.start.model_copy(
        update={"agent_run_id": cmd.runtime_run_ref, "limits": limits or ResourceLimits()}
    )
    await repository.create(
        start,
        record.start.input["conversation_id"],
        ConversationEvidence(
            evidence_ref="synthetic:" + cmd.runtime_run_ref,
            conversation_id=record.start.input["conversation_id"],
            role="user",
            original_expression="Synthetic test input",
        ),
        {},
    )
    current = await repository.get(p, cmd.runtime_run_ref)
    await repository.checkpoint(
        current.model_copy(
            update={
                "snapshot": current.snapshot.model_copy(
                    update={"status": RunStatus.RUNNING, "revision": 1}
                )
            }
        ),
        0,
    )
    return values, repository, versions


def client(values, ledger, versions, provider, policy=None, telemetry=None, cost=0.02, timeout=0.1):
    _, p, _, _, _, cmd, research, _, _ = values
    policy = policy or Policy()
    return RuntimeTool(
        provider=provider,
        repository=ledger,
        authorization=policy,
        gate=ResearchOperationGate(research, policy, p, cmd.run_ref, cmd.runtime_run_ref),
        principal=p,
        agent_run_id=cmd.runtime_run_ref,
        versions=versions,
        policy=ToolPolicy(max_cost_usd=cost, timeout_seconds=timeout),
        telemetry=telemetry or Telemetry(),
    )


def request():
    return ToolRequest(
        operation_ref=tool_operation_ref("step:1", "search:1"),
        tool_name="synthetic-search",
        tool_version="v1",
        arguments={"query": "synthetic private query", "limit": 1},
    )


def test_shared_discovery_ledger_survives_runtime_receipt_replay(tmp_path):
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget

    async def exercise():
        values, ledger, versions = await prepared()
        provider = Provider()
        path = tmp_path / "shared-allowance.json"
        path.write_text(
            json.dumps(
                {
                    "approval_ref": "synthetic-shared-discovery",
                    "max_usd": 1,
                    "max_calls": 3,
                    "single_attempt_per_operation": True,
                    "calls": [],
                }
            )
        )

        class FundedTool:
            def __init__(self):
                self.budget = LocalAcceptanceBudget(None, path, 0.000002, 0.000010)

            async def execute(self, req):
                return await self.budget.execute_discovery(req, 0.02, lambda: provider.execute(req))

        response = await client(values, ledger, versions, FundedTool()).execute(request())
        before = path.read_bytes()
        restarted = client(
            values, PostgresRuntimeRepository(values[0], versions), versions, FundedTool()
        )
        assert (await restarted.execute(request())) == response
        assert provider.calls == 1 and path.read_bytes() == before
        calls = json.loads(before)["calls"]
        assert len(calls) == 1 and calls[0]["charged_usd"] == 0.01
        assert calls[0]["input_tokens"] == calls[0]["output_tokens"] == 0
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.cost_usd == pytest.approx(0.01)

    run(exercise())


@pytest.mark.parametrize(
    "crash,calls,replay",
    [
        ("tool.requested", 0, True),
        ("tool.reserved", 0, False),
        ("tool.received", 1, False),
        ("tool.succeeded", 1, True),
    ],
)
def test_crash_windows_never_duplicate_uncertain_dispatch(crash, calls, replay):
    async def exercise():
        values, ledger, versions = await prepared()
        _, p, _, _, _, cmd, _, _, _ = values
        provider, telemetry = Provider(), Telemetry(crash)
        tool = client(values, ledger, versions, provider, telemetry=telemetry)
        with pytest.raises(RuntimeError, match="synthetic process failure"):
            await tool.execute(request())
        assert provider.calls == calls
        restarted = client(
            values, PostgresRuntimeRepository(values[0], versions), versions, provider
        )
        if replay:
            assert (await restarted.execute(request())).content == {"synthetic_source": "bounded"}
            assert provider.calls == 1
        else:
            with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
                await restarted.execute(request())
            usage = (await ledger.get(p, cmd.runtime_run_ref)).snapshot.usage
            assert usage.reserved_cost_usd == pytest.approx(0.02)
            assert provider.calls == calls
        assert all(
            "synthetic private query" not in event.model_dump_json() for event in telemetry.events
        )

    run(exercise())


@pytest.mark.parametrize(
    "mode,code",
    [
        ("timeout", "TOOL_TIMEOUT"),
        ("ambiguous", "TOOL_AMBIGUOUS"),
        ("unexpected", "TOOL_AMBIGUOUS"),
    ],
)
def test_timeout_or_provider_error_keeps_exposure_and_blocks_retry(mode, code):
    async def exercise():
        values, ledger, versions = await prepared()
        provider = Provider(mode)
        tool = client(values, ledger, versions, provider)
        with pytest.raises(PortError, match=code):
            await tool.execute(request())
        with pytest.raises(PortError, match="AMBIGUOUS_OPERATION"):
            await tool.execute(request())
        assert provider.calls == 1
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert usage.tool_calls == 1 and usage.reserved_cost_usd == pytest.approx(0.02)

    run(exercise())


def test_narrow_worker_grant_allows_purge_without_lifecycle_role_membership():
    async def exercise():
        values = await setup()
        db, p, tracking, _, record, cmd, research, source, result = values
        await research.admit(p, cmd)
        await research.store_observation(p, cmd.run_ref, source)
        await research.publish(p, cmd.run_ref, result)
        await tracking.remove(p, record.id)
        worker = "research_test_" + uuid4().hex
        async with db.transaction() as cx:
            await cx.execute(f"CREATE ROLE {worker} NOLOGIN")
            await cx.execute(f"GRANT USAGE ON SCHEMA pii TO {worker}")
        try:
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(f"SET LOCAL ROLE {worker}")
                    await cx.execute(
                        "SELECT * FROM pii.purge_research_artifacts(%s,'denied')", (owner_scope(p),)
                    )
            async with db.transaction() as cx:
                await cx.execute(
                    f"GRANT EXECUTE ON FUNCTION pii.purge_research_artifacts(text,text) TO {worker}"
                )
            with pytest.raises(PortError):
                async with db.transaction() as cx:
                    await cx.execute(f"SET LOCAL ROLE {worker}")
                    await cx.execute(
                        "DELETE FROM pii.research_publications WHERE owner_scope=%s",
                        (owner_scope(p),),
                    )
            async with db.transaction() as cx:
                await cx.execute(f"SET LOCAL ROLE {worker}")
                role = await (
                    await cx.execute(
                        "SELECT pg_has_role(current_user,'pii_evidence_lifecycle','MEMBER') "
                        "AS member"
                    )
                ).fetchone()
                assert role["member"] is False
                row = await (
                    await cx.execute(
                        "SELECT * FROM pii.purge_research_artifacts(%s,'authorized')",
                        (owner_scope(p),),
                    )
                ).fetchone()
                assert row == {"purged_count": 2, "pending_count": 0}
        finally:
            async with db.transaction() as cx:
                await cx.execute(
                    "REVOKE EXECUTE ON FUNCTION pii.purge_research_artifacts(text,text) "
                    f"FROM {worker}"
                )
                await cx.execute(f"REVOKE USAGE ON SCHEMA pii FROM {worker}")
                await cx.execute(f"DROP ROLE {worker}")

    run(exercise())


@pytest.mark.parametrize(
    "denied,outage", [("pii.runtime.recover", False), ("pii.research.execute", False), (None, True)]
)
def test_tool_policy_denial_or_outage_precedes_reservation(denied, outage):
    async def exercise():
        values, ledger, versions = await prepared()
        provider = Provider()
        tool = client(values, ledger, versions, provider, policy=Policy(denied, outage))
        with pytest.raises(PortError):
            await tool.execute(request())
        assert provider.calls == 0
        assert (
            await ledger.operation(values[1], values[5].runtime_run_ref, request().operation_ref)
            is None
        )

    run(exercise())


def test_success_replay_fingerprint_conflict_and_atomic_budget():
    async def exercise():
        values, ledger, versions = await prepared(ResourceLimits(max_cost_usd=0.025))
        provider = Provider()
        tool = client(values, ledger, versions, provider)
        first = await tool.execute(request())
        assert await tool.execute(request()) == first
        reordered = request().model_copy(
            update={"arguments": {"limit": 1, "query": "synthetic private query"}}
        )
        assert await tool.execute(reordered) == first
        with pytest.raises(PortError, match="IDEMPOTENCY_CONFLICT"):
            await tool.execute(request().model_copy(update={"arguments": {"query": "changed"}}))
        with pytest.raises(PortError, match="COST_LIMIT"):
            await tool.execute(request().model_copy(update={"operation_ref": "tool:new"}))
        usage = (await ledger.get(values[1], values[5].runtime_run_ref)).snapshot.usage
        assert provider.calls == 1 and usage.tool_calls == 1
        assert usage.reserved_cost_usd == 0 and usage.cost_usd == pytest.approx(0.01)

    run(exercise())


@pytest.mark.parametrize(
    "limits,cost,timeout,code",
    [
        (ResourceLimits(max_tool_calls=0), 0.02, 0.1, "CAPABILITY_CALL_LIMIT"),
        (ResourceLimits(max_cost_usd=0.01), 0.02, 0.1, "COST_LIMIT"),
        (ResourceLimits(operation_timeout_seconds=1), 0.02, 2, "TOOL_TIMEOUT_LIMIT"),
    ],
)
def test_tool_limits_reject_before_dispatch_or_reservation(limits, cost, timeout, code):
    async def exercise():
        values, ledger, versions = await prepared(limits)
        provider = Provider()
        tool = client(values, ledger, versions, provider, cost=cost, timeout=timeout)
        with pytest.raises(PortError, match=code):
            await tool.execute(request())
        assert provider.calls == 0
        assert (
            await ledger.operation(values[1], values[5].runtime_run_ref, request().operation_ref)
            is None
        )

    run(exercise())


def test_concurrent_same_tool_operation_dispatches_at_most_once():
    async def exercise():
        values, ledger, versions = await prepared()
        provider = Provider()
        tool = client(values, ledger, versions, provider)
        results = await asyncio.gather(
            *(tool.execute(request()) for _ in range(3)), return_exceptions=True
        )
        assert any(isinstance(value, ToolResponse) for value in results)
        assert all(
            isinstance(value, ToolResponse)
            or (isinstance(value, PortError) and value.error.code == "AMBIGUOUS_OPERATION")
            for value in results
        )
        assert provider.calls == 1
        assert (
            await ledger.get(values[1], values[5].runtime_run_ref)
        ).snapshot.usage.tool_calls == 1

    run(exercise())


def test_revocation_between_reservation_and_dispatch_keeps_exposure_without_call():
    async def exercise():
        values, ledger, versions = await prepared()
        _, p, tracking, _, record, cmd, research, _, _ = values
        provider = Provider()
        tool = client(values, ledger, versions, provider)
        target = tool.gate

        class Gate:
            calls = 0

            async def check(self):
                self.calls += 1
                if self.calls == 2:
                    await tracking.remove(p, record.id)
                await target.check()

        tool.gate = Gate()
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await tool.execute(request())
        assert provider.calls == 0
        stored = await ledger.operation(p, cmd.runtime_run_ref, request().operation_ref)
        assert stored.status == OperationStatus.STARTED
        assert (
            await ledger.get(p, cmd.runtime_run_ref)
        ).snapshot.usage.reserved_cost_usd == pytest.approx(0.02)
        with pytest.raises(PortError, match="RUN_REVOKED"):
            await ledger.begin_operation(p, stored)
        assert await research.get(p, cmd.run_ref) is None

    run(exercise())


@pytest.mark.parametrize("kind", ["runtime", "tenant", "published"])
def test_research_tool_gate_rejects_wrong_linkage_or_finished_result(kind):
    async def exercise():
        values, _, _ = await prepared()
        _, p, _, _, _, cmd, research, source, result = values
        if kind == "published":
            await research.store_observation(p, cmd.run_ref, source)
            await research.publish(p, cmd.run_ref, result)
        identity = p.model_copy(update={"tenant_id": "foreign"}) if kind == "tenant" else p
        runtime_ref = "foreign-run" if kind == "runtime" else cmd.runtime_run_ref
        with pytest.raises(PortError):
            await ResearchOperationGate(
                research, Policy(), identity, cmd.run_ref, runtime_ref
            ).check()

    run(exercise())


@pytest.mark.parametrize("denied", [None, "pii.runtime.cancel", "pii.runtime.status"])
def test_authorized_lifecycle_cancels_via_runtime_and_preserves_denied_dependencies(denied):
    async def exercise():
        values, ledger, _ = await prepared()
        db, p, tracking, _, record, cmd, research, source, result = values
        await research.store_observation(p, cmd.run_ref, source)
        await research.publish(p, cmd.run_ref, result)
        await tracking.remove(p, record.id)
        policy = Policy(denied)
        service = RuntimeService(
            repository=ledger, execution=None, authorization=policy, telemetry=Telemetry()
        )
        lifecycle = PostgresResearchLifecycle(db, service, policy)
        report = await lifecycle.expire(p, "first-pass")
        assert report.backup_status == "UNVERIFIED"
        assert await research.get(p, cmd.run_ref) is None
        current = await ledger.get(p, cmd.runtime_run_ref)
        if denied:
            assert report.purged_records == 0 and report.active_runs_remaining == 1
            assert current.snapshot.status == RunStatus.RUNNING
            policy.denied = None
            await lifecycle.reconcile()
            report = await lifecycle.expire(p, "recovered-pass")
        assert report.purged_records == 2 and report.active_runs_remaining == 0
        assert (await ledger.get(p, cmd.runtime_run_ref)).snapshot.status == RunStatus.CANCELLED
        assert await lifecycle.expire(p, "first-pass" if not denied else "recovered-pass") == report
        assert "pii.evidence.expire" in policy.calls and "pii.runtime.cancel" in policy.calls
        with pytest.raises(PortError):
            await research.store_observation(p, cmd.run_ref, source)

    run(exercise())


@pytest.mark.parametrize("denied,outcome", [(None, "PURGED"), ("pii.runtime.cancel", "PENDING")])
def test_housekeeper_reports_research_purge_or_pending_dependencies_truthfully(denied, outcome):
    async def exercise():
        from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle
        from pib.bootstrap.retention import RetentionHousekeeper

        values, ledger, _ = await prepared()
        db, p, tracking, _, record, cmd, research, source, result = values
        await research.store_observation(p, cmd.run_ref, source)
        await research.publish(p, cmd.run_ref, result)
        await tracking.remove(p, record.id)
        policy, telemetry = Policy(denied), Telemetry()
        service = RuntimeService(
            repository=ledger, execution=None, authorization=policy, telemetry=Telemetry()
        )
        housekeeper = RetentionHousekeeper(
            db,
            PostgresEvidenceLifecycle(db, service, policy),
            telemetry,
            research=PostgresResearchLifecycle(db, service, policy),
        )
        housekeeper.cursor = owner_scope(p)[:-1]
        await housekeeper.sweep()
        own = [
            event
            for event in telemetry.events
            if event.agent_run_id == "retention:" + owner_scope(p)
        ]
        assert len(own) == 1 and own[0].attributes["outcome"] == outcome

    run(exercise())


@pytest.mark.parametrize("purge_before_receipt", [False, True])
def test_delete_during_tool_call_cannot_publish_or_refill_purged_ledger(purge_before_receipt):
    async def exercise():
        values, ledger, versions = await prepared()
        db, p, tracking, _, record, cmd, research, source, result = values
        provider = Provider("wait")
        tool = client(values, ledger, versions, provider, timeout=2)
        pending = asyncio.create_task(tool.execute(request()))
        await provider.started.wait()
        await tracking.remove(p, record.id)
        policy = Policy()
        service = RuntimeService(
            repository=ledger, execution=None, authorization=policy, telemetry=Telemetry()
        )
        lifecycle = PostgresResearchLifecycle(db, service, policy)
        await lifecycle.reconcile()
        from pib.adapters.postgres.evidence_lifecycle import PostgresEvidenceLifecycle

        if purge_before_receipt:
            await lifecycle.expire(p, "before-receipt")
            await PostgresEvidenceLifecycle(db, service, policy).expire(p, "ledger-before-receipt")
        provider.release.set()
        if purge_before_receipt:
            with pytest.raises(PortError, match="OPERATION_NOT_STARTED"):
                await pending
            assert await ledger.operation(p, cmd.runtime_run_ref, request().operation_ref) is None
            assert (
                await ledger.get(p, cmd.runtime_run_ref)
            ).snapshot.usage.reserved_cost_usd == pytest.approx(0.02)
        else:
            assert (await pending).cost_usd == 0.01
            assert (
                await ledger.operation(p, cmd.runtime_run_ref, request().operation_ref)
            ).status == OperationStatus.SUCCEEDED
        assert (await ledger.get(p, cmd.runtime_run_ref)).snapshot.status == RunStatus.CANCELLED
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await tool.execute(request())
        with pytest.raises(PortError, match="RESEARCH_UNAVAILABLE"):
            await research.publish(p, cmd.run_ref, result)
        assert provider.calls == 1
        await lifecycle.expire(p, "terminal-purge")
        # The existing authorized evidence lifecycle also owns Runtime ledger erasure.
        await PostgresEvidenceLifecycle(db, service, policy).expire(p, "runtime-purge")
        assert await ledger.operation(p, cmd.runtime_run_ref, request().operation_ref) is None
        async with db.transaction() as cx:
            assert await (
                await cx.execute(
                    "SELECT 1 FROM pii.retention_run_revocations "
                    "WHERE owner_scope=%s AND run_id=%s",
                    (owner_scope(p), cmd.runtime_run_ref),
                )
            ).fetchone()

    run(exercise())
