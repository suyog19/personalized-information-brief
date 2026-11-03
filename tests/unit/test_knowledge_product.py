import asyncio
import json

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.application.knowledge_capability import AuthorizedKnowledgeCapability
from pib.application.knowledge_product import KnowledgeProduct
from pib.application.user_understanding import UserUnderstandingService
from pib.bootstrap.user_understanding import learning_versions
from pib.core.errors import ErrorCategory
from pib.identity.models import AuthorizationDecision, Principal
from pib.memory.user_knowledge import InMemoryUserKnowledgeRepository, KnowledgeConflict
from pib.runtime.models import ResourceLimits
from pib.runtime.policy import fail


class Authority:
    async def authenticate(self, token):
        return Principal(user_id=token)

    async def authorize(self, request):
        return AuthorizationDecision(
            allowed=request.principal.user_id != "denied", policy_version="test", reason_code="TEST"
        )

    async def verify(self):
        return True

    async def permitted(self, principal, task_ref):
        return True


def test_owner_api_projection_consent_cas_replay_and_logical_deletion():
    async def exercise():
        authority, repo = Authority(), InMemoryUserKnowledgeRepository()
        cap = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo), authority, authority, authority
        )
        # This test never invokes Runtime/model work.
        product = KnowledgeProduct(cap, None, learning_versions(), ResourceLimits())
        api = ProductAPI(None, authority, product)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner"}
            assert (await client.get("/api/v1/knowledge")).status_code == 401
            denied = await client.get(
                "/api/v1/knowledge", headers={"Authorization": "Bearer denied"}
            )
            assert denied.status_code == 503
            empty = await client.get("/api/v1/knowledge", headers=headers)
            assert empty.headers["cache-control"] == "private, no-store"
            assert empty.json()["status"] == "EMPTY"
            command = dict(
                expected_generation=0,
                idempotency_key="enable",
                learning_enabled=True,
                personalization_enabled=False,
            )
            first = await client.post("/api/v1/knowledge/controls", headers=headers, json=command)
            assert first.status_code == 200
            assert (
                await client.post("/api/v1/knowledge/controls", headers=headers, json=command)
            ).json() == first.json()
            stale = {**command, "idempotency_key": "another", "personalization_enabled": True}
            assert (
                await client.post("/api/v1/knowledge/controls", headers=headers, json=stale)
            ).status_code == 409
            assert (
                await client.post(
                    "/api/v1/knowledge/controls",
                    headers=headers,
                    json={**command, "learning_enabled": "false"},
                )
            ).status_code == 400
            p = Principal(user_id="owner")
            await repo.commit(
                p,
                narrative_id="n",
                prose="<img src=x onerror=bad()> May like astronomy.",
                expected_version=None,
                idempotency_key="seed",
                basis="INFERRED",
            )
            view = (await client.get("/api/v1/knowledge", headers=headers)).json()
            assert view["narratives"][0]["basis"] == "INFERRED"
            assert "evidence_refs" not in json.dumps(view)
            assert (
                await client.get("/api/v1/knowledge", headers={"Authorization": "Bearer other"})
            ).json()["narratives"] == []
            deletion = dict(
                expected_generation=view["generation"], idempotency_key="delete", narrative_id="n"
            )
            deleted = await client.post("/api/v1/knowledge/delete", headers=headers, json=deletion)
            assert deleted.json()["deletion"]["logically_revoked"] is True
            assert deleted.json()["deletion"]["backup_purge"] == "UNVERIFIED"
            await client.post("/api/v1/knowledge/delete", headers=headers, json=deletion)
            assert await repo.generation(p) == view["generation"] + 1
            # A replayed clear may never remove knowledge created later.
            clear = dict(expected_generation=await repo.generation(p), idempotency_key="clear")
            await client.post("/api/v1/knowledge/clear", headers=headers, json=clear)
            await repo.commit(
                p,
                narrative_id="new",
                prose="New permitted knowledge",
                expected_version=None,
                idempotency_key="new",
            )
            replay = await client.post("/api/v1/knowledge/clear", headers=headers, json=clear)
            assert replay.json()["knowledge"]["narratives"][0]["id"] == "new"
            with pytest.raises(KnowledgeConflict):
                await repo.set_controls(
                    p,
                    learning=False,
                    personalization=True,
                    expected_generation=0,
                    idempotency_key="enable",
                )

    asyncio.run(exercise())


def test_default_product_reports_unavailable_and_never_enables_learning():
    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=ProductAPI(None, Authority())), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner"}
            assert (await client.get("/api/v1/knowledge", headers=headers)).json() == {
                "status": "UNAVAILABLE"
            }
            assert (
                await client.post("/api/v1/knowledge/clear", headers=headers, json={})
            ).status_code == 503

    asyncio.run(exercise())


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("CORRECTION_PRIVACY_DENIED", 422),
        ("KNOWLEDGE_MANAGEMENT_DENIED", 404),
        ("RESTORE_RECONCILIATION_REQUIRED", 404),
    ],
)
def test_only_authenticated_prewrite_correction_privacy_veto_is_explained(code, status):
    class DenyingRuntime:
        calls = 0

        async def start(self, request):
            self.calls += 1
            assert request.input["mode"] == "CORRECTION"
            raise fail(ErrorCategory.AUTHORIZATION_DENIED, code)

    async def exercise():
        authority, repo, runtime = Authority(), InMemoryUserKnowledgeRepository(), DenyingRuntime()
        cap = AuthorizedKnowledgeCapability(
            UserUnderstandingService(repo), authority, authority, authority
        )
        api = ProductAPI(
            None, authority, KnowledgeProduct(cap, runtime, learning_versions(), ResourceLimits())
        )
        command = {
            "statement": "An unchanged statement.",
            "expected_generation": 0,
            "idempotency_key": "fixed",
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            assert (
                await client.post("/api/v1/knowledge/corrections", json=command)
            ).status_code == 401
            assert runtime.calls == 0
            result = await client.post(
                "/api/v1/knowledge/corrections",
                headers={"Authorization": "Bearer owner"},
                json=command,
            )
            assert result.status_code == status
            assert result.json()["error"]["code"] == (
                "KNOWLEDGE_PRIVACY_DENIED" if status == 422 else "NOT_FOUND"
            )
            assert runtime.calls == 1
            assert await repo.generation(Principal(user_id="owner")) == 0
            assert not (await repo.controls(Principal(user_id="owner"))).learning_enabled

    asyncio.run(exercise())
