"""Regressions from independent cloud-dev review; no paid transports."""

import asyncio
import json

import httpx
import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.research_tools.http import ExaSearchAdapter, ToolDispatchAmbiguous
from pib.bootstrap.private_cloud import (
    PrivateCloudIdentity,
    capture_pin,
    private_composition,
    require_private_composition,
    validate_campaign,
)
from pib.bootstrap.research import compose_research, load_research_configuration
from pib.runtime.policy import fingerprint
from pib.tools.research import SearchRequest, SourceToolStatus
from tests.unit.test_private_cloud import campaign, enable
from tests.unit.test_research_source_tools import NOW, discovery_grant


def test_direct_research_factory_cannot_select_unwrapped_provider(monkeypatch):
    enable(monkeypatch)
    for funded in (None, object()):
        with pytest.raises(ValueError, match="composition context"):
            compose_research(None, funded_model=funded)


def test_direct_product_factory_cannot_use_environment_only(monkeypatch):
    from pib.bootstrap.product_runtime import compose_product_runtime

    enable(monkeypatch)
    with pytest.raises(ValueError, match="composition context"):
        compose_product_runtime(
            database=None,
            model=None,
            authentication=None,
            authorization=None,
            privacy=None,
            sanitizer=None,
            restore_fence=None,
            telemetry=None,
            provider_name="openai",
            model_name="gpt-6-sol",
            input_token_price_usd=0.000006,
            output_token_price_usd=0.000017,
            learning_limits=None,
        )


def test_validated_context_cannot_mix_models_identities_or_survive_exit(tmp_path, monkeypatch):
    path, _ = campaign(tmp_path, monkeypatch)
    provider = DatabaseControlledModel(
        object(),
        expected_provider="openai",
        expected_model="gpt-6-sol",
        standard_pricing=True,
        disable_cache_writes=True,
    )
    model = LocalAcceptanceBudget(
        provider, path, 0.000006, 0.000017, pre_dispatch_check=validate_campaign
    )
    identity = PrivateCloudIdentity("a" * 32)
    with private_composition(model, identity):
        require_private_composition(model, identity)
        with pytest.raises(ValueError):
            require_private_composition(object(), identity)
        with pytest.raises(ValueError):
            require_private_composition(model, PrivateCloudIdentity("b" * 32))
    with pytest.raises(ValueError):
        require_private_composition(model, identity)
    model.pre_dispatch_check = None
    with pytest.raises(ValueError):
        with private_composition(model, identity):
            pass


@pytest.mark.parametrize("model_cap,research_cap", [(7, 3), (9, 1), (1, 9)])
def test_other_immutable_allocations_preserve_combined_ceiling(
    tmp_path, monkeypatch, model_cap, research_cap
):
    path, research_path = campaign(tmp_path, monkeypatch)
    config = json.loads(research_path.read_text())
    config["program"]["approved_budget_usd"] = research_cap
    research_path.write_text(json.dumps(config))
    config = load_research_configuration(research_path)
    ledger = json.loads(path.read_text())
    ledger["max_usd"] = model_cap
    ledger["private_cloud_campaign"].update(
        capture_fingerprint=capture_pin(ledger),
        research_fingerprint=fingerprint(config.model_dump(mode="json")),
        model_ceiling_usd=str(model_cap),
        research_ceiling_usd=str(float(research_cap)),
    )
    path.write_text(json.dumps(ledger))
    validate_campaign()


@pytest.mark.parametrize("cost", [0, 0.006, float("nan"), float("inf")])
def test_underbounded_exa_never_dispatches(cost):
    calls = []

    def transport(request):
        calls.append(request)
        raise AssertionError("No external attempt allowed")

    adapter = ExaSearchAdapter(
        "fixture",
        discovery_grant,
        max_cost_usd=cost,
        transport=httpx.MockTransport(transport),
        clock=lambda: NOW,
    )
    assert adapter.capability() is None
    response = asyncio.run(adapter.search(SearchRequest(query="synthetic public news")))
    assert response.content["status"] == SourceToolStatus.DENIED
    assert not calls


def test_exa_exact_metadata_shape_known_overrun_and_ambiguous_usage():
    calls = []
    payload = {"results": [], "costDollars": {"total": 0.008}}

    def transport(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json=payload)

    adapter = ExaSearchAdapter(
        "fixture", discovery_grant, transport=httpx.MockTransport(transport), clock=lambda: NOW
    )
    result = asyncio.run(
        adapter.search(SearchRequest(query="synthetic public news", max_results=10))
    )
    assert result.cost_usd == 0.008
    assert result.content["status"] == SourceToolStatus.UNAVAILABLE
    assert calls == [{"query": "synthetic public news", "type": "auto", "numResults": 10}]
    payload.clear()
    with pytest.raises(ToolDispatchAmbiguous):
        asyncio.run(adapter.search(SearchRequest(query="synthetic public news")))


def test_openai_ceiling_below_published_conservative_floor_is_denied(tmp_path, monkeypatch):
    path, _ = campaign(tmp_path, monkeypatch)
    ledger = json.loads(path.read_text())
    ledger["input_token_price_ceiling_usd"] = 0.000002
    path.write_text(json.dumps(ledger))
    with pytest.raises(ValueError):
        validate_campaign()


def test_nonstandard_openai_endpoint_is_denied(tmp_path, monkeypatch):
    campaign(tmp_path, monkeypatch)
    monkeypatch.setenv("OPENAI_BASE_URL", "https://regional.invalid/v1")
    with pytest.raises(ValueError):
        validate_campaign()


def test_basic_capture_dispatch_needs_no_unrelated_conversation_activity(tmp_path, monkeypatch):
    from tests.unit.test_conversation_budget import Output, Provider, request

    path, _ = campaign(tmp_path, monkeypatch)
    provider = Provider()
    model = LocalAcceptanceBudget(
        provider, path, 0.000006, 0.000017, pre_dispatch_check=validate_campaign
    )
    response = asyncio.run(model.generate(request("initial-capture"), Output))
    assert response.output == {"ok": True}
    assert provider.calls == 1
    ledger = json.loads(path.read_text())
    assert ledger["calls"][0]["status"] == "COMPLETED"
    assert not any(k.startswith("conversation_") for k in ledger)


def test_private_basic_refuses_existing_conversation_activity_ledger(tmp_path, monkeypatch):
    path, _ = campaign(tmp_path, monkeypatch)
    ledger = json.loads(path.read_text())
    ledger["conversation_binding_fingerprint"] = "old-c6-binding"
    path.write_text(json.dumps(ledger))
    with pytest.raises(ValueError):
        validate_campaign()
    assert json.loads(path.read_text())["conversation_binding_fingerprint"] == "old-c6-binding"


def test_private_basic_refuses_brief_followup_config(tmp_path, monkeypatch):
    campaign(tmp_path, monkeypatch)
    monkeypatch.setenv("PIB_LOCAL_CONVERSATION_CONFIG", str(tmp_path / "old-binding.json"))
    with pytest.raises(ValueError, match="brief-conversation"):
        validate_campaign()
