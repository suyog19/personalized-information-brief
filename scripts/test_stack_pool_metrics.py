"""Bounded, payload-free TEST instrumentation; never used by runtime composition."""

import asyncio
import contextlib
import json
import threading
import time
from pathlib import Path

import psycopg


class PoolMetrics:
    def __init__(self, database):
        self.database = database
        self.loop = asyncio.get_running_loop()
        self.lock = threading.Lock()
        self.bytes = 0
        self.original_connect = psycopg.AsyncConnection.connect.__func__
        self.original_transaction = database.transaction

    def record(self, kind, started, **fields):
        data = (
            json.dumps(
                dict(wall=time.time(), kind=kind, seconds=time.perf_counter() - started, **fields)
            )
            + "\n"
        ).encode()
        with self.lock:
            if self.bytes + len(data) > 3_000_000:
                raise RuntimeError("TEST metrics limit exceeded")
            with Path("/evidence/pool-events.jsonl").open("ab") as stream:
                stream.write(data)
            self.bytes += len(data)

    def install(self):
        original = self.original_connect
        metrics = self

        async def connect(cls, *args, **kwargs):
            path = "persistent" if asyncio.get_running_loop() is metrics.loop else "activity"
            started = time.perf_counter()
            ok = False
            try:
                connection = await original(cls, *args, **kwargs)
                ok = True
                return connection
            finally:
                metrics.record("connect", started, path=path, ok=ok)

        psycopg.AsyncConnection.connect = classmethod(connect)
        self.database.transaction = self.transaction

    @contextlib.asynccontextmanager
    async def transaction(self):
        persistent = asyncio.get_running_loop() is self.loop
        started = time.perf_counter()
        ok = False
        try:
            async with self.original_transaction() as connection:
                self.record(
                    "acquire",
                    started,
                    path="persistent" if persistent else "activity",
                    pool=self.database.pool_stats() if persistent else {},
                )
                yield connection
            ok = True
        finally:
            self.record(
                "transaction",
                started,
                path="persistent" if persistent else "activity",
                ok=ok,
                pool=self.database.pool_stats() if persistent else {},
            )
