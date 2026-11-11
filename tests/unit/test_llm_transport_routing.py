"""Actual OpenAI SDK and Anthropic HTTP transport routing; synthetic responses only."""

import asyncio
import json

import httpx
from openai import AsyncOpenAI
from pydantic import SecretStr

from pib.adapters.model.provider_control import DatabaseControlledModel
from pib.adapters.openai import model as openai_module
from pib.adapters.secrets.memory import MemorySecretStore
from pib.model.binding import ModelBinding, model_binding
from tests.integration.test_openai_adapter import response_body
from tests.unit.test_anthropic_model import Output, payload
from tests.unit.test_llm_provider_selection import Controls
from tests.unit.test_operator_model_dispatch import request


def test_same_model_port_routes_openai_anthropic_openai_at_transport_boundary(monkeypatch):
    calls = []
    original_client = httpx.AsyncClient

    def handle(req):
        data = json.loads(req.content)
        calls.append((req.url.host, data["model"]))
        if req.url.host == "api.anthropic.com":
            return httpx.Response(200, json=payload())
        body = response_body('{"answer":"ok"}')
        body["model"] = "gpt-6-sol"
        return httpx.Response(200, json=body)

    class MockClient(original_client):
        def __init__(self, **kwargs):
            kwargs["transport"] = httpx.MockTransport(handle)
            super().__init__(**kwargs)

    def sdk_client(**kwargs):
        assert kwargs["max_retries"] == 0
        return AsyncOpenAI(**kwargs, http_client=MockClient())

    monkeypatch.setattr(httpx, "AsyncClient", MockClient)
    monkeypatch.setattr(openai_module, "AsyncOpenAI", sdk_client)

    async def scenario():
        controls, store = Controls(), MemorySecretStore()
        for provider in ("openai", "anthropic"):
            await store.put(provider, SecretStr("synthetic-" + provider), expected_revision="0")
        model = DatabaseControlledModel(controls, secret_store=store)
        for provider in ("openai", "anthropic", "openai"):
            controls.provider = provider
            controls.version += 1
            with model_binding(ModelBinding(provider, controls.rows[provider]["model_id"], 1, 1)):
                response = await model.generate(request(), Output)
            assert response.provider == provider and response.output == {"answer": "ok"}

    asyncio.run(scenario())
    assert calls == [
        ("api.openai.com", "gpt-6-sol"),
        ("api.anthropic.com", "claude-sonnet-5-5"),
        ("api.openai.com", "gpt-6-sol"),
    ]
