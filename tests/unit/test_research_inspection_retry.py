"""Failed page reads borrow the recovery quota only where recovery cannot use it."""

import pytest

from pib.agents.research.inspection_retry import (
    FAILED_INSPECTIONS,
    INSPECTION_RETRY,
    INSPECTION_RETRY_ENV,
    INSPECTION_RETRY_VERSION,
    record_inspection_outcome,
    retry_credit,
)
from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.core.errors import PortError
from pib.model.capacity import OutputCapacityPolicy
from pib.tools.research import SourceToolStatus
from tests.unit.test_research_product_service import service_fixture


@pytest.mark.parametrize(
    "status,counted",
    [
        (SourceToolStatus.DENIED, True),
        (SourceToolStatus.UNAVAILABLE, True),
        (SourceToolStatus.OK, False),
        (SourceToolStatus.INVALID, False),
    ],
)
def test_only_denied_and_unavailable_reads_are_counted(status, counted):
    state: dict[str, object] = {}
    record_inspection_outcome(state, status)
    record_inspection_outcome(state, status)
    assert state.get(FAILED_INSPECTIONS, 0) == (2 if counted else 0)


def test_credit_never_exceeds_the_recovery_quota_and_rejects_corrupt_state():
    assert retry_credit({}, 2) == 0
    assert retry_credit({FAILED_INSPECTIONS: 1}, 2) == 1
    assert retry_credit({FAILED_INSPECTIONS: 5}, 2) == 2
    for corrupt in (-1, "2", 1.0, True):
        with pytest.raises(ValueError):
            retry_credit({FAILED_INSPECTIONS: corrupt}, 2)


def demo_start(mutation=None):
    _, stored, *_ = service_fixture()
    snapshot = research_capability_snapshot()
    versions = snapshot["versions"]
    versions["research-sequence-feasibility"] = "v0.1"
    versions["research-correction-privacy"] = "v0.1"
    versions[INSPECTION_RETRY] = INSPECTION_RETRY_VERSION
    root = stored.start.versions.model_copy(
        update={
            "capability_versions": {
                **stored.start.versions.capability_versions,
                "research-revision": "v0.2",
                "model-post-response-child": "v0.1",
            }
        }
    )
    if mutation == "wrong-version":
        versions[INSPECTION_RETRY] = "v0.2"
    elif mutation == "missing-sequence":
        versions.pop("research-sequence-feasibility")
        versions.pop("research-correction-privacy")
    elif mutation == "missing-privacy":
        versions.pop("research-correction-privacy")
    elif mutation == "acquisition":
        versions["research-review-remedy"] = "v0.1"
        versions["research-review-acquisition"] = "v0.1"
    elif mutation == "qualified-gap":
        versions["research-evidence-gap-recovery"] = "v0.3"
    elif mutation == "root":
        root.capability_versions[INSPECTION_RETRY] = INSPECTION_RETRY_VERSION
    return stored.start.model_copy(
        update={
            "versions": root,
            "limits": stored.start.limits.model_copy(
                update={"output_capacity_policy": OutputCapacityPolicy(), "max_attempts": 1}
            ),
            "input": {"research_capabilities": snapshot},
        }
    )


def test_demo_pin_is_admitted_and_dispatched_with_its_dependencies():
    effective = component_versions(demo_start())
    assert effective[INSPECTION_RETRY] == INSPECTION_RETRY_VERSION
    assert effective["research-sequence-feasibility"] == "v0.1"


@pytest.mark.parametrize(
    "mutation",
    [
        "wrong-version",
        "missing-sequence",
        "missing-privacy",
        "acquisition",
        "qualified-gap",
        "root",
    ],
)
def test_pin_without_declined_recovery_or_outside_the_snapshot_is_refused(mutation):
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(demo_start(mutation))


def test_snapshots_without_the_pin_are_unchanged():
    assert INSPECTION_RETRY not in research_capability_snapshot()["versions"]
    start = demo_start()
    start.input["research_capabilities"]["versions"].pop(INSPECTION_RETRY)
    assert INSPECTION_RETRY not in component_versions(start)


def demo_environment(monkeypatch):
    for key, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    }.items():
        monkeypatch.setenv(key, value)
    for key in ("PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN"):
        monkeypatch.delenv(key, raising=False)


def test_flag_pins_the_version_only_for_the_academic_demo_correction_profile(monkeypatch):
    from datetime import UTC, datetime

    from pib.bootstrap.demo_setup import CAPACITY_PROFILE, DemoSettings
    from pib.bootstrap.research import configured_research_capabilities
    from pib.persistence.research_execution import ACADEMIC_DEMO_CORRECTION_PROFILE

    demo_environment(monkeypatch)
    legacy = DemoSettings(
        installation="a" * 32, created_at=datetime.now(UTC), capacity_profile=CAPACITY_PROFILE
    )
    corrected = legacy.model_copy(update={"capacity_profile": ACADEMIC_DEMO_CORRECTION_PROFILE})
    config = corrected.configuration()

    monkeypatch.delenv(INSPECTION_RETRY_ENV, raising=False)
    baseline = configured_research_capabilities(config)["versions"]
    assert isinstance(baseline, dict) and INSPECTION_RETRY not in baseline

    monkeypatch.setenv(INSPECTION_RETRY_ENV, "1")
    pinned = configured_research_capabilities(config)["versions"]
    assert pinned == {**baseline, INSPECTION_RETRY: INSPECTION_RETRY_VERSION}
    # The retained programme and capacity are untouched: no installation amendment.
    assert corrected.configuration() == config

    with pytest.raises(ValueError, match="Inspection retry allowance requires"):
        configured_research_capabilities(legacy.configuration())

    monkeypatch.setenv(INSPECTION_RETRY_ENV, "true")
    assert INSPECTION_RETRY not in configured_research_capabilities(config)["versions"]
