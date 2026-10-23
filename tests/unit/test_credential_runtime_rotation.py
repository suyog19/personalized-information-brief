"""Full research composition with synthetic HTTP; each attempt resolves a fresh snapshot."""

import asyncio

import httpx
import pytest
from pydantic import SecretStr

from pib.adapters.model.provider_control import DatabaseControlledOpenAI
from pib.adapters.openai.scoped_model import ScopedOpenAIModel
from pib.adapters.secrets.memory import MemorySecretStore
from pib.bootstrap import research
from pib.core.errors import PortError
from pib.tools.research import SourceToolStatus
from tests.unit.test_operator_model_dispatch import Controls, Output
from tests.unit.test_operator_model_dispatch import request as model_request
from tests.unit.test_provider_authority import OPERATIONS, PROVIDERS, fixture, request, wire_payload


def compose(tmp_path, monkeypatch):
    store = MemorySecretStore()
    monkeypatch.setenv("PIB_SECRET_BACKEND", "encrypted_file")
    monkeypatch.setattr(research, "configured_secret_store", lambda: store)
    tools, controls, config, path = fixture(tmp_path, monkeypatch)
    return store, tools, controls, config, path


def test_all_provider_add_rotate_remove_catalog_and_disabled_controls(tmp_path, monkeypatch):
    store, tools, controls, _, _ = compose(tmp_path, monkeypatch)
    calls = []
    original = httpx.AsyncClient

    def handle(req):
        calls.append(req)
        return httpx.Response(200, json=wire_payload(req))

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return original(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)

    async def scenario():
        await tools.refresh()
        assert not tools.discovery_catalog()  # inherited env keys never activate encrypted mode
        for generation in ("first", "replacement"):
            for provider in PROVIDERS:
                prior = await store.status(provider)
                await store.put(
                    provider, SecretStr("synthetic-" + generation), expected_revision=prior.revision
                )
            await tools.refresh()
            assert {c.tool_name for c in tools.discovery_catalog()} == set(OPERATIONS)
            for operation in OPERATIONS:
                response = await tools.execute(request(operation))
                assert response.content["status"] == SourceToolStatus.OK
                assert response.cost_usd > 0
                assert "synthetic-" + generation not in response.model_dump_json()
            for req in calls[-7:]:
                assert any("synthetic-" + generation in v for v in req.headers.values())
        controls.enabled.remove("brave")
        with pytest.raises(PortError):
            await tools.execute(request("research.search.brave.news"))
        controls.enabled.add("brave")
        # Even an adapter retained from the earlier catalog cannot use its old key.
        retained = tools.provider.discovery["research.search.brave.web"]
        prior = await store.status("brave")
        await store.delete("brave", expected_revision=prior.revision)
        assert (await retained.discover(request("research.search.brave.web").arguments)).content[
            "status"
        ] == SourceToolStatus.DENIED
        for provider in PROVIDERS:
            prior = await store.status(provider)
            await store.delete(provider, expected_revision=prior.revision)
        await tools.refresh()
        assert not tools.discovery_catalog()
        for operation in OPERATIONS:
            with pytest.raises(PortError):
                await tools.execute(request(operation))
        assert len(calls) == 14

    asyncio.run(scenario())


@pytest.mark.parametrize("veto", ["rights", "tariff", "source"])
def test_credentials_do_not_override_rights_tariff_or_source_policy(tmp_path, monkeypatch, veto):
    store, tools, _, config, path = compose(tmp_path, monkeypatch)

    async def scenario():
        await store.put("brave", SecretStr("synthetic-present"), expected_revision="0")
        data = config.model_dump(mode="json")
        if veto == "rights":
            data["provider_discovery_authority"]["brave"]["rights"]["allow_metadata_retention"] = (
                False
            )
        elif veto == "tariff":
            data["provider_discovery_authority"]["brave"]["tariff_ref"] = "unapproved-change"
        else:
            for source in data["source_rights"]:
                source["allow_fetch"] = False
        path.write_text(research.ResearchConfiguration.model_validate(data).model_dump_json())
        await tools.refresh()
        assert not any(c.provider_ref == "brave" for c in tools.discovery_catalog())
        with pytest.raises(PortError):
            await tools.execute(request("research.search.brave.web"))

    asyncio.run(scenario())


def test_openai_attempt_snapshot_rotation_removal_and_model_veto(monkeypatch):
    store = MemorySecretStore()
    controls = Controls()
    provider = DatabaseControlledOpenAI(controls, secret_store=store)
    calls = []
    started, release = None, None

    async def generate(self, req, output_type):
        calls.append(self.api_key)
        started.set()
        await release.wait()
        assert self.api_key == calls[-1]  # in-flight snapshot survives removal
        from pib.model.models import ModelResponse, ModelUsage

        return ModelResponse(
            output={"answer": "fixture"},
            provider="openai",
            model=self.model,
            usage=ModelUsage(input_tokens=1, output_tokens=1),
        )

    monkeypatch.setattr(ScopedOpenAIModel, "generate", generate)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-stale-env")

    async def scenario():
        nonlocal started, release
        started, release = asyncio.Event(), asyncio.Event()
        with pytest.raises(PortError):
            await provider.generate(model_request(), Output)
        first = await store.put("openai", SecretStr("synthetic-first"), expected_revision="0")
        task = asyncio.create_task(provider.generate(model_request(), Output))
        await started.wait()
        deleted = await store.delete("openai", expected_revision=first.revision)
        with pytest.raises(PortError):
            await provider.generate(model_request(), Output)
        release.set()
        await task
        await store.put(
            "openai", SecretStr("synthetic-replacement"), expected_revision=deleted.revision
        )
        await provider.generate(model_request(), Output)
        controls.row["model_id"] = "unselected-model"
        with pytest.raises(PortError):
            await provider.generate(model_request(), Output)
        controls.row["model_id"] = "gpt-6-sol"
        controls.row["enabled"] = False
        with pytest.raises(PortError):
            await provider.generate(model_request(), Output)
        assert calls == ["synthetic-first", "synthetic-replacement"]

    asyncio.run(scenario())


@pytest.mark.parametrize("secret", ["synthetic-replacement", 'synthetic-quote-"-backslash-\\-key'])
def test_research_inflight_key_snapshot_and_sanitized_exception(tmp_path, monkeypatch, secret):
    import traceback

    from pib.tools.research import ToolDispatchAmbiguous

    store, tools, _, _, _ = compose(tmp_path, monkeypatch)
    original = httpx.AsyncClient
    calls = []
    started, release = None, None

    async def handle(req):
        calls.append(req.headers["x-api-key"])
        started.set()
        await release.wait()
        assert req.headers["x-api-key"] == "synthetic-first"
        return httpx.Response(200, json=wire_payload(req))

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return original(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)

    async def scenario():
        nonlocal started, release
        started, release = asyncio.Event(), asyncio.Event()
        first = await store.put("exa", SecretStr("synthetic-first"), expected_revision="0")
        adapter = tools.provider.discovery["research.search"]
        task = asyncio.create_task(adapter.discover({"query": "fixture", "max_results": 1}))
        await started.wait()
        deleted = await store.delete("exa", expected_revision=first.revision)
        denied = await adapter.discover({"query": "fixture", "max_results": 1})
        assert denied.content["status"] == SourceToolStatus.DENIED
        release.set()
        assert (await task).content["status"] == SourceToolStatus.OK
        assert calls == ["synthetic-first"]
        await store.put("exa", SecretStr(secret), expected_revision=deleted.revision)

        def fail(req):
            raise RuntimeError("provider echoed " + secret)

        monkeypatch.setattr(
            httpx,
            "AsyncClient",
            lambda **kwargs: original(**{**kwargs, "transport": httpx.MockTransport(fail)}),
        )
        with pytest.raises(ToolDispatchAmbiguous) as error:
            await adapter.discover({"query": "fixture", "max_results": 1})
        assert secret not in "".join(traceback.format_exception(error.value))

        def echo(req):
            payload = wire_payload(req)
            payload["requestId"] = secret
            return httpx.Response(200, json=payload)

        monkeypatch.setattr(
            httpx,
            "AsyncClient",
            lambda **kwargs: original(**{**kwargs, "transport": httpx.MockTransport(echo)}),
        )
        withheld = await adapter.discover({"query": "fixture", "max_results": 1})
        assert secret not in withheld.model_dump_json()
        assert withheld.cost_usd == 0.001
        assert withheld.content["status"] == SourceToolStatus.UNAVAILABLE

    asyncio.run(scenario())


def test_credential_rotation_never_replenishes_exhausted_financial_envelope(tmp_path, monkeypatch):
    import json

    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget

    async def unexpected(*args):
        pytest.fail("Exhausted allowance must prevent every external attempt")

    monkeypatch.setattr(ScopedOpenAIModel, "generate", unexpected)
    ledger = {
        "approval_ref": "synthetic",
        "max_calls": 1,
        "max_usd": 0.01,
        "calls": [{"status": "COMPLETED", "operation_hash": "old", "charged_usd": 0.01}],
    }
    path = tmp_path / "budget.json"
    path.write_text(json.dumps(ledger))
    store = MemorySecretStore()
    provider = DatabaseControlledOpenAI(Controls(), secret_store=store)
    funded = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)

    async def scenario():
        revision = "0"
        for value in ("synthetic-first", "synthetic-rotation"):
            revision = (
                await store.put("openai", SecretStr(value), expected_revision=revision)
            ).revision
            with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_CEILING"):
                await funded.generate(model_request(), Output)
        assert json.loads(path.read_text()) == ledger

    asyncio.run(scenario())
