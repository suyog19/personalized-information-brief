"""Finite owner-scoped DEV composition; no live identities or provider calls."""

import asyncio

import pytest
from pydantic import ValidationError

from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.bootstrap.research import (
    DevRecoveryAdmission,
    ResearchConfiguration,
    configured_research_capabilities,
)
from pib.bootstrap.research_execution import research_versions
from pib.identity.models import Principal
from pib.model.capacity import OutputCapacityPolicy
from pib.persistence.research_execution import utc_now
from pib.runtime.policy import fingerprint
from tests.unit.test_research_configuration import configuration
from tests.unit.test_research_product_service import OWNER, service_fixture


def configured(version="dev-recovery-admission-v0.1"):
    value = configuration()
    program = value.program.model_copy(
        update={
            "stage": "DEVELOPMENT",
            "limits": value.program.limits.model_copy(
                update={
                    "output_capacity_policy": OutputCapacityPolicy(),
                    "max_output_tokens": 8192,
                    **({"max_attempts": 1} if version == "dev-recovery-admission-v0.3" else {}),
                }
            ),
        }
    )
    admission = DevRecoveryAdmission(
        version=version,
        approval_ref="fixture-owner-dev-approval",
        program_ref=program.program_ref,
        program_fingerprint=fingerprint(program.model_dump(mode="json")),
        expires_at=program.expires_at,
        owners=(OWNER,),
    )
    return ResearchConfiguration.model_validate(
        {**value.model_dump(), "program": program, "dev_recovery": admission}
    )


@pytest.mark.parametrize("kind", ["funding", "unprofiled", "programme", "uat", "output"])
@pytest.mark.parametrize(
    "version",
    [
        "dev-recovery-admission-v0.1",
        "dev-recovery-admission-v0.2",
        "dev-recovery-admission-v0.3",
    ],
)
def test_dev_admission_cannot_attach_to_a_different_or_unbounded_programme(kind, version):
    data = configured(version).model_dump(mode="json")
    data["dev_recovery"]["version"] = version
    if kind == "funding":
        data["program"]["approved_budget_usd"] += 1
    elif kind == "unprofiled":
        data["program"]["limits"].pop("output_capacity_policy")
    elif kind == "programme":
        data["dev_recovery"]["program_ref"] = "other"
    elif kind == "uat":
        data["program"]["stage"] = "UAT"
    else:
        data["program"]["limits"]["max_output_tokens"] = 4096
    with pytest.raises(ValidationError):
        ResearchConfiguration.model_validate(data)


def test_owner_tenant_and_expiry_close_new_admission_without_changing_history(monkeypatch):
    now = utc_now()
    monkeypatch.setattr("pib.bootstrap.research.utc_now", lambda: now)
    admission = configured().dev_recovery
    assert admission is not None and admission.permits(OWNER)
    assert not admission.permits(Principal(user_id="other"))
    assert not admission.permits(OWNER.model_copy(update={"tenant_id": "other-tenant"}))
    expired = admission.model_copy(update={"expires_at": now})
    assert not expired.permits(OWNER)

    async def exercise():
        service, record, *_ = service_fixture()
        service.admission_check = admission.permits
        await service.start(OWNER, record.id, record.edit_token)
        original = service.sessions.value
        service.admission_check = expired.permits
        assert not await service.available(OWNER, record.id)
        assert service.sessions.value == original

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "version",
    [
        "dev-recovery-admission-v0.1",
        "dev-recovery-admission-v0.2",
        "dev-recovery-admission-v0.3",
    ],
)
def test_pins_are_dev_only_validate_dependencies_and_do_not_change_defaults(monkeypatch, version):
    value = configured(version)
    value = ResearchConfiguration.model_validate(
        {
            **value.model_dump(),
            "dev_recovery": {**value.dev_recovery.model_dump(), "version": version},
        }
    )
    baseline = research_capability_snapshot(
        inspection_denial_guard=True, selected_writing_version="v0.3"
    )
    monkeypatch.delenv("PIB_DEPLOYMENT_ENVIRONMENT", raising=False)
    with pytest.raises(ValueError, match="DEV environment"):
        configured_research_capabilities(value)
    assert configured_research_capabilities(configuration()) == baseline
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    snapshot = configured_research_capabilities(value)
    service, record, *_ = service_fixture()
    service.program = value.program
    service.versions = research_versions(value.program)
    service.research_capabilities = snapshot
    service.admission_check = value.dev_recovery.permits
    asyncio.run(service.start(OWNER, record.id, record.edit_token))
    start = service.sessions.value.start
    versions = component_versions(start)
    for name in (
        "research-review-remedy",
        "research-sequence-feasibility",
        "research-review-acquisition",
    ):
        assert versions[name] == "v0.1"
        assert name not in baseline["versions"]
    if version in {"dev-recovery-admission-v0.2", "dev-recovery-admission-v0.3"}:
        assert versions["research-evidence-gap-recovery"] == "v0.3"
        assert versions["research-locator-judgment"] == "v0.1"
    else:
        assert versions["research-evidence-gap-recovery"] == "v0.2"
        assert "research-locator-judgment" not in versions
    if version == "dev-recovery-admission-v0.3":
        assert versions["research-correction-privacy"] == "v0.1"
    else:
        assert "research-correction-privacy" not in versions
