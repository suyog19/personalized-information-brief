"""Synthetic SDK transport: output/metadata echoes cannot enter persistence or diagnostics."""

import asyncio
import hashlib
import json
import traceback

import httpx
import pytest
from openai import AsyncOpenAI

from pib.adapters.openai import model as module
from pib.core.errors import PortError
from tests.integration.test_openai_adapter import FixtureOutput, request, response_body


@pytest.mark.parametrize("location", ["output", "response_id", "usage_extra"])
@pytest.mark.parametrize("secret", ["synthetic-echo-credential", 'synthetic-quote-"-slash-\\-key'])
def test_openai_echo_is_withheld_without_losing_usage_or_hashing_the_key(
    monkeypatch, location, secret
):
    payload = response_body()
    if location == "output":
        payload = response_body(json.dumps({"value": secret}))
    elif location == "response_id":
        payload["id"] = secret
    else:
        payload["usage"]["unexpected"] = secret

    def factory(**kwargs):
        return AsyncOpenAI(
            **kwargs,
            http_client=httpx.AsyncClient(
                transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
            ),
        )

    monkeypatch.setattr(module, "AsyncOpenAI", factory)
    adapter = module.OpenAIModelAdapter(api_key=secret, model="configured-model")

    async def scenario():
        try:
            with pytest.raises(PortError) as error:
                await adapter.generate(request(), FixtureOutput)
            evidence = error.value.error.model_execution
            assert evidence.phase == "AFTER_RESPONSE"
            assert evidence.input_tokens == 2 and evidence.output_tokens == 1
            assert evidence.provider_response_ref is None
            assert error.value.error.diagnostics.response_fingerprint is None
            safe = error.value.error.model_dump_json() + json.dumps(adapter.last_response_metadata)
            assert secret not in safe and hashlib.sha256(secret.encode()).hexdigest() not in safe
            assert secret not in "".join(traceback.format_exception(error.value))
        finally:
            await adapter.aclose()

    asyncio.run(scenario())
