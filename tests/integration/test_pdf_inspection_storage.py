"""Actual Linux parser and PostgreSQL fences; synthetic owners and originals only."""

import os
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.adapters.postgres.research_content import (
    PostgresResearchRuntimeRepository,
    inspection_permit,
)
from pib.adapters.postgres.research_execution import PostgresResearchSessions
from pib.agents.research.models import ResearchInspectionWindow
from pib.bootstrap.research_execution import ResearchBudgetOperations
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.runtime.policy import fail
from pib.runtime.records import OperationStatus, RuntimeOperationRecord
from tests.integration.test_global_source_storage_postgres import fixture, settings
from tests.integration.test_research_storage import run
from tests.pdf_support import pdf_bytes
from tests.unit.test_pdf_inspection import request
from tests.unit.test_public_source_acquisition import prepared

pytestmark = pytest.mark.skipif(
    sys.platform != "linux" or not os.environ.get("PIB_TEST_POSTGRES_DSN"),
    reason="isolated PostgreSQL and bounded Linux PDF worker required",
)


async def pdf_fixture():
    values, sessions, launch, operations, _, _ = await fixture()
    db, owner = values[:2]
    body = pdf_bytes()

    def page(req):
        return (
            httpx.Response(404)
            if req.url.path == "/robots.txt"
            else httpx.Response(200, headers={"content-type": "application/pdf"}, content=body)
        )

    inspector, _, _, _ = prepared(handler=page)
    inspector.capabilities = PostgresCapabilities(db)
    result = await inspector.inspect(
        request().model_copy(update={"url": "https://unlisted.example/report.pdf"}), "pdf:receipt"
    )
    assert result.status == "OK"
    wrapper = ResearchBudgetOperations(
        operations, sessions, launch, SimpleNamespace(check=AsyncMock())
    )
    operation = RuntimeOperationRecord(
        agent_run_id=launch.start.agent_run_id,
        operation_ref="pdf:receipt",
        kind="TOOL",
        status="STARTED",
        request_fingerprint="fixed-pdf-acquisition-identity",
        attribution={"tool": "research.inspect", "cost_reservation": 0},
    )
    claimed = await wrapper.begin_operation(owner, operation)
    completed = claimed.model_copy(
        update={
            "status": OperationStatus.SUCCEEDED,
            "result": {"content": result.model_dump(mode="json"), "cost_usd": 0},
        }
    )
    return values, sessions, launch, operations, wrapper, completed, result


def test_pdf_provenance_checkpoint_reload_owner_and_immutable_receipt():
    async def exercise():
        values, sessions, launch, operations, wrapper, completed, result = await pdf_fixture()
        db, owner = values[:2]
        await wrapper.finish_operation(owner, completed, {"cost_usd": 0})
        retained = await operations.operation(
            owner, launch.start.agent_run_id, completed.operation_ref
        )
        permit = inspection_permit(result)
        await sessions.store_source(owner, launch.admission.run_ref, result.observation, permit)
        window = ResearchInspectionWindow(
            observation_ref=result.observation.observation_ref,
            pdf=result.pdf,
            extraction_version=result.extraction_version,
            offset=result.text_offset,
            total_characters=result.total_characters,
            sections=result.sections,
            source_type=result.source_type,
            truncated=result.truncated,
        )
        current = await operations.get(owner, launch.start.agent_run_id)
        state = {"inspection_windows": [window.model_dump(mode="json")]}
        await operations.checkpoint(
            current.model_copy(
                update={
                    "working_state": state,
                    "snapshot": current.snapshot.model_copy(
                        update={"revision": current.snapshot.revision + 1}
                    ),
                }
            ),
            current.snapshot.revision,
        )
        restored = PostgresResearchRuntimeRepository(db, launch.start.versions)
        saved = await restored.get(owner, launch.start.agent_run_id)
        assert saved.working_state == state
        reader = PostgresResearchSessions(db)
        assert (await reader.observations(owner, launch.admission.run_ref))[0].pdf == result.pdf
        assert (await reader.permits(owner, launch.admission.run_ref))[0].pdf == result.pdf
        assert (
            await wrapper.begin_operation(
                owner,
                completed.model_copy(update={"status": OperationStatus.STARTED, "result": None}),
            )
            == retained
        )
        with pytest.raises(PortError):
            await reader.observations(Principal(user_id="another-owner"), launch.admission.run_ref)
        changed = permit.model_copy(
            update={"pdf": permit.pdf.model_copy(update={"page_number": 2})}
        )
        with pytest.raises(PortError, match="SOURCE_PERMIT_INVALID"):
            await sessions.store_source(
                owner, launch.admission.run_ref, result.observation, changed
            )

    run(exercise())


@pytest.mark.parametrize("change", ["disable", "expiry", "revoke"])
def test_pdf_rights_revalidated_before_new_model_and_checkpoint(monkeypatch, change):
    async def exercise():
        values, sessions, launch, operations, wrapper, completed, result = await pdf_fixture()
        db, owner = values[:2]
        await wrapper.finish_operation(owner, completed, {"cost_usd": 0})
        await sessions.store_source(
            owner, launch.admission.run_ref, result.observation, inspection_permit(result)
        )
        if change == "disable":
            await settings(db, False)
        elif change == "expiry":
            monkeypatch.setattr(
                "pib.adapters.postgres.research_content.utc_now", lambda: result.retention_until
            )
        else:

            def revoked(_):
                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CONTENT_STORAGE_DENIED")

            operations.source_check = sessions.source_storage_check = revoked
        operation = RuntimeOperationRecord(
            agent_run_id=launch.start.agent_run_id,
            operation_ref="pdf:stale-model",
            kind="MODEL",
            status="STARTED",
            request_fingerprint="pdf:fixed-model-identity",
            request_snapshot={"input_json": result.observation.excerpt},
            attribution={"cost_reservation": 0},
        )
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await wrapper.begin_operation(owner, operation)
        denied = await operations.operation(
            owner, launch.start.agent_run_id, operation.operation_ref
        )
        assert denied.status == "FAILED" and denied.request_snapshot is None
        assert denied.attribution["financial_outcome"] == "NOT_DISPATCHED"
        current = await operations.get(owner, launch.start.agent_run_id)
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await operations.checkpoint(
                current.model_copy(
                    update={
                        "snapshot": current.snapshot.model_copy(
                            update={"revision": current.snapshot.revision + 1}
                        )
                    }
                ),
                current.snapshot.revision,
            )
        finance = await sessions.financial_status(owner, launch.admission.run_ref)
        assert finance.actual_cost_usd == finance.unsettled_operation_count == 0

    run(exercise())


def test_pdf_permission_disable_before_receipt_stores_no_source_content():
    async def exercise():
        values, sessions, launch, operations, wrapper, completed, _ = await pdf_fixture()
        db, owner = values[:2]
        await settings(db, False)
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await wrapper.finish_operation(owner, completed, {"cost_usd": 0})
        receipt = await operations.operation(
            owner, launch.start.agent_run_id, completed.operation_ref
        )
        assert receipt.status == "FAILED" and receipt.result is None
        assert receipt.request_fingerprint == completed.request_fingerprint
        assert await sessions.observations(owner, launch.admission.run_ref) == ()

    run(exercise())
