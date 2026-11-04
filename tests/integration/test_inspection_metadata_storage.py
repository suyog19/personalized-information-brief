"""Real receipt/checkpoint/model fences for failed source menus; no external calls."""

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.adapters.postgres.capabilities import PostgresCapabilities
from pib.bootstrap.research_execution import ResearchBudgetOperations, _AuthorizedResearchModel
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.runtime.records import OperationStatus, RuntimeOperationRecord
from tests.integration.test_global_source_storage_postgres import fixture, settings
from tests.integration.test_research_storage import run
from tests.unit.test_inspection_feedback import request
from tests.unit.test_inspection_metadata_authority import menu
from tests.unit.test_public_source_acquisition import prepared

pytestmark = pytest.mark.skipif(
    not os.environ.get("PIB_TEST_POSTGRES_DSN"), reason="isolated PostgreSQL required"
)


async def failed_fixture(extraction_version=None):
    values, sessions, launch, operations, _, _ = await fixture()
    db, owner = values[:2]
    inspector, _, _, _ = prepared(handler=menu)
    inspector.capabilities = PostgresCapabilities(db)
    result = await inspector.inspect(
        request(url="https://unlisted.example/doc", extraction_version=extraction_version),
        "menu:failed",
    )
    assert result.metadata_version == "v0.1" and result.observation is None
    wrapper = ResearchBudgetOperations(
        operations, sessions, launch, SimpleNamespace(check=AsyncMock())
    )
    operation = RuntimeOperationRecord(
        agent_run_id=launch.start.agent_run_id,
        operation_ref="menu:failed",
        kind="TOOL",
        status="STARTED",
        request_fingerprint="stable-menu-identity",
        attribution={"tool": "research.inspect", "cost_reservation": 0.01},
    )
    claimed = await wrapper.begin_operation(owner, operation)
    completed = claimed.model_copy(
        update={
            "status": OperationStatus.SUCCEEDED,
            "result": {"content": result.model_dump(mode="json"), "cost_usd": 0.006},
        }
    )
    return values, sessions, launch, operations, wrapper, completed, result


@pytest.mark.parametrize("extraction_version", [None, "v0.2"])
def test_failed_menu_permission_disabled_race_preserves_charge_without_content(extraction_version):
    async def exercise():
        values, sessions, launch, operations, wrapper, completed, _ = await failed_fixture(
            extraction_version
        )
        db, owner = values[:2]
        await settings(db, False)
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await wrapper.finish_operation(owner, completed, {"cost_usd": 0.006})
        receipt = await operations.operation(
            owner, launch.start.agent_run_id, completed.operation_ref
        )
        assert receipt.status == "FAILED" and receipt.result is None
        assert receipt.request_fingerprint == completed.request_fingerprint
        finance = await sessions.financial_status(owner, launch.admission.run_ref)
        assert finance.actual_cost_usd == 0.006 and finance.unsettled_operation_count == 0
        assert await sessions.inspection_metadata(owner, launch.admission.run_ref) == {}
        assert await sessions.observations(owner, launch.admission.run_ref) == ()

    run(exercise())


@pytest.mark.parametrize("change", ["disable", "expiry", "revoke"])
@pytest.mark.parametrize("extraction_version", [None, "v0.2"])
def test_retained_failed_menu_revalidated_on_context_model_and_checkpoint(
    monkeypatch, change, extraction_version
):
    async def exercise():
        values, sessions, launch, operations, wrapper, completed, result = await failed_fixture(
            extraction_version
        )
        db, owner = values[:2]
        await wrapper.finish_operation(owner, completed, {"cost_usd": 0.006})
        retained = await operations.operation(
            owner, launch.start.agent_run_id, completed.operation_ref
        )
        run_ref = launch.admission.run_ref
        assert await sessions.inspection_metadata(owner, run_ref) == {
            completed.operation_ref: result
        }
        assert await sessions.permits(owner, run_ref) == ()
        assert await sessions.observations(owner, run_ref) == ()
        current = await operations.get(owner, launch.start.agent_run_id)
        saved = current.model_copy(
            update={
                "working_state": {"attempt": completed.operation_ref},
                "snapshot": current.snapshot.model_copy(
                    update={"revision": current.snapshot.revision + 1}
                ),
            }
        )
        await operations.checkpoint(saved, current.snapshot.revision)
        with pytest.raises(PortError):
            await sessions.inspection_metadata(Principal(user_id="another-owner"), run_ref)
        if change == "disable":
            await settings(db, False)
        elif change == "expiry":
            monkeypatch.setattr(
                "pib.adapters.postgres.research_content.utc_now", lambda: result.retention_until
            )
        else:

            def revoked(_):
                from pib.core.errors import ErrorCategory
                from pib.runtime.policy import fail

                raise fail(ErrorCategory.AUTHORIZATION_DENIED, "RESEARCH_CONTENT_STORAGE_DENIED")

            operations.source_check = sessions.source_storage_check = revoked
        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await sessions.inspection_metadata(owner, run_ref)

        # The previously constructed prompt remains unusable at model release.
        async def revalidate(*_):
            await sessions.inspection_metadata(owner, run_ref)

        provider = SimpleNamespace(generate=AsyncMock())
        model = _AuthorizedResearchModel(
            provider,
            SimpleNamespace(check=AsyncMock()),
            SimpleNamespace(revalidate_evidence=revalidate),
            owner,
            run_ref,
            AsyncMock(),
        )
        from pib.agents.research.models import ResearchDecision
        from pib.model.models import ModelRequest

        with pytest.raises(PortError, match="RESEARCH_CONTENT_STORAGE_DENIED"):
            await model.generate(
                ModelRequest(
                    operation_ref="model:stale-menu",
                    prompt_version="fixture",
                    instructions="Controlled request",
                    output_schema_version="fixture",
                    max_output_tokens=100,
                    input_json=result.model_dump_json(),
                ),
                ResearchDecision,
            )
        provider.generate.assert_not_called()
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
        # Exact receipt recovery is immutable; no source re-acquisition or ledger replay.
        assert (
            await wrapper.begin_operation(
                owner,
                completed.model_copy(update={"status": OperationStatus.STARTED, "result": None}),
            )
            == retained
        )

    run(exercise())
