"""Real SQL fences and financial receipts; no live sources or semantic calls."""

import asyncio
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.research_content import (
    PostgresResearchRuntimeRepository,
    inspection_permit,
)
from pib.application.capabilities import CapabilityPatch
from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.persistence.models import ConversationEvidence
from pib.persistence.research_execution import ResearchEvent, utc_now
from pib.runtime.models import RunStatus
from pib.runtime.records import OperationStatus, RuntimeOperationRecord
from pib.tools.research import InspectRequest
from tests.integration.test_integrated_research_storage import integrated_fixture
from tests.integration.test_research_storage import run
from tests.unit.test_public_source_acquisition import prepared

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)
ADMIN = Principal(user_id="synthetic-admin", roles=("ADMIN",))


async def settings(db, enabled):
    controls = PostgresCapabilities(db)
    current = await controls.current()
    return await controls.update(
        ADMIN,
        CapabilityPatch(
            expected_version=current.version,
            allow_fetch_all_public=True,
            allow_inspect_all_public=True,
            allow_store_all_public=enabled,
        ),
    )


async def fixture():
    values, sessions, launch, _, _ = await integrated_fixture()
    db, owner = values[:2]
    await settings(db, True)
    inspector, _, _, _ = prepared()
    inspector.capabilities = PostgresCapabilities(db)
    result = await inspector.inspect(
        InspectRequest(url="https://unlisted.example/doc"), "source:postgres"
    )
    permit = inspection_permit(result)
    operations = PostgresResearchRuntimeRepository(db, launch.start.versions)

    def source_check(stored):
        for url, ref in zip(stored.source_lineage, stored.lineage_rights_refs, strict=True):
            inspector.retained_permission(
                str(url),
                ref,
                display=stored.display_excerpt,
                permissions=stored.operation_permissions,
            )

    operations.source_check = sessions.source_storage_check = source_check
    conversation = "source-fence:" + launch.admission.run_ref
    await operations.create(
        launch.start,
        conversation,
        ConversationEvidence(
            evidence_ref=conversation,
            conversation_id=conversation,
            original_expression="Controlled source test",
            role="research_command",
        ),
        {},
    )
    created = await operations.get(owner, launch.start.agent_run_id)
    await operations.checkpoint(
        created.model_copy(
            update={
                "snapshot": created.snapshot.model_copy(
                    update={"revision": 1, "status": RunStatus.RUNNING}
                )
            }
        ),
        0,
    )
    return values, sessions, launch, operations, result, permit


def test_unconfigured_source_checker_grants_no_global_storage():
    async def scenario():
        values, sessions, launch, _, result, permit = await fixture()
        _, owner = values[:2]
        sessions.source_storage_check = None
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        assert await sessions.observations(owner, launch.admission.run_ref) == ()

    run(scenario())


def test_first_inspection_receipt_disable_preserves_charge_without_source_content():
    async def scenario():
        values, sessions, launch, operations, result, _ = await fixture()
        db, owner = values[:2]
        wrapper = ResearchBudgetOperations(
            operations, sessions, launch, SimpleNamespace(check=AsyncMock())
        )
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="source:first-receipt",
            kind="TOOL",
            status="STARTED",
            request_fingerprint="stable-acquisition-identity",
            attribution={"tool": "research.inspect", "cost_reservation": 0.01},
        )
        claimed = await wrapper.begin_operation(owner, operation)
        await settings(db, False)
        completed = claimed.model_copy(
            update={
                "status": OperationStatus.SUCCEEDED,
                "result": {
                    "content": result.model_dump(mode="json"),
                    "cost_usd": 0.006,
                },
            }
        )
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await wrapper.finish_operation(owner, completed, {"cost_usd": 0.006})
        receipt = await operations.operation(
            owner, launch.start.agent_run_id, operation.operation_ref
        )
        assert receipt.status == "FAILED" and receipt.result is None
        assert receipt.request_fingerprint == operation.request_fingerprint
        assert receipt.usage["cost_usd"] == 0.006
        assert await sessions.observations(owner, launch.admission.run_ref) == ()
        financial = await sessions.financial_status(owner, launch.admission.run_ref)
        assert financial.actual_cost_usd == 0.006 and financial.unsettled_operation_count == 0
        assert financial.unresolved_operation_count == 0

    run(scenario())


def test_exact_persisted_receipt_recovers_after_disable_without_rewriting_content():
    async def scenario():
        values, sessions, launch, operations, result, _ = await fixture()
        db, owner = values[:2]
        wrapper = ResearchBudgetOperations(
            operations, sessions, launch, SimpleNamespace(check=AsyncMock())
        )
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="source:existing-receipt",
            kind="TOOL",
            status="STARTED",
            request_fingerprint="existing-receipt-identity",
            attribution={"tool": "research.inspect", "cost_reservation": 0.01},
        )
        claimed = await wrapper.begin_operation(owner, operation)
        completed = claimed.model_copy(
            update={
                "status": OperationStatus.SUCCEEDED,
                "result": {"content": result.model_dump(mode="json"), "cost_usd": 0.006},
            }
        )
        await wrapper.finish_operation(owner, completed, {"cost_usd": 0.006})
        original = await operations.operation(
            owner, launch.start.agent_run_id, operation.operation_ref
        )
        await settings(db, False)
        assert await wrapper.begin_operation(owner, operation) == original
        await wrapper.finish_operation(owner, original, {"cost_usd": 0.006})
        assert (
            await operations.operation(owner, launch.start.agent_run_id, operation.operation_ref)
            == original
        )
        finance = await sessions.financial_status(owner, launch.admission.run_ref)
        assert finance.actual_cost_usd == 0.006 and finance.unsettled_operation_count == 0
        # Crash before SourcePermit persistence must not let a later prompt or
        # checkpoint ignore the already retained inspection receipt dependency.
        assert await sessions.permits(owner, launch.admission.run_ref) == ()
        new_operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="model:receipt-dependency",
            kind="MODEL",
            status="STARTED",
            request_fingerprint="receipt-dependency",
            request_snapshot={"input_json": result.observation.excerpt},
        )
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await operations.begin_operation(owner, new_operation)
        current = await operations.get(owner, launch.start.agent_run_id)
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await operations.checkpoint(
                current.model_copy(
                    update={
                        "working_state": {"source": result.observation.excerpt},
                        "snapshot": current.snapshot.model_copy(
                            update={"revision": current.snapshot.revision + 1}
                        ),
                    }
                ),
                current.snapshot.revision,
            )

    run(scenario())


def test_disable_blocks_new_content_and_checkpoint_but_keeps_history():
    async def scenario():
        values, sessions, launch, operations, result, permit = await fixture()
        db, owner = values[:2]
        await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        await settings(db, False)
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="model:new-content",
            kind="MODEL",
            status="STARTED",
            request_fingerprint="new-prompt",
            request_snapshot={"input_json": result.observation.excerpt},
        )
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await operations.begin_operation(owner, operation)
        current = await operations.get(owner, launch.start.agent_run_id)
        unsafe = current.model_copy(
            update={
                "working_state": {"source": result.observation.excerpt},
                "snapshot": current.snapshot.model_copy(
                    update={"revision": current.snapshot.revision + 1}
                ),
            }
        )
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await operations.checkpoint(unsafe, current.snapshot.revision)
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await sessions.event(
                owner,
                launch.admission.run_ref,
                ResearchEvent(
                    event_ref="source:late-event",
                    actor="researcher",
                    kind="research.action",
                    summary=result.observation.excerpt,
                    occurred_at=utc_now(),
                ),
            )
        assert (
            await operations.get(owner, launch.start.agent_run_id)
        ).working_state == current.working_state
        assert await sessions.observations(owner, launch.admission.run_ref) == (result.observation,)
        assert await sessions.permits(owner, launch.admission.run_ref) == (permit,)
        await settings(db, True)
        assert await operations.begin_operation(owner, operation)

    run(scenario())


def test_source_write_and_admin_disable_are_serialized_without_deleting_history(monkeypatch):
    async def scenario():
        values, sessions, launch, _, result, permit = await fixture()
        db, owner = values[:2]
        admitted, release = asyncio.Event(), asyncio.Event()
        original = PostgresCapabilities.in_transaction

        async def pause_after_fence(cls, cx, *, fence=False):
            value = await original(cx, fence=fence)
            if fence and not admitted.is_set():
                admitted.set()
                await asyncio.wait_for(release.wait(), 3)
            return value

        with monkeypatch.context() as patch:
            patch.setattr(PostgresCapabilities, "in_transaction", classmethod(pause_after_fence))
            writing = asyncio.create_task(
                sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
            )
            await asyncio.wait_for(admitted.wait(), 3)
            disabling = asyncio.create_task(settings(db, False))
            with pytest.raises(TimeoutError):
                await asyncio.wait_for(asyncio.shield(disabling), 0.05)
            release.set()
            await writing
            await disabling
        assert await sessions.observations(owner, launch.admission.run_ref) == (result.observation,)
        later = result.observation.model_copy(update={"observation_ref": "source:after-disable"})
        later_permit = permit.model_copy(update={"observation_ref": later.observation_ref})
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await sessions.store_source(owner, launch.admission.run_ref, later, later_permit)

    run(scenario())


@pytest.mark.parametrize("previously_claimed", [False, True])
def test_begin_denial_proves_fresh_non_dispatch_without_resetting_uncertain_claim(
    previously_claimed,
):
    async def scenario():
        values, sessions, launch, operations, result, permit = await fixture()
        db, owner = values[:2]
        await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        wrapper = ResearchBudgetOperations(
            operations, sessions, launch, SimpleNamespace(check=AsyncMock())
        )
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="model:before-dispatch",
            kind="MODEL",
            status="STARTED",
            request_fingerprint="stable-before-dispatch-identity",
            request_snapshot={"input_json": result.observation.excerpt},
            attribution={"cost_reservation": 0.01},
        )
        if previously_claimed:
            await wrapper.begin_operation(owner, operation)
        await settings(db, False)
        expected = (
            "AMBIGUOUS_OPERATION" if previously_claimed else "RESEARCH_CONTENT_STORAGE_DENIED"
        )
        with pytest.raises(PortError, match=expected):
            await wrapper.begin_operation(owner, operation)
        receipt = await operations.operation(
            owner, launch.start.agent_run_id, operation.operation_ref
        )
        assert receipt.request_fingerprint == operation.request_fingerprint
        finance = await sessions.financial_status(owner, launch.admission.run_ref)
        if previously_claimed:
            assert (
                receipt.status == "STARTED"
                and receipt.request_snapshot == operation.request_snapshot
            )
            assert finance.unsettled_operation_count == 1
        else:
            assert receipt.status == "FAILED" and receipt.request_snapshot is None
            assert receipt.attribution["financial_outcome"] == "NOT_DISPATCHED"
            assert receipt.usage["cost_usd"] == 0
            assert finance.unsettled_operation_count == 0 and finance.actual_cost_usd == 0

    run(scenario())
