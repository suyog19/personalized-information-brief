"""Dedicated synthetic ingress, policy and provider exclusion tests."""

import asyncio

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.bootstrap.developer_auth import LocalIdentity, LocalLogin, academic_cloud_host
from pib.bootstrap.developer_runtime import (
    PlatformRequiredLocalModel,
    UnavailableLocalModel,
    validate_local_mode,
)
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal
from tests.unit.test_operator_model_dispatch import request


def test_ephemeral_sessions_stable_distinct_identity_and_default_deny(monkeypatch):
    async def run():
        auth = LocalIdentity("a" * 32)
        admin = await auth.authenticate(auth.login("admin"))
        user = await auth.authenticate(auth.login("user"))
        assert admin != user and admin.roles == ("ADMIN",) and user.roles == ()
        assert LocalIdentity("a" * 32).personas["user"] == user
        assert LocalIdentity("b" * 32).personas["user"] != user
        # PlatformIAM issues tenant_id=None; matching user text cannot inherit ownership.
        assert Principal(user_id=user.user_id) != user
        assert auth.login("user") != auth.login("user")
        for token in ("synthetic-admin", "user", ""):
            with pytest.raises(PortError):
                await auth.authenticate(token)
        for who, action, expected in (
            (user, "pii.context.read", True),
            (user, "pii.admin.manage", False),
            (admin, "unknown", False),
            (Principal(user_id="foreign"), "pii.context.read", False),
        ):
            result = await auth.authorize(
                AuthorizationRequest(principal=who, action=action, resource_ref="task")
            )
            assert result.allowed is expected
        token = auth.login("admin")
        monkeypatch.setattr("pib.bootstrap.developer_auth.time.monotonic", lambda: float("inf"))
        with pytest.raises(PortError):
            await auth.authenticate(token)

    asyncio.run(run())


def test_login_role_isolation_logout_and_cross_origin_rejection():
    async def run():
        auth = LocalIdentity("a" * 32)

        class Controls:
            async def list(self, principal):
                return {"items": []}

        api = LocalLogin(ProductAPI(None, auth, administration=Controls()), auth)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://localhost"
        ) as client:
            for persona, expected in (("admin", 200), ("user", 404)):
                login = await client.post("/auth/local/login", json={"persona": persona})
                assert login.status_code == 200
                headers = {"Authorization": "Bearer " + login.json()["accessToken"]}
                me = await client.get("/me", headers=headers)
                assert me.json()["user"]["status"] == "ACTIVE"
                assert ("ADMIN" in me.json()["user"]["roles"]) == (persona == "admin")
                # User is denied before storage access.
                response = await client.get("/api/v1/admin/providers", headers=headers)
                assert response.status_code == expected
                assert (await client.post("/auth/logout", headers=headers)).status_code == 200
                assert (await client.get("/me", headers=headers)).status_code == 401
            assert (await client.get("/me")).status_code == 401
            assert (
                await client.post("/auth/local/login", json={"persona": "unknown"})
            ).status_code == 401
            assert (
                await client.post(
                    "/auth/local/login",
                    json={"persona": "admin"},
                    headers={"Origin": "https://foreign.invalid"},
                )
            ).status_code == 401
            assert (await client.post("/auth/otp/verify", json={})).status_code == 404

    asyncio.run(run())


def test_shared_and_production_modes_fail_closed(monkeypatch):
    for name, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEV_AUTH": "synthetic",
        "PIB_DEV_PROVIDERS": "simulated",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    }.items():
        monkeypatch.setenv(name, value)
    with pytest.raises(ValueError, match="dedicated"):
        validate_local_mode(dedicated=False)
    validate_local_mode(dedicated=True)
    for deployment in ("PROD", "TEST", "STAGING", ""):
        monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", deployment)
        with pytest.raises(ValueError):
            validate_local_mode(dedicated=True)


def test_cloud_email_login_requires_exact_https_host_and_origin():
    async def run():
        origin = "https://demo.example.test"
        auth = LocalIdentity("a" * 32, email_mode=True)
        api = LocalLogin(ProductAPI(None, auth), auth, cloud_origin=origin)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url=origin
        ) as client:
            body = {"emailId": "Faculty@Example.test"}
            for url, headers in (
                (origin, {"Origin": "https://foreign.test"}),
                (origin, {"Origin": "http://demo.example.test"}),
                (origin, {"Origin": "null"}),
                (origin, {"Origin": "https://demo.example.test/"}),
                (origin, {}),
                (origin, {"Origin": origin, "Host": "demo.example.test:443"}),
                (origin, {"Origin": origin, "Host": "demo.example.test.evil.test"}),
                (origin, {"Origin": origin, "Host": "localhost"}),
                (
                    origin,
                    {
                        "Origin": origin,
                        "Host": "foreign.test",
                        "X-Forwarded-Host": "demo.example.test",
                    },
                ),
                ("http://demo.example.test", {"Origin": origin, "X-Forwarded-Proto": "https"}),
            ):
                response = await client.post(url + "/auth/local/login", json=body, headers=headers)
                assert response.status_code == 401
            response = await client.post("/auth/local/login", json=body, headers={"Origin": origin})
            assert response.status_code == 200
            bearer = {"Authorization": "Bearer " + response.json()["accessToken"]}
            assert (await client.get("/me", headers=bearer)).json()["user"]["userId"] == (
                auth.email_principal("faculty@example.test").user_id
            )
            assert (
                await client.post("/auth/logout", headers={**bearer, "Origin": origin})
            ).is_success
            assert (await client.get("/me", headers=bearer)).status_code == 401

        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=LocalLogin(ProductAPI(None, auth), auth)),
            base_url="https://demo.example.test",
        ) as client:
            assert (await client.post("/auth/local/login", json=body)).status_code == 401

    asyncio.run(run())


@pytest.mark.parametrize(
    "origin",
    [
        "http://demo.example.test",
        "https://*.example.test",
        "https://user@demo.example.test",
        "https://demo.example.test:443",
        "https://demo.example.test/",
        "https://127.0.0.1",
        "https://demo.example.test?x",
        "https://demo.example.test\n",
    ],
)
def test_cloud_origin_configuration_refuses_ambiguous_url(origin):
    with pytest.raises(ValueError, match="exact HTTPS"):
        academic_cloud_host(origin)


def test_cloud_configuration_requires_dedicated_academic_mode_and_proxy(monkeypatch):
    for name, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEV_AUTH": "simulated_email",
        "PIB_DEV_PROVIDERS": "simulated",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
        "PIB_ACADEMIC_DEMO": "1",
        "PIB_ACADEMIC_CLOUD_ORIGIN": "https://demo.example.test",
        "PIB_ACADEMIC_CLOUD_PROXY": "10.254.241.2",
    }.items():
        monkeypatch.setenv(name, value)
    validate_local_mode(dedicated=True)
    with pytest.raises(ValueError, match="dedicated"):
        validate_local_mode(dedicated=False)
    for mode in ("platform", "synthetic"):
        monkeypatch.setenv("PIB_DEV_AUTH", mode)
        with pytest.raises(ValueError, match="Academic Demo"):
            validate_local_mode(dedicated=True)
    monkeypatch.setenv("PIB_DEV_AUTH", "simulated_email")
    monkeypatch.setenv("PIB_ACADEMIC_CLOUD_PROXY", "*")
    with pytest.raises(ValueError):
        validate_local_mode(dedicated=True)


def test_unavailable_model_never_constructs_transport(monkeypatch):
    def reject(*args, **kwargs):
        pytest.fail("External transport must not be constructed")

    monkeypatch.setattr(httpx, "AsyncClient", reject)

    async def run():
        with pytest.raises(PortError) as error:
            await UnavailableLocalModel().generate(request(), None)
        assert error.value.error.code == "SIMULATED_MODEL_CAPABILITY_UNAVAILABLE"
        assert error.value.error.model_execution.phase == "BEFORE_DISPATCH"
        with pytest.raises(PortError) as denied:
            await PlatformRequiredLocalModel().generate(request(), None)
        assert denied.value.error.code == "LIVE_EXECUTION_REQUIRES_PLATFORM_DEV_IAM"

    asyncio.run(run())


@pytest.mark.parametrize(
    "iam,providers", [("synthetic", "simulated"), ("platform", "simulated"), ("synthetic", "live")]
)
def test_no_research_composition_can_bypass_developer_modes(monkeypatch, iam, providers):
    from pib.bootstrap.research import compose_research

    for name, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEV_AUTH": iam,
        "PIB_DEV_PROVIDERS": providers,
        "PIB_RESEARCH_CONFIGURATION": "/must-not-be-read.json",
    }.items():
        monkeypatch.setenv(name, value)
    assert compose_research(None) is None


def test_production_application_rejects_developer_environment(monkeypatch):
    from pib.bootstrap.durable_runtime import production_application

    monkeypatch.setenv("PIB_DEV_AUTH", "synthetic")
    with pytest.raises(ValueError, match="dedicated"):
        production_application(
            dsn="not-connected",
            model=None,
            model_name="not-called",
            iam_base_url="https://not-called.invalid",
            aws_region="not-called",
            input_token_price_usd=1,
            output_token_price_usd=1,
        )
