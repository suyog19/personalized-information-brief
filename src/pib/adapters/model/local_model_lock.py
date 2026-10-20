"""Bounded, cancellable local gate across ASGI/Dapr loops and local processes."""

import asyncio
import errno
import importlib
import math
import os
import time
from pathlib import Path
from threading import Lock
from types import TracebackType
from typing import BinaryIO

from pib.core.errors import ControlError, ErrorCategory, PortError


def lock_failure(code: str) -> PortError:
    return PortError(ControlError(category=ErrorCategory.RESOURCE_LIMIT_REACHED, code=code))


class LocalModelLock:
    def __init__(
        self, path: Path | None = None, *, acquisition_timeout_seconds: float = 300
    ) -> None:
        if not math.isfinite(acquisition_timeout_seconds) or acquisition_timeout_seconds <= 0:
            raise ValueError("Model lock acquisition timeout must be finite and positive")
        self.acquisition_timeout_seconds = acquisition_timeout_seconds
        self._lock = Lock()
        self.path = path
        self._file: BinaryIO | None = None

    async def _wait(self, deadline: float) -> None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise lock_failure("LOCAL_MODEL_LOCK_TIMEOUT")
        await asyncio.sleep(min(0.02, remaining))

    def _check_deadline(self, deadline: float) -> None:
        if time.monotonic() >= deadline:
            raise lock_failure("LOCAL_MODEL_LOCK_TIMEOUT")

    async def __aenter__(self) -> None:
        # One deadline spans both gates; acquisition never limits a holder's work.
        # Nonblocking polling is cancellable across independent activity loops.
        deadline = time.monotonic() + self.acquisition_timeout_seconds
        while True:
            self._check_deadline(deadline)
            if self._lock.acquire(blocking=False):
                break
            await self._wait(deadline)
        try:
            if self.path is not None:
                self._file = self.path.open("a+b")
                while True:
                    self._check_deadline(deadline)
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
                    except OSError as error:
                        if error.errno not in {
                            errno.EACCES,
                            errno.EAGAIN,
                            errno.EDEADLK,
                        } and getattr(error, "winerror", None) not in {32, 33}:
                            raise
                        await self._wait(deadline)
        except BaseException as error:
            try:
                if self._file is not None:
                    self._file.close()
            finally:
                self._file = None
                self._lock.release()
            if isinstance(error, OSError):
                raise lock_failure("LOCAL_MODEL_LOCK_UNAVAILABLE") from None
            raise

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        try:
            if self._file is not None:
                # Close only this acquisition's descriptor, never another holder's.
                self._file.close()
                self._file = None
        finally:
            self._lock.release()
