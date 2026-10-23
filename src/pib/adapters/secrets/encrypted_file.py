"""Linux local DEV AES-256-GCM store. No automatic provisioning or corruption reset."""

import asyncio
import base64
import json
import os
import stat
import tempfile
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import SecretStr

from pib.application.provider_credentials import (
    CredentialStatus,
    SecretConflict,
    SecretUnavailable,
    validate_credential,
    validate_provider,
)


class EncryptedFileSecretStore:
    def __init__(self, directory: Path, key_file: Path) -> None:
        self.directory, self.key_file = directory, key_file

    @staticmethod
    def _check(info: os.stat_result, *, directory: bool = False) -> None:
        kind = stat.S_ISDIR if directory else stat.S_ISREG
        if (
            not kind(info.st_mode)
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != (0o700 if directory else 0o600)
            or (not directory and info.st_nlink != 1)
        ):
            raise SecretUnavailable()

    @classmethod
    def _read(cls, path: Path, limit: int) -> bytes:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, "rb") as stream:
            cls._check(os.fstat(stream.fileno()))
            data = stream.read(limit + 1)
        if len(data) > limit:
            raise SecretUnavailable()
        return data

    @contextmanager
    def _locked(self) -> Iterator[bytes]:
        import fcntl

        self._check(self.directory.lstat(), directory=True)
        if self.key_file.resolve().is_relative_to(self.directory.resolve()):
            raise SecretUnavailable()
        key = self._read(self.key_file, 32)
        if len(key) != 32:
            raise SecretUnavailable()
        fd = os.open(self.directory / ".lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            self._check(os.fstat(fd))
            deadline = time.monotonic() + 5
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise SecretUnavailable() from None
                    time.sleep(0.01)
            marker = self._read(self.directory / ".identity", 128)
            if (
                AESGCM(key).decrypt(marker[:12], marker[12:], b"pib-secret-store-v1")
                != b"pib-secret-store-v1"
            ):
                raise SecretUnavailable()
            yield key
        finally:
            os.close(fd)

    def _load(self, provider: str, key: bytes) -> tuple[SecretStr | None, CredentialStatus]:
        try:
            raw = self._read(self.directory / (provider + ".json"), 16384)
        except FileNotFoundError:
            return None, CredentialStatus()
        envelope = json.loads(raw)
        if (
            not isinstance(envelope, dict)
            or set(envelope) != {"version", "nonce", "ciphertext"}
            or type(envelope["version"]) is not int
            or envelope["version"] != 1
        ):
            raise SecretUnavailable()
        nonce = base64.b64decode(envelope["nonce"], validate=True)
        if len(nonce) != 12:
            raise SecretUnavailable()
        data = json.loads(
            AESGCM(key).decrypt(
                nonce,
                base64.b64decode(envelope["ciphertext"], validate=True),
                ("pib-provider-credential-v1:" + provider).encode("ascii"),
            )
        )
        if (
            not isinstance(data, dict)
            or set(data) != {"provider", "revision", "changed_at", "credential"}
            or data["provider"] != provider
            or not isinstance(data["revision"], str)
            or len(data["revision"]) != 32
            or any(c not in "0123456789abcdef" for c in data["revision"])
            or not isinstance(data["changed_at"], str)
            or datetime.fromisoformat(data["changed_at"]).tzinfo is None
        ):
            raise SecretUnavailable()
        value = data["credential"]
        if value is not None:
            validate_credential(value)
        return (
            SecretStr(value) if value is not None else None,
            CredentialStatus(value is not None, data["revision"], data["changed_at"]),
        )

    def _replace(
        self, provider: str, key: bytes, value: SecretStr | None, result: CredentialStatus
    ) -> None:
        body = json.dumps(
            {
                "provider": provider,
                "revision": result.revision,
                "changed_at": result.changed_at,
                "credential": value.get_secret_value() if value is not None else None,
            }
        ).encode("utf-8")
        nonce = os.urandom(12)
        ciphertext = AESGCM(key).encrypt(
            nonce, body, ("pib-provider-credential-v1:" + provider).encode("ascii")
        )
        envelope = json.dumps(
            {
                "version": 1,
                "nonce": base64.b64encode(nonce).decode("ascii"),
                "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
            }
        )
        fd, temporary = tempfile.mkstemp(prefix=".pending-", dir=self.directory)
        try:
            with os.fdopen(fd, "w", encoding="ascii", newline="\n") as stream:
                stream.write(envelope)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.directory / (provider + ".json"))
            directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            # Interrupted encrypted temp files are never read as canonical state.
            Path(temporary).unlink(missing_ok=True)

    def _operation(
        self,
        provider: str,
        action: Literal["get", "status", "put", "delete"],
        credential: SecretStr | None = None,
        expected: str = "0",
    ) -> tuple[SecretStr | None, CredentialStatus]:
        validate_provider(provider)
        try:
            with self._locked() as key:
                value, metadata = self._load(provider, key)
                if action in {"put", "delete"}:
                    if metadata.revision != expected:
                        raise SecretConflict()
                    if credential is not None:
                        validate_credential(credential.get_secret_value())
                    metadata = CredentialStatus(
                        credential is not None, uuid4().hex, datetime.now(UTC).isoformat()
                    )
                    self._replace(provider, key, credential, metadata)
                    value = credential
                return value, metadata
        except SecretConflict:
            raise
        except Exception:
            raise SecretUnavailable() from None

    async def get(self, provider: str) -> SecretStr | None:
        return (await asyncio.to_thread(self._operation, provider, "get"))[0]

    async def status(self, provider: str) -> CredentialStatus:
        return (await asyncio.to_thread(self._operation, provider, "status"))[1]

    async def put(
        self, provider: str, credential: SecretStr, *, expected_revision: str
    ) -> CredentialStatus:
        return (
            await asyncio.to_thread(self._operation, provider, "put", credential, expected_revision)
        )[1]

    async def delete(self, provider: str, *, expected_revision: str) -> CredentialStatus:
        return (
            await asyncio.to_thread(self._operation, provider, "delete", None, expected_revision)
        )[1]
