"""Private-only opt-in and disjoint campaign bounds. No real provider dispatch."""

import asyncio
import json

import pytest

import dev
from pib.bootstrap.private_cloud import PrivateCloudIdentity, private_cloud_live, validate_campaign
from pib.identity.models import AuthorizationRequest
from pib.runtime.policy import fingerprint
from tests.unit.test_conversation_budget import setup
from tests.unit.test_research_configuration import configuration


def enable(monkeypatch):
    for key, value in {
        "PIB_PRIVATE_CLOUD_LIVE": "1",
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEV_AUTH": "synthetic",
        "PIB_DEV_PROVIDERS": "live",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_DEV_INSTANCE": "a" * 32,
    }.items():
        monkeypatch.setenv(key, value)


@pytest.mark.parametrize(
    "key,value",
    [
        ("PIB_DEV_LAUNCHER", "0"),
        ("PIB_DEPLOYMENT_ENVIRONMENT", "PROD"),
        ("PIB_DEV_AUTH", "platform"),
        ("PIB_DEV_PROVIDERS", "simulated"),
    ],
)
def test_opt_in_cannot_escape_dedicated_development(monkeypatch, key, value):
    enable(monkeypatch)
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError):
        private_cloud_live()


def test_default_and_shared_entrypoint_deny(monkeypatch):
    monkeypatch.delenv("PIB_PRIVATE_CLOUD_LIVE", raising=False)
    assert not private_cloud_live()
    enable(monkeypatch)
    from pib.bootstrap.developer_runtime import validate_local_mode

    with pytest.raises(ValueError):
        validate_local_mode(dedicated=False)


def test_paid_owner_and_foreign_installation_isolation():
    async def run():
        identity = PrivateCloudIdentity("a" * 32)
        for principal, allowed in (
            (identity.personas["user"], True),
            (identity.personas["admin"], False),
            (PrivateCloudIdentity("b" * 32).personas["user"], False),
        ):
            for action in ("pii.runtime.start", "pii.research.execute", "pii.knowledge.learn"):
                result = await identity.authorize(
                    AuthorizationRequest(
                        principal=principal, action=action, resource_ref="synthetic"
                    )
                )
                assert result.allowed is allowed
        assert identity.personas["admin"].roles == ("ADMIN",)
        assert not identity.personas["user"].roles

    asyncio.run(run())


def campaign(tmp_path, monkeypatch):
    enable(monkeypatch)
    allowance, _, _, _, ledger_path = setup(tmp_path, ceiling=8)
    binding = allowance.binding.model_copy(
        update={
            "provider": "openai",
            "model": "gpt-6-sol",
            "input_price_usd": 0.000006,
            "output_price_usd": 0.000017,
            "owner": PrivateCloudIdentity("a" * 32).personas["user"],
        }
    )
    config = configuration()
    config = config.model_copy(
        update={
            "program": config.program.model_copy(
                update={
                    "program_ref": binding.programme_ref,
                    "approval_ref": binding.approval_ref,
                    "model_provider": "openai",
                    "model": binding.model,
                    "input_token_price_usd": binding.input_price_usd,
                    "output_token_price_usd": binding.output_price_usd,
                    "approved_budget_usd": 2.0,
                    "uat_reserve_usd": 0.0,
                }
            )
        }
    )
    ledger = json.loads(ledger_path.read_text())
    ledger["input_token_price_ceiling_usd"] = binding.input_price_usd
    ledger["output_token_price_ceiling_usd"] = binding.output_price_usd
    ledger["private_cloud_campaign"] = {
        "version": "private-cloud-campaign-v0.2",
        "instance": "a" * 32,
        "research_fingerprint": fingerprint(config.model_dump(mode="json")),
        "binding_fingerprint": fingerprint(binding.model_dump(mode="json")),
        "model_ceiling_usd": "8",
        "research_ceiling_usd": "2.0",
    }
    ledger_path.write_text(json.dumps(ledger))
    binding_path = tmp_path / "binding.json"
    binding_path.write_text(binding.model_dump_json())
    research_path = tmp_path / "research.json"
    research_path.write_text(config.model_dump_json())
    for key, path in (
        ("PIB_LOCAL_ACCEPTANCE_LEDGER", ledger_path),
        ("PIB_LOCAL_CONVERSATION_CONFIG", binding_path),
        ("PIB_RESEARCH_CONFIGURATION", research_path),
    ):
        monkeypatch.setenv(key, str(path))
    return ledger_path, research_path


def test_fixed_allocations_and_immutable_programme(tmp_path, monkeypatch):
    ledger_path, research_path = campaign(tmp_path, monkeypatch)
    validate_campaign()
    original = ledger_path.read_text()
    ledger = json.loads(original)
    ledger["max_usd"] = 9
    ledger_path.write_text(json.dumps(ledger))
    with pytest.raises(ValueError):
        validate_campaign()
    ledger_path.write_text(original)
    config = json.loads(research_path.read_text())
    config["program"]["program_ref"] = "new-programme-cannot-refill-search"
    research_path.write_text(json.dumps(config))
    with pytest.raises(ValueError):
        validate_campaign()


def test_missing_campaign_never_creates_or_refills(tmp_path, monkeypatch):
    ledger_path, _ = campaign(tmp_path, monkeypatch)
    ledger_path.unlink()
    with pytest.raises(ValueError):
        validate_campaign()
    assert not ledger_path.exists()


def test_launcher_explicit_opt_in_required_before_docker():
    args = dev.parser().parse_args(["up", "--private-cloud-live"])
    with pytest.raises(dev.Rejected, match="requires synthetic IAM"):
        dev.up({"providers": "simulated"}, args)


def test_campaign_guard_precedes_provider_and_preserves_history(tmp_path, monkeypatch):
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from tests.unit.test_conversation_budget import Output, Provider, request

    ledger_path, _ = campaign(tmp_path, monkeypatch)
    provider = Provider()
    model = LocalAcceptanceBudget(
        provider, ledger_path, 0.000001, 0.000002, pre_dispatch_check=validate_campaign
    )
    ledger = json.loads(ledger_path.read_text())
    ledger["max_usd"] = 9
    ledger_path.write_text(json.dumps(ledger))
    before = ledger_path.read_bytes()
    with pytest.raises(ValueError):
        asyncio.run(model.generate(request(), Output))
    assert provider.calls == 0
    assert ledger_path.read_bytes() == before


@pytest.mark.parametrize("field,value", [("max_usd", 8.01), ("max_usd", float("nan"))])
def test_model_allocation_cannot_break_combined_ceiling(tmp_path, monkeypatch, field, value):
    ledger_path, _ = campaign(tmp_path, monkeypatch)
    ledger = json.loads(ledger_path.read_text())
    ledger[field] = value
    ledger_path.write_text(json.dumps(ledger))
    with pytest.raises(ValueError):
        validate_campaign()


def test_combined_allocation_cannot_exceed_ten_even_with_updated_pin(tmp_path, monkeypatch):
    from pib.bootstrap.research import load_research_configuration

    ledger_path, research_path = campaign(tmp_path, monkeypatch)
    config = json.loads(research_path.read_text())
    config["program"]["approved_budget_usd"] = 2.01
    research_path.write_text(json.dumps(config))
    parsed = load_research_configuration(research_path)
    ledger = json.loads(ledger_path.read_text())
    ledger["private_cloud_campaign"]["research_fingerprint"] = fingerprint(
        parsed.model_dump(mode="json")
    )
    ledger["private_cloud_campaign"]["research_ceiling_usd"] = "2.01"
    ledger_path.write_text(json.dumps(ledger))
    with pytest.raises(ValueError):
        validate_campaign()


def test_private_live_overlay_retains_loopback_and_local_login(tmp_path, monkeypatch):
    monkeypatch.setattr(dev, "STATE", tmp_path / "state")
    dev.STATE.mkdir()
    state = dict(
        project="fixture-private-cloud",
        owner="a" * 32,
        password="b" * 64,
        iam="synthetic",
        providers="live",
        private_cloud_live=True,
    )
    paths = [tmp_path / name for name in ("ledger.json", "binding.json", "research.json")]
    for path in paths:
        path.write_text("{}")
    args = dev.parser().parse_args(
        [
            "up",
            "--private-cloud-live",
            "--live-providers",
            "--ledger",
            str(paths[0]),
            "--financial-binding",
            str(paths[1]),
            "--research-config",
            str(paths[2]),
        ]
    )
    configuration = json.loads(dev.overlay(state, args).read_text())
    runtime = configuration["services"]["pii-runtime"]
    web = configuration["services"]["web"]
    # API publication inherits compose.yaml's fixed loopback binding.
    assert "ports" not in runtime
    assert dev.environment(state)["PIB_HTTP_PORT"] == "8124"
    assert web["ports"] == ["127.0.0.1:5174:5173"]
    assert runtime["environment"]["PIB_PRIVATE_CLOUD_LIVE"] == "1"
    assert web["environment"]["VITE_PIB_LOCAL_AUTH"] == "1"
    assert web["environment"]["VITE_PIB_SIMULATED"] == "0"


def test_research_metadata_does_not_claim_platform_auth(monkeypatch):
    from pib.bootstrap.research_execution import research_versions

    enable(monkeypatch)
    versions = research_versions(configuration().program)
    assert versions.capability_versions["local-dev-iam"] == "v0.1"
    assert "platform-iam" not in versions.capability_versions
