"""Linux-only offline operation controls; all state is synthetic and disposable."""

import json
import os
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag

from pib.bootstrap.cloud_state import archive, prepare, restore

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux permissions required")


def test_prepare_never_adopts_or_replaces_state(tmp_path: Path) -> None:
    root = tmp_path / "installation"
    root.mkdir()
    prepare(root, "owned-test")
    original = (root / "provider-key/master.key").read_bytes()
    values = (root / "deployment.env").read_text().splitlines()
    assert len({line.split("=", 1)[1] for line in values}) == 3
    with pytest.raises(ValueError):
        prepare(root, "owned-test")
    assert (root / "provider-key/master.key").read_bytes() == original


def test_authenticated_cold_restore_quarantines_and_rejects_bad_key(tmp_path: Path) -> None:
    root = tmp_path / "source"
    root.mkdir()
    prepare(root, "owned-test")
    (root / "knowledge-authority/authority.json").write_text(
        json.dumps({"epoch": "original", "status": "INITIALIZED"})
    )
    (root / "acceptance/unknown-charge.json").write_text('{"status":"UNKNOWN"}')
    key = tmp_path / "backup.key"
    key.write_bytes(os.urandom(32))
    key.chmod(0o600)
    backup = tmp_path / "cold.pib"
    archive(root, backup, key)
    destination = tmp_path / "restored"
    destination.mkdir()
    wrong = tmp_path / "wrong.key"
    wrong.write_bytes(os.urandom(32))
    wrong.chmod(0o600)
    with pytest.raises(InvalidTag):
        restore(backup, destination, wrong)
    assert not list(destination.iterdir())
    restore(backup, destination, key)
    assert (destination / "provider-key/master.key").read_bytes() == (
        root / "provider-key/master.key"
    ).read_bytes()
    assert (destination / "acceptance/unknown-charge.json").read_bytes() == (
        root / "acceptance/unknown-charge.json"
    ).read_bytes()
    assert (
        json.loads((destination / "knowledge-authority/authority.json").read_text())["status"]
        == "INVALIDATED"
    )
    assert (destination / "RESTORE-QUARANTINED").exists()
    with pytest.raises(ValueError):
        restore(backup, destination, key)
    corrupt = bytearray(backup.read_bytes())
    corrupt[len(corrupt) // 2] ^= 1
    backup.write_bytes(corrupt)
    other = tmp_path / "corrupt-destination"
    other.mkdir()
    with pytest.raises(InvalidTag):
        restore(backup, other, key)
    assert not list(other.iterdir())


def test_archive_rejects_symlinks_and_internal_destination(tmp_path: Path) -> None:
    root = tmp_path / "source"
    root.mkdir()
    key = tmp_path / "key"
    key.write_bytes(os.urandom(32))
    key.chmod(0o600)
    with pytest.raises(ValueError):
        archive(root, root / "backup", key)
    (root / "link").symlink_to(key)
    with pytest.raises(ValueError):
        archive(root, tmp_path / "backup", key)
