"""Readiness harness control paths without a sidecar or real-time sleeps."""

from types import SimpleNamespace

import pytest

from tests.runtime import test_dapr_runtime as harness


@pytest.mark.parametrize(
    "marker_at,exit_at,exit_code,expected",
    [
        (31.5, None, None, None),
        (None, 2, 1, "exited before readiness"),
        (None, 30, 1, "exited before readiness"),
        (0, 0, 89, "exited before readiness"),
        (None, None, None, "readiness timed out"),
    ],
)
def test_worker_requires_marker_and_live_process_with_bounded_wait(
    monkeypatch, tmp_path, marker_at, exit_at, exit_code, expected
):
    now = 0.0
    ready = tmp_path / "worker.ready"
    log = tmp_path / "worker.log"
    secret = "private-connection-and-request-material"
    log.write_text(secret, encoding="utf-8")

    def sleep(seconds):
        nonlocal now
        now += seconds

    def poll():
        if marker_at is not None and now >= marker_at:
            ready.touch()
        return exit_code if exit_at is not None and now >= exit_at else None

    monkeypatch.setattr(harness.time, "monotonic", lambda: now)
    monkeypatch.setattr(harness.time, "sleep", sleep)
    process = SimpleNamespace(poll=poll)
    if expected is None:
        harness.wait_worker_ready(process, ready, log)
        assert ready.exists()
        assert 31.5 <= now < 32
    else:
        with pytest.raises(pytest.fail.Exception, match=expected) as failure:
            harness.wait_worker_ready(process, ready, log)
        diagnostic = str(failure.value)
        assert secret not in diagnostic
        assert str(tmp_path) not in diagnostic
        assert "worker_log=worker.log" in diagnostic
        assert f"log_bytes={len(secret)}" in diagnostic
        assert f"exit_code={exit_code}" in diagnostic
        assert "deadline=45s" in diagnostic
        if exit_at is None:
            assert 45 <= now < 45.2
        else:
            assert exit_at <= now < exit_at + 0.2
