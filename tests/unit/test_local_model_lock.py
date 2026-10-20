"""Native Windows/Linux locks, no providers or external services."""

import asyncio
import json
import subprocess
import sys
import time

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.adapters.model.local_model_lock import LocalModelLock
from pib.core.errors import PortError
from pib.runtime.policy import retryable
from tests.integration.test_openai_adapter import request
from tests.unit.test_local_model_concurrency import Provider


@pytest.mark.parametrize("kind", ["thread", "thread-with-file", "native-os"])
def test_deadline_and_cancellation_never_release_a_holder(tmp_path, kind):
    os_gate = kind == "native-os"
    path = tmp_path / "lock" if kind != "thread" else None
    holder = LocalModelLock(path, acquisition_timeout_seconds=0.05)
    waiter = LocalModelLock(path, acquisition_timeout_seconds=0.05) if os_gate else holder

    async def enter(gate):
        async with gate:
            pytest.fail("contending waiter acquired holder's gate")

    async def exercise():
        async with holder:
            with pytest.raises(PortError, match="LOCAL_MODEL_LOCK_TIMEOUT") as failure:
                await enter(waiter)
            assert not retryable(failure.value.error)
            if os_gate:
                assert waiter._file is None and not waiter._lock.locked()
            assert holder._lock.locked()
            task = asyncio.create_task(enter(waiter))
            await asyncio.sleep(0.01)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert holder._lock.locked()
            if os_gate:
                assert waiter._file is None and not waiter._lock.locked()
            # Neither timeout nor cancellation freed the holder's OS/thread lock.
            with pytest.raises(PortError, match="LOCAL_MODEL_LOCK_TIMEOUT"):
                await enter(waiter)
        async with waiter:
            pass
        assert waiter._file is None and not waiter._lock.locked()

    asyncio.run(exercise())


def test_contender_can_wait_for_a_lengthy_valid_holder(tmp_path):
    path = tmp_path / "lock"
    first = LocalModelLock(path)
    second = LocalModelLock(path, acquisition_timeout_seconds=1)
    assert first.acquisition_timeout_seconds == 300

    async def exercise():
        async def hold():
            async with first:
                await asyncio.sleep(0.12)

        task = asyncio.create_task(hold())
        await asyncio.sleep(0.01)
        async with second:
            assert task.done()
        await task

    asyncio.run(exercise())


@pytest.mark.parametrize("seconds", [0, -1, float("inf"), float("nan")])
def test_invalid_acquisition_deadline_is_rejected(seconds):
    with pytest.raises(ValueError, match="finite and positive"):
        LocalModelLock(acquisition_timeout_seconds=seconds)


def test_timeout_precedes_financial_reservation_and_provider_dispatch(tmp_path):
    path = tmp_path / "ledger.json"
    original = json.dumps(
        {
            "approval_ref": "fixture",
            "max_calls": 1,
            "max_usd": 1,
            "single_attempt_per_operation": True,
            "calls": [],
        }
    )
    path.write_text(original)
    provider = Provider()
    model = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010, lock_timeout_seconds=0.04)
    holder = LocalModelLock(path.with_suffix(".dispatch.lock"))

    async def exercise():
        async with holder:
            with pytest.raises(PortError, match="LOCAL_MODEL_LOCK_TIMEOUT"):
                await model.generate(request(), PrivacyDecision)
            assert provider.calls == 0
            assert path.read_text() == original
        # An explicit later invocation is not an automatic billable retry:
        # the blocked attempt did not reserve money or dispatch anything.
        await model.generate(request(), PrivacyDecision)

    asyncio.run(exercise())
    assert provider.calls == 1
    assert len(json.loads(path.read_text())["calls"]) == 1


def test_unavailable_lock_is_explicit_and_releases_thread_gate(tmp_path):
    gate = LocalModelLock(tmp_path / "missing" / "lock")

    async def exercise():
        with pytest.raises(PortError, match="LOCAL_MODEL_LOCK_UNAVAILABLE") as failure:
            async with gate:
                pytest.fail("unavailable path acquired")
        assert not retryable(failure.value.error)
        assert gate._file is None and not gate._lock.locked()

    asyncio.run(exercise())


def test_external_process_lock_survives_waiter_timeout_and_cancellation(tmp_path):
    path, ready = tmp_path / "external.lock", tmp_path / "ready"
    script = """
import os, sys
from pathlib import Path
with Path(sys.argv[1]).open('a+b') as f:
    f.write(b'0'); f.flush(); f.seek(0)
    if os.name == 'nt':
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    Path(sys.argv[2]).touch()
    sys.stdin.readline()
"""
    child = subprocess.Popen(
        [sys.executable, "-c", script, str(path), str(ready)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 5
        while not ready.exists() and child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.01)
        assert ready.exists(), "fixture holder did not start"
        gate = LocalModelLock(path, acquisition_timeout_seconds=0.05)

        async def contend():
            with pytest.raises(PortError, match="LOCAL_MODEL_LOCK_TIMEOUT"):
                await gate.__aenter__()
            task = asyncio.create_task(gate.__aenter__())
            await asyncio.sleep(0.01)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert gate._file is None and not gate._lock.locked()
            assert child.poll() is None
            # Another waiter still cannot acquire the other process's lock.
            with pytest.raises(PortError, match="LOCAL_MODEL_LOCK_TIMEOUT"):
                await gate.__aenter__()

        asyncio.run(contend())
        _, errors = child.communicate("release\n", timeout=5)
        assert child.returncode == 0, errors

        async def released():
            async with gate:
                pass

        asyncio.run(released())
    finally:
        if child.poll() is None:
            child.kill()
        child.communicate(timeout=5)


@pytest.mark.parametrize("cancel", [False, True], ids=["caller-timeout", "caller-cancel"])
def test_interrupted_holder_closes_its_own_descriptor(tmp_path, cancel):
    path = tmp_path / "interrupted.lock"
    holder = LocalModelLock(path)
    successor = LocalModelLock(path, acquisition_timeout_seconds=0.2)

    async def exercise():
        acquired = asyncio.Event()

        async def hold():
            async with asyncio.timeout(0.04), holder:
                acquired.set()
                await asyncio.Event().wait()

        task = asyncio.create_task(hold())
        await acquired.wait()
        if cancel:
            task.cancel()
        with pytest.raises(asyncio.CancelledError if cancel else TimeoutError):
            await task
        assert holder._file is None and not holder._lock.locked()
        async with successor:
            pass

    asyncio.run(exercise())
