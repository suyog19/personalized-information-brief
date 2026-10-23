"""Unpaid browser fixture: real local auth, no database, IAM or providers."""

import sys

import uvicorn

from pib.bootstrap.developer_auth import LocalIdentity, LocalLogin


async def empty_product(scope, receive, send):
    await send(
        {
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": b'{"items": []}'})


if __name__ == "__main__":
    uvicorn.run(
        LocalLogin(empty_product, LocalIdentity("a" * 32)),
        host="127.0.0.1",
        port=int(sys.argv[1]),
        log_level="error",
        lifespan="off",
    )
