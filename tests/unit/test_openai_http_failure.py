"""Synthetic HTTP failures retain recovery evidence without granting paid retries."""

import httpx
import pytest

from pib.adapters.openai.http_failure import http_failure
from pib.core.errors import PortError
from tests.integration.test_openai_adapter import generate, make_adapter


@pytest.mark.parametrize(
    "code,kind,condition",
    [
        ("rate_limit_exceeded", "rate_limit_error", "WAIT_FOR_PROVIDER"),
        ("slow_down", "rate_limit_error", "WAIT_FOR_PROVIDER"),
        ("insufficient_quota", "insufficient_quota", "RESTORE_PROVIDER_CAPACITY"),
        ("credit_balance_exhausted", "insufficient_quota", "RESTORE_PROVIDER_CAPACITY"),
        ("unrecognized", "other", "INVESTIGATE_PROVIDER"),
    ],
)
def test_actual_sdk_error_retains_typed_evidence_without_usage_or_automatic_retry(
    monkeypatch, code, kind, condition
):
    adapter, calls = make_adapter(
        monkeypatch,
        lambda _: httpx.Response(
            429,
            json={"error": {"code": code, "type": kind, "message": "private provider message"}},
            headers={
                "x-request-id": "req_unit123",
                "openai-project": "proj_unit123",
                "retry-after": "2.5",
                "x-ratelimit-limit-requests": "100",
                "x-ratelimit-remaining-tokens": "0",
                "x-ratelimit-reset-tokens": "1m2.5s",
                "authorization": "private-header",
            },
        ),
    )
    with pytest.raises(PortError) as caught:
        generate(adapter)
    diagnostic = caught.value.error.diagnostics
    assert len(calls) == 1
    assert caught.value.error.code == "provider_http_429"
    assert diagnostic.http_failure.error_code == code
    assert diagnostic.http_failure.error_type == kind
    assert diagnostic.http_failure.recovery_condition == condition
    assert diagnostic.http_failure.request_id == "req_unit123"
    assert diagnostic.http_failure.project_id == "proj_unit123"
    assert diagnostic.http_failure.retry_after_seconds == 2.5
    assert diagnostic.http_failure.reset_tokens_seconds == 62.5
    assert diagnostic.http_failure.limit_requests == 100
    assert diagnostic.http_failure.remaining_tokens == 0
    assert diagnostic.input_tokens is None and diagnostic.output_tokens is None
    assert diagnostic.financial_exposure == "UNCONFIRMED"
    assert "private" not in diagnostic.model_dump_json()


@pytest.mark.parametrize("secret", ["test_secret", "req_secret", "proj_secret"])
def test_credential_echo_is_not_retained_even_in_allowlisted_fields(secret):
    result = http_failure(
        429,
        {"error": {"code": secret, "message": secret}},
        httpx.Headers({"x-request-id": secret, "openai-project": secret}),
        secret,
    )
    assert secret not in result.model_dump_json()
    assert result.recovery_condition == "INVESTIGATE_PROVIDER"


def test_malformed_or_unbounded_headers_grant_no_diagnostic_values():
    result = http_failure(
        429,
        {},
        httpx.Headers(
            {
                "retry-after": "inf",
                "x-ratelimit-limit-tokens": "9" * 30,
                "x-ratelimit-reset-tokens": "999999h",
                "x-request-id": "private message",
            }
        ),
        "test-secret",
    )
    assert result.retry_after_seconds is None and result.limit_tokens is None
    assert result.reset_tokens_seconds is None and result.request_id is None
