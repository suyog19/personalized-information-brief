"""Optional immutable admission pins, without changing the strict Runtime envelope."""

from copy import deepcopy

import pytest

from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import PortError
from tests.presentation_support import OWNER, run
from tests.unit.test_research_product_service import service_fixture


def legacy_snapshot():
    value = research_capability_snapshot()
    value["versions"].pop("research-evidence-gap-recovery")
    value["versions"].pop("research-finishing-capacity")
    value["versions"].pop("research-correction-context")
    return value


@pytest.mark.parametrize("pin,expected", [(None, "v0.1"), ("legacy", "v0.1"), ("new", "v0.2")])
def test_real_application_admission_pins_new_contract_without_changing_root(pin, expected):
    async def exercise():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        root = research_versions(service.program)
        assert root.capability_versions["research-evidence-gap-recovery"] == "v0.1"
        assert root.capability_versions["research-finishing-capacity"] == "v0.1"
        service.versions = root
        service.research_capabilities = (
            None
            if pin is None
            else legacy_snapshot()
            if pin == "legacy"
            else research_capability_snapshot()
        )
        await service.start(OWNER, record.id, record.edit_token)
        retained = deepcopy(sessions.value.start.model_dump(mode="json"))
        assert sessions.value.start.versions == root
        assert (
            component_versions(sessions.value.start)["research-evidence-gap-recovery"] == expected
        )
        assert component_versions(sessions.value.start)["research-finishing-capacity"] == expected
        # Current defaults cannot rebind an existing accepted launch on re-entry.
        service.research_capabilities = research_capability_snapshot()
        await service.start(OWNER, record.id, record.edit_token)
        assert sessions.value.start.model_dump(mode="json") == retained
        assert (
            component_versions(sessions.value.start)["research-evidence-gap-recovery"] == expected
        )

    run(exercise())


@pytest.mark.parametrize("version", ["v0.1", "v0.3", "fabricated", None])
def test_unsupported_explicit_snapshot_recovery_pin_is_rejected(version):
    service, record, _, _, _, _, _, _ = service_fixture()
    snapshot = research_capability_snapshot()
    snapshot["versions"]["research-evidence-gap-recovery"] = version
    start = record.start.model_copy(update={"input": {"research_capabilities": snapshot}})
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(start)


def test_old_snapshot_retains_prior_inspection_versions_and_root_capacity():
    service, record, _, _, _, _, _, _ = service_fixture()
    root = research_versions(service.program)
    snapshot = legacy_snapshot()
    snapshot["versions"]["research-inspection-feedback"] = "v0.1"
    start = record.start.model_copy(
        update={"versions": root, "input": {"research_capabilities": snapshot}}
    )
    effective = component_versions(start)
    assert effective["research-evidence-gap-recovery"] == "v0.1"
    assert effective["research-inspection-feedback"] == "v0.1"
    assert effective["html-inspection"] == "v0.2"
    assert effective["pdf-inspection"] == "v0.1"
    assert effective["research-finishing-capacity"] == "v0.1"


@pytest.mark.parametrize("version", ["v0.1", "v0.3", "fabricated", None])
def test_unsupported_explicit_snapshot_capacity_pin_is_rejected(version):
    _, record, _, _, _, _, _, _ = service_fixture()
    snapshot = research_capability_snapshot()
    snapshot["versions"]["research-finishing-capacity"] = version
    start = record.start.model_copy(update={"input": {"research_capabilities": snapshot}})
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(start)


def test_pre_capacity_optional_snapshot_keeps_independent_gap_reference_pin():
    service, record, _, _, _, _, _, _ = service_fixture()
    snapshot = research_capability_snapshot()
    snapshot["versions"].pop("research-finishing-capacity")
    start = record.start.model_copy(
        update={
            "versions": research_versions(service.program),
            "input": {"research_capabilities": snapshot},
        }
    )
    assert component_versions(start)["research-finishing-capacity"] == "v0.1"
    assert component_versions(start)["research-evidence-gap-recovery"] == "v0.2"
