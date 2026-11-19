"""Deterministic transport tests; these do not establish deployed TLS/IAM behavior."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from pib.api.browser_session import COOKIE, BrowserSession

NOW = datetime(2026, 11, 6, tzinfo=UTC)
TOKEN = "sj_sess_test.fake_test_secret"
ORIGIN = "https://consumer.example"


def identity(expires=NOW + timedelta(days=30)):
    return {
        "accessToken": TOKEN,
        "user": {"emailId": "fixture@example.test", "status": "ACTIVE", "roles": ["USER"]},
        "session": {"expiresAt": expires.isoformat()},
        "secretExtra": "must-not-leak",
    }


def run(path, *, method="GET", body=None, headers=(), handler=None, clock=NOW, scheme="https"):
    seen = []

    async def application(scope, receive, send):
        seen.append(scope)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})

    bridge = BrowserSession(
        application,
        origin=ORIGIN,
        iam_base_url="https://iam.example",
        clock=lambda: clock,
        transport=httpx.MockTransport(handler or (lambda r: httpx.Response(200, json=identity()))),
    )
    output = []

    async def receive():
        return {"type": "http.request", "body": json.dumps(body).encode()}

    async def send(message):
        output.append(message)

    asyncio.run(
        bridge(
            {
                "type": "http",
                "path": path,
                "method": method,
                "scheme": scheme,
                "headers": [(b"host", b"consumer.example"), *headers],
                "query_string": b"",
            },
            receive,
            send,
        )
    )
    return output[0], json.loads(output[1]["body"]), seen


POST = [(b"origin", ORIGIN.encode()), (b"content-type", b"application/json")]
COOKIE_HEADER = (b"cookie", f"{COOKIE}={TOKEN}".encode())


def test_changes_bridge_preserves_expected_revision_and_rejects_generic_recovery():
    path = "/browser/api/v1/tracking/trk_" + "a" * 32
    response, _, seen = run(
        path + "/changes",
        method="POST",
        body={"message": "Compare routes"},
        headers=[*POST, COOKIE_HEADER, (b"if-match", b'"expected-revision"')],
    )
    assert response["status"] == 200
    assert dict(seen[0]["headers"])[b"if-match"] == b'"expected-revision"'
    response, _, seen = run(
        path + "/recover", method="POST", body={}, headers=[*POST, COOKIE_HEADER]
    )
    assert response["status"] == 404 and not seen


def test_verify_never_returns_bearer_and_sets_persistent_host_cookie():
    response, value, _ = run(
        "/browser/auth/otp/verify",
        method="POST",
        body={
            "emailId": "fixture@example.test",
            "otp": "123456",
        },
        headers=POST,
    )
    assert response["status"] == 200
    assert set(value) == {"user", "session"}
    assert TOKEN not in json.dumps(value)
    cookie = dict(response["headers"])[b"set-cookie"].decode()
    for part in [
        COOKIE + "=" + TOKEN,
        "Secure",
        "HttpOnly",
        "SameSite=Strict",
        "Path=/",
        "Max-Age=2592000",
        "Expires=",
    ]:
        assert part in cookie
    assert "Domain=" not in cookie


@pytest.mark.parametrize("days,remaining", [(1, 29), (29, 1)])
def test_me_does_not_slide_cookie(days, remaining):
    response, value, _ = run(
        "/browser/me", headers=[COOKIE_HEADER], clock=NOW + timedelta(days=days)
    )
    assert response["status"] == 200
    assert value["session"]["expiresAt"] == (NOW + timedelta(days=30)).isoformat()
    assert b"set-cookie" not in dict(response["headers"])


@pytest.mark.parametrize("elapsed", [timedelta(days=30), timedelta(days=30, seconds=1)])
def test_absolute_expiry_boundary(elapsed):
    response, _, _ = run("/browser/me", headers=[COOKIE_HEADER], clock=NOW + elapsed)
    assert response["status"] == 401


@pytest.mark.parametrize(
    "headers",
    [
        [],
        [POST[1]],
        [POST[0]],
        [(b"origin", b"https://attacker.example"), POST[1]],
        [*POST, (b"sec-fetch-site", b"cross-site")],
    ],
)
def test_csrf_rejected_before_upstream(headers):
    def never(request):
        pytest.fail("CSRF reached IAM")

    response, _, _ = run(
        "/browser/auth/otp/request", method="POST", body={}, headers=headers, handler=never
    )
    assert response["status"] == 403


@pytest.mark.parametrize(
    "path", ["/browser/api/v1/admin/providers", "/browser/runtime/start", "/browser/me/extra"]
)
def test_browser_surface_cannot_reach_admin_or_runtime(path):
    response, _, seen = run(path, headers=[COOKIE_HEADER])
    assert response["status"] == 404
    assert seen == []


def test_cookie_is_injected_only_at_allowlisted_product_route():
    response, _, seen = run("/browser/api/v1/tracking", headers=[COOKIE_HEADER])
    assert response["status"] == 200
    assert seen[0]["path"] == "/api/v1/tracking"
    assert dict(seen[0]["headers"])[b"authorization"] == ("Bearer " + TOKEN).encode()
    assert b"cookie" not in dict(seen[0]["headers"])


def test_legacy_bearer_surface_is_unchanged():
    _, _, seen = run("/api/v1/tracking", headers=[(b"authorization", b"Bearer legacy")])
    assert dict(seen[0]["headers"])[b"authorization"] == b"Bearer legacy"


@pytest.mark.parametrize("status", [200, 401])
def test_logout_revokes_before_clearing(status):
    def upstream(request):
        assert request.url.path == "/auth/logout"
        assert request.headers["authorization"] == "Bearer " + TOKEN
        return httpx.Response(status, json={"status": "logged_out"})

    response, value, _ = run(
        "/browser/auth/logout",
        method="POST",
        body={},
        headers=[*POST, COOKIE_HEADER],
        handler=upstream,
    )
    assert response["status"] == 200
    assert value == {"status": "logged_out"}
    assert b"Max-Age=0" in dict(response["headers"])[b"set-cookie"]


@pytest.mark.parametrize("status", [403, 500, 503, 302])
def test_logout_failure_keeps_cookie_to_allow_retry(status):
    response, _, _ = run(
        "/browser/auth/logout",
        method="POST",
        body={},
        headers=[*POST, COOKIE_HEADER],
        handler=lambda r: httpx.Response(status, text=TOKEN),
    )
    assert response["status"] == 503
    assert b"set-cookie" not in dict(response["headers"])


@pytest.mark.parametrize(
    "cookie", ["bad", f"{COOKIE}=malformed", f"{COOKIE}={TOKEN}; {COOKIE}={TOKEN}"]
)
def test_malformed_and_duplicate_cookies_rejected(cookie):
    response, _, _ = run("/browser/me", headers=[(b"cookie", cookie.encode())])
    assert response["status"] == 401


@pytest.mark.parametrize("status", [401, 403, 500, 302])
def test_revoked_disabled_or_unavailable_sessions_fail_closed(status):
    response, value, _ = run(
        "/browser/me", headers=[COOKIE_HEADER], handler=lambda r: httpx.Response(status, text=TOKEN)
    )
    assert response["status"] == (status if status in {401, 403} else 503)
    assert TOKEN not in json.dumps(value)
    assert dict(response["headers"])[b"cache-control"] == b"private, no-store"


def test_browser_bearer_header_is_rejected_to_prevent_credential_override():
    response, _, _ = run(
        "/browser/me", headers=[COOKIE_HEADER, (b"authorization", b"Bearer other")]
    )
    assert response["status"] == 403


def test_cookie_capped_to_thirty_days_if_upstream_longer():
    response, _, _ = run(
        "/browser/auth/otp/verify",
        method="POST",
        body={"emailId": "x", "otp": "x"},
        headers=POST,
        handler=lambda r: httpx.Response(200, json=identity(NOW + timedelta(days=60))),
    )
    assert b"Max-Age=2592000" in dict(response["headers"])[b"set-cookie"]


@pytest.mark.parametrize(
    "value",
    [
        None,
        {},
        {"user": {}},
        {**identity(), "session": {"expiresAt": "not-a-date"}},
        {**identity(), "accessToken": "injected; cookie=value"},
    ],
)
def test_malformed_iam_response_never_sets_a_cookie(value):
    response, projected, _ = run(
        "/browser/auth/otp/verify",
        method="POST",
        body={"emailId": "x", "otp": "x"},
        headers=POST,
        handler=lambda r: httpx.Response(200, json=value),
    )
    assert response["status"] == 503
    assert b"set-cookie" not in dict(response["headers"])
    assert TOKEN not in json.dumps(projected)


@pytest.mark.parametrize(
    "header", [b"host", b"origin", b"cookie", b"content-type", b"authorization"]
)
def test_duplicate_security_headers_rejected(header):
    pairs = [(header, b"first"), (header, b"second")]
    response, _, _ = run("/browser/me", headers=pairs)
    assert response["status"] == 400


def test_login_replaces_existing_cookie_with_fresh_platform_credential():
    old = f"{COOKIE}=sj_sess_old.preexisting_secret".encode()
    response, _, _ = run(
        "/browser/auth/otp/verify",
        method="POST",
        body={"emailId": "x", "otp": "x"},
        headers=[*POST, (b"cookie", old)],
    )
    cookie = dict(response["headers"])[b"set-cookie"]
    assert TOKEN.encode() in cookie
    assert b"preexisting_secret" not in cookie


@pytest.mark.parametrize(
    "cookie",
    [
        f'{COOKIE}="{TOKEN}; injected=value"',
        f"{COOKIE}={TOKEN}\r\nSet-Cookie: attack=value",
        f"{COOKIE}={TOKEN}; {COOKIE} =sj_sess_other.secret",
    ],
)
def test_cookie_delimiter_injection_rejected(cookie):
    response, _, _ = run("/browser/me", headers=[(b"cookie", cookie.encode())])
    assert response["status"] == 401


def test_redirect_and_oversized_iam_bodies_fail_closed():
    response, _, _ = run(
        "/browser/me",
        headers=[COOKIE_HEADER],
        handler=lambda r: httpx.Response(200, text="x" * 32769),
    )
    assert response["status"] == 503


def test_disabled_claims_rejected_even_with_success_status():
    value = identity()
    value["user"]["status"] = "DISABLED"
    response, _, _ = run(
        "/browser/me", headers=[COOKIE_HEADER], handler=lambda r: httpx.Response(200, json=value)
    )
    assert response["status"] == 401


@pytest.mark.parametrize("cookie", [None, b"unrelated=value", b"__Host-pib_session=broken"])
def test_logout_without_usable_credential_is_idempotent(cookie):
    response, _, _ = run(
        "/browser/auth/logout",
        method="POST",
        body={},
        headers=[*POST, *([(b"cookie", cookie)] if cookie else [])],
        handler=lambda r: pytest.fail("No usable credential should reach IAM"),
    )
    assert response["status"] == 200
    assert b"Max-Age=0" in dict(response["headers"])[b"set-cookie"]


def test_malformed_logout_success_does_not_clear_valid_cookie():
    response, _, _ = run(
        "/browser/auth/logout",
        method="POST",
        body={},
        headers=[*POST, COOKIE_HEADER],
        handler=lambda r: httpx.Response(200, json={}),
    )
    assert response["status"] == 503
    assert b"set-cookie" not in dict(response["headers"])


def test_http_browser_session_surface_is_denied():
    response, _, seen = run("/browser/me", headers=[COOKIE_HEADER], scheme="http")
    assert response["status"] == 403
    assert seen == []


def test_legacy_api_does_not_get_bearer_from_cookie():
    _, _, seen = run("/api/v1/tracking", headers=[COOKIE_HEADER])
    assert b"authorization" not in dict(seen[0]["headers"])


def test_cookie_required_to_reach_product_application():
    response, _, seen = run("/browser/api/v1/tracking")
    assert response["status"] == 401
    assert seen == []
