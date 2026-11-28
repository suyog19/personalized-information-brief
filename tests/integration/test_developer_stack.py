"""Opt-in unpaid smoke against the *launcher-owned synthetic* stack, never owner DEV."""

import asyncio
import os

import httpx
import pytest

import dev

pytestmark = pytest.mark.skipif(
    os.environ.get("PIB_LOCAL_DEVELOPER_SMOKE") != "1",
    reason="Explicit isolated launcher smoke only",
)


def test_developer_stack_login_owner_isolation_and_zero_paid_configuration():
    state = dev.load(create=False)
    assert (state["iam"], state["providers"]) == ("synthetic", "simulated")
    dev.check_resources(state)

    async def run():
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8124", timeout=10) as client:
            health = await client.get("/healthz")
            assert health.status_code == 200 and all(health.json().values())
            sessions = {}
            for persona in ("admin", "user"):
                response = await client.post("/auth/local/login", json={"persona": persona})
                assert response.status_code == 200
                headers = {"Authorization": "Bearer " + response.json()["accessToken"]}
                me = (await client.get("/me", headers=headers)).json()["user"]
                assert me["userId"] == f"local-dev:{state['owner']}:{persona}"
                assert ("ADMIN" in me["roles"]) == (persona == "admin")
                sessions[persona] = headers
            admin, user = sessions["admin"], sessions["user"]
            providers = (await client.get("/api/v1/admin/providers", headers=admin)).json()
            assert len(providers["items"]) == 12
            assert not any(row["enabled"] for row in providers["items"])
            for row in providers["items"]:
                path = f"/api/v1/admin/providers/{row['provider']}/credential"
                assert (await client.get(path, headers=admin)).status_code == 200
                assert (await client.get(path, headers=user)).status_code == 404
            assert (await client.get("/api/v1/admin/providers", headers=user)).status_code == 404
            # The unavailable model path can record an honest failure, never a saved intent.
            response = await client.post(
                "/api/v1/tracking",
                headers=admin,
                json={"message": "Synthetic local smoke: follow software releases"},
            )
            assert response.status_code == 202
            tracking = response.json()["id"]
            path = "/api/v1/tracking/" + tracking
            assert (await client.get(path, headers=user)).status_code == 404
            for _ in range(30):
                value = (await client.get(path, headers=admin)).json()
                assert value["state"] != "saved"
                if value["state"] == "error":
                    break
                await asyncio.sleep(0.5)
            assert value["state"] == "error"
            assert not (await client.get("/api/v1/tracking", headers=user)).json()["items"]

    asyncio.run(run())
