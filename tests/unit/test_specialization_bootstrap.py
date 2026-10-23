"""Trusted composition and owner-scoped receipts; no live model, IAM or database calls."""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.bootstrap.conversation_execution import conversation_versions
from pib.bootstrap.durable_runtime import compose_durable, deployed_versions
from pib.bootstrap.focused_investigations import focused_versions
from pib.bootstrap.specialization import SpecializationPolicy
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.runtime.models import ResourceLimits, ResourceUsage, RunSnapshot
from pib.runtime.policy import compatible
from pib.runtime.records import AgentRunRecord
from pib.specialization import SkillApproval, SpecializationCatalog
from pib.specialization.domains import LEGACY_AI_ML_RESEARCH
from tests.presentation_support import run


def record():
    now = datetime(2026, 10, 20, tzinfo=UTC)
    versions = deployed_versions("scripted", "fixture")
    return AgentRunRecord(
        snapshot=RunSnapshot(
            agent_run_id="run:owned",
            status="RUNNING",
            revision=1,
            versions=versions,
            usage=ResourceUsage(),
        ),
        principal=Principal(user_id="owner"),
        conversation_id="conversation:owned",
        agent_definition=versions.agent_definition,
        limits=ResourceLimits(),
        working_state={"history": [], "iteration": 0},
        created_at=now,
        updated_at=now,
    )


def binding():
    current = record()
    repository = SimpleNamespace(
        get=AsyncMock(return_value=current), operation=AsyncMock(return_value=None)
    )
    authorization = SimpleNamespace(authorize=AsyncMock(return_value=SimpleNamespace(allowed=True)))
    policy = SpecializationPolicy(SpecializationCatalog(), (), "approved:test-configuration")
    current = current.model_copy(
        update={
            "snapshot": current.snapshot.model_copy(
                update={"versions": policy.versions(current.snapshot.versions)}
            )
        }
    )
    repository.get.return_value = current
    return policy, repository, authorization, current


def test_policy_pins_admission_while_research_evidence_and_runtime_usage_evolve():
    async def exercise():
        policy, repository, authorization, current = binding()
        session = await policy.resolver(repository, authorization)(
            current.principal, current.snapshot.agent_run_id
        )
        repository.get.return_value = current.model_copy(
            update={
                "working_state": {
                    "history": [{"summary": "A fresh inspected source"}],
                    "iteration": 1,
                }
            }
        )
        await session.revalidate()
        second = await policy.resolver(repository, authorization)(
            current.principal, current.snapshot.agent_run_id
        )
        assert second.revision_ref == session.revision_ref
        assert {call.args[0].action for call in authorization.authorize.call_args_list} == {
            "pii.runtime.recover"
        }
        await session.load_record("selection:owned")
        repository.operation.assert_awaited_once_with(
            current.principal, current.snapshot.agent_run_id, "selection:owned"
        )

    run(exercise())


@pytest.mark.parametrize("change", ["owner", "cancelled", "iam", "meaning", "versions"])
def test_policy_revalidates_owner_authority_liveness_and_meaning_before_reuse(change):
    async def exercise():
        policy, repository, authorization, current = binding()
        session = await policy.resolver(repository, authorization)(
            current.principal, current.snapshot.agent_run_id
        )
        if change == "owner":
            current = current.model_copy(update={"principal": Principal(user_id="foreign")})
        elif change == "cancelled":
            current = current.model_copy(
                update={"snapshot": current.snapshot.model_copy(update={"status": "CANCELLED"})}
            )
        elif change == "iam":
            authorization.authorize.return_value = SimpleNamespace(allowed=False)
        elif change == "meaning":
            current = current.model_copy(
                update={"working_state": {"specialization_revision": "v2"}}
            )
        else:
            current = current.model_copy(
                update={
                    "snapshot": current.snapshot.model_copy(
                        update={
                            "versions": current.snapshot.versions.model_copy(
                                update={"runtime_configuration": "changed-configuration"}
                            )
                        }
                    )
                }
            )
        repository.get.return_value = current
        with pytest.raises(PortError, match="SPECIALIZATION_RUN_UNAVAILABLE"):
            await session.revalidate()

    run(exercise())


def test_intent_new_user_turn_gets_explicit_new_selection_revision():
    async def exercise():
        policy, repository, authorization, current = binding()
        first = await policy.resolver(repository, authorization)(
            current.principal, current.snapshot.agent_run_id
        )
        current = current.model_copy(
            update={
                "working_state": {
                    "semantic_input": {"latest_user_input": {"evidence_ref": "turn:clarification"}}
                }
            }
        )
        repository.get.return_value = current
        with pytest.raises(PortError):
            await first.revalidate()
        second = await policy.resolver(repository, authorization)(
            current.principal, current.snapshot.agent_run_id
        )
        assert first.revision_ref != second.revision_ref

    run(exercise())


@pytest.mark.parametrize("enabled", [False, True])
def test_real_durable_composition_injects_only_explicit_policy(monkeypatch, enabled):
    from pib.bootstrap import durable_runtime

    monkeypatch.setattr(
        durable_runtime,
        "DaprAgentRuntimeAdapter",
        lambda **kwargs: SimpleNamespace(**kwargs),
    )
    policy, _, authorization, _ = binding()
    app = compose_durable(
        database=SimpleNamespace(dsn="unused"),
        model=SimpleNamespace(),
        authorization=authorization,
        versions=deployed_versions("scripted", "fixture"),
        telemetry=SimpleNamespace(),
        specialization=policy if enabled else None,
    )
    assert app.specialization is (policy if enabled else None)
    assert callable(app.service.execution.specialization_session) is enabled
    if enabled:
        assert app.repository.deployed_versions == policy.versions(
            deployed_versions("scripted", "fixture")
        )
    else:
        assert app.repository.deployed_versions == deployed_versions("scripted", "fixture")
    assert not authorization.authorize.called


def test_policy_configuration_requires_explicit_approval_and_bounded_distinct_grants():
    for approval, grants in (("", ()), ("approved", ("duplicate", "duplicate"))):
        with pytest.raises(ValueError):
            SpecializationPolicy(SpecializationCatalog(), grants, approval)


def test_resolver_rejects_direct_consumption_without_policy_bound_admission():
    policy, repository, authorization, current = binding()
    repository.get.return_value = current.model_copy(
        update={
            "snapshot": current.snapshot.model_copy(
                update={"versions": deployed_versions("scripted", "fixture")}
            )
        }
    )
    with pytest.raises(PortError, match="SPECIALIZATION_POLICY_NOT_ADMITTED"):
        run(
            policy.resolver(repository, authorization)(
                current.principal, current.snapshot.agent_run_id
            )
        )


@pytest.mark.parametrize("enabled", [False, True])
def test_product_composition_passes_policy_to_real_intent_and_learning_executions(
    monkeypatch, enabled
):
    from pib.bootstrap import durable_runtime, product_runtime

    class Adapter:
        def __init__(self, **kwargs):
            self.execution_services = {}

        def register_execution_service(self, name, service):
            self.execution_services[name] = service

    monkeypatch.setattr(durable_runtime, "DaprAgentRuntimeAdapter", Adapter)
    # Product route construction is unrelated to model/worker composition and can
    # consult explicit DEV research configuration. Keep it outside this unit test.
    monkeypatch.setattr(product_runtime, "product_api", lambda *args, **kwargs: None)
    policy, _, authorization, _ = binding()
    api = product_runtime.compose_product_runtime(
        database=SimpleNamespace(dsn="unused"),
        model=SimpleNamespace(),
        authentication=SimpleNamespace(),
        authorization=authorization,
        privacy=SimpleNamespace(),
        sanitizer=SimpleNamespace(),
        restore_fence=SimpleNamespace(),
        telemetry=SimpleNamespace(),
        provider_name="scripted",
        model_name="fixture",
        input_token_price_usd=0.1,
        output_token_price_usd=0.1,
        learning_limits=ResourceLimits(),
        semantics=SimpleNamespace(),
        specialization=policy if enabled else None,
    )
    app = api.application
    learning = app.runtime.execution_services["knowledge-learning-v0.1"]
    assert app.specialization is (policy if enabled else None)
    assert callable(app.service.execution.specialization_session) is enabled
    assert callable(learning.execution.specialization_session) is enabled
    if enabled:
        assert "specialization-policy" in learning.repository.deployed_versions.capability_versions
        assert "specialization-policy" in app.repository.deployed_versions.capability_versions
    assert not authorization.authorize.called


def test_policy_versions_bind_configuration_and_grants_without_binding_active_versions():
    policy, _, _, _ = binding()
    base = deployed_versions("scripted", "fixture")
    enabled = policy.versions(base)
    assert policy.versions(enabled) == enabled
    assert enabled != base
    with pytest.raises(PortError):
        compatible(enabled, base)  # Removing policy cannot resume the opted-in run generically.
    changed = SpecializationPolicy(policy.catalog, (), "approved:different-configuration")
    with pytest.raises(ValueError, match="differs"):
        changed.versions(enabled)
    different_grants = SpecializationPolicy(policy.catalog, ("new-skill",), policy.approval_ref)
    assert different_grants.versions(base) != enabled
    with pytest.raises(PortError):
        compatible(enabled, different_grants.versions(base))
    # Derived envelopes replace their capability maps, but retain exact policy
    # configuration. Restoring markers must not duplicate the configuration suffix.
    for derived in (conversation_versions(enabled), focused_versions(enabled)):
        rebound = policy.versions(derived)
        assert rebound.runtime_configuration == enabled.runtime_configuration
        assert (
            rebound.capability_versions["specialization-policy"]
            == (enabled.capability_versions["specialization-policy"])
        )
    # Catalog activation/disable controls are deliberately absent from the policy
    # version identity; exact skill versions are pinned by selection receipts.
    definition = LEGACY_AI_ML_RESEARCH
    policy.catalog.register(
        definition,
        SkillApproval(
            reference=definition.reference,
            approved_by="scripted-policy-test",
            independent_evaluation_refs=("scripted-control",),
        ),
    )
    policy.catalog.activate(definition.reference)
    assert policy.versions(base) == enabled
    policy.catalog.deactivate(definition.skill_id)
    assert policy.versions(base) == enabled
