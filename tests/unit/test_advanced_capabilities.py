"""Installation availability, consent fallback and unchanged execution identities."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.application.attention import AttentionIntelligence
from pib.application.capabilities import CapabilitySettings
from pib.application.world import WorldKnowledge
from pib.bootstrap.research_execution import (
    component_versions,
    research_capability_snapshot,
    research_versions,
)
from pib.core.errors import PortError
from pib.core.world import WorldQuery
from pib.identity.models import Principal
from pib.memory.personalization import AdvisoryContext
from tests.capability_support import StaticCapabilities
from tests.presentation_support import run
from tests.unit.test_research_dialogue_execution import fixture
from tests.unit.test_world import Policy, Repository, Rights, revision


@pytest.mark.parametrize("world", [False, True])
@pytest.mark.parametrize("attention", [False, True])
def test_new_component_attribution_obeys_admission_without_changing_runtime_identity(
    monkeypatch, world, attention
):
    _, launch, *_ = fixture(monkeypatch)
    original = research_versions(launch.program)
    start = launch.start.model_copy(
        update={
            "input": {
                **launch.start.input,
                "research_capabilities": research_capability_snapshot(),
                "admin_capabilities": CapabilitySettings(
                    enable_world_knowledge=world, enable_attention_intelligence=attention
                ).model_dump(mode="json"),
            }
        }
    )
    versions = component_versions(start)
    assert ("world-knowledge" in versions) is world
    assert ("attention" in versions) is attention
    assert "attention-meaning" not in versions
    assert start.versions == launch.start.versions
    assert research_versions(launch.program) == original
    bad = start.model_copy(update={"input": {**start.input, "research_capabilities": {}}})
    with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
        component_versions(bad)


def test_world_off_denies_new_use_without_hiding_historical_authorized_evidence():
    async def scenario():
        repository, policy, rights = Repository(), Policy(True), Rights()
        world = WorldKnowledge(repository, policy, rights)
        owner = Principal(user_id="synthetic-owner")
        await world.revalidate(owner, (revision(),))
        with pytest.raises(PortError, match="WORLD_KNOWLEDGE_DISABLED"):
            await world.retrieve(owner, "new-investigation", WorldQuery())
        assert repository.bound == []

    run(scenario())


def test_attention_off_skips_processing_before_authority_or_model_calls():
    async def scenario():
        repository, authority, model = AsyncMock(), AsyncMock(), AsyncMock()
        attention = AttentionIntelligence(repository, authority, AsyncMock())
        with pytest.raises(PortError, match="ATTENTION_INTELLIGENCE_DISABLED"):
            await attention.evaluate(
                Principal(user_id="synthetic-owner"),
                (),
                model=model,
                operation_key="new",
                runtime_run_ref="runtime",
                expires_at=revision().expires_at,
            )
        authority.authorize.assert_not_awaited()
        model.generate.assert_not_awaited()

    run(scenario())


def test_attention_admin_on_does_not_remove_experimental_semantic_quarantine():
    from pib.application.models import ProductError
    from tests.presentation_support import OWNER
    from tests.unit.test_research_product_service import service_fixture

    async def scenario():
        service, record, _, _, sessions, orchestrator, _, _ = service_fixture()
        service.program = service.program.model_copy(
            update={
                "attention_approval_ref": "historical-financial-attribution",
                "communication_meaning_version": "v0.1",
            }
        )
        service.capabilities = StaticCapabilities(enable_attention_intelligence=True)
        with pytest.raises(ProductError):
            await service.start(OWNER, record.id, record.edit_token)
        assert sessions.admits == 0 and not orchestrator.calls

    run(scenario())


@pytest.mark.parametrize("admin", [False, True])
def test_personalization_off_or_user_disabled_uses_ordinary_research(monkeypatch, admin):
    async def scenario():
        execution, launch, _, _, model, sessions, _ = fixture(monkeypatch)
        launch = launch.model_copy(
            update={
                "program": launch.program.model_copy(
                    update={"personalization_approval_ref": "existing-financial-authority"}
                )
            }
        )
        sessions.value = launch
        execution.capabilities = StaticCapabilities(enable_personalized_research=admin)
        execution._personal_context = AsyncMock(
            return_value=AdvisoryContext(launch.admission.tracking_ref, "research", "DISABLED")
        )
        execution.personal_state = SimpleNamespace(bind=AsyncMock())
        intake = await execution.prepare_start(launch.start)
        assert "personal_context_fingerprint" not in intake.working_state
        execution.personal_state.bind.assert_not_awaited()
        assert execution._personal_context.await_count == int(admin)
        assert not model.calls

    run(scenario())
