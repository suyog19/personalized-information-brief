"""Current /me role checks, forged claim rejection and non-cacheable API responses."""

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.application.provider_administration import is_admin
from tests.unit.test_platform_iam_recovery import adapter_fixture
from tests.unit.test_product_tracking import http


class Administration:
    calls = 0

    async def list(self, principal):
        assert is_admin(principal)
        self.calls += 1
        return {"items": [], "supported_models": ["gpt-6-sol"]}

    async def update(self, *args):
        raise AssertionError("Invalid request must not reach database")


def test_admin_revocation_reauthenticates_every_request(monkeypatch):
    user = {"userId": "same-owner", "status": "ACTIVE", "roles": ["USER", "ADMIN"]}
    adapter, calls, _ = adapter_fixture(
        monkeypatch,
        [
            httpx.Response(200, json={"user": user}),
            httpx.Response(200, json={"user": {**user, "roles": ["USER"]}}),
        ],
    )
    store = Administration()
    api = ProductAPI(None, adapter, administration=store)
    path = "/api/v1/admin/providers"
    status, _, headers = http(api, path=path, method="GET")
    assert status == 200 and (b"cache-control", b"private, no-store") in headers
    assert http(api, path=path, method="GET", extra_headers=((b"x-roles", b"ADMIN"),))[0] == 404
    assert len(calls) == 2 and store.calls == 1


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(401, json={}),
        httpx.Response(403, json={}),
        httpx.Response(
            200, json={"user": {"userId": "user", "status": "DISABLED", "roles": ["USER", "ADMIN"]}}
        ),
        httpx.Response(
            200, json={"user": {"userId": "user", "status": "ACTIVE", "roles": ["USER"]}}
        ),
    ],
)
def test_inactive_expired_or_regular_session_cannot_administer(monkeypatch, response):
    adapter, _, _ = adapter_fixture(monkeypatch, [response])
    api = ProductAPI(None, adapter, administration=Administration())
    status, _, headers = http(api, path="/api/v1/admin/providers", method="GET")
    assert status in {401, 404}
    assert (b"cache-control", b"private, no-store") in headers


def test_request_body_cannot_forge_role_or_add_credential_settings(monkeypatch):
    response = httpx.Response(
        200,
        json={
            "user": {
                "userId": "admin",
                "status": "ACTIVE",
                "roles": ["USER", "ADMIN"],
            }
        },
    )
    adapter, _, _ = adapter_fixture(monkeypatch, [response])
    api = ProductAPI(None, adapter, administration=Administration())
    for field in ("roles", "credential_reference", "automatic_paid_execution"):
        assert (
            http(
                api,
                path="/api/v1/admin/providers/openai",
                method="PUT",
                body={
                    "expected_version": 0,
                    field: "untrusted",
                },
            )[0]
            == 400
        )
