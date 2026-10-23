"""Real encryption, Linux permission/atomicity/process boundaries; no external requests."""

import asyncio
import json
import multiprocessing
import os
from pathlib import Path

import pytest
from pydantic import SecretStr

from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.application.provider_credentials import SecretConflict, SecretUnavailable
from pib.bootstrap.provision_secrets import provision

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux DEV filesystem contract")
SYNTHETIC = "synthetic-provider-credential-DO-NOT-USE"


@pytest.fixture
def store(tmp_path):
    directory, key = tmp_path / "data", tmp_path / "key"
    directory.mkdir()
    key.mkdir()
    provision(directory, key, uid=os.geteuid())
    return EncryptedFileSecretStore(directory, key / "master.key")


def put(store, revision="0", value=SYNTHETIC, provider="openai"):
    return asyncio.run(store.put(provider, SecretStr(value), expected_revision=revision))


def test_encryption_restart_nonce_tombstone_and_permissions(store):
    first = put(store)
    before = (store.directory / "openai.json").read_bytes()
    second = put(store, first.revision)
    after = (store.directory / "openai.json").read_bytes()
    assert before != after
    assert json.loads(before)["nonce"] != json.loads(after)["nonce"]
    restarted = EncryptedFileSecretStore(store.directory, store.key_file)
    assert asyncio.run(restarted.get("openai")).get_secret_value() == SYNTHETIC
    assert asyncio.run(restarted.status("openai")) == second
    for file in store.directory.iterdir():
        assert SYNTHETIC.encode() not in file.read_bytes()
        assert file.stat().st_mode & 0o777 == 0o600
    deleted = asyncio.run(store.delete("openai", expected_revision=second.revision))
    assert not deleted.configured and deleted.revision not in {"0", first.revision, second.revision}
    assert asyncio.run(restarted.get("openai")) is None
    with pytest.raises(SecretConflict):
        put(store)


@pytest.mark.parametrize(
    "damage",
    [
        "wrong_key",
        "tamper",
        "schema",
        "provider",
        "key_missing",
        "key_short",
        "directory_missing",
        "permissions",
        "symlink",
    ],
)
def test_fail_closed_and_never_overwrite_corrupt_state(store, damage):
    first = put(store)
    path = store.directory / "openai.json"
    if damage == "wrong_key":
        store.key_file.write_bytes(os.urandom(32))
    elif damage == "tamper":
        data = json.loads(path.read_text())
        data["ciphertext"] = ("B" if data["ciphertext"][0] == "A" else "A") + data["ciphertext"][1:]
        path.write_text(json.dumps(data))
    elif damage == "schema":
        data = json.loads(path.read_text())
        data["version"] = 2
        path.write_text(json.dumps(data))
    elif damage == "provider":
        other = store.directory / "tavily.json"
        other.write_bytes(path.read_bytes())
        other.chmod(0o600)
    elif damage == "key_missing":
        store.key_file.unlink()
    elif damage == "key_short":
        store.key_file.write_bytes(b"short")
    elif damage == "directory_missing":
        store.directory = store.directory / "missing"
    elif damage == "permissions":
        path.chmod(0o644)
    elif damage == "symlink":
        path.rename(path.with_suffix(".original"))
        path.symlink_to(path.with_suffix(".original"))
    target = "tavily" if damage == "provider" else "openai"
    original = path.read_bytes()
    for action in (
        store.get(target),
        store.status(target),
        store.put(target, SecretStr("replacement"), expected_revision=first.revision),
    ):
        with pytest.raises(SecretUnavailable) as error:
            asyncio.run(action)
        assert SYNTHETIC not in str(error.value)
    assert path.read_bytes() == original
    if damage == "wrong_key":
        with pytest.raises(SecretUnavailable):
            put(store, provider="brave")  # absent provider cannot create a mixed-key store


def test_interrupted_replace_preserves_old_and_ignores_orphan_temp(store, monkeypatch):
    first = put(store)
    path = store.directory / "openai.json"
    original = path.read_bytes()

    def fail(*args):
        raise OSError("synthetic interrupted replace")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(SecretUnavailable):
        put(store, first.revision, "replacement")
    assert path.read_bytes() == original
    assert not list(store.directory.glob(".pending-*"))
    (store.directory / ".pending-crashed-process").write_bytes(b"encrypted-orphan")
    assert asyncio.run(store.get("openai")).get_secret_value() == SYNTHETIC


def test_failure_after_replace_reports_unknown_and_status_recovers(store, monkeypatch):
    first = put(store)
    real = os.fsync
    count = 0

    def fail_directory(fd):
        nonlocal count
        count += 1
        if count == 2:
            raise OSError("synthetic directory fsync failure")
        real(fd)

    monkeypatch.setattr(os, "fsync", fail_directory)
    with pytest.raises(SecretUnavailable):
        put(store, first.revision, "replacement")
    assert asyncio.run(store.get("openai")).get_secret_value() == "replacement"
    assert asyncio.run(store.status("openai")).revision != first.revision


def process_put(directory, key_file, revision, queue):
    try:
        put(EncryptedFileSecretStore(Path(directory), Path(key_file)), revision)
        queue.put("completed")
    except SecretConflict:
        queue.put("conflict")


def test_multiple_processes_cas_serialize_on_stable_lock(store):
    first = put(store)
    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue()
    processes = [
        ctx.Process(
            target=process_put,
            args=(str(store.directory), str(store.key_file), first.revision, queue),
        )
        for _ in range(4)
    ]
    for p in processes:
        p.start()
    for p in processes:
        p.join(15)
        assert p.exitcode == 0
    outcomes = [queue.get(timeout=2) for _ in processes]
    assert outcomes.count("completed") == 1 and outcomes.count("conflict") == 3


def test_provisioning_never_resets_existing_store_or_key(store):
    original = store.key_file.read_bytes()
    with pytest.raises(ValueError):
        provision(store.directory, store.key_file.parent, uid=os.geteuid())
    assert original == store.key_file.read_bytes()


@pytest.mark.parametrize("damage", ["missing", "tamper"])
def test_store_identity_is_required_even_for_empty_provider(store, damage):
    marker = store.directory / ".identity"
    if damage == "missing":
        marker.unlink()
    else:
        data = marker.read_bytes()
        marker.write_bytes(bytes([data[0] ^ 1]) + data[1:])
    with pytest.raises(SecretUnavailable):
        asyncio.run(store.status("brave"))
    with pytest.raises(SecretUnavailable):
        put(store, provider="brave")
    assert not (store.directory / "brave.json").exists()
