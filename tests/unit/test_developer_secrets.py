"""Real Linux provisioning/reuse/fail-closed checks, confined to temporary directories."""

import asyncio
import os

import pytest

from pib.adapters.secrets.encrypted_file import EncryptedFileSecretStore
from pib.application.provider_credentials import SecretUnavailable
from pib.bootstrap import developer_secrets
from pib.bootstrap.provision_secrets import provision

pytestmark = pytest.mark.skipif(os.name != "posix", reason="Linux container filesystem contract")


@pytest.fixture
def storage(tmp_path, monkeypatch):
    data, key = tmp_path / "data", tmp_path / "key"
    data.mkdir()
    key.mkdir()
    provision(data, key, uid=os.geteuid())
    store = EncryptedFileSecretStore(data, key / "master.key")
    monkeypatch.setattr(developer_secrets, "EncryptedFileSecretStore", lambda *args: store)
    return data, key, store


def test_verification_reuses_key_and_store(storage):
    data, key, _ = storage
    original = (key / "master.key").read_bytes(), (data / ".identity").read_bytes()
    asyncio.run(developer_secrets.verify())
    asyncio.run(developer_secrets.verify())
    assert original == ((key / "master.key").read_bytes(), (data / ".identity").read_bytes())
    with pytest.raises(ValueError, match="empty dedicated"):
        provision(data, key, uid=os.geteuid())


@pytest.mark.parametrize(
    "failure", ["missing-key", "wrong-key", "short-key", "bad-marker", "bad-record", "permissions"]
)
def test_damaged_storage_never_provisions_or_repairs(storage, failure, capsys, monkeypatch):
    data, key, _ = storage
    key_file = key / "master.key"
    if failure == "missing-key":
        key_file.unlink()
    elif failure == "wrong-key":
        key_file.write_bytes(os.urandom(32))
    elif failure == "short-key":
        key_file.write_bytes(b"short")
    elif failure == "bad-marker":
        (data / ".identity").write_bytes(b"corrupted")
    elif failure == "bad-record":
        (data / "openai.json").write_bytes(b"not an encrypted record")
        (data / "openai.json").chmod(0o600)
    else:
        key_file.chmod(0o644)
    before = key_file.read_bytes() if key_file.exists() else None
    with pytest.raises(SecretUnavailable):
        asyncio.run(developer_secrets.verify())
    with pytest.raises(SystemExit, match="no replacement"):
        developer_secrets.main()
    from pib.bootstrap import developer_runtime, runtime_server

    for name, value in {
        "PIB_DEV_LAUNCHER": "1",
        "PIB_DEV_AUTH": "synthetic",
        "PIB_DEV_PROVIDERS": "simulated",
        "PIB_DEPLOYMENT_ENVIRONMENT": "DEV",
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(
        runtime_server, "main", lambda **kwargs: pytest.fail("Server must not start")
    )
    with pytest.raises(SystemExit, match="no replacement"):
        developer_runtime.main()
    assert (key_file.read_bytes() if key_file.exists() else None) == before
    assert capsys.readouterr().out == ""
