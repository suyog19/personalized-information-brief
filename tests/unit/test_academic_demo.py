"""Academic auth, startup exclusion and immutable default boundaries; no paid transport."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

import dev
from pib.api.product_api import ProductAPI
from pib.bootstrap.demo_setup import (
    CAPACITY_PROFILE,
    DemoSettings,
    attention_capacity,
    cloud_capacity,
    validate_serving,
)
from pib.bootstrap.developer_auth import (
    DEMO_POLICY,
    LocalIdentity,
    LocalLogin,
    identity_versions,
    normalize_email,
)
from pib.bootstrap.developer_runtime import validate_local_mode
from pib.bootstrap.durable_runtime import deployed_versions
from pib.identity.models import AuthorizationRequest, Principal
from pib.persistence.research_execution import ACADEMIC_DEMO_CORRECTION_PROFILE


@pytest.mark.parametrize(
    "email,normalized",
    [
        (" Alice@Example.TEST ", "alice@example.test"),
        ("alice+demo@example.test", "alice+demo@example.test"),
        ("a.lice@example.test", "a.lice@example.test"),
        ("alice@localhost", "alice@localhost"),
    ],
)
def test_email_normalization_without_dns_or_registration(email, normalized):
    assert normalize_email(email) == normalized


@pytest.mark.parametrize(
    "email",
    [
        "",
        "alice",
        "@example.test",
        "a@",
        "a@@b.test",
        "a@example.test\nBcc: x@y.test",
        "a@-bad.test",
        "a@bad..test",
        "A <a@b.test>",
        "a@b.test,c@d.test",
    ],
)
def test_bad_email_refused(email):
    with pytest.raises(ValueError):
        normalize_email(email)


def test_email_login_admin_logout_restart_and_durable_authorization(monkeypatch):
    from pib.adapters.platform_iam.authorization import PlatformIAM

    async def forbidden(*args, **kwargs):
        pytest.fail("Demo auth must never call Platform IAM")

    monkeypatch.setattr(PlatformIAM, "_request", forbidden)

    async def exercise():
        identity = LocalIdentity("a" * 32, email_mode=True)

        class Administration:
            async def list(self, principal):
                return {"items": [], "actor": principal.user_id}

        app = LocalLogin(ProductAPI(None, identity, administration=Administration()), identity)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://localhost"
        ) as client:
            login = await client.post("/auth/local/login", json={"emailId": " Alice@Example.test "})
            assert login.status_code == 200
            token = login.json()["accessToken"]
            headers = {"Authorization": "Bearer " + token}
            me = (await client.get("/me", headers=headers)).json()["user"]
            assert me["roles"] == ["USER", "ADMIN"] and me["emailId"] == "alice@example.test"
            assert (await client.get("/api/v1/admin/providers", headers=headers)).status_code == 200
            assert (
                await client.get("/me", headers={"Authorization": "Bearer " + me["userId"]})
            ).status_code == 401
            assert (
                await client.post("/auth/local/login", json={"persona": "admin"})
            ).status_code == 401
            assert (
                await client.post(
                    "/auth/local/login",
                    json={"emailId": "a@b.test"},
                    headers={"Origin": "https://foreign.test"},
                )
            ).status_code == 401
            assert (await client.post("/auth/logout", headers=headers)).status_code == 200
            assert (await client.get("/me", headers=headers)).status_code == 401
            fresh = LocalIdentity("a" * 32, email_mode=True)
            principal = await fresh.authenticate(fresh.login("alice@example.test"))
            assert principal.user_id == me["userId"]
            assert principal != fresh.email_principal("bob@example.test")
            assert principal != LocalIdentity("b" * 32, email_mode=True).email_principal(
                "alice@example.test"
            )
            persisted = Principal.model_validate(principal.model_dump())
            assert not persisted.roles
            assert (
                await fresh.authorize(
                    AuthorizationRequest(
                        principal=persisted,
                        action="intent.canonicalize",
                        resource_ref="conversation",
                    )
                )
            ).allowed
            for actor, action in (
                (persisted, "unknown"),
                (Principal(user_id=principal.user_id), "pii.context.read"),
            ):
                assert not (
                    await fresh.authorize(
                        AuthorizationRequest(principal=actor, action=action, resource_ref="owner")
                    )
                ).allowed
            original = deployed_versions("openai", "gpt-6-sol")
            updated = identity_versions(original, fresh)
            assert updated.capability_versions["authorization"] == DEMO_POLICY
            assert identity_versions(original, LocalIdentity("a" * 32)) == original

    asyncio.run(exercise())


@pytest.mark.parametrize("cloud", [False, True], ids=["localhost", "academic-cloud"])
def test_demo_uses_admin_model_for_intent_and_research_without_restart(
    tmp_path, monkeypatch, cloud
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
    from pib.adapters.model.provider_control import DatabaseControlledModel
    from pib.adapters.postgres.database import Database
    from pib.adapters.postgres.operator_controls import PostgresOperatorProviderControls
    from pib.adapters.postgres.tracking import PostgresTrackingRepository
    from pib.adapters.secrets.memory import MemorySecretStore
    from pib.application.model_catalog import STANDARD_TOKEN_PRICES
    from pib.bootstrap.durable_runtime import compose_durable
    from pib.bootstrap.model_selection import uses_demo_model_selection
    from pib.bootstrap.runtime_server import product_api
    from pib.core.errors import PortError

    instance = "a" * 32
    settings = DemoSettings(installation=instance, created_at=datetime.now(UTC))
    configuration = settings.configuration()
    research_path = tmp_path / "research.json"
    research_json = configuration.model_dump_json()
    research_path.write_text(research_json, encoding="utf-8")
    for key, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEV_PROVIDERS": "live",
        "PIB_DEV_INSTANCE": instance,
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_DEMO_DIRECTORY": str(tmp_path),
        "PIB_RESEARCH_CONFIGURATION": str(research_path),
        "PIB_SECRET_BACKEND": "environment",
    }.items():
        monkeypatch.setenv(key, value)
    for key in (
        "PIB_CLOUD_LIVE",
        "PIB_CLOUD_WORKLOAD",
        "PIB_BROWSER_ORIGIN",
        "PIB_ACADEMIC_CLOUD_ORIGIN",
        "PIB_ACADEMIC_CLOUD_PROXY",
        "PIB_RESEARCH_WORKBENCH_DEV_OWNERS",
    ):
        monkeypatch.delenv(key, raising=False)

    program = configuration.program
    assert uses_demo_model_selection(program)
    with monkeypatch.context() as hosted:
        hosted.setenv("PIB_ACADEMIC_CLOUD_ORIGIN", "https://demo.example.test")
        assert not uses_demo_model_selection(program)
    if cloud:
        monkeypatch.setenv("PIB_ACADEMIC_CLOUD_ORIGIN", "https://demo.example.test")
        monkeypatch.setenv("PIB_ACADEMIC_CLOUD_PROXY", "10.254.219.2")
        validate_local_mode(dedicated=True)
        assert uses_demo_model_selection(program)
    with monkeypatch.context() as legacy:
        legacy.setenv("PIB_CLOUD_LIVE", "1")
        assert not uses_demo_model_selection(program)

    ledger_path = tmp_path / "ledger.json"
    ledger_json = json.dumps(
        {
            "approval_ref": program.approval_ref,
            "single_attempt_per_operation": True,
            "max_usd": settings.budget_usd,
            "max_calls": 1000,
            "calls": [],
            "input_token_price_ceiling_usd": program.input_token_price_usd,
            "output_token_price_ceiling_usd": program.output_token_price_usd,
        }
    )
    ledger_path.write_text(ledger_json, encoding="utf-8")
    selection = {"provider": "openai", "model_id": "gpt-6-sol", "enabled": True}
    monkeypatch.setattr(
        PostgresOperatorProviderControls, "active", AsyncMock(return_value=selection)
    )
    monkeypatch.setattr(PostgresTrackingRepository, "create", AsyncMock())
    monkeypatch.setattr(PostgresTrackingRepository, "admitted", AsyncMock())
    monkeypatch.setattr("pib.bootstrap.research.source_policy_control", lambda config: None)
    monkeypatch.setattr("pib.bootstrap.execution_trace.execution_trace_service", lambda db: None)
    monkeypatch.setattr("pib.bootstrap.research.execution_trace_service", lambda db: None)
    monkeypatch.setattr(
        "pib.adapters.secrets.configuration.credential_configured", AsyncMock(return_value=True)
    )
    identity = LocalIdentity(instance, email_mode=True)
    database = Database("fixture:unused")
    raw = DatabaseControlledModel(
        PostgresOperatorProviderControls(database),
        expected_provider="openai",
        standard_pricing=True,
        disable_cache_writes=True,
        secret_store=MemorySecretStore(),
    )
    model = LocalAcceptanceBudget(
        raw, ledger_path, program.input_token_price_usd, program.output_token_price_usd
    )
    transport = AsyncMock(side_effect=AssertionError("Unexpected provider dispatch"))
    monkeypatch.setattr(raw, "generate", transport)
    knowledge = SimpleNamespace(
        capability=SimpleNamespace(
            _authorize=AsyncMock(),
            restore_fence=SimpleNamespace(verify=AsyncMock(return_value=True)),
            service=SimpleNamespace(
                privacy_review=LocalKnowledgePrivacy(model),
                repository=SimpleNamespace(
                    generation=AsyncMock(return_value=0),
                    controls=AsyncMock(return_value=SimpleNamespace(learning_enabled=False)),
                ),
            ),
        )
    )

    def startup():
        application = compose_durable(
            database=database,
            model=model,
            authorization=identity,
            versions=deployed_versions(selection["provider"], selection["model_id"]),
            input_token_price_usd=program.input_token_price_usd,
            output_token_price_usd=program.output_token_price_usd,
        )
        application.runtime.start = AsyncMock()
        return application, product_api(application, identity, knowledge)

    async def exercise():
        application, product = startup()
        research = product.research
        assert research is not None and research.program == program
        runtime = application.runtime.execution_services[research.versions.agent_definition]
        first = await runtime.repository.current_versions()
        assert first.model == "gpt-6-sol"

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(product),
            base_url="http://localhost",
            headers={"Authorization": "Bearer " + identity.login("owner@example.test")},
        ) as client:
            for selected in ("gpt-6.1-sol", "gpt-6.2-sol"):
                selection["model_id"] = selected
                assert (await client.get("/api/v1/capabilities")).json()["execution_issue"] is None
                created = await client.post("/api/v1/tracking", json={"message": "A fixture need"})
                assert created.status_code == 202, created.text
                assert application.runtime.start.await_args.args[0].versions.model == selected
                assert (await research.current_versions()).model == selected
                assert (await runtime.repository.current_versions()).model == selected
                assert runtime.repository.record_versions(first) == first

            restarted, fresh = startup()
            assert (await restarted.repository.current_versions()).model == "gpt-6.2-sol"
            assert fresh.research is not None and fresh.research.program == program
            assert (await fresh.research.current_versions()).model == "gpt-6.2-sol"

            with monkeypatch.context() as rates:
                rates.setitem(
                    STANDARD_TOKEN_PRICES["openai"],
                    "gpt-6.2-sol",
                    (program.input_token_price_usd, program.output_token_price_usd * 2),
                )
                blocked = await client.get("/api/v1/capabilities")
                assert "pricing limits" in blocked.json()["execution_issue"]
                with pytest.raises(PortError, match="DEMO_LLM_CONFIGURATION_REQUIRED"):
                    await research.current_versions()
                with pytest.raises(PortError, match="DEMO_LLM_CONFIGURATION_REQUIRED"):
                    await application.repository.current_versions()

            selection.update(provider="unsupported", model_id="unsupported-model")
            blocked = await client.get("/api/v1/capabilities")
            assert "Select an enabled model" in blocked.json()["execution_issue"]
            assert (
                await client.post("/api/v1/tracking", json={"message": "Blocked"})
            ).status_code == 503
            with pytest.raises(PortError, match="DEMO_LLM_CONFIGURATION_REQUIRED"):
                await research.current_versions()
            with pytest.raises(PortError, match="DEMO_LLM_CONFIGURATION_REQUIRED"):
                await application.repository.current_versions()

    asyncio.run(exercise())
    transport.assert_not_awaited()
    assert ledger_path.read_text(encoding="utf-8") == ledger_json
    assert research_path.read_text(encoding="utf-8") == research_json


def test_demo_requires_dedicated_local_environment(monkeypatch):
    for name, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEV_PROVIDERS": "live",
        "PIB_ACADEMIC_DEMO": "1",
    }.items():
        monkeypatch.setenv(name, value)
    for name in ("PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN"):
        monkeypatch.delenv(name, raising=False)
    validate_local_mode(dedicated=True)
    with pytest.raises(ValueError):
        validate_local_mode(dedicated=False)
    for name, value in (
        ("PIB_ACADEMIC_DEMO", ""),
        ("PIB_DEPLOYMENT_ENVIRONMENT", "PROD"),
        ("PIB_CLOUD_LIVE", "1"),
        ("PIB_BROWSER_ORIGIN", "https://pib-dev.suyogjoshi.com"),
    ):
        with monkeypatch.context() as scoped:
            scoped.setenv(name, value)
            with pytest.raises(ValueError):
                validate_local_mode(dedicated=True)


def test_demo_defaults_have_shared_finite_allowance_and_no_manufactured_grants():
    settings = DemoSettings(installation="a" * 32, created_at=datetime.now(UTC))
    restored = DemoSettings.model_validate_json(settings.model_dump_json())
    cfg = restored.configuration()
    assert cfg == settings.configuration() and cfg.valid()
    assert cfg.discovery_mode == "DISABLED" and not cfg.discovery_rights and not cfg.source_rights
    assert cfg.program.approved_budget_usd == 100 and cfg.program.limits.max_attempts == 1
    assert cfg.program.personalization_approval_ref == cfg.program.approval_ref
    assert cfg.source_policy.tenant_id == "local-demo:" + "a" * 32
    assert not cfg.dev_recovery and not cfg.token_capacity


def test_retained_demo_accepts_exact_shared_exa_configuration_without_new_grants():
    settings = DemoSettings(
        installation="a" * 32, created_at=datetime.now(UTC), web_discovery="shared-exa-v1"
    )
    current = settings.configuration()
    saved = type(current).model_validate(
        current.model_dump(mode="json", exclude={"provider_discovery_authority"})
    )

    assert current.provider_discovery_authority
    assert saved.discovery_rights == current.discovery_rights
    assert not saved.provider_discovery_authority
    assert settings.matches_configuration(current)
    assert settings.matches_configuration(saved)

    partial_grants = {"tavily": current.provider_discovery_authority["tavily"]}
    assert not settings.matches_configuration(
        saved.model_copy(update={"provider_discovery_authority": partial_grants})
    )
    foreign = settings.model_copy(update={"installation": "b" * 32})
    assert not foreign.matches_configuration(saved)
    expired = settings.model_copy(update={"created_at": settings.created_at - timedelta(days=91)})
    assert not expired.matches_configuration(expired.configuration())


@pytest.mark.parametrize("busy", [False, True])
def test_discovery_operator_requires_idle_before_amendment_and_restart(monkeypatch, busy):
    calls = []
    state = {"demo": True, "providers": "live", "owner": "a" * 32, "demo_budget_usd": 100}

    def prepare(value):
        assert value is state
        calls.append("idle")
        if busy:
            raise dev.Rejected("Drain active work")

    monkeypatch.setattr(dev, "prepare_demo_update", prepare)
    monkeypatch.setattr(dev, "compose", lambda state, *args: calls.append(args))
    if busy:
        with pytest.raises(dev.Rejected, match="Drain"):
            dev.enable_web_discovery(state)
        assert calls == ["idle"]
    else:
        dev.enable_web_discovery(state)
        assert calls[0] == "idle"
        assert calls[1][-1] == "--enable-web-discovery"
        assert calls[1][0] == "run"
        assert calls[2][-2:] == ("pii-runtime", "web")
        assert "--no-build" in calls[2]


def test_cloud_role_limits_and_future_capacity_amendment_preserve_original_authority():
    from pib.agents.research.models import ResearchDecision
    from pib.core.errors import PortError
    from pib.model.capacity import check_capacity
    from pib.model.models import ModelRequest

    before = DemoSettings(installation="a" * 32, created_at=datetime.now(UTC))
    after = before.model_copy(update={"capacity_profile": CAPACITY_PROFILE})
    legacy, current = before.configuration(), after.configuration()
    assert current.program == legacy.program
    assert current.source_policy == legacy.source_policy
    assert after.reference == before.reference  # The existing inclusive ledger stays authoritative.
    assert current.token_capacity.version == "research-capacity-v0.2"
    assert current.effective_limits.max_cost_usd == 4
    assert current.effective_limits.max_total_tokens == 2000000
    expected = {
        "decision": (160000, 4096),
        "synthesis": (192000, 8192),
        "evaluation": (224000, 4096),
        "composition": (96000, 4096),
        "fidelity": (112000, 4096),
    }
    for role in type(cloud_capacity()).model_fields:
        if role != "version":
            bound = cloud_capacity().profile(role)
            assert (bound.max_input_bytes, bound.max_output_tokens) == expected.get(
                role, (56000, 4096)
            )
    # Real Research schema and realistic instructions/context exceed the former
    # cap after one ordinary source, before any provider dispatch or reservation.
    request = ModelRequest(
        operation_ref="capacity-regression",
        instructions="x" * 22809,
        input_json="x" * 15240,
        prompt_version="test",
        output_schema_version="test",
        max_output_tokens=1536,
    )
    with pytest.raises(PortError, match="MODEL_INPUT_CAPACITY"):
        check_capacity(
            legacy.effective_limits.output_capacity_policy.prepare(request, ResearchDecision),
            ResearchDecision,
        )
    check_capacity(cloud_capacity().prepare(request, ResearchDecision), ResearchDecision)


def test_capacity_amendment_cannot_increase_money_calls_or_override_v1():
    from pib.persistence.research_execution import ResearchTokenCapacity

    config = DemoSettings(
        installation="a" * 32, created_at=datetime.now(UTC), capacity_profile=CAPACITY_PROFILE
    ).configuration()
    capacity = config.token_capacity
    for update in (
        {"version": "research-token-capacity-v0.1"},
        {"max_total_tokens": 1000},
        {"output_capacity_policy": None},
        {"program_fingerprint": "b" * 64},
    ):
        with pytest.raises(ValueError):
            capacity.model_copy(update=update).limits_for(config.program)
    with pytest.raises(ValueError):
        ResearchTokenCapacity.model_validate({**capacity.model_dump(), "max_cost_usd": 100})


def test_demo_correction_profile_pins_only_retained_correction_and_fits(monkeypatch):
    from pib.application.research_sequence import ResearchSequence, finishing_roles
    from pib.bootstrap.research import configured_research_capabilities
    from pib.core.errors import PortError
    from pib.runtime.feasibility import check_sequence_capacity
    from pib.runtime.models import ResourceUsage
    from tests.unit.test_research_sequence import record

    legacy = DemoSettings(
        installation="a" * 32, created_at=datetime.now(UTC), capacity_profile=CAPACITY_PROFILE
    )
    saved = legacy.model_copy(update={"capacity_profile": ACADEMIC_DEMO_CORRECTION_PROFILE})
    old = legacy.configuration()
    config = DemoSettings.model_validate_json(saved.model_dump_json()).configuration()
    assert config.program == old.program and config.source_policy == old.source_policy
    limits = config.effective_limits
    assert (
        limits.max_total_tokens,
        limits.max_cost_usd,
        limits.max_model_calls,
        limits.max_steps,
    ) == (5_000_000, 12, 60, 50)
    assert limits.max_tool_calls == 6 and limits.max_attempts == 1
    assert limits.output_capacity_policy == old.effective_limits.output_capacity_policy
    assert config.token_capacity is not None
    for update in ({"max_total_tokens": 5_000_001}, {"approval_ref": "another-approval"}):
        with pytest.raises(ValueError, match="exact Academic Demo approval"):
            config.token_capacity.model_copy(update=update).limits_for(config.program)

    monkeypatch.delenv("PIB_ACADEMIC_DEMO", raising=False)
    with pytest.raises(ValueError, match="localhost Academic Demo"):
        configured_research_capabilities(config)
    for key, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    }.items():
        monkeypatch.setenv(key, value)
    for key in ("PIB_CLOUD_LIVE", "PIB_CLOUD_WORKLOAD", "PIB_BROWSER_ORIGIN"):
        monkeypatch.delenv(key, raising=False)
    original_pins = configured_research_capabilities(old)["versions"]
    pins = configured_research_capabilities(config)["versions"]
    assert isinstance(original_pins, dict) and isinstance(pins, dict)
    assert pins == {
        **original_pins,
        "research-sequence-feasibility": "v0.1",
        "research-correction-privacy": "v0.1",
    }

    roles = finishing_roles(
        reference_repair=True,
        audit_repair=True,
        selectors=0,
        composition=True,
        composition_attempts=2,
        attention=True,
        attention_correction=False,
    )
    tail = (
        ResearchSequence(
            roles,
            limits.output_capacity_policy,
            provider=config.program.model_provider,
            input_price=config.program.input_token_price_usd,
            output_price=config.program.output_token_price_usd,
            scope="test",
            funding="test",
            context="test",
            privacy_screening=True,
        )
        .remaining("correction")
        .model_copy(update={"tail_steps": 1})
    )
    assert (tail.tail_model_calls, tail.tail_tokens, tail.tail_cost_usd) == (
        20,
        2_362_112,
        5.445120,
    )
    historical = record().model_copy(update={"limits": old.effective_limits})
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_TOKENS"):
        check_sequence_capacity(historical, tail, 0, 0, model_calls=0)
    usage = ResourceUsage(model_calls=38, input_tokens=2_000_000, cost_usd=6, steps=49)
    current = record()
    current = current.model_copy(
        update={"limits": limits, "snapshot": current.snapshot.model_copy(update={"usage": usage})}
    )
    check_sequence_capacity(current, tail, 0, 0, model_calls=0)
    costly = current.model_copy(
        update={
            "snapshot": current.snapshot.model_copy(
                update={"usage": usage.model_copy(update={"cost_usd": 7})}
            )
        }
    )
    with pytest.raises(PortError, match="SEQUENCE_CAPACITY_COST"):
        check_sequence_capacity(costly, tail, 0, 0, model_calls=0)


def test_attention_capacity_keeps_previous_profile_and_rejects_oversized_requests():
    from pib.bootstrap.research import configured_research_capabilities
    from pib.bootstrap.research_execution import research_versions
    from pib.core.attention import AttentionProposalV03
    from pib.core.errors import PortError
    from pib.model.capacity import check_capacity, operation_role
    from pib.model.models import ModelRequest

    previous = DemoSettings(
        installation="a" * 32,
        created_at=datetime.now(UTC),
        capacity_profile="pib-dev-20261114",
    )
    current = previous.model_copy(update={"capacity_profile": CAPACITY_PROFILE})
    old, new = previous.configuration(), current.configuration()
    assert old.program == new.program
    assert old.source_policy == new.source_policy
    # Monitoring identities include programme and Research versions: this capacity
    # amendment must not itself create fresh paid feasibility assessments.
    assert research_versions(old.program) == research_versions(new.program)
    assert configured_research_capabilities(old) == configured_research_capabilities(new)
    assert old.token_capacity.approval_ref.endswith(":pib-dev-20261114")
    assert new.token_capacity.approval_ref.endswith(":" + CAPACITY_PROFILE)
    assert old.effective_limits.model_dump(exclude={"output_capacity_policy"}) == (
        new.effective_limits.model_dump(exclude={"output_capacity_policy"})
    )
    old_policy = old.effective_limits.output_capacity_policy
    new_policy = new.effective_limits.output_capacity_policy
    assert old_policy == cloud_capacity()
    assert new_policy == attention_capacity()
    assert old_policy.planning.max_input_bytes == 56000
    assert new_policy.planning.max_input_bytes == 240000
    assert old_policy.model_dump(exclude={"planning"}) == new_policy.model_dump(
        exclude={"planning"}
    )
    assert operation_role(AttentionProposalV03) == "planning"
    request = ModelRequest(
        operation_ref="attention-capacity-regression",
        instructions="Synthetic Attention context, no provider dispatch.",
        input_json=json.dumps({"context": "x" * 100000}),
        prompt_version="test",
        output_schema_version="test",
        max_output_tokens=4096,
    )
    with pytest.raises(PortError, match="MODEL_INPUT_CAPACITY"):
        check_capacity(old_policy.prepare(request, AttentionProposalV03), AttentionProposalV03)
    check_capacity(new_policy.prepare(request, AttentionProposalV03), AttentionProposalV03)
    oversized = request.model_copy(update={"input_json": json.dumps({"context": "x" * 240000})})
    with pytest.raises(PortError, match="MODEL_INPUT_CAPACITY"):
        check_capacity(new_policy.prepare(oversized, AttentionProposalV03), AttentionProposalV03)


def test_missing_authority_never_recreates_files(tmp_path):
    before = list(tmp_path.iterdir())
    with pytest.raises(FileNotFoundError):
        validate_serving(tmp_path, "a" * 32)
    assert list(tmp_path.iterdir()) == before


@pytest.mark.parametrize("providers", ["live", "simulated"])
def test_demo_overlay_reuses_existing_stores_and_keeps_provider_axis_independent(
    tmp_path, monkeypatch, providers
):
    monkeypatch.setattr(dev, "STATE", tmp_path)
    state = dict(
        owner="a" * 32,
        project="pib-demo-test",
        password="b" * 64,
        iam="simulated_email",
        providers=providers,
        demo=True,
        demo_budget_usd=100,
    )
    value = json.loads(dev.overlay(state, dev.parser().parse_args(["up", "--demo"])).read_text())
    runtime = value["services"]["pii-runtime"]
    assert runtime["environment"]["PIB_DEV_AUTH"] == "simulated_email"
    assert bool(runtime["environment"]["PIB_RESEARCH_CONFIGURATION"]) == (providers == "live")
    witness = next(m for m in runtime["volumes"] if m["target"] == "/source-policy-witness")
    assert witness["read_only"] and value["services"]["demo-setup"]["user"] == "0:0"
    assert value["services"]["web"]["environment"]["VITE_PIB_ACADEMIC_DEMO"] == "1"
    assert len(dev.volume_names(state)) == len(dev.RESOURCES) + 2


def test_demo_cannot_adopt_existing_installation_or_refill(monkeypatch):
    monkeypatch.setattr(dev, "check_resources", lambda *args, **kwargs: pytest.fail("No mutations"))
    state = dict(provision="ready", providers="simulated", iam="synthetic")
    with pytest.raises(dev.Rejected, match="new/empty"):
        dev.up(state, dev.parser().parse_args(["up", "--demo"]))
    state.update(demo=True, demo_budget_usd=100)
    with pytest.raises(dev.Rejected, match="replenished"):
        dev.up(state, dev.parser().parse_args(["up", "--demo", "--demo-budget-usd", "200"]))


def test_demo_privacy_reviews_have_new_execution_identity_after_process_restart(monkeypatch):
    from pib.adapters.model.local_knowledge_privacy import create_policy
    from tests.unit.test_local_privacy_policy import Provider

    async def exercise():
        p = Principal(user_id="owner")
        normal_a, normal_b = Provider(), Provider()
        await create_policy(normal_a).permit_narrative(p, "Prefers concise explanations.")
        await create_policy(normal_b).permit_narrative(p, "Prefers concise explanations.")
        assert normal_a.requests[0].operation_ref == normal_b.requests[0].operation_ref
        monkeypatch.setenv("PIB_ACADEMIC_DEMO", "1")
        monkeypatch.setenv("PIB_DEV_AUTH", "simulated_email")
        first, second = Provider(), Provider()
        policy = create_policy(first)
        await policy.permit_narrative(p, "Prefers concise explanations.")
        await policy.permit_narrative(p, "Prefers concise explanations.")
        await create_policy(second).permit_narrative(p, "Prefers concise explanations.")
        assert len(first.requests) == 1
        assert first.requests[0].operation_ref != second.requests[0].operation_ref

    asyncio.run(exercise())
