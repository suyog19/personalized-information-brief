"""Disposable scripted IAM + real local Product API/Dapr/Postgres browser fixture.

This is test-only and must run on an isolated network without provider credentials.
"""

import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import uvicorn

sys.path.insert(0, str(Path(__file__).parent))
from integrated_research_support import application, install  # noqa: E402

from pib.bootstrap.runtime_server import RuntimeAPI, product_api  # noqa: E402
from pib.identity.models import Principal  # noqa: E402


class FixtureAuthentication:
    async def authenticate(self, token):
        if token != "synthetic-browser-token":
            raise ValueError("invalid synthetic browser identity")
        return Principal(user_id="runtime-test:" + token)


async def main():
    mode = os.environ.get("PIB_TEST_RESEARCH_CASE", "quote-partial")
    if mode not in {"quote-partial", "isolation-partial"}:
        raise ValueError("unsupported synthetic browser fixture mode")
    app, research, program = application(os.environ["PIB_TEST_POSTGRES_DSN"], mode)
    await install(app, program)
    auth = FixtureAuthentication()
    product = product_api(app, auth)
    product.research = research
    api = RuntimeAPI(app, auth, product=product)
    ready = "/tmp/pib145-browser-worker.ready"
    Path(ready).unlink(missing_ok=True)
    worker = subprocess.Popen(
        [sys.executable, "tests/runtime/integrated_research_support.py"],
        env={
            **os.environ,
            "PIB_TEST_WORKER_READY": ready,
            "PIB_TEST_RESEARCH_CASE": mode,
        },
    )
    try:
        async with asyncio.timeout(30):
            while not Path(ready).exists():
                if worker.poll() is not None:
                    raise RuntimeError("isolated synthetic worker exited")
                await asyncio.sleep(0.1)

        async def reconcile():
            while True:
                await product.service.reconcile_presentations()
                await asyncio.sleep(0.2)

        async def asgi(scope, receive, send):
            if scope["type"] == "http" and scope["path"] in {
                "/auth/otp/request",
                "/auth/otp/verify",
                "/auth/logout",
                "/me",
            }:
                path = scope["path"]
                body = (
                    {"accessToken": "synthetic-browser-token"}
                    if path == "/auth/otp/verify"
                    else {
                        "user": {
                            "emailId": "fixture@example.test",
                            "roles": ["USER"],
                            "status": "ACTIVE",
                        }
                    }
                    if path == "/me"
                    else {}
                )
                payload = json.dumps(body).encode()
                await send(
                    {
                        "type": "http.response.start",
                        "status": 200,
                        "headers": [(b"content-type", b"application/json")],
                    }
                )
                await send({"type": "http.response.body", "body": payload})
                return
            await api(scope, receive, send)

        reconcile_task = asyncio.create_task(reconcile())
        try:
            server = uvicorn.Server(
                uvicorn.Config(
                    asgi, host="0.0.0.0", port=18766, log_level="warning", lifespan="off"
                )
            )
            await server.serve()
        finally:
            reconcile_task.cancel()
    finally:
        worker.terminate()
        worker.wait(timeout=10)


if __name__ == "__main__":
    asyncio.run(main())
