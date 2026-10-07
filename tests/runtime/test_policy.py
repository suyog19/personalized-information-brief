import asyncio
from itertools import product
from types import SimpleNamespace

import httpx
import pytest

from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.runtime_server import RuntimeAPI
from pib.core.errors import ControlError, ErrorCategory, PortError
from pib.identity.models import Principal
from pib.runtime.policy import compatible, fingerprint, retryable


@pytest.mark.parametrize(
    "category,code",
    tuple(
        product(
            ErrorCategory,
            [
                "provider_http_429",
                "provider_http_503",
                "provider_connection",
                "provider_timeout",
                "STALE_REVISION",
                "IDEMPOTENCY_CONFLICT",
            ],
        )
    ),
)
def test_only_known_transient_outcomes_retry(category, code):
    assert retryable(ControlError(category=category, code=code)) == (
        category == ErrorCategory.MODEL_UNAVAILABLE
        and code in {"provider_http_429", "provider_http_503"}
    )


def test_fingerprints_ignore_mapping_order_preserve_values_and_unicode():
    assert fingerprint({"b": 1, "a": "é"}) == fingerprint({"a": "é", "b": 1})
    assert fingerprint([None, "owner"]) != fingerprint(["", "owner"])
    assert fingerprint({"a": 1}) != fingerprint({"a": "1"})
    with pytest.raises(ValueError):
        fingerprint(float("nan"))


@pytest.mark.parametrize(
    "field",
    [
        "agent_definition",
        "agent_contract",
        "prompt",
        "schema_version",
        "semantic_policy",
        "model_provider",
        "model",
        "runtime",
        "runtime_configuration",
        "capability_versions",
    ],
)
def test_full_envelope_is_required_for_recovery(field):
    versions = deployed_versions("test", "test")
    changed = versions.model_validate(
        {
            **versions.model_dump(),
            field: {"context": "incompatible"}
            if field == "capability_versions"
            else "incompatible",
        }
    )
    with pytest.raises(PortError) as caught:
        compatible(versions, changed)
    assert caught.value.error.category == ErrorCategory.VERSION_INCOMPATIBLE


class Authentication:
    async def authenticate(self, token):
        if token != "valid":
            raise PortError(
                ControlError(category=ErrorCategory.AUTHORIZATION_DENIED, code="DENIED")
            )
        return Principal(user_id="trusted")


def test_authenticated_http_rejects_principal_injection_and_untrusted_session():
    async def exercise():
        api = RuntimeAPI(SimpleNamespace(runtime=None), Authentication())
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            injected = await client.post(
                "/v0.1/runs",
                headers={"Authorization": "Bearer valid"},
                json={"principal": {"user_id": "victim"}},
            )
            assert injected.status_code == 400
            denied = await client.get("/v0.1/runs/run", headers={"Authorization": "Bearer invalid"})
            assert denied.status_code == 403
            missing = await client.get("/v0.1/runs/run")
            assert missing.status_code == 403

    asyncio.run(exercise())


@pytest.mark.parametrize("worker_ready", [False, True])
def test_health_exposes_only_dependency_status_and_keeps_runs_authenticated(
    monkeypatch, worker_ready
):
    async def infrastructure_health(database):
        return {"postgres": True, "migrations": True, "dapr_sidecar": True}

    class Worker:
        def wait_for_worker_ready(self, *, timeout):
            return worker_ready

    monkeypatch.setattr("pib.bootstrap.local_dev.infrastructure_health", infrastructure_health)

    async def exercise():
        app = SimpleNamespace(database=None, runtime=SimpleNamespace(worker=Worker()))
        api = RuntimeAPI(app, Authentication())
        api.worker_initialized = True
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            health = await client.get("/healthz")
            assert health.status_code == (200 if worker_ready else 503)
            assert health.json() == {
                "postgres": True,
                "migrations": True,
                "dapr_sidecar": True,
                "workflow_worker": worker_ready,
            }
            assert (await client.get("/v0.1/runs/private-run")).status_code == 403

    asyncio.run(exercise())
