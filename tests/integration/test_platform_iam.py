"""Client contract tests; live AWS deployment remains a documented prerequisite."""

import asyncio
import json

import httpx
import pytest

from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal


@pytest.mark.parametrize(
    "status,allowed,policy",
    [
        (200, True, "pii-authorization-v0.1"),
        (403, False, "pii-authorization-v0.1"),
        (503, True, "pii-authorization-v0.1"),
        (200, True, "unknown"),
    ],
)
def test_platform_decision_is_fail_closed(monkeypatch, status, allowed, policy):
    original = httpx.AsyncClient
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            status,
            json={
                "allowed": allowed,
                "policy_version": policy,
                "reason_code": "DECISION",
            },
        )
    )
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kwargs: original(transport=transport, **kwargs)
    )
    adapter = PlatformIAM("https://iam.example", "us-east-1")
    monkeypatch.setattr(adapter, "_signed", lambda request: (b"{}", {}))
    request = AuthorizationRequest(
        principal=Principal(user_id="user"), action="pii.runtime.recover", resource_ref="run"
    )
    if policy != "pii-authorization-v0.1" or (status != 200 and allowed):
        with pytest.raises(PortError):
            asyncio.run(adapter.authorize(request))
    else:
        assert asyncio.run(adapter.authorize(request)).allowed == allowed


def test_sigv4_body_contains_no_resource_or_session_secret(monkeypatch):
    from botocore.credentials import Credentials

    class Session:
        def get_credentials(self):
            return Credentials("test-key", "test-secret", "test-session")

    monkeypatch.setattr("pib.adapters.platform_iam.authorization.Session", Session)
    adapter = PlatformIAM("https://iam.example", "us-east-1")
    body, headers = adapter._signed(
        AuthorizationRequest(
            principal=Principal(user_id="user"),
            action="pii.runtime.recover",
            resource_ref="run",
        )
    )
    assert json.loads(body) == {
        "schema_version": "pii-authorization-v0.1",
        "action": "pii.runtime.recover",
        "principal": {"subject_id": "user", "tenant_id": None},
    }
    assert headers["Authorization"].startswith("AWS4-HMAC-SHA256 ")
    assert b"test-secret" not in body and b"test-session" not in body
