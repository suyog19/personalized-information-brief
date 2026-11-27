"""Recovery fixture transport contract, without starting PostgreSQL/Dapr or TLS."""

import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from cryptography import x509

from pib.api.product_api import ProductAPI
from pib.core.errors import PortError
from tests.runtime.quote_browser_fixture import (
    ORIGINS,
    OWNER,
    TOKEN,
    FixtureAuthentication,
    FixtureIAM,
    certificate,
    fixture_bridge,
)


@pytest.mark.parametrize("origin", [None, "http://localhost:18766", "https://live.example:18766"])
def test_recovery_fixture_rejects_other_origins(tmp_path, origin):
    with pytest.raises(ValueError, match="explicit isolated HTTPS"):
        fixture_bridge(None, origin, tmp_path, authority=FixtureIAM())


def test_recovery_fixture_requires_built_consumer(tmp_path):
    with pytest.raises(ValueError, match="Build pib-app/dist-browser"):
        fixture_bridge(None, "https://localhost:18766", tmp_path, authority=FixtureIAM())


def test_recovery_bridge_hides_bearer_and_restores_cookie_session(tmp_path):
    (tmp_path / "index.html").write_text("selected-build")
    seen = []

    async def product(scope, receive, send):
        seen.append(scope)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})

    async def exercise():
        authority = FixtureIAM()
        bridge = fixture_bridge(product, "https://localhost:18766", tmp_path, authority=authority)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=bridge), base_url="https://localhost:18766"
        ) as client:
            headers = {"Origin": "https://localhost:18766"}
            assert (await client.get("/saved/deep-link")).text == "selected-build"
            assert (await client.get("/browser/me")).status_code == 401
            assert (
                await client.post(
                    "/auth/otp/verify",
                    json={"emailId": "fixture@example.test", "otp": "123456"},
                    headers=headers,
                )
            ).status_code == 404
            response = await client.post(
                "/browser/auth/otp/verify",
                json={"emailId": "fixture@example.test", "otp": "123456"},
                headers=headers,
            )
            assert response.status_code == 200
            assert TOKEN not in response.text and "accessToken" not in response.text
            assert (
                datetime.fromisoformat(response.json()["session"]["expiresAt"]).tzinfo is not None
            )
            cookie = response.headers["set-cookie"]
            assert all(
                part in cookie for part in ("Secure", "HttpOnly", "SameSite=Strict", "Path=/")
            )
            assert "Domain=" not in cookie
            restored = await client.get("/browser/me")
            assert restored.status_code == 200 and TOKEN not in restored.text
            result = await client.get("/browser/api/v1/tracking")
            assert result.status_code == 200
            assert result.headers["cache-control"] == "private, no-store"
            assert dict(seen[0]["headers"])[b"authorization"] == ("Bearer " + TOKEN).encode()
            assert b"cookie" not in dict(seen[0]["headers"])
            assert (
                await client.post(
                    "/browser/auth/otp/verify", json={}, headers={"Origin": "https://other.example"}
                )
            ).status_code == 403
        principal = await FixtureAuthentication(authority).authenticate(TOKEN)
        assert principal.user_id == OWNER and TOKEN not in principal.user_id

    asyncio.run(exercise())


def test_recovery_certificate_has_both_isolated_browser_hosts(tmp_path):
    certificate(tmp_path)
    cert = x509.load_pem_x509_certificate((tmp_path / "cert.pem").read_bytes())
    sans = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    assert set(sans.get_values_for_type(x509.DNSName)) == {
        origin.removeprefix("https://").split(":")[0] for origin in ORIGINS
    }


@pytest.mark.parametrize("stage", ["before-otp", "after-logout", "expired", "wrong-token"])
def test_product_authentication_checks_shared_authority_each_request(stage):
    async def exercise():
        authority = FixtureIAM()
        auth = FixtureAuthentication(authority)
        if stage != "before-otp":
            authority(httpx.Request("POST", "https://synthetic-iam.invalid/auth/otp/verify"))
            assert (await auth.authenticate(TOKEN)).user_id == OWNER
        if stage == "after-logout":
            authority(
                httpx.Request(
                    "POST",
                    "https://synthetic-iam.invalid/auth/logout",
                    headers={"Authorization": "Bearer " + TOKEN},
                )
            )
        elif stage == "expired":
            authority.expires = datetime.now(UTC) - timedelta(seconds=1)
        token = "invalid-synthetic-token" if stage == "wrong-token" else TOKEN
        with pytest.raises(PortError):
            await auth.authenticate(token)
        assert (
            authority(
                httpx.Request(
                    "GET",
                    "https://synthetic-iam.invalid/me",
                    headers={"Authorization": "Bearer " + token},
                )
            ).status_code
            == 401
        )
        # Exercise ProductAPI's actual authentication boundary; no service or
        # database should be reached for a rejected bearer.
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=ProductAPI(None, auth)),
            base_url="https://localhost:18766",
        ) as client:
            denied = await client.get(
                "/api/v1/tracking", headers={"Authorization": "Bearer " + token}
            )
            assert denied.status_code == 401
            assert denied.json()["error"]["code"] == "NOT_AUTHENTICATED"

    asyncio.run(exercise())
