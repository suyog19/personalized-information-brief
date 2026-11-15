"""PIB admission and internal Research Again identities, never semantic-quality evidence."""

import asyncio
import shutil

import pytest

from pib.application.models import ProductError
from pib.persistence.research_execution import ResearchLaunch
from tests.presentation_support import OWNER
from tests.unit.test_research_product_service import service_fixture
from tests.unit.test_snapshot_tools import ROOT, tools


def test_new_run_modes_lost_ack_release_pin_restart_and_financial_refusal(tmp_path):
    root = tmp_path / "library"
    shutil.copytree(ROOT, root)

    async def exercise():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        service.demo_source_root = root
        first = await service.start(OWNER, record.id, record.edit_token, source_mode="SNAPSHOT")
        admitted = sessions.value
        pin = first["source_binding"]["release_sha256"]
        # A later unavailable active pointer cannot rebind a recovered command.
        (root / "active.json").write_text('{"release_sha256":"' + "0" * 64 + '"}')
        repeated = await service.start(OWNER, record.id, record.edit_token, source_mode="SNAPSHOT")
        assert repeated["run_id"] == first["run_id"]
        assert repeated["source_binding"]["release_sha256"] == pin
        assert len(orchestrator.calls) == 1
        sessions.launches[first["run_id"]] = ResearchLaunch.model_validate_json(
            admitted.model_dump_json()
        )
        # No new successor while active or with unsettled exposure, including mode changes.
        with pytest.raises(ProductError):
            await service.start(
                OWNER,
                record.id,
                record.edit_token,
                source_mode="LIVE",
                previous_run=first["run_id"],
            )
        sessions.runtime.snapshot.status = "COMPLETED"
        sessions.finance = sessions.finance.model_copy(update={"unsettled_operation_count": 1})
        with pytest.raises(ProductError):
            await service.start(
                OWNER,
                record.id,
                record.edit_token,
                source_mode="LIVE",
                previous_run=first["run_id"],
            )
        sessions.finance = sessions.finance.model_copy(update={"unsettled_operation_count": 0})
        second = await service.start(
            OWNER, record.id, record.edit_token, source_mode="LIVE", previous_run=first["run_id"]
        )
        assert second["run_id"] != first["run_id"]
        assert second["source_binding"]["mode"] == "LIVE"
        assert sessions.launches[first["run_id"]].admission.source_binding.release_sha256 == pin
        with pytest.raises(ProductError):
            await service.start(
                OWNER,
                record.id,
                record.edit_token,
                source_mode="SNAPSHOT",
                previous_run=first["run_id"],
            )

    asyncio.run(exercise())


def test_non_demo_source_command_rejected_and_launch_binding_cannot_change():
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        with pytest.raises(ProductError, match="INVALID_REQUEST"):
            await service.start(OWNER, record.id, record.edit_token, source_mode="SNAPSHOT")
        assert not sessions.admits

    asyncio.run(exercise())


def test_snapshot_catalog_exception_does_not_admit_other_controlled_providers(tmp_path):
    from pib.bootstrap.research import AuthorizedResearchTools
    from tests.unit.test_research_configuration import configuration

    provider, library, _ = tools()
    config = configuration()
    path = tmp_path / "research.json"
    path.write_text(config.model_dump_json(), encoding="utf-8")
    ordinary = AuthorizedResearchTools(provider, None, path, config)
    assert ordinary.discovery_catalog() == ()
    snapshot = AuthorizedResearchTools(
        provider, None, path, config, snapshot_root=ROOT, snapshot_release=library.digest
    )
    assert {c.provider_ref for c in snapshot.discovery_catalog()} == {"pib-snapshot"}
    assert ordinary.discovery_catalog() == ()  # No process-global mode mutation.
