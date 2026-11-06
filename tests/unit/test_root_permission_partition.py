"""FAST must execute both native partitions and propagate isolated-root failure."""

import subprocess
import sys
from types import SimpleNamespace

import pytest

from scripts import verify
from scripts.verify_root_permissions import MODULES


@pytest.mark.parametrize("uid", [0, 1000])
def test_fast_keeps_every_root_module_in_exactly_one_required_partition(monkeypatch, uid):
    monkeypatch.setattr(verify, "os", SimpleNamespace(name="posix", geteuid=lambda: uid))
    monkeypatch.setattr(sys, "argv", ["verify.py", "fast", "--part", "python"])
    calls = []
    monkeypatch.setattr(verify, "execute", lambda *args, **kwargs: calls.append(args))
    verify.main()
    regular = next(call for call in calls if "pytest" in call)
    isolated = [call for call in calls if "scripts/verify_root_permissions.py" in call]
    assert len(isolated) == (1 if uid else 0)
    ignored = {regular[i + 1] for i, value in enumerate(regular) if value == "--ignore"}
    assert ignored == (set(MODULES) if uid else set())


def test_isolated_failure_cannot_be_hidden_by_fast_success(monkeypatch):
    monkeypatch.setattr(verify, "os", SimpleNamespace(name="posix", geteuid=lambda: 1000))
    monkeypatch.setattr(sys, "argv", ["verify.py", "fast", "--part", "python"])

    def execute(*args, **kwargs):
        if "scripts/verify_root_permissions.py" in args:
            raise subprocess.CalledProcessError(1, args)

    monkeypatch.setattr(verify, "execute", execute)
    with pytest.raises(subprocess.CalledProcessError):
        verify.main()
