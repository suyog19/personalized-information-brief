"""Cancellable local gate shared by ASGI and Dapr activity event loops."""

import asyncio
import importlib
import os
from pathlib import Path
from threading import Lock
from types import TracebackType
from typing import BinaryIO


class LocalModelLock:
    def __init__(self, path: Path | None = None) -> None:
        self._lock = Lock()
        self.path = path
        self._file: BinaryIO | None = None

    async def __aenter__(self) -> None:
        # asyncio.Lock binds contended waiters to one event loop. Dapr activities
        # execute in separate threads/loops; never wake their futures cross-thread.
        # Nonblocking acquisition also leaves cancellation without an orphan holder.
        while not self._lock.acquire(blocking=False):
            await asyncio.sleep(0.02)
        try:
            if self.path is not None:
                self._file = self.path.open("a+b")
                while True:
                    try:
                        if self.path.stat().st_size == 0:
                            self._file.write(b"0")
                            self._file.flush()
                        self._file.seek(0)
                        if os.name == "nt":
                            module = importlib.import_module("msvcrt")
                            module.locking(self._file.fileno(), module.LK_NBLCK, 1)
                        else:
                            module = importlib.import_module("fcntl")
                            module.flock(self._file, module.LOCK_EX | module.LOCK_NB)
                        break
                    except OSError:
                        await asyncio.sleep(0.02)
        except BaseException:
            if self._file is not None:
                self._file.close()
                self._file = None
            self._lock.release()
            raise

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            if self._file is not None:
                # Closing the descriptor releases the OS lock, including errors.
                self._file.close()
                self._file = None
        finally:
            self._lock.release()
