"""Synthetic credentials only; actual Platform /me adapter with controlled transport."""

import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from pib.adapters.secrets.memory import MemorySecretStore
from pib.api.product_api import ProductAPI
from pib.application.provider_credentials import ProviderCredentials, SecretUnavailable
from tests.unit.test_platform_iam_recovery import adapter_fixture
from tests.unit.test_product_tracking import http
from tests.unit.test_provider_admin_security import Administration

SYNTHETIC = "synthetic-credential-DO-NOT-USE"


class Audit:
    def __init__(self, fail_phase=None):
        self.rows = []
        self.fail_phase = fail_phase

    async def record(self, *args):
        if args[4] == self.fail_phase:
            raise RuntimeError(SYNTHETIC)
        self.rows.append(args)


def setup(monkeypatch, roles=("USER", "ADMIN"), store=None, audit=None):
    user = {"userId": "synthetic-admin", "status": "ACTIVE", "roles": list(roles)}
    adapter, calls, _ = adapter_fixture(monkeypatch, [httpx.Response(200, json={"user": user})])
    store = store or MemorySecretStore()
    audit = audit or Audit()
    return (
        ProductAPI(
            None,
            adapter,
            administration=Administration(),
            credentials=ProviderCredentials(store, audit),
        ),
        store,
        audit,
        calls,
    )


def call(api, method="GET", body=None, provider="openai"):
    return http(
        api, path=f"/api/v1/admin/providers/{provider}/credential", method=method, body=body
    )


def test_admin_add_replace_delete_status_and_no_disclosure(monkeypatch, caplog):
    api, store, audit, calls = setup(monkeypatch)
    status, body, headers = call(api)
    assert status == 200 and body["status"] == "not_configured"
    assert (b"cache-control", b"private, no-store") in headers
    for method, secret in (("PUT", SYNTHETIC), ("PUT", SYNTHETIC + "-next"), ("DELETE", None)):
        request = {"expected_revision": body["revision"]}
        if secret:
            request["credential"] = secret
        status, body, _ = call(api, method, request)
        assert status == 200
        assert body["status"] == ("configured" if secret else "not_configured")
        assert SYNTHETIC not in json.dumps(body)
        saved = asyncio.run(store.get("openai"))
        assert (saved.get_secret_value() if saved else None) == secret
    assert len(audit.rows) == 6 and len(calls) == 4
    assert SYNTHETIC not in repr(audit.rows) + caplog.text
    assert body["revision"] != "0"  # deletion tombstone prevents stale re-creation
    assert call(api, "PUT", {"expected_revision": "0", "credential": SYNTHETIC})[0] == 409


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
def test_real_iam_user_denied_on_direct_credential_endpoint(monkeypatch, method):
    api, store, audit, _ = setup(monkeypatch, roles=("USER",))
    assert call(api, method, {"expected_revision": "0", "credential": SYNTHETIC})[0] == 404
    assert not audit.rows and not asyncio.run(store.status("openai")).configured


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"expected_revision": "0", "credential": ""},
        {"expected_revision": "0", "credential": "x" * 4097},
        {"expected_revision": "0", "credential": "header\r\ninjection"},
        {"expected_revision": "0", "credential": 123},
        {"expected_revision": "0", "credential": SYNTHETIC, "roles": ["ADMIN"]},
        {"expected_revision": "invalid", "credential": SYNTHETIC},
    ],
)
def test_invalid_requests_are_sanitized(monkeypatch, body):
    api, _, audit, _ = setup(monkeypatch)
    status, response, _ = call(api, "PUT", body)
    assert status == 400 and SYNTHETIC not in str(response) and not audit.rows


def test_unknown_provider_and_extra_delete_fields(monkeypatch):
    api, _, audit, _ = setup(monkeypatch)
    assert call(api, provider="unknown")[0] == 400
    assert call(api, "DELETE", {"expected_revision": "0", "credential": SYNTHETIC})[0] == 400
    assert not audit.rows


@pytest.mark.parametrize("phase,configured", [("requested", False), ("completed", True)])
def test_audit_failure_does_not_claim_success_or_blindly_rollback(monkeypatch, phase, configured):
    api, store, audit, _ = setup(monkeypatch, audit=Audit(phase))
    status, body, _ = call(api, "PUT", {"expected_revision": "0", "credential": SYNTHETIC})
    assert status == 503 and "unconfirmed" in str(body)
    assert asyncio.run(store.status("openai")).configured == configured
    assert SYNTHETIC not in str(body) + repr(audit.rows)


def test_unavailable_storage_is_not_unconfigured(monkeypatch):
    class Unavailable(MemorySecretStore):
        async def status(self, provider):
            raise SecretUnavailable()

    api, _, _, _ = setup(monkeypatch, store=Unavailable())
    status, body, _ = call(api)
    assert status == 503 and body == {"provider": "openai", "status": "unavailable"}


def test_environment_backend_never_used_by_encrypted_backend(monkeypatch, tmp_path):
    from pib.adapters.secrets.configuration import configured_secret_store

    monkeypatch.setenv("OPENAI_API_KEY", SYNTHETIC)
    monkeypatch.setenv("PIB_SECRET_BACKEND", "encrypted_file")
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", "DEV")
    monkeypatch.setenv("PIB_SECRET_DIRECTORY", str(tmp_path / "missing"))
    with pytest.raises(SecretUnavailable):
        asyncio.run(configured_secret_store().get("openai"))
    monkeypatch.setenv("PIB_SECRET_BACKEND", "environment")
    assert asyncio.run(configured_secret_store().get("openai")) == SecretStr(SYNTHETIC)
    monkeypatch.setenv("PIB_SECRET_BACKEND", "typo")
    with pytest.raises(ValueError):
        configured_secret_store()


def test_cancellation_preserves_requested_audit_without_claiming_completion():
    from pib.application.provider_credentials import CredentialUpdate
    from pib.identity.models import Principal

    class Cancelled(MemorySecretStore):
        async def put(self, *args, **kwargs):
            raise asyncio.CancelledError()

    audit = Audit()
    service = ProviderCredentials(Cancelled(), audit)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(
            service.mutate(
                Principal(user_id="admin", roles=("ADMIN",)),
                "openai",
                CredentialUpdate(expected_revision="0", credential=SYNTHETIC),
            )
        )
    assert len(audit.rows) == 1 and audit.rows[0][4] == "requested"
