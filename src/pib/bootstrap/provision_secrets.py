"""Explicit empty-volume provisioning, outside the application. Never prints key bytes."""

import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def provision(directory: Path, key_directory: Path, *, uid: int = 10001) -> None:
    # Existing material is never repaired, regenerated, imported or overwritten.
    for root in (directory, key_directory):
        if root.is_symlink() or not root.is_dir() or any(root.iterdir()):
            raise ValueError("Provisioning requires two empty dedicated volumes")
    key = os.urandom(32)
    nonce = os.urandom(12)
    marker = nonce + AESGCM(key).encrypt(nonce, b"pib-secret-store-v1", b"pib-secret-store-v1")
    for root, name, content in (
        (key_directory, "master.key", key),
        (directory, ".identity", marker),
    ):
        os.chmod(root, 0o700)
        fd = os.open(root / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            os.fchown(stream.fileno(), uid, uid)
        os.chown(root, uid, uid)
        directory_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)


def main() -> None:
    try:
        provision(Path("/provider-credentials"), Path("/provider-key"))
    except Exception:
        raise SystemExit(
            "Credential provisioning incomplete. Preserve volumes for inspection."
        ) from None
    print("Empty credential store provisioned. No provider credential imported or dispatched.")


if __name__ == "__main__":
    main()
