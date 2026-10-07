"""Product facade -> application -> real Dapr/PostgreSQL/canonical boundary.

Deterministic ModelPort supplies semantic plumbing, not quality evidence.
The separate browser smoke uses DEV IAM and the real configured model.
"""

import asyncio
import os
import sys
from pathlib import Path

import httpx
import pytest

from pib.bootstrap.runtime_server import RuntimeAPI, product_api
from pib.identity.models import Principal

sys.path.insert(0, str(Path(__file__).parent))
from support import application  # noqa: E402
from test_dapr_runtime import worker  # noqa: E402, F401

DSN = os.environ.get("PIB_TEST_POSTGRES_DSN")
pytestmark = pytest.mark.skipif(
    not DSN or os.environ.get("PIB_TEST_DAPR") != "1", reason="real PostgreSQL/Dapr required"
)


class Authentication:
    async def authenticate(self, token):
        return Principal(user_id="runtime-test:" + token)


def run(coroutine):
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        return runner.run(coroutine)


@pytest.mark.parametrize("message", ["direct", "clarify"])
def test_product_http_real_workflow_canonical_and_resume(worker, message):  # noqa: F811
    worker()
    app = application(DSN)
    authentication = Authentication()
    product = product_api(app, authentication)
    api = RuntimeAPI(app, authentication, product=product)

    async def exercise():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://test"
        ) as client:
            headers = {"Authorization": "Bearer owner"}
            response = await client.post(
                "/api/v1/tracking", headers=headers, json={"message": message}
            )
            assert response.status_code == 202
            identity = response.json()["id"]
            path = "/api/v1/tracking/" + identity
            assert (
                await client.get(path, headers={"Authorization": "Bearer foreign"})
            ).status_code == 404

            async def wait_for_state(states):
                async with asyncio.timeout(45):
                    while True:
                        response = await client.get(path, headers=headers)
                        assert response.status_code == 200, response.json()
                        view = response.json()
                        if view["state"] in states:
                            return view
                        await asyncio.sleep(0.2)

            view = await wait_for_state({"needs_input", "saved", "error"})
            record = await product.service.repository.get(
                Principal(user_id="runtime-test:owner"), identity
            )
            original_run = record.start.agent_run_id
            if message == "clarify":
                assert view["state"] == "needs_input"
                answer = {"question_id": view["question"]["id"], "message": "Pune"}
                response = await client.post(path + "/responses", headers=headers, json=answer)
                assert response.status_code == 202, response.json()
                assert (
                    await client.post(path + "/responses", headers=headers, json=answer)
                ).status_code == 202
                conflict = {**answer, "message": "Mumbai"}
                assert (
                    await client.post(path + "/responses", headers=headers, json=conflict)
                ).status_code == 409
                view = await wait_for_state({"saved", "error"})
            assert view["state"] == "saved", view
            reloaded = await product.service.repository.get(record.start.principal, identity)
            assert reloaded.start.agent_run_id == original_run
            assert reloaded.canonical_version == 1 and reloaded.canonical_ref
            assert view["title"] and view["description"]
            assert "canonical_ref" not in view and "agent_run_id" not in view
            assert "monitoring" not in str(view).lower()

    run(exercise())
