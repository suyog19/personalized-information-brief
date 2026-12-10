import asyncio
import json
from unittest.mock import AsyncMock

import httpx
import pytest
from openai import AsyncOpenAI

import pib.adapters.openai.model as adapter_module
from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.core.errors import ErrorCategory, PortError
from pib.core.types import Contract, Text
from pib.model.binding import ModelBinding, model_binding
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import structured_schema
from pib.runtime.policy import retryable


class FixtureOutput(Contract):
    value: Text


def request():
    return ModelRequest(
        operation_ref="op:fixture",
        instructions="fixture",
        input_json="{}",
        prompt_version="fixture-v1",
        output_schema_version="fixture-v1",
        max_output_tokens=20,
    )


def response_body(text='{"value":"fixture"}', status="completed", refusal=False):
    content = (
        {"type": "refusal", "refusal": "fixture refusal"}
        if refusal
        else {"type": "output_text", "text": text, "annotations": []}
    )
    return {
        "id": "resp_fixture",
        "object": "response",
        "created_at": 0,
        "status": status,
        "model": "configured-model",
        "output": [
            {
                "id": "msg_fixture",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [content],
            }
        ],
        "usage": {
            "input_tokens": 2,
            "output_tokens": 1,
            "total_tokens": 3,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }


def make_adapter(
    monkeypatch,
    handler,
    *,
    standard_pricing=False,
    disable_cache_writes=False,
    model="configured-model",
):
    calls = []

    def tracked(req):
        calls.append(req)
        return handler(req)

    def factory(**kwargs):
        assert kwargs["max_retries"] == 0
        return AsyncOpenAI(
            **kwargs, http_client=httpx.AsyncClient(transport=httpx.MockTransport(tracked))
        )

    monkeypatch.setattr(adapter_module, "AsyncOpenAI", factory)
    return adapter_module.OpenAIModelAdapter(
        api_key="test-secret",
        model=model,
        standard_pricing=standard_pricing,
        disable_cache_writes=disable_cache_writes,
    ), calls


def generate(adapter, model_request=None):
    async def run():
        try:
            return await adapter.generate(model_request or request(), FixtureOutput)
        finally:
            await adapter.aclose()

    return asyncio.run(run())


def test_exact_schema_request_and_pii_only_response(monkeypatch):
    adapter, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=response_body()))
    result = generate(adapter)
    assert type(result) is ModelResponse
    assert result.output == {"value": "fixture"}
    assert result.usage.input_tokens == 2
    assert result.usage.latency_ms >= 0
    body = json.loads(calls[0].content)
    assert body["text"]["format"]["schema"] == structured_schema(FixtureOutput)
    assert body["text"]["format"]["strict"] is True
    assert body["store"] is False
    assert body["model"] == "configured-model"
    assert "prompt_cache_options" not in body
    assert len(calls) == 1


def test_unicode_input_is_preserved_on_provider_wire(monkeypatch):
    adapter, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=response_body()))
    expression = "Budget under \u20b980,000; \u092a\u0941\u0923\u0947"
    model_request = request().model_copy(
        update={"input_json": json.dumps({"expression": expression}, ensure_ascii=False)}
    )
    generate(adapter, model_request)
    assert json.loads(json.loads(calls[0].content)["input"])["expression"] == expression


def test_schema_diagnostics_preserve_usage_without_values_or_unexpected_field_names(monkeypatch):
    adapter, _ = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(
            200, json=response_body('{"value":"fixture","private-secret-as-key":"protected prose"}')
        ),
    )
    with pytest.raises(PortError, match="local_schema_validation"):
        generate(adapter)
    diagnostics = adapter.last_response_metadata["validation_errors"]
    assert diagnostics == [{"location": ["UNEXPECTED_FIELD"], "type": "extra_forbidden"}]
    assert "private-secret" not in json.dumps(adapter.last_response_metadata)
    assert "protected prose" not in json.dumps(adapter.last_response_metadata)
    assert adapter.last_response_metadata["usage"]["input_tokens"] == 2


@pytest.mark.parametrize(
    "receipt_condition", ["verified", "missing_usage", "different_tier", "unexpected_cache_write"]
)
def test_demo_schema_rejection_settles_only_with_verified_usage(
    monkeypatch, tmp_path, receipt_condition
):
    monkeypatch.setenv("PIB_ACADEMIC_DEMO", "1")
    invalid = response_body('{"value":"","private-field":"rejected response text"}')
    invalid["service_tier"] = "priority" if receipt_condition == "different_tier" else "default"
    if receipt_condition == "missing_usage":
        invalid["usage"] = None
    elif receipt_condition == "unexpected_cache_write":
        invalid["usage"]["input_tokens_details"]["cache_write_tokens"] = 1
    elif receipt_condition == "verified":
        invalid["usage"]["input_tokens_details"]["cache_write_tokens"] = 0
    responses = iter((invalid, dict(response_body(), service_tier="default")))
    adapter, calls = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(200, json=next(responses)),
        standard_pricing=True,
        disable_cache_writes=True,
    )
    path = tmp_path / "ledger.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture",
                "max_calls": 3,
                "max_usd": 1,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    input_price, output_price = 0.000002, 0.000010
    budget = LocalAcceptanceBudget(adapter, path, input_price, output_price)
    binding = ModelBinding("openai", "configured-model", input_price, output_price)
    first = request()
    later = request().model_copy(update={"operation_ref": "op:later"})

    async def exercise():
        try:
            with model_binding(binding):
                with pytest.raises(PortError, match="local_schema_validation") as caught:
                    await budget.generate(first, FixtureOutput)
                evidence = caught.value.error.model_execution
                assert evidence is not None and evidence.phase == "AFTER_RESPONSE"
                if receipt_condition == "verified":
                    assert (evidence.input_tokens, evidence.output_tokens) == (2, 1)
                    assert evidence.cost_usd == pytest.approx(2 * input_price + output_price)
                    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_RETRY_DENIED"):
                        await budget.generate(first, FixtureOutput)
                    assert (await budget.generate(later, FixtureOutput)).output == {
                        "value": "fixture"
                    }
                else:
                    assert evidence.cost_usd is None and evidence.input_tokens is None
                    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
                        await budget.generate(later, FixtureOutput)
        finally:
            await adapter.aclose()

    asyncio.run(exercise())
    raw = path.read_text()
    assert "rejected response text" not in raw and "private-field" not in raw
    entry = json.loads(raw)["calls"][0]
    assert entry["failure_code"] == "local_schema_validation"
    if receipt_condition == "verified":
        assert entry["status"] == "COMPLETED"
        assert entry["charged_usd"] == pytest.approx(2 * input_price + output_price)
        assert len(calls) == 2
    else:
        assert entry["status"] == "AMBIGUOUS_OR_FAILED"
        assert len(calls) == 1


def test_standard_pricing_and_usage_metadata_for_bounded_evaluation(monkeypatch):
    body = response_body()
    body["service_tier"] = "default"
    adapter, calls = make_adapter(
        monkeypatch, lambda _: httpx.Response(200, json=body), standard_pricing=True
    )
    generate(adapter)
    assert json.loads(calls[0].content)["service_tier"] == "default"
    assert adapter.last_response_metadata["service_tier"] == "default"
    assert adapter.last_response_metadata["usage"]["input_tokens"] == 2
    assert adapter.last_response_metadata["usage"]["input_tokens_details"]["cached_tokens"] == 0
    assert len(calls) == 1


def test_research_can_disable_cache_writes_without_changing_default_requests(monkeypatch):
    adapter, calls = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(200, json=response_body()),
        standard_pricing=True,
        disable_cache_writes=True,
    )
    generate(adapter)
    body = json.loads(calls[0].content)
    assert body["prompt_cache_options"] == {"mode": "explicit"}
    assert body["service_tier"] == "default"
    assert isinstance(body["input"], str)  # no developer-selected cache breakpoints
    assert body["store"] is False


@pytest.mark.parametrize(
    "text,status,refusal",
    [
        ('{"value":"fixture","principal":{"user_id":"intruder"}}', "completed", False),
        ('{"value":""}', "completed", False),
        ("malformed-json", "completed", False),
        ('{"value":"fixture"}', "incomplete", False),
        ("", "completed", True),
    ],
)
def test_structured_output_refusal_and_incomplete_rejected(monkeypatch, text, status, refusal):
    adapter, calls = make_adapter(
        monkeypatch, lambda _: httpx.Response(200, json=response_body(text, status, refusal))
    )
    with pytest.raises(PortError) as caught:
        generate(adapter)
    assert caught.value.error.category == ErrorCategory.INVALID_STRUCTURED_OUTPUT
    assert "test-secret" not in str(caught.value)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "status,code,category",
    [
        (400, "invalid_json_schema", ErrorCategory.INVALID_OPERATION),
        (401, "invalid_api_key", ErrorCategory.AUTHORIZATION_DENIED),
        (403, "permission_denied", ErrorCategory.AUTHORIZATION_DENIED),
        (429, "rate_limit_exceeded", ErrorCategory.MODEL_UNAVAILABLE),
        (503, "server_error", ErrorCategory.MODEL_UNAVAILABLE),
    ],
)
def test_provider_exception_translation_no_retry_or_content_leak(
    monkeypatch, status, code, category
):
    adapter, calls = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(
            status,
            json={
                "error": {
                    "message": "private provider text test-secret",
                    "type": "fixture",
                    "code": code,
                    "param": "text.format.schema",
                }
            },
        ),
    )
    with pytest.raises(PortError) as caught:
        generate(adapter)
    assert type(caught.value) is PortError
    assert caught.value.error.category == category
    assert "private" not in str(caught.value)
    assert caught.value.__cause__ is None
    assert len(calls) == 1


def test_timeout_translated(monkeypatch):
    def handler(req):
        raise httpx.ReadTimeout("private diagnostic", request=req)

    adapter, calls = make_adapter(monkeypatch, handler)
    with pytest.raises(PortError) as caught:
        generate(adapter)
    assert caught.value.error.category == ErrorCategory.TIMEOUT
    assert len(calls) == 1


@pytest.mark.parametrize(
    "failure,expected,zero_charge",
    [
        ("timeout", "provider_timeout", False),
        ("connection", "provider_connection", False),
        (503, "provider_http_503", False),
        (429, "provider_http_429", False),
        ("quota", "provider_http_429", True),
        (401, "provider_access_denied", True),
        ("non-dispatch", "provider_disabled", True),
    ],
)
def test_demo_budget_reconciles_actual_adapter_outcomes(
    monkeypatch, tmp_path, failure, expected, zero_charge
):
    monkeypatch.setenv("PIB_ACADEMIC_DEMO", "1")
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(demo_ledger()), encoding="utf-8")

    def handler(req):
        if len(calls) > 1:
            return httpx.Response(200, json=dict(response_body(), service_tier="default"))
        if failure == "timeout":
            raise httpx.ReadTimeout("fixture timeout", request=req)
        if failure == "connection":
            raise httpx.ConnectError("fixture connection loss", request=req)
        status = 429 if failure == "quota" else failure
        return httpx.Response(
            status,
            json={"error": {"code": "insufficient_quota" if failure == "quota" else "fixture"}},
        )

    adapter, calls = make_adapter(
        monkeypatch, handler, standard_pricing=True, disable_cache_writes=True
    )
    trace = AsyncMock()
    monkeypatch.setattr("pib.adapters.model.local_acceptance_budget.trace", trace)
    first = request()
    later = first.model_copy(update={"operation_ref": "op:later"})

    class RefusingGuard:
        async def generate(self, model_request, output_type):
            from pib.model.execution import execution_failure
            from pib.runtime.policy import fail

            raise execution_failure(
                fail(ErrorCategory.AUTHORIZATION_DENIED, "provider_disabled"),
                model_request,
                "BEFORE_DISPATCH",
            )

    async def exercise():
        provider = RefusingGuard() if failure == "non-dispatch" else adapter
        try:
            with model_binding(demo_binding()):
                with pytest.raises(PortError, match=expected) as caught:
                    await demo_budget(provider, path).generate(first, FixtureOutput)
                assert not retryable(caught.value.error)
                entries = json.loads(path.read_text())["calls"]
                reserved = trace.await_args_list[0].kwargs["reservation_ceiling_usd"]
                outcome = trace.await_args_list[1]
                assert outcome.args == ("LOCAL_LEDGER_OUTCOME",)
                assert outcome.kwargs["held_reservation_ceiling_usd"] == (
                    0 if zero_charge else reserved
                )
                assert outcome.kwargs["settled_accounting_usd"] == (0 if zero_charge else None)
                assert outcome.kwargs["financial_outcome"] == (
                    "SETTLED" if zero_charge else "UNRESOLVED"
                )
                if failure == "non-dispatch":
                    assert entries == [] and calls == []
                    return
                assert len(entries) == len(calls) == 1
                assert entries[0]["charged_usd"] == (0 if zero_charge else reserved)
                assert entries[0]["status"] == (
                    "COMPLETED" if zero_charge else "AMBIGUOUS_OR_FAILED"
                )
                restarted = demo_budget(adapter, path)
                code = (
                    "LOCAL_ACCEPTANCE_RETRY_DENIED" if zero_charge else "LOCAL_ACCEPTANCE_UNSETTLED"
                )
                with pytest.raises(PortError, match=code):
                    await restarted.generate(first, FixtureOutput)
                if zero_charge:
                    await restarted.generate(later, FixtureOutput)
                    assert len(calls) == 2
                else:
                    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
                        await restarted.generate(later, FixtureOutput)
                    assert len(calls) == 1
                    assert json.loads(path.read_text())["calls"] == entries
        finally:
            await adapter.aclose()

    asyncio.run(exercise())


def demo_binding():
    return ModelBinding("openai", "configured-model", 0.000002, 0.000010)


def demo_budget(adapter, path):
    binding = demo_binding()
    return LocalAcceptanceBudget(adapter, path, binding.input_price_usd, binding.output_price_usd)


def demo_ledger(calls=None):
    return {
        "approval_ref": "fixture",
        "max_calls": 20,
        "max_usd": 5,
        "single_attempt_per_operation": True,
        "calls": calls or [],
    }


def test_companion_paid_gate_bounds_tariff_and_blocks_distinct_repair_calls(monkeypatch, tmp_path):
    monkeypatch.setenv("PIB_ACADEMIC_DEMO", "1")
    monkeypatch.setenv("PIB_COMPANION_E001_SNAPSHOT_ONLY", "1")
    path = tmp_path / "ledger.json"
    path.write_text(json.dumps(demo_ledger()), encoding="utf-8")
    body = dict(response_body(), model="gpt-6-sol", service_tier="default")
    adapter, calls = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(200, json=body),
        standard_pricing=True,
        disable_cache_writes=True,
        model="gpt-6-sol",
    )

    async def exercise():
        try:
            budget = demo_budget(adapter, path)
            with model_binding(demo_binding()):
                with pytest.raises(PortError, match="E001_TARIFF_BOUND_NOT_ADMITTED"):
                    await budget.generate(request(), FixtureOutput)
            with model_binding(ModelBinding("openai", "gpt-6-sol", 0.000002, 0.000010)):
                oversized = request().model_copy(update={"instructions": "a" * 240000})
                with pytest.raises(PortError, match="E001_TARIFF_BOUND_NOT_ADMITTED"):
                    await budget.generate(oversized, FixtureOutput)
                for ref in (
                    "intent:repair:1:formation",
                    "research:propose:reference-repair:1",
                    "research:review:audit-repair:1",
                    "brief:compose:1",
                    "brief:fidelity:1",
                ):
                    follow_up = request().model_copy(update={"operation_ref": ref})
                    with pytest.raises(PortError, match="E001_PAID_REPAIR_NOT_ADMITTED"):
                        await budget.generate(follow_up, FixtureOutput)
                assert not calls and not json.loads(path.read_text())["calls"]
                first = request().model_copy(update={"operation_ref": "brief:compose:0"})
                result = await budget.generate(first, FixtureOutput)
                assert result.usage.cost_usd == pytest.approx(0.000014)
        finally:
            await adapter.aclose()

    asyncio.run(exercise())
    assert len(calls) == 1


@pytest.mark.parametrize("case", ["ceiling", "normal", "over_bound", "unpriced"])
def test_demo_five_dollar_quote_and_settlement(monkeypatch, tmp_path, case):
    monkeypatch.setenv("PIB_ACADEMIC_DEMO", "1")
    path = tmp_path / "ledger.json"
    opening = 4.9999 if case == "ceiling" else 4.98
    path.write_text(
        json.dumps(
            demo_ledger(
                [
                    {
                        "operation_hash": "earlier-operation",
                        "status": "COMPLETED",
                        "charged_usd": opening,
                        "input_tokens": 10,
                        "output_tokens": 1,
                    }
                ]
            )
        ),
        encoding="utf-8",
    )
    body = dict(response_body(), service_tier="priority" if case == "unpriced" else "default")
    if case == "over_bound":
        body["usage"]["input_tokens"] = 15000
    adapter, calls = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(200, json=body),
        standard_pricing=True,
        disable_cache_writes=True,
    )
    work = request().model_copy(update={"input_json": '{"user":"₹ · 你好"}'})

    async def exercise():
        try:
            with model_binding(demo_binding()):
                budget = demo_budget(adapter, path)
                if case == "normal":
                    await budget.generate(work, FixtureOutput)
                    return
                code = {
                    "ceiling": "LOCAL_ACCEPTANCE_CEILING",
                    "over_bound": "LOCAL_ACCEPTANCE_BOUND_EXCEEDED",
                    "unpriced": "LOCAL_ACCEPTANCE_UNSETTLED",
                }[case]
                with pytest.raises(PortError, match=code):
                    await budget.generate(work, FixtureOutput)
                with pytest.raises(PortError, match=code):
                    await demo_budget(adapter, path).generate(
                        work.model_copy(update={"operation_ref": "later-op"}), FixtureOutput
                    )
        finally:
            await adapter.aclose()

    asyncio.run(exercise())
    durable = json.loads(path.read_text())
    if case == "ceiling":
        assert not calls and len(durable["calls"]) == 1
        return
    assert len(calls) == 1
    payload = json.loads(calls[0].content)
    assert payload["max_output_tokens"] == work.max_output_tokens
    assert payload["service_tier"] == "default"
    assert payload["prompt_cache_options"] == {"mode": "explicit"}
    entry = durable["calls"][-1]
    if case == "normal":
        assert entry["charged_usd"] == pytest.approx(0.000014)
    elif case == "over_bound":
        assert durable["reservation_bound_exceeded"] is True
        assert opening + entry["charged_usd"] == pytest.approx(5.01001)
    else:
        assert entry["status"] == "AMBIGUOUS_OR_FAILED"
        maximum_wire_quote = len(calls[0].content) * 0.000002 + work.max_output_tokens * 0.000010
        assert entry["charged_usd"] >= maximum_wire_quote
        assert opening + entry["charged_usd"] < 5
