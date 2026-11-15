"""Offline curator commands; never acquires sources or grants operational rights."""

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

from pydantic import ValidationError

from pib.adapters.model.local_model_lock import LocalModelLock
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.snapshots import (
    MAX_ASSET_BYTES,
    SnapshotDocument,
    SnapshotLibrary,
    SnapshotRelease,
    safe_file,
)


def write_exclusive(path: Path, body: bytes) -> None:
    if path.exists():
        if path.read_bytes() != body:
            raise ValueError("Immutable content collision")
        return
    with path.open("xb") as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def operate(args: argparse.Namespace) -> object:
    root = args.root
    if args.command in {"validate", "read", "list"} and args.release:
        library = SnapshotLibrary(root, args.release)
        library.validate()
        documents = library.release.documents
    else:
        documents = tuple(
            SnapshotDocument.model_validate_json(safe_file(root, f"drafts/{p.name}", 16000))
            for p in sorted((root / "drafts").glob("*.json"))
        )
    if args.command in {"read", "list"}:
        selected_documents = [
            d
            for d in documents
            if (not args.id or d.version_id == args.id)
            and (not args.query or args.query.casefold() in d.model_dump_json().casefold())
        ]
        return [d.model_dump(mode="json") for d in selected_documents]
    if args.command in {"create", "update"}:
        metadata = json.loads(args.metadata.read_bytes())
        if args.content:
            body = args.content.read_bytes()
            if len(body) > MAX_ASSET_BYTES or contains_obvious_secret_or_payment_data(
                body.decode("utf-8")
            ):
                raise ValueError("Content exceeds bounds or technical privacy screen")
            metadata.update(asset_sha256=hashlib.sha256(body).hexdigest(), size_bytes=len(body))
        document = SnapshotDocument.model_validate(metadata)
        path = root / "drafts" / f"{document.version_id}.json"
        if args.command == "update":
            for manifest in (root / "releases").glob("*.json"):
                release = SnapshotRelease.model_validate_json(manifest.read_bytes())
                if any(d.version_id == document.version_id for d in release.documents):
                    raise ValueError(
                        "Frozen version cannot be updated; create a superseding version"
                    )
            if not path.exists():
                raise ValueError("Draft does not exist")
        elif path.exists():
            raise ValueError("Draft already exists")
        if args.content:
            write_exclusive(root / "assets" / f"{document.asset_sha256}.txt", body)
        if args.command == "create":
            write_exclusive(path, encoded(document.model_dump(mode="json")))
        else:
            path.write_bytes(encoded(document.model_dump(mode="json")))
        return {"draft": document.version_id}
    if args.command == "delete":
        retiring = next((d for d in documents if d.version_id == args.id), None)
        if retiring is None:
            raise ValueError("Draft/version not found")
        retired = retiring.model_dump(mode="json")
        retired["status"] = "retired"
        (root / "drafts" / f"{retiring.version_id}.json").write_bytes(encoded(retired))
        return {
            "retired_from_future_releases": retiring.version_id,
            "notice": "Frozen history/rights unchanged; erasure needs reviewed remediation",
        }
    if args.command == "freeze":
        members = tuple(d for d in documents if d.version_id in args.ids)
        if len(members) != len(args.ids) or len(args.ids) != len(set(args.ids)):
            raise ValueError("Missing or duplicate draft selection")
        release = SnapshotRelease(documents=tuple(sorted(members, key=lambda d: d.version_id)))
        for d in release.documents:
            body = safe_file(root, f"assets/{d.asset_sha256}.txt", MAX_ASSET_BYTES)
            if len(body) != d.size_bytes or hashlib.sha256(body).hexdigest() != d.asset_sha256:
                raise ValueError("Asset differs from draft")
        write_exclusive(
            root / "releases" / f"{release.digest}.json", encoded(release.model_dump(mode="json"))
        )
        SnapshotLibrary(root, release.digest).validate()
        return {"release_sha256": release.digest, "notice": "Freeze grants no source authority"}
    if args.command == "activate-release":
        library = SnapshotLibrary(root, args.release)
        library.validate()
        active = root / "active.json"
        current = json.loads(active.read_bytes())["release_sha256"] if active.exists() else None
        if current == args.release:
            return {"release_sha256": current}
        if current != args.expected:
            raise ValueError("Active release changed; inspect before retrying")
        pending = root / "active.pending"
        # Existing pending file represents an interrupted operation; never auto-repair.
        with pending.open("xb") as stream:
            stream.write(encoded({"release_sha256": library.digest}))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, active)
        return {
            "release_sha256": library.digest,
            "notice": "Selection only; current source rights still required",
        }
    if args.command == "validate":
        library = (
            SnapshotLibrary.active(root)
            if not args.release
            else SnapshotLibrary(root, args.release)
        )
        library.validate()
        return {"valid": True, "release_sha256": library.digest}
    raise ValueError("Unknown operation")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument(
        "command",
        choices=[
            "create",
            "read",
            "update",
            "delete",
            "list",
            "validate",
            "freeze",
            "activate-release",
        ],
    )
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--content", type=Path)
    parser.add_argument("--id")
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--query")
    parser.add_argument("--release")
    parser.add_argument("--expected")
    args = parser.parse_args(argv)

    async def execute() -> object:
        if args.command in {"read", "list", "validate"}:
            return operate(args)
        args.root.mkdir(parents=True, exist_ok=True)
        for name in ("assets", "drafts", "releases"):
            (args.root / name).mkdir(exist_ok=True)
        async with LocalModelLock(
            args.root / ".snapshot-manager.lock", acquisition_timeout_seconds=2
        ):
            return operate(args)

    try:
        print(json.dumps(asyncio.run(execute()), ensure_ascii=False, indent=2))
        return 0
    except ValidationError as error:
        print(
            "Invalid snapshot metadata: "
            + ", ".join(".".join(map(str, e["loc"])) + ":" + e["type"] for e in error.errors())
        )
        return 1
    except (OSError, UnicodeError, TypeError, AttributeError) as error:
        print(f"Snapshot operation refused: {type(error).__name__}")
        return 1
    except ValueError as error:
        print(f"Snapshot operation refused: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
