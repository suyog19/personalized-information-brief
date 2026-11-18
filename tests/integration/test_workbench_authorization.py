"""Exercise the configured Workbench through HTTP and isolated PostgreSQL."""

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest

from pib.adapters.postgres.canonical_intents import PostgresCanonicalIntentRepository
from pib.adapters.postgres.database import Database
from pib.adapters.postgres.tracking import PostgresTrackingRepository
from pib.application.orchestration.service import ApplicationOrchestrator
from pib.bootstrap.developer_auth import LocalIdentity, LocalLogin
from pib.bootstrap.durable_runtime import deployed_versions
from pib.bootstrap.runtime_server import product_api
from pib.core.canonicalization import AcceptedIntent, CanonicalCommit, Committer
from pib.identity.models import AuthorizationDecision, Principal
from tests.presentation_support import canonical, run

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="PIB_TEST_POSTGRES_DSN required")


def application(database, authorization):
    def unexpected_dispatch(*args, **kwargs):
        pytest.fail("Workbench reads must not dispatch runtime or provider operations")

    return SimpleNamespace(
        database=database,
        service=SimpleNamespace(authorization=authorization),
        repository=SimpleNamespace(
            deployed_versions=deployed_versions("test", "test"), version_resolver=None
        ),
        runtime=Mock(spec_set=["start", "resume", "status"]),
        model=SimpleNamespace(generate=unexpected_dispatch),
        telemetry=None,
        input_token_price_usd=0,
        output_token_price_usd=0,
    )


async def saved_request(database, principal):
    versions = deployed_versions("test", "test")
    record = ApplicationOrchestrator(None, versions).create_record(principal, "Follow astronomy")
    accepted = AcceptedIntent.model_validate(
        canonical().model_dump(exclude={"canonical_ref", "version", "canonical_schema_version"})
    ).model_copy(
        update={
            "conversation_id": record.start.input["conversation_id"],
            "committed_by": Committer(user_id=principal.user_id, tenant_id=principal.tenant_id),
        }
    )
    receipt = await PostgresCanonicalIntentRepository(database).commit_next(
        CanonicalCommit(
            accepted=accepted,
            expected_current_version=None,
            idempotency_key=uuid4().hex,
            request_fingerprint=uuid4().hex,
        )
    )
    await PostgresTrackingRepository(database).create(
        record.model_copy(
            update={
                "state": "saved",
                "canonical_ref": receipt.receipt.canonical_ref,
                "canonical_version": receipt.receipt.version,
            }
        )
    )
    return f"/api/v1/tracking/{record.id}/workbench", {"If-Match": f'"{record.edit_token}"'}


def isolated_environment(monkeypatch, deployment):
    monkeypatch.setenv("PIB_DEPLOYMENT_ENVIRONMENT", deployment)
    monkeypatch.setenv("PIB_SECRET_BACKEND", "environment")
    monkeypatch.delenv("PIB_RESEARCH_CONFIGURATION", raising=False)
    monkeypatch.delenv("PIB_DEV_PROVIDERS", raising=False)


@pytest.mark.parametrize("allowlisted", [False, True])
def test_demo_workbench_keeps_email_session_and_owner_scope(monkeypatch, allowlisted):
    isolated_environment(monkeypatch, "DEV")
    identity = LocalIdentity(uuid4().hex, email_mode=True)
    first_email, second_email = "reader@example.test", "other@example.test"
    first, second = map(identity.email_principal, (first_email, second_email))
    monkeypatch.setenv("PIB_RESEARCH_WORKBENCH_DEV_OWNERS", first.user_id if allowlisted else "")

    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        first_path, first_etag = await saved_request(database, first)
        second_path, second_etag = await saved_request(database, second)
        app = application(database, identity)
        api = LocalLogin(product_api(app, identity), identity)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(api), base_url="http://localhost"
        ) as client:

            async def login(email):
                response = await client.post("/auth/local/login", json={"emailId": email})
                assert response.status_code == 200
                assert set(response.json()) == {"accessToken"}
                return {"Authorization": "Bearer " + response.json()["accessToken"]}

            first_headers, second_headers = (
                await login(first_email.upper()),
                await login(second_email),
            )
            who = await client.get("/me", headers=first_headers)
            assert who.json() == {
                "user": {
                    "userId": first.user_id,
                    "emailId": first_email,
                    "status": "ACTIVE",
                    "roles": ["USER", "ADMIN"],
                }
            }
            for headers, expected in ((first_headers, allowlisted), (second_headers, False)):
                capabilities = await client.get("/api/v1/capabilities", headers=headers)
                assert capabilities.json()["research_workbench"] is expected
                assert capabilities.json()["provider_administration"] is True
            response = await client.get(first_path, headers=first_headers | first_etag)
            assert response.status_code == (200 if allowlisted else 404)
            if allowlisted:
                assert response.json()["canonical"]["committed_by"] == first.model_dump()
                assert response.json()["research_status"] == "NOT_RESEARCHED"
                assert response.headers["cache-control"] == "private, no-store"
            for headers in (first_headers, second_headers):
                denied = await client.get(second_path, headers=headers | second_etag)
                assert denied.status_code == 404
            assert (await client.post("/auth/logout", headers=first_headers)).status_code == 200
            assert (
                await client.get(first_path, headers=first_headers | first_etag)
            ).status_code == 401
        assert app.runtime.mock_calls == []

    run(exercise())


@pytest.mark.parametrize(("deployment", "expected"), [("DEV", 200), ("PROD", 404)])
def test_platform_workbench_keeps_existing_deployment_gate(monkeypatch, deployment, expected):
    isolated_environment(monkeypatch, deployment)
    owner = Principal(user_id="platform-workbench:" + uuid4().hex)
    monkeypatch.setenv("PIB_RESEARCH_WORKBENCH_DEV_OWNERS", owner.user_id)

    class Platform:
        async def authenticate(self, bearer):
            assert bearer == "test-session"
            return owner

        async def authorize(self, request):
            assert request.principal == owner and request.action == "pii.context.read"
            return AuthorizationDecision(allowed=True, policy_version="test", reason_code="test")

    async def exercise():
        database = Database(DSN)
        await database.migrate_all(Path("migrations"))
        path, etag = await saved_request(database, owner)
        platform = Platform()
        app = application(database, platform)
        api = product_api(app, platform)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(api), base_url="http://localhost"
        ) as client:
            headers = {"Authorization": "Bearer test-session"}
            capabilities = await client.get("/api/v1/capabilities", headers=headers)
            assert capabilities.json()["research_workbench"] is (expected == 200)
            assert (await client.get(path, headers=headers | etag)).status_code == expected
        assert app.runtime.mock_calls == []

    run(exercise())
