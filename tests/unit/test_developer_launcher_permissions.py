"""Linux execution of the exact accounting probe as UID/GID 10001, no providers."""

import os
import subprocess
import sys

import pytest

import dev

pytestmark = pytest.mark.skipif(
    os.name != "posix" or os.geteuid() != 0,
    reason="Isolated root Linux container required to switch UID/GID",
)


@pytest.mark.parametrize(
    "blocked", [None, "config", "ledger", "directory", "lock", "pending", "sticky"]
)
def test_accounting_permissions_as_runtime_identity(tmp_path, monkeypatch, blocked):
    # pytest parent paths must be traversable by the container runtime identity.
    for parent in (tmp_path.parent.parent, tmp_path.parent, tmp_path):
        parent.chmod(0o755)
    config, ledger = tmp_path / "binding.json", tmp_path / "ledger.json"
    config.write_text("{}")
    config.chmod(0o640)
    os.chown(config, 0, 10001)
    ledger.write_text("{}")
    os.chown(ledger, 10001, 10001)
    ledger.chmod(0o600)
    os.chown(tmp_path, 10001, 10001)
    tmp_path.chmod(0o700)
    if blocked == "config":
        config.chmod(0o600)
    elif blocked == "ledger":
        os.chown(ledger, 0, 0)
    elif blocked == "directory":
        tmp_path.chmod(0o500)
    elif blocked == "sticky":
        os.chown(tmp_path, 0, 0)
        tmp_path.chmod(0o1777)
        os.chown(ledger, 0, 10001)
        ledger.chmod(0o660)
    elif blocked in {"lock", "pending"}:
        sibling = ledger.with_suffix(".dispatch.lock" if blocked == "lock" else ".pending")
        sibling.write_text("existing")
        sibling.chmod(0o600)

    def compose(state, *args, **kwargs):
        assert args[:7] == (
            "run",
            "--rm",
            "--no-deps",
            "--user",
            "10001:10001",
            "--entrypoint",
            "python",
        )
        result = subprocess.run(
            [sys.executable, "-c", args[-1]],
            user=10001,
            group=10001,
            extra_groups=[],
            capture_output=True,
            env={
                "PIB_LOCAL_CONVERSATION_CONFIG": str(config),
                "PIB_LOCAL_ACCEPTANCE_LEDGER": str(ledger),
            },
        )
        if result.returncode:
            raise dev.Rejected("probe failed")

    monkeypatch.setattr(dev, "compose", compose)
    if blocked:
        with pytest.raises(dev.Rejected, match="UID/GID 10001"):
            dev.check_live_access({})
    else:
        dev.check_live_access({})
    assert ledger.read_text() == config.read_text() == "{}"
    assert not list(tmp_path.glob(".pib-access-*"))
