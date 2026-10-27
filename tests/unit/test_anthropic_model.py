"""Synthetic Messages transport evidence; no external provider requests."""

import asyncio
import json

import httpx
import pytest

from pib.adapters.model.anthropic import AnthropicModelAdapter
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import Contract
from pib.model.schema import structured_schema
from tests.unit.test_operator_model_dispatch import request


class Output(Contract):
    answer: str


class TypedMapOutput(Contract):
    counts: dict[str, int]


def payload(**changes):
    return {
        "id": "msg_synthetic",
        "model": "claude-sonnet-5-5",
        "stop_reason": "end_turn",
        "content": [{"type": "text", "text": '{"answer":"ok"}'}],
        "usage": {
            "input_tokens": 10,
            "output_tokens": 5,
            "cache_read_input_tokens": 20,
            "cache_creation_input_tokens": 0,
        },
        **changes,
    }


def transport(monkeypatch, response):
    calls = []
    original = httpx.AsyncClient

    def handle(req):
        calls.append(req)
        if isinstance(response, Exception):
            raise response
        return response

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handle)
        return original(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return calls


def adapter():
    return AnthropicModelAdapter(api_key="synthetic-credential", model="claude-sonnet-5-5")


def test_exact_schema_single_request_usage_no_tools_cache_or_endpoint_override(monkeypatch):
    calls = transport(monkeypatch, httpx.Response(200, json=payload()))
    result = asyncio.run(adapter().generate(request(), Output))
    assert result.output == {"answer": "ok"} and result.provider == "anthropic"
    assert result.usage.input_tokens == 30 and result.usage.output_tokens == 5
    assert result.usage.cache_read_input_tokens == 20
    assert result.usage.cache_write_input_tokens == 0
    assert result.usage.provider_effort == "anthropic:high"
    assert result.usage.cost_usd == pytest.approx(0.000072)
    assert result.usage.reasoning_tokens is None
    assert len(calls) == 1
    sent = json.loads(calls[0].content)
    assert sent["output_config"]["format"]["schema"] == structured_schema(Output)
    assert sent["max_tokens"] == request().max_output_tokens
    assert set(sent) == {"model", "system", "messages", "max_tokens", "output_config"}
    assert str(calls[0].url) == "https://api.anthropic.com/v1/messages"


@pytest.mark.parametrize(
    "status,category",
    [
        (401, ErrorCategory.AUTHORIZATION_DENIED),
        (403, ErrorCategory.AUTHORIZATION_DENIED),
        (400, ErrorCategory.INVALID_OPERATION),
        (429, ErrorCategory.MODEL_UNAVAILABLE),
        (500, ErrorCategory.MODEL_UNAVAILABLE),
        (302, ErrorCategory.INVALID_OPERATION),
    ],
)
def test_http_failures_no_retry_no_response_body_exposure(monkeypatch, status, category):
    calls = transport(monkeypatch, httpx.Response(status, text="synthetic-credential private body"))
    with pytest.raises(PortError) as caught:
        asyncio.run(adapter().generate(request(), Output))
    assert caught.value.error.category == category and len(calls) == 1
    assert "synthetic-credential" not in caught.value.error.model_dump_json()
    assert caught.value.error.model_execution.phase == "DISPATCH"


@pytest.mark.parametrize(
    "message,kind",
    [
        ("Schema is too complex for compilation. private prose", "structured_schema"),
        ("Your credit balance is too low. private prose", "account_billing"),
        ("output_config.effort is invalid. private prose", "request_configuration"),
        ("The requested model is unavailable. private prose", "model_availability"),
    ],
)
def test_http_diagnostics_retain_only_safe_categories_without_retry(monkeypatch, message, kind):
    calls = transport(
        monkeypatch,
        httpx.Response(
            400,
            json={"error": {"type": "invalid_request_error", "message": message}},
            headers={"request-id": "req_synthetic123"},
        ),
    )
    model = adapter()
    with pytest.raises(PortError, match="provider_http_400"):
        asyncio.run(model.generate(request(), Output))
    assert model.last_response_metadata == {
        "http_status": 400,
        "request_id": "req_synthetic123",
        "error_type": "invalid_request_error",
        "error_kind": kind,
    }
    assert "private prose" not in json.dumps(model.last_response_metadata)
    assert len(calls) == 1


@pytest.mark.parametrize("secret_field", ["message", "type", "request-id"])
def test_http_diagnostics_withhold_provider_fields_containing_credentials(
    monkeypatch, secret_field
):
    error = {"type": "invalid_request_error", "message": "Schema invalid"}
    request_id = "req_synthetic123"
    if secret_field == "request-id":
        request_id = "req_synthetic-credential"
    else:
        error[secret_field] = "synthetic-credential"
    transport(
        monkeypatch,
        httpx.Response(
            400,
            json={"error": error},
            headers={"request-id": request_id},
        ),
    )
    model = adapter()
    with pytest.raises(PortError):
        asyncio.run(model.generate(request(), Output))
    assert model.last_response_metadata == {"http_status": 400}


@pytest.mark.parametrize(
    "error,category",
    [
        (httpx.ReadTimeout("synthetic-credential"), ErrorCategory.TIMEOUT),
        (httpx.ConnectError("synthetic-credential"), ErrorCategory.MODEL_UNAVAILABLE),
    ],
)
def test_transport_uncertainty_is_retained(monkeypatch, error, category):
    calls = transport(monkeypatch, error)
    with pytest.raises(PortError) as caught:
        asyncio.run(adapter().generate(request(), Output))
    assert caught.value.error.category == category and len(calls) == 1
    assert caught.value.error.model_execution.cost_usd is None
    assert "synthetic-credential" not in str(caught.value)


@pytest.mark.parametrize(
    "body",
    [None, [], {"error": []}, {"error": {"type": [], "message": {}}}],
)
def test_malformed_http_error_payload_preserves_original_safe_failure(monkeypatch, body):
    calls = transport(monkeypatch, httpx.Response(400, json=body))
    model = adapter()
    with pytest.raises(PortError, match="provider_http_400"):
        asyncio.run(model.generate(request(), Output))
    assert model.last_response_metadata == {"http_status": 400}
    assert len(calls) == 1


@pytest.mark.parametrize(
    "changes,code",
    [
        ({"stop_reason": "refusal"}, "provider_refusal"),
        ({"stop_reason": "max_tokens"}, "provider_incomplete"),
        (
            {"content": [{"type": "text", "text": '{"answer":"ok","extra":1}'}]},
            "local_schema_validation",
        ),
        ({"content": [{"type": "text", "text": "invalid json"}]}, "local_schema_validation"),
        ({"id": "synthetic-credential"}, "provider_credential_echo"),
        (
            {"content": [{"type": "text", "text": '{"answer":"synthetic-credential"}'}]},
            "provider_credential_echo",
        ),
    ],
)
def test_rejected_output_preserves_numeric_receipt_never_content(monkeypatch, changes, code):
    transport(monkeypatch, httpx.Response(200, json=payload(**changes)))
    model = adapter()
    with pytest.raises(PortError) as caught:
        asyncio.run(model.generate(request(), Output))
    error = caught.value.error
    assert error.code == code
    assert error.model_execution.phase == "AFTER_RESPONSE"
    assert error.model_execution.input_tokens == 30
    assert error.model_execution.cost_usd == pytest.approx(0.000072)
    assert error.model_execution.cache_read_input_tokens == 20
    assert error.model_execution.cache_write_input_tokens == 0
    assert error.model_execution.provider_effort == "anthropic:high"
    assert "synthetic-credential" not in error.model_dump_json()
    assert "synthetic-credential" not in str(model.last_response_metadata)
    if changes.get("stop_reason") == "max_tokens":
        assert error.diagnostics.completion_status == "incomplete"
        assert error.diagnostics.incomplete_reason == "max_output_tokens"
    elif changes.get("stop_reason") == "refusal":
        assert error.diagnostics.completion_status == "completed"
        assert error.diagnostics.incomplete_reason is None


@pytest.mark.parametrize(
    "changes",
    [
        {"model": "unexpected-model"},
        {"usage": {"input_tokens": True, "output_tokens": 5}},
        {"usage": {"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": 1}},
    ],
)
def test_unverifiable_tariff_or_usage_remains_uncertain(monkeypatch, changes):
    transport(monkeypatch, httpx.Response(200, json=payload(**changes)))
    with pytest.raises(PortError) as caught:
        asyncio.run(adapter().generate(request(), Output))
    assert caught.value.error.model_execution.cost_usd is None


def test_encoded_map_cannot_bypass_original_strict_value_types(monkeypatch):
    body = payload(content=[{"type": "text", "text": json.dumps({"counts": '{"a":"3"}'})}])
    transport(monkeypatch, httpx.Response(200, json=body))
    with pytest.raises(PortError, match="local_schema_validation") as caught:
        asyncio.run(adapter().generate(request(), TypedMapOutput))
    assert caught.value.error.model_execution.cost_usd is not None


def test_escaped_credential_is_screened_after_json_decoding(monkeypatch):
    body = payload(content=[{"type": "text", "text": '{"answer":"synthetic-\\u0063redential"}'}])
    transport(monkeypatch, httpx.Response(200, json=body))
    with pytest.raises(PortError, match="provider_credential_echo") as caught:
        asyncio.run(adapter().generate(request(), Output))
    assert "synthetic-credential" not in caught.value.error.model_dump_json()
