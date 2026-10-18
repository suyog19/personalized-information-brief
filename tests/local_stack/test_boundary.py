"""Small unpaid HTTP/PG/Dapr witness; only the new isolated runner enables it."""

import asyncio
import os

import httpx
import pytest

pytestmark = pytest.mark.skipif(
    not os.environ.get("PII_TEST_RUN"), reason="owned local TEST stack required"
)


def test_durable_http_owner_and_canonical_journey():
    async def exercise():
        async with httpx.AsyncClient(base_url="http://127.0.0.1:8000", timeout=10) as client:
            headers = {"Authorization": "Bearer owner"}
            result = await client.post(
                "/api/v1/tracking", headers=headers, json={"message": "direct"}
            )
            assert result.status_code == 202
            path = "/api/v1/tracking/" + result.json()["id"]
            assert (
                await client.get(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404
            async with asyncio.timeout(60):
                while True:
                    result = await client.get(path, headers=headers)
                    assert result.status_code == 200
                    if result.json()["state"] in {"saved", "error"}:
                        break
                    await asyncio.sleep(0.2)
            assert result.json()["state"] == "saved"
            assert "canonical_ref" not in result.json()
            assert (await client.get(path, headers=headers)).json() == result.json()

    asyncio.run(exercise())
