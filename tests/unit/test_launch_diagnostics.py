"""Observation cannot change launch results or disclose error payloads."""

import asyncio

import pytest

from tests.runtime.launch_diagnostics import observe_launch


def test_success_preserves_result_and_arguments(capsys):
    result = object()

    async def start(*args, **kwargs):
        assert args == ("argument",) and kwargs == {"keyword": "value"}
        return result

    assert asyncio.run(observe_launch(start)("argument", keyword="value")) is result
    assert capsys.readouterr().err == ""


def test_failure_preserves_identity_and_hides_messages(capsys):
    class DatabaseError(Exception):
        sqlstate = "42704"

    error = RuntimeError("private request payload")

    async def start():
        try:
            raise DatabaseError("private credential")
        except DatabaseError:
            raise error from None

    with pytest.raises(RuntimeError) as caught:
        asyncio.run(observe_launch(start)())
    assert caught.value is error
    output = capsys.readouterr().err
    assert "RuntimeError" in output and "DatabaseError sqlstate=42704" in output
    assert "private" not in output and "credential" not in output


def test_observer_failure_cannot_replace_launch_exception(monkeypatch):
    error = RuntimeError("original")

    async def start():
        raise error

    def broken_print(*args, **kwargs):
        raise OSError("diagnostic output unavailable")

    monkeypatch.setattr("tests.runtime.launch_diagnostics.print", broken_print, raising=False)
    with pytest.raises(RuntimeError) as caught:
        asyncio.run(observe_launch(start)())
    assert caught.value is error
