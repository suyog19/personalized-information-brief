"""Unpaid authority retries and session failures; no credentials or live calls."""

import asyncio
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest

from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal

DECISION = {"allowed": True, "policy_version": "pii-authorization-v0.1", "reason_code": "OK"}
USER = {"user": {"userId": "test-user", "status": "ACTIVE", "roles": ["USER"]}}
REQUEST = AuthorizationRequest(
    principal=Principal(user_id="test-user"), action="pii.research.execute", resource_ref="test"
)


def adapter_fixture(monkeypatch, responses):
    original = httpx.AsyncClient
    calls, signatures = [], []

    def handle(request):
        calls.append(request)
        response = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs),
    )
    adapter = PlatformIAM("https://iam.example", "us-east-1")

    def sign(request):
        signatures.append(len(signatures) + 1)
        return b"{}", {"X-Test-Attempt": str(signatures[-1])}

    monkeypatch.setattr(adapter, "_signed", sign)
    monkeypatch.setattr(adapter, "_retry_delay", lambda attempt, response: 0)
    return adapter, calls, signatures


@pytest.mark.parametrize("mode", ["authenticate", "authorize"])
@pytest.mark.parametrize("failure", [429, 500, 502, 503, 504, "timeout", "network"])
def test_transient_authority_failure_recovers_with_fresh_request(monkeypatch, mode, failure):
    initial = (
        httpx.ReadTimeout("synthetic timeout")
        if failure == "timeout"
        else httpx.ConnectError("synthetic network failure")
        if failure == "network"
        else httpx.Response(failure, json={"error": "unavailable"})
    )
    adapter, calls, signatures = adapter_fixture(
        monkeypatch,
        [initial, httpx.Response(200, json=USER if mode == "authenticate" else DECISION)],
    )
    result = asyncio.run(
        adapter.authenticate("test-session")
        if mode == "authenticate"
        else adapter.authorize(REQUEST)
    )
    assert len(calls) == 2
    if mode == "authorize":
        assert result.allowed and signatures == [1, 2]
        assert [request.headers["X-Test-Attempt"] for request in calls] == ["1", "2"]
    else:
        assert result.user_id == "test-user"


@pytest.mark.parametrize("mode", ["authenticate", "authorize"])
@pytest.mark.parametrize("status", [401, 403, 501])
def test_terminal_http_failure_never_retries_into_permission(monkeypatch, mode, status):
    adapter, calls, _ = adapter_fixture(
        monkeypatch, [httpx.Response(status, json={}), httpx.Response(200, json=DECISION)]
    )
    with pytest.raises(PortError):
        asyncio.run(
            adapter.authenticate("test-session")
            if mode == "authenticate"
            else adapter.authorize(REQUEST)
        )
    assert len(calls) == 1


@pytest.mark.parametrize("status", [200, 403, 429, 503])
def test_explicit_valid_denial_is_terminal(monkeypatch, status):
    denied = {**DECISION, "allowed": False}
    adapter, calls, _ = adapter_fixture(
        monkeypatch, [httpx.Response(status, json=denied), httpx.Response(200, json=DECISION)]
    )
    assert not asyncio.run(adapter.authorize(REQUEST)).allowed
    assert len(calls) == 1


@pytest.mark.parametrize("mode", ["authenticate", "authorize"])
def test_malformed_success_is_not_retried_or_admitted(monkeypatch, mode):
    adapter, calls, _ = adapter_fixture(monkeypatch, [httpx.Response(200, text="invalid json")])
    with pytest.raises(PortError):
        asyncio.run(
            adapter.authenticate("test-session")
            if mode == "authenticate"
            else adapter.authorize(REQUEST)
        )
    assert len(calls) == 1


@pytest.mark.parametrize("status", [200, 503])
def test_unknown_policy_is_terminal(monkeypatch, status):
    adapter, calls, _ = adapter_fixture(
        monkeypatch, [httpx.Response(status, json={**DECISION, "policy_version": "unknown"})]
    )
    with pytest.raises(PortError):
        asyncio.run(adapter.authorize(REQUEST))
    assert len(calls) == 1


@pytest.mark.parametrize("mode", ["authenticate", "authorize"])
def test_retry_exhaustion_is_bounded_unavailability(monkeypatch, mode):
    adapter, calls, signatures = adapter_fixture(
        monkeypatch, [httpx.Response(429, json={"error": "throttled"})]
    )
    code = (
        "PLATFORM_AUTHENTICATION_UNAVAILABLE"
        if mode == "authenticate"
        else "PLATFORM_AUTHORIZATION_UNAVAILABLE"
    )
    with pytest.raises(PortError, match=code):
        asyncio.run(
            adapter.authenticate("test-session")
            if mode == "authenticate"
            else adapter.authorize(REQUEST)
        )
    assert len(calls) == 3
    assert len(signatures) == (3 if mode == "authorize" else 0)


def test_retry_after_respects_seconds_dates_and_bounded_deadline(monkeypatch):
    assert PlatformIAM._retry_delay(0, httpx.Response(429, headers={"Retry-After": "7"})) == 7
    future = format_datetime(datetime.now(UTC) + timedelta(seconds=12))
    assert (
        10
        <= PlatformIAM._retry_delay(0, httpx.Response(503, headers={"Retry-After": future}))
        <= 12
    )
    for value in ("invalid", "-5", "NaN"):
        assert PlatformIAM._retry_delay(0, httpx.Response(429, headers={"Retry-After": value})) == 1
    adapter, calls, _ = adapter_fixture(
        monkeypatch, [httpx.Response(429, headers={"Retry-After": "120"}, json={})]
    )
    monkeypatch.setattr(adapter, "_retry_delay", PlatformIAM._retry_delay)
    with pytest.raises(PortError, match="PLATFORM_AUTHENTICATION_UNAVAILABLE"):
        asyncio.run(adapter.authenticate("test-session"))
    assert len(calls) == 1


def test_total_deadline_stops_waiting_and_fails_closed(monkeypatch):
    original_client, original_timeout = httpx.AsyncClient, asyncio.timeout

    async def slow(request):
        await asyncio.sleep(0.1)
        return httpx.Response(200, json=USER)

    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original_client(transport=httpx.MockTransport(slow), **kwargs),
    )
    monkeypatch.setattr(asyncio, "timeout", lambda seconds: original_timeout(0.001))
    with pytest.raises(PortError, match="PLATFORM_AUTHENTICATION_UNAVAILABLE"):
        asyncio.run(PlatformIAM("https://iam.example", "us-east-1").authenticate("test-session"))


@pytest.mark.parametrize(
    "code,expected_status",
    [("PLATFORM_AUTHENTICATION_UNAVAILABLE", 503), ("PLATFORM_AUTHENTICATION_DENIED", 401)],
)
def test_product_boundary_distinguishes_temporary_iam_failure_from_invalid_session(
    code, expected_status
):
    from pib.api.product_api import ProductAPI
    from pib.core.errors import ErrorCategory
    from pib.runtime.policy import fail

    class Authentication:
        async def authenticate(self, token):
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, code)

    async def exercise():
        responses = []

        async def receive():
            return {"type": "http.request", "body": b""}

        async def send(response):
            responses.append(response)

        api = ProductAPI(None, Authentication())
        await api(
            {
                "method": "GET",
                "path": "/api/v1/tracking",
                "headers": [(b"authorization", b"Bearer test-session")],
            },
            receive,
            send,
        )
        assert responses[0]["status"] == expected_status

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "failure,stage,status",
    [
        ("network", "transport", None),
        ("http", "http", 503),
        ("response", "response_validation", 200),
        ("signing", "signing", None),
    ],
)
def test_authorization_failure_has_safe_action_stage_and_correlation(
    monkeypatch,
    failure,
    stage,
    status,
):
    from botocore.exceptions import BotoCoreError

    secret = "synthetic-secret-never-record"
    response = (
        httpx.ConnectError(secret)
        if failure == "network"
        else httpx.Response(
            503 if failure == "http" else 200,
            json={"secret": secret},
            headers={
                "x-amzn-requestid": "12ab3456-789a-4bcd-8ef0-123456789abc",
                "authorization": secret,
            },
        )
    )
    adapter, calls, _ = adapter_fixture(monkeypatch, [response])
    if failure == "signing":

        def bad_signature(request):
            raise BotoCoreError()

        monkeypatch.setattr(adapter, "_signed", bad_signature)
    with pytest.raises(PortError) as captured:
        asyncio.run(adapter.authorize(REQUEST))
    diagnostic = captured.value.error.authorization
    assert diagnostic.action == "pii.research.execute" and diagnostic.stage == stage
    assert diagnostic.http_status == status
    assert len(diagnostic.correlation_id) == 32
    assert (
        diagnostic.resource_fingerprint
        and "test-user" not in captured.value.error.model_dump_json()
    )
    assert secret not in captured.value.error.model_dump_json()
    assert "test-session" not in captured.value.error.model_dump_json()
    if status:
        assert diagnostic.server_request_id == "12ab3456-789a-4bcd-8ef0-123456789abc"
    if calls:
        assert {r.headers["x-pii-correlation-id"] for r in calls} == {diagnostic.correlation_id}


def test_concurrent_authorization_failures_do_not_share_diagnostics(monkeypatch):
    adapter, _, _ = adapter_fixture(monkeypatch, [httpx.Response(503, json={})])

    async def attempt(resource):
        request = REQUEST.model_copy(update={"resource_ref": resource})
        try:
            await adapter.authorize(request)
        except PortError as error:
            return error.error.authorization
        raise AssertionError("fixture must fail")

    async def exercise():
        return await asyncio.gather(attempt("resource-a"), attempt("resource-b"))

    a, b = asyncio.run(exercise())
    assert a.correlation_id != b.correlation_id
    assert a.resource_fingerprint != b.resource_fingerprint
    assert a.attempt == b.attempt == 3


def test_arbitrary_response_header_is_not_retained_as_a_correlation_identifier(monkeypatch):
    adapter, _, _ = adapter_fixture(
        monkeypatch,
        [
            httpx.Response(503, json={}, headers={"x-amzn-requestid": "synthetic-secret"}),
        ],
    )
    with pytest.raises(PortError) as captured:
        asyncio.run(adapter.authorize(REQUEST))
    assert captured.value.error.authorization.server_request_id is None
    assert "synthetic-secret" not in captured.value.error.model_dump_json()


@pytest.mark.parametrize(
    ("status", "kind", "expected"),
    [
        (429, "ThrottlingException", "TRANSIENT"),
        (429, "TooManyRequestsException", "TRANSIENT"),
        (429, "QuotaExceededException", "QUOTA"),
        (429, "LimitExceededException", "QUOTA"),
        (429, "", "UNKNOWN"),
        (503, "", "TRANSIENT"),
    ],
)
def test_bounded_transport_classification_never_equates_generic_429_with_throttling(
    monkeypatch, status, kind, expected
):
    adapter, _, _ = adapter_fixture(
        monkeypatch,
        [
            httpx.Response(
                status,
                json={},
                headers={
                    "x-amzn-errortype": kind,
                    "retry-after": "7",
                    "apigw-requestid": "GQDdKidihcwEMEg=",
                },
            )
        ],
    )
    with pytest.raises(PortError) as caught:
        asyncio.run(adapter.authorize(REQUEST))
    diagnostic = caught.value.error.authorization
    assert diagnostic.response_kind == expected
    assert diagnostic.retry_after_seconds == 7
    assert diagnostic.server_request_id == "GQDdKidihcwEMEg="


@pytest.mark.parametrize("header", ["400", "100000", "http-date"])
def test_server_minimum_wait_is_retained_or_recovery_refused(monkeypatch, header):
    value = (
        format_datetime(datetime.now(UTC) + timedelta(seconds=120))
        if header == "http-date"
        else header
    )
    adapter, _, _ = adapter_fixture(
        monkeypatch, [httpx.Response(503, json={}, headers={"retry-after": value})]
    )
    with pytest.raises(PortError) as caught:
        asyncio.run(adapter.authorize(REQUEST))
    diagnostic = caught.value.error.authorization
    if header == "100000":
        assert diagnostic.response_kind == "UNKNOWN"
        assert diagnostic.retry_after_seconds is None
    elif header == "400":
        assert diagnostic.retry_after_seconds == 400
    else:
        assert 100 <= diagnostic.retry_after_seconds <= 120
