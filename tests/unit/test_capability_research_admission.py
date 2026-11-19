from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.application.capabilities import CapabilitySettings
from pib.application.models import ProductError
from tests.presentation_support import OWNER, run
from tests.unit.test_research_product_service import service_fixture


def test_admin_flag_replaces_reference_for_new_recurring_admission():
    async def scenario():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        service.program = service.program.model_copy(update={"recurring_approval_ref": "historic"})
        with pytest.raises(ProductError, match="RECURRING_MONITORING_DISABLED"):
            await service.start(OWNER, record.id, record.edit_token, execution_key="occ:test")
        service.program = service.program.model_copy(update={"recurring_approval_ref": None})
        reader = AsyncMock(return_value=CapabilitySettings(enable_recurring_monitoring=True))
        service.capabilities = SimpleNamespace(current=reader)
        result = await service.start(OWNER, record.id, record.edit_token, execution_key="occ:test")
        assert result["scheduled"] and sessions.admits == 1 and len(orchestrator.calls) == 1
        reader.return_value = CapabilitySettings(enable_recurring_monitoring=False)
        with pytest.raises(ProductError, match="RECURRING_MONITORING_DISABLED"):
            await service.start(OWNER, record.id, record.edit_token, execution_key="occ:next")
        assert sessions.admits == 1 and len(orchestrator.calls) == 1

    run(scenario())


def test_switch_change_does_not_reenter_or_rebind_existing_research():
    async def scenario():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        reader = AsyncMock(return_value=CapabilitySettings())
        service.capabilities = SimpleNamespace(current=reader)
        result = await service.start(OWNER, record.id, record.edit_token)
        original = sessions.launches[result["run_id"]]
        assert original.start.input["admin_capabilities"]["enable_brief_composition"] is False
        reader.return_value = CapabilitySettings(version=1, enable_brief_composition=True)
        repeated = await service.start(OWNER, record.id, record.edit_token)
        assert repeated["run_id"] == result["run_id"]
        assert sessions.launches[result["run_id"]] == original
        assert len(orchestrator.calls) == sessions.admits == 1

    run(scenario())


def test_new_admissions_explicitly_version_bounded_correction_policy():
    from datetime import UTC, datetime

    from pib.bootstrap.research_execution import research_versions
    from pib.runtime.policy import fingerprint
    from tests.integration.test_integrated_research_storage import program

    approved = program().model_copy(
        update={
            "program_ref": "compatibility-fixture",
            "expires_at": datetime(2027, 1, 1, tzinfo=UTC),
            "recurring_approval_ref": "historic",
            "brief_composition_approval_ref": "historic",
        }
    )
    # New admissions declare the changed policy; retained launches keep their own envelope.
    current = research_versions(approved)
    assert current.capability_versions["research-revision"] == "v0.2"
    assert fingerprint(current.model_dump(mode="json")) != (
        "70a223c679ce2fefee69832ae13ee2eba877b9fdb31c584a2bc6de47cdfb1526"
    )


def test_disable_during_reconciliation_does_not_mark_a_valid_schedule_blocked():
    from pib.application.fulfilment import FulfilmentService

    async def scenario():
        repository = SimpleNamespace(
            records=AsyncMock(return_value=(SimpleNamespace(id="tracking:test"),)),
            current=AsyncMock(),
            transition=AsyncMock(),
        )
        service = FulfilmentService(repository, None, None, None, None)
        service.reconcile = AsyncMock(side_effect=ProductError("RECURRING_MONITORING_DISABLED"))
        await service.sweep()
        repository.current.assert_not_called()
        repository.transition.assert_not_called()

    run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
def test_quote_source_span_is_new_admission_only(pinned):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )

    async def scenario():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        service.research_capabilities = research_capability_snapshot(quote_source_span=pinned)
        service.versions = service.versions.model_copy(
            update={
                "capability_versions": {
                    **service.versions.capability_versions,
                    "research-quote-source-span": "v0.1",
                }
            }
        )
        await service.start(OWNER, record.id, record.edit_token)
        start = sessions.value.start
        assert (component_versions(start).get("research-quote-source-span") == "v0.1") == pinned
        invalid = start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": {
                        **start.input["research_capabilities"],
                        "versions": {
                            **start.input["research_capabilities"]["versions"],
                            "research-quote-source-span": "v999",
                        },
                    },
                }
            }
        )
        with pytest.raises(Exception, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(invalid)

    run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
def test_checkpoint_reference_pin_is_unconditional_and_legacy_snapshot_cannot_inherit_it(pinned):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )

    async def scenario():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        # Snapshot omission represents an older accepted launch. Even a new
        # envelope must not silently enable the new response grammar for it.
        service.research_capabilities = research_capability_snapshot(checkpoint_references=pinned)
        service.versions = service.versions.model_copy(
            update={
                "capability_versions": {
                    **service.versions.capability_versions,
                    "research-checkpoint-references": "v0.1",
                }
            }
        )
        await service.start(OWNER, record.id, record.edit_token)
        start = sessions.value.start
        assert not start.input["admin_capabilities"]["enable_world_knowledge"]
        assert (component_versions(start).get("research-checkpoint-references") == "v0.1") == pinned
        changed = {
            **start.input["research_capabilities"]["versions"],
            "research-checkpoint-references": "v999",
        }
        unsupported = start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": {
                        **start.input["research_capabilities"],
                        "versions": changed,
                    },
                }
            }
        )
        with pytest.raises(Exception, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(unsupported)

    run(scenario())


@pytest.mark.parametrize("correction", [False, True])
@pytest.mark.parametrize("enabled", [False, True])
def test_attention_correction_snapshot_preserves_legacy_and_admin_admission(correction, enabled):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )

    async def scenario():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        service.research_capabilities = research_capability_snapshot(
            attention_correction=correction
        )
        service.capabilities = SimpleNamespace(
            current=AsyncMock(
                return_value=CapabilitySettings(
                    enable_attention_intelligence=enabled,
                )
            )
        )
        service.versions = service.versions.model_copy(
            update={
                "capability_versions": {
                    **service.versions.capability_versions,
                    "attention-correction": "v0.1",
                }
            }
        )
        await service.start(OWNER, record.id, record.edit_token)
        actual = component_versions(sessions.value.start)
        assert (actual.get("attention-correction") == "v0.1") == (enabled and correction)
        assert not service.program.attention_approval_ref

    run(scenario())


@pytest.mark.parametrize("pinned,enabled", [(True, True), (False, True), (True, False)])
def test_commitment_authority_requires_exact_attentive_admission_pin(pinned, enabled):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )

    async def scenario():
        key = "attention-commitment-authority"
        service, record, _, _, sessions, _, _, _ = service_fixture()
        service.research_capabilities = (
            research_capability_snapshot()
            if pinned
            else research_capability_snapshot(attention_commitment_authority=False)
        )
        service.capabilities = SimpleNamespace(
            current=AsyncMock(
                return_value=CapabilitySettings(enable_attention_intelligence=enabled)
            )
        )
        await service.start(OWNER, record.id, record.edit_token)
        start = sessions.value.start
        assert (component_versions(start).get(key) == "v0.1") == (pinned and enabled)

        without_snapshot = start.model_copy(
            update={"input": {k: v for k, v in start.input.items() if k != "research_capabilities"}}
        )
        assert key not in component_versions(without_snapshot)

        snapshot = start.input["research_capabilities"]
        unsupported = start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": {
                        **snapshot,
                        "versions": {**snapshot["versions"], key: "v999"},
                    },
                }
            }
        )
        root_pin = start.model_copy(
            update={
                "versions": start.versions.model_copy(
                    update={
                        "capability_versions": {**start.versions.capability_versions, key: "v0.1"}
                    }
                )
            }
        )
        for invalid in (unsupported, root_pin):
            with pytest.raises(Exception, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
                component_versions(invalid)

    run(scenario())


@pytest.mark.parametrize("pinned", [False, True])
def test_reviewed_quotation_delivery_binds_the_admitted_pilot_contract(pinned):
    from pib.application.research_capabilities import (
        component_versions,
        research_capability_snapshot,
    )
    from pib.core.brief_quotation import QUOTATION_DELIVERY_CAPABILITY, QUOTATION_DELIVERY_VERSION

    async def scenario():
        service, record, _, _, sessions, _, _, _ = service_fixture()
        snapshot = research_capability_snapshot(reader_composition=False)
        snapshot["versions"]["brief-selected-writing"] = "v0.2"
        if pinned:
            snapshot["versions"][QUOTATION_DELIVERY_CAPABILITY] = QUOTATION_DELIVERY_VERSION
        service.research_capabilities = snapshot
        service.capabilities = SimpleNamespace(
            current=AsyncMock(
                return_value=CapabilitySettings(
                    enable_brief_composition=True, enable_attention_intelligence=True
                )
            )
        )
        await service.start(OWNER, record.id, record.edit_token)
        start = sessions.value.start
        assert (QUOTATION_DELIVERY_CAPABILITY in component_versions(start)) is pinned

        mismatched = start.model_copy(
            update={
                "input": {
                    **start.input,
                    "research_capabilities": {
                        **snapshot,
                        "versions": {
                            **snapshot["versions"],
                            "brief-selected-writing": "v0.1",
                            QUOTATION_DELIVERY_CAPABILITY: QUOTATION_DELIVERY_VERSION,
                        },
                    },
                }
            }
        )
        with pytest.raises(Exception, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(mismatched)

    run(scenario())
