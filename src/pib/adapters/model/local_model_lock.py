"""Cancellable local gate shared by ASGI and Dapr activity event loops."""

import asyncio
from threading import Lock
from types import TracebackType


class LocalModelLock:
    def __init__(self) -> None:
        self._lock = Lock()

    async def __aenter__(self) -> None:
        # asyncio.Lock binds contended waiters to one event loop. Dapr activities
        # execute in separate threads/loops; never wake their futures cross-thread.
        # Nonblocking acquisition also leaves cancellation without an orphan holder.
        while not self._lock.acquire(blocking=False):
            await asyncio.sleep(0.02)

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self._lock.release()
