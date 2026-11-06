"""Fail-closed host command sequencing; no Docker/AWS processes are executed."""

import contextlib
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux operator")


def operator():
    directory = Path(__file__).resolve().parents[2] / "infra/cloud/pib-dev"
    sys.path.insert(0, str(directory))
    try:
        spec = importlib.util.spec_from_file_location("cloudctl_test", directory / "cloudctl.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


@pytest.mark.parametrize("state", ["running", "restarting", "paused", "removing", "dead"])
def test_backup_refuses_non_quiescent_containers(monkeypatch, state):
    module = operator()
    monkeypatch.setattr(module, "compose", lambda *args, **kwargs: "owned-test-id")
    monkeypatch.setattr(
        module, "execute", lambda *args, **kwargs: json.dumps([{"State": {"Status": state}}])
    )
    with pytest.raises(ValueError, match="stopped"):
        module.stopped({})


@pytest.mark.parametrize("count", ["0", "1", "unknown"])
def test_safe_stop_refuses_execution_or_uncertainty_before_stopping_worker(
    monkeypatch, tmp_path, count
):
    module = operator()
    for name in ("acceptance", "research"):
        (tmp_path / name).mkdir()
    calls = []
    monkeypatch.setattr(module, "locked", lambda *args: contextlib.nullcontext())
    monkeypatch.setattr(module, "execute", lambda *args, **kwargs: "")
    monkeypatch.setattr(module, "environment", lambda *args: {})
    monkeypatch.setattr(module, "preflight", lambda *args: calls.append(("preflight",)))

    def compose(*args, **kwargs):
        calls.append(args)
        return count if args[0] == "exec" else ""

    monkeypatch.setattr(module, "compose", compose)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cloudctl",
            "safe-stop-empty",
            "--root",
            str(tmp_path),
            "--filesystem-uuid",
            "synthetic-uuid",
            "--installation",
            "synthetic",
            "--tag",
            "test",
        ],
    )
    if count == "0":
        module.main()
        assert ("stop", "--timeout", "60", "pib-runtime") in calls
        assert calls[-1] == ("stop", "--timeout", "60")
    else:
        with pytest.raises(ValueError, match="refused"):
            module.main()
        assert not any("pib-runtime" in call for call in calls)
    assert calls[0] == ("preflight",)
    assert calls[1] == ("stop", "--timeout", "30", "consumer-edge", "operator-edge")


def test_start_release_rejects_changed_image_or_schema(monkeypatch, tmp_path):
    module = operator()
    retained = {"source_tag": "original", "images": {"runtime": "sha256:original"}}
    (tmp_path / "release.json").write_text(json.dumps(retained))
    monkeypatch.setattr(module, "release_identity", lambda *args: retained)
    module.verify_release(tmp_path, "original", "owned-filesystem")
    monkeypatch.setattr(
        module,
        "release_identity",
        lambda *args: {**retained, "images": {"runtime": "sha256:replaced"}},
    )
    with pytest.raises(ValueError, match="reviewed rollout"):
        module.verify_release(tmp_path, "original", "owned-filesystem")


@pytest.mark.parametrize("count", ["0", "1", "unknown"])
@pytest.mark.parametrize("same_source", [False, True])
def test_empty_handoff_preserves_history_and_refuses_state_before_release_change(
    monkeypatch, tmp_path, count, same_source
):
    module = operator()
    previous_source = tmp_path / "previous"
    directory = previous_source / "infra/cloud/pib-dev"
    directory.mkdir(parents=True)
    files = (
        "compose.runtime.yaml",
        "compose.edge.yaml",
        "compose.private.yaml",
        "Caddyfile.private-consumer",
        "Caddyfile.private-admin",
    )
    for name in files:
        (directory / name).write_text("synthetic prior configuration")
    previous = {
        "source_tag": "a" * 40,
        "filesystem_uuid": "test-uuid",
        "migrations": {"test.sql": "digest"},
        "configuration": {
            name: hashlib.sha256((directory / name).read_bytes()).hexdigest() for name in files
        },
        "images": {"runtime": "sha256:prior"},
    }
    target = {
        **previous,
        "source_tag": ("a" if same_source else "b") * 40,
        "credential_mode": "backend-workload",
    }
    root = tmp_path / "state"
    root.mkdir()
    for name in ("acceptance", "research"):
        (root / name).mkdir()
    (root / "release.json").write_text(json.dumps(previous))
    monkeypatch.setattr(module, "preflight", lambda *args: None)
    monkeypatch.setattr(module, "stopped", lambda *args: None)
    monkeypatch.setattr(module, "release_identity", lambda *args, **kwargs: target)
    monkeypatch.setattr(
        module, "execute", lambda *args, **kwargs: json.dumps([{"Id": "sha256:prior"}])
    )
    calls = []

    def compose(*args, **kwargs):
        calls.append(args)
        return count if args[0] == "exec" else ""

    monkeypatch.setattr(module, "compose", compose)
    args = SimpleNamespace(
        root=root,
        tag=target["source_tag"],
        previous_tag="a" * 40,
        previous_source=previous_source,
        filesystem_uuid="test-uuid",
        installation="synthetic",
        workload=True,
        private_auth=False,
    )
    if count == "0":
        module.promote_empty_release(args, {})
        assert json.loads((root / "release.json").read_text()) == target
        records = list((root / "release-history").glob("*.json"))
        assert len(records) == 1 and json.loads(records[0].read_text()) == previous
    else:
        with pytest.raises(ValueError, match="refuses"):
            module.promote_empty_release(args, {})
        assert json.loads((root / "release.json").read_text()) == previous
        assert not (root / "release-history").exists()
    assert calls[-1] == ("stop", "--timeout", "60", "postgres")
    assert not any("migrate" in command or "pib-runtime" in command for command in calls)
