"""Read-only host preflight for a *previously provisioned* pib-dev EBS installation.

No mounts, volumes, secrets, database or AWS resources are created/repaired.
This is an operator safety gate, not a backup-restore acceptance test.
"""

import argparse
import json
import os
import stat
from pathlib import Path

ENVIRONMENT = "pib-dev"
DIRS = (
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


def preflight(
    data_root: Path,
    installation_id: str,
    *,
    require_mount: bool = True,
    min_available_bytes: int = 2 * 1024**3,
) -> None:
    """Reject wrong/missing state without even attempting to reconstruct it."""
    if (data_root / "RESTORE-QUARANTINED").exists():
        raise ValueError(
            "Restored installation remains quarantined; independent reconciliation required"
        )
    if not data_root.is_absolute() or data_root.is_symlink() or not data_root.is_dir():
        raise ValueError("Encrypted data root must be an existing absolute directory")
    if require_mount and not os.path.ismount(data_root):
        raise ValueError("Data root must be the verified encrypted EBS mountpoint")
    if not installation_id or len(installation_id) > 128:
        raise ValueError("Retained installation identity required")
    marker = data_root / "installation.json"
    if marker.is_symlink() or not marker.is_file():
        raise ValueError("Missing private installation identity; no adoption or reset")
    if marker.stat().st_size > 4096:
        raise ValueError("Unexpected installation marker")
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError):
        raise ValueError("Invalid private installation identity") from None
    if (
        not isinstance(data, dict)
        or data.get("schema_version") != 1
        or data.get("environment") != ENVIRONMENT
        or data.get("installation_id") != installation_id
    ):
        raise ValueError("Mismatched private installation identity")
    for name in DIRS:
        candidate = data_root
        for component in Path(name).parts:
            candidate = candidate / component
            if candidate.is_symlink() or not candidate.is_dir():
                raise ValueError(f"Missing or unsafe retained {name} directory")
    for name in (
        "provider-credentials/.identity",
        "provider-key/master.key",
        "postgres/PG_VERSION",
        "dapr-scheduler/.pib-scheduler-initialized",
    ):
        candidate = data_root / name
        if candidate.is_symlink() or not candidate.is_file() or candidate.stat().st_size == 0:
            raise ValueError(f"Missing retained {name}; no automatic reinitialization")
    if (data_root / "postgres/PG_VERSION").read_text().strip() != "17":
        raise ValueError("PostgreSQL major version mismatch")
    scheduler = data_root / "dapr-scheduler/default-dapr-scheduler-server-0/dapr-0.1/member"
    if not (scheduler / "snap/db").is_file() or not any((scheduler / "wal").glob("*.wal")):
        raise ValueError("Missing retained scheduler database/WAL; no reinitialization")
    key = data_root / "provider-key/master.key"
    if stat.S_IMODE(key.stat().st_mode) & 0o077:
        raise ValueError("Provider encryption key permissions are too broad")
    fs = os.statvfs(data_root)
    if fs.f_bavail * fs.f_frsize < min_available_bytes:
        raise ValueError("Insufficient free persistent storage")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", required=True, type=Path)
    parser.add_argument("--installation-id", required=True)
    args = parser.parse_args()
    try:
        preflight(args.data_root, args.installation_id)
    except ValueError as error:
        parser.exit(1, f"pib-dev PRECHECK BLOCKED: {error}\n")
    print("pib-dev retained EBS identity, key presence, and storage precheck PASSED")


if __name__ == "__main__":
    main()
