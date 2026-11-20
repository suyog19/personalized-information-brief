"""Admin scope, non-operative staging and no activation through the serving API."""

import asyncio

import httpx
import pytest

from pib.api.product_api import ProductAPI
from pib.identity.models import Principal
from tests.source_policy_support import ADMIN, enroll, policy_fixture


@pytest.mark.parametrize("identity", ["admin", "user", "other-tenant"])
def test_api_staging_cannot_activate_or_bypass_scope(identity):
    async def scenario():
        service, repo, witness, policy = policy_fixture()
        await enroll(service, policy)

        class Authentication:
            async def authenticate(self, token):
                return {
                    "admin": ADMIN,
                    "user": Principal(user_id="synthetic-user", tenant_id=ADMIN.tenant_id),
                    "other-tenant": Principal(
                        user_id="synthetic-admin", tenant_id="other", roles=("ADMIN",)
                    ),
                }[token]

        app = ProductAPI(None, Authentication(), administration=object(), source_policy=service)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="https://test"
        ) as client:
            headers = {"Authorization": "Bearer " + identity}
            response = await client.get("/api/v1/admin/source-policy", headers=headers)
            assert response.status_code == (200 if identity == "admin" else 404)
            target = policy.model_copy(update={"revision": 2, "rules": ()})
            response = await client.post(
                "/api/v1/admin/source-policy/stage",
                headers=headers,
                json=target.model_dump(mode="json"),
            )
            assert response.status_code == (200 if identity == "admin" else 404)
            if identity == "admin":
                assert response.json()["staged_digest"] == target.digest
            assert repo.state.epoch == 1 and witness.head.epoch == 1
            response = await client.post(
                "/api/v1/admin/source-policy/activate", headers=headers, json={}
            )
            assert response.status_code != 200
            assert repo.state.epoch == 1

    asyncio.run(scenario())


def test_startup_does_not_start_workers_when_independent_policy_is_unavailable():
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, Mock

    from pib.bootstrap.runtime_server import RuntimeAPI
    from pib.tools.source_policy import PolicyUnavailable

    async def scenario():
        runtime = SimpleNamespace(start_worker=Mock(), stop_worker=Mock())
        database = SimpleNamespace(open=AsyncMock(), close=AsyncMock())
        policy = SimpleNamespace(
            read=AsyncMock(side_effect=PolicyUnavailable("private diagnostic"))
        )
        api = RuntimeAPI(
            SimpleNamespace(database=database, runtime=runtime),
            None,
            product=SimpleNamespace(source_policy=policy),
        )
        sent = AsyncMock()
        await api({"type": "lifespan"}, AsyncMock(return_value={"type": "lifespan.startup"}), sent)
        runtime.start_worker.assert_not_called()
        database.close.assert_awaited_once()
        assert sent.call_args_list[0].args[0]["type"] == "lifespan.startup.failed"
        assert "private diagnostic" not in str(sent.call_args_list)

    asyncio.run(scenario())
