"""Offline Linux operator primitives; never used by application startup.

Backups require an already stopped installation. Restore only targets a fresh
directory and invalidates knowledge authority; it never certifies reconciliation.
"""

import argparse
import json
import os
import stat
import tarfile
import tempfile
from pathlib import Path
from uuid import uuid4

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from pib.bootstrap.provision_secrets import provision

DIRECTORIES = (
    "postgres",
    "dapr-scheduler",
    "provider-credentials",
    "provider-key",
    "knowledge-authority",
    "acceptance",
    "research",
    "caddy/data",
    "caddy/config",
)
MAGIC = b"PIB-COLD-BACKUP-v1\x00"


def prepare(root: Path, installation: str) -> None:
    if not installation or any(
        c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in installation
    ):
        raise ValueError("Use a lowercase installation identifier")
    if root.is_symlink() or not root.is_dir() or any(root.iterdir()):
        raise ValueError("First provisioning requires an empty dedicated filesystem")
    root.chmod(0o700)
    for name in DIRECTORIES:
        (root / name).mkdir(parents=True, exist_ok=True, mode=0o700)
    provision(root / "provider-credentials", root / "provider-key")
    for name in ("knowledge-authority", "acceptance", "research"):
        os.chown(root / name, 10001, 10001)
    marker = {"schema_version": 1, "environment": "pib-dev", "installation_id": installation}
    (root / "installation.json").write_text(json.dumps(marker), encoding="utf-8")
    # Hex avoids URL/libpq/environment quoting ambiguity. All three are distinct.
    passwords = [os.urandom(32).hex() for _ in range(3)]
    with (root / "deployment.env").open("x", encoding="ascii") as stream:
        os.fchmod(stream.fileno(), 0o600)
        for name, value in zip(("POSTGRES", "APP", "DAPR"), passwords, strict=True):
            stream.write(f"PIB_DEV_{name}_PASSWORD={value}\n")


def backup_key(path: Path) -> bytes:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600:
        raise ValueError("Backup key must be a protected regular file (0600)")
    key = path.read_bytes()
    if len(key) != 32:
        raise ValueError("Backup key must contain exactly 32 random bytes")
    return key


def archive(root: Path, output: Path, key_file: Path) -> None:
    root = root.resolve(strict=True)
    if output.resolve().is_relative_to(root) or key_file.resolve().is_relative_to(root):
        raise ValueError("Backup and independent backup key must be outside the installation")
    key = backup_key(key_file)
    nonce = os.urandom(12)
    encryptor = Cipher(algorithms.AES(key), modes.GCM(nonce)).encryptor()
    encryptor.authenticate_additional_data(MAGIC)
    # Private temporary storage must itself be on encrypted operator storage.
    with tempfile.TemporaryFile(dir=root) as plain:
        with tarfile.open(fileobj=plain, mode="w") as tar:
            for item in sorted(root.rglob("*")):
                if (
                    item.is_symlink()
                    or not (item.is_dir() or item.is_file())
                    or (item.is_file() and item.stat().st_nlink != 1)
                ):
                    raise ValueError("Special files and symlinks are not valid installation state")
                tar.add(item, arcname=str(item.relative_to(root)), recursive=False)
        plain.seek(0)
        with output.open("xb") as target:
            os.fchmod(target.fileno(), 0o600)
            target.write(MAGIC + nonce)
            while chunk := plain.read(1024 * 1024):
                target.write(encryptor.update(chunk))
            target.write(encryptor.finalize())
            target.write(encryptor.tag)
            target.flush()
            os.fsync(target.fileno())


def restore(source: Path, root: Path, key_file: Path) -> None:
    if root.is_symlink() or not root.is_dir() or any(root.iterdir()):
        raise ValueError("Restore requires a fresh empty isolated directory")
    key = backup_key(key_file)
    with source.open("rb") as encrypted, tempfile.TemporaryFile(dir=root) as plain:
        if encrypted.read(len(MAGIC)) != MAGIC:
            raise ValueError("Unknown backup format")
        nonce = encrypted.read(12)
        remaining = source.stat().st_size - len(MAGIC) - 12 - 16
        if remaining <= 0:
            raise ValueError("Truncated backup")
        encrypted.seek(-16, 2)
        tag = encrypted.read(16)
        encrypted.seek(len(MAGIC) + 12)
        decryptor = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
        decryptor.authenticate_additional_data(MAGIC)
        while remaining:
            chunk = encrypted.read(min(1024 * 1024, remaining))
            if not chunk:
                raise ValueError("Truncated backup")
            remaining -= len(chunk)
            plain.write(decryptor.update(chunk))
        plain.write(decryptor.finalize())  # Authenticate before extracting anything.
        plain.seek(0)
        with tarfile.open(fileobj=plain) as tar:
            members = tar.getmembers()
            for member in members:
                destination = root / member.name
                if (
                    not destination.resolve().is_relative_to(root.resolve())
                    or not (member.isdir() or member.isfile())
                    or member.name == "RESTORE-QUARANTINED"
                ):
                    raise ValueError("Unsafe backup member")
            root.chmod(0o700)
            with (root / "RESTORE-QUARANTINED").open("x") as marker:
                marker.write(
                    "Independent reconciliation required; "
                    "do not start serving or workflow workers.\n"
                )
                marker.flush()
                os.fsync(marker.fileno())
            directory_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
            tar.extractall(root, members=members, filter="data")
            # Restore ownership only after every member/path has been validated.
            for member in members:
                os.chown(root / member.name, member.uid, member.gid)
        authority = root / "knowledge-authority/authority.json"
        if authority.exists():
            body = json.loads(authority.read_text())
            body.update(status="INVALIDATED", epoch="invalidated:" + uuid4().hex)
            authority.write_text(json.dumps(body), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "backup", "restore"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--installation")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--key", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.root, args.installation or "")
    elif args.archive is None or args.key is None:
        parser.error("--archive and --key are required for backup/restore")
    elif args.command == "backup":
        archive(args.root, args.archive, args.key)
    else:
        restore(args.archive, args.root, args.key)


if __name__ == "__main__":
    main()
