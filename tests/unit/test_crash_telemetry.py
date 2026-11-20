"""Fault injection must target one run without suppressing other telemetry."""

import json
from types import SimpleNamespace

import pytest

from pib.observability.models import TelemetryEvent
from tests.runtime import support


class InjectedCrash(BaseException):
    pass


@pytest.fixture
def crash_hook(tmp_path, monkeypatch):
    emitted = []
    marker = tmp_path / "crash.json"
    monkeypatch.setenv("PIB_TEST_CRASH_EVENT", "tool.succeeded")
    monkeypatch.setenv("PIB_TEST_CRASH_RUN_ID", "run:target")
    monkeypatch.setenv("PIB_TEST_CRASH_MARKER", str(marker))
    monkeypatch.setattr(
        support, "PostgresTelemetry", lambda _: SimpleNamespace(emit=emitted.append)
    )

    def crash(code):
        assert code == 89
        raise InjectedCrash

    monkeypatch.setattr(support.os, "_exit", crash)
    return support.CrashTelemetry(SimpleNamespace(dsn="unused")), marker, emitted


def event(run="run:target", name="tool.succeeded"):
    return TelemetryEvent(
        name=name,
        agent_run_id=run,
        trace_ref=run,
        attributes={"operation_ref": run + ":operation"},
    )


@pytest.mark.parametrize(
    "value", [event("run:other"), event(name="tool.reserved"), event("run:target:other")]
)
def test_unrelated_event_is_recorded_without_crashing(crash_hook, value):
    hook, marker, emitted = crash_hook
    hook.emit(value)
    assert emitted == [value]
    assert not marker.exists()


def test_matching_boundary_records_identity_before_exit_and_crashes_once(crash_hook):
    hook, marker, emitted = crash_hook
    value = event()
    with pytest.raises(InjectedCrash):
        hook.emit(value)
    assert json.loads(marker.read_text()) == {
        "agent_run_id": "run:target",
        "event": "tool.succeeded",
        "operation_ref": "run:target:operation",
        "event_ref": None,
    }
    hook.emit(value)
    assert emitted == [value, value]


def test_learning_boundary_preserves_its_event_reference(crash_hook):
    hook, marker, _ = crash_hook
    hook.event = "learning.finished"
    value = TelemetryEvent(
        name=hook.event,
        agent_run_id="run:target",
        trace_ref="run:target",
        attributes={"event_ref": "event:fingerprint"},
    )
    with pytest.raises(InjectedCrash):
        hook.emit(value)
    assert json.loads(marker.read_text()) == {
        "agent_run_id": "run:target",
        "event": "learning.finished",
        "operation_ref": None,
        "event_ref": "event:fingerprint",
    }


def test_configured_crash_requires_explicit_run_id(monkeypatch):
    monkeypatch.setenv("PIB_TEST_CRASH_EVENT", "tool.succeeded")
    monkeypatch.delenv("PIB_TEST_CRASH_RUN_ID", raising=False)
    monkeypatch.setattr(support, "PostgresTelemetry", lambda _: None)
    with pytest.raises(ValueError, match="run"):
        support.CrashTelemetry(SimpleNamespace(dsn="unused"))
