"""Reproduce the reviewed T0 extracts offline; never acquire, grant rights or alter a release.

python -m scripts.verify_snapshot_t0 [--captured-originals PRIVATE_CAPTURE_DIRECTORY]
The optional directory also verifies complete HTTP payloads and blocked cricket archives.
"""

import argparse
import hashlib
import json
import zipfile
from datetime import datetime
from pathlib import Path

from pib.snapshots import SnapshotLibrary
from scripts.pib_snapshot import main as curate
from scripts.snapshot_t0_content import extract

ROOT = Path("evals/capstone-demo/t0")


def digest(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def verify(
    root: Path = ROOT,
    captured_originals: Path | None = None,
    manifest: str = "ingestion-manifest.json",
) -> dict[str, object]:
    ledger = json.loads((root / manifest).read_text(encoding="utf-8"))
    expected = {f"PY-{i:02}" for i in range(1, 7)} | {f"CR-{i:02}" for i in range(1, 7)}
    expected |= {"AI-01", "AI-02", "AI-03", "AI-04", "AI-05", "AI-07"}
    records = ledger["records"]
    if len(records) != 18 or {r["id"] for r in records} != expected:
        raise ValueError("Selected registry differs")
    library = SnapshotLibrary(root, ledger["release_sha256"])
    library.validate()
    admitted = {r["version_id"]: r for r in records if r["status"] == "PASS"}
    if {d.version_id for d in library.release.documents} != set(admitted):
        raise ValueError("Release does not match PASS membership")
    if ledger["admitted_count"] != len(admitted) or ledger["complete"] != (len(admitted) == 18):
        raise ValueError("Completion claim differs from membership")
    historical = ledger["version"] == "t0-ingestion-v1"
    if not historical and ledger.get("definition") != "initial-frozen-baseline-v2":
        raise ValueError("Unknown baseline definition")
    cutoff = datetime.fromisoformat(ledger["cutoff"].replace("Z", "+00:00")) if historical else None
    if not historical:
        previous = SnapshotLibrary(root, ledger["previous_release_sha256"])
        current = {d.version_id: d for d in library.release.documents}
        if any(current.get(d.version_id) != d for d in previous.release.documents):
            raise ValueError("Previously frozen member differs or is missing")
    for document in library.release.documents:
        record = admitted[document.version_id]
        source = (root / record["retained_source_path"]).read_bytes()
        notice = (root / record["licence_notice_path"]).read_bytes()
        if digest(source) != record["retained_source_sha256"]:
            raise ValueError("Retained original component differs")
        if digest(notice) != record["licence_notice_path_sha256"]:
            raise ValueError("Licence notice differs")
        extraction = record["extraction"]
        if extraction.get("match_id"):
            match = json.loads(source)
            if (
                match["meta"] != record["meta"]
                or match["info"]["dates"] != record["event_date"]
                or extraction["match_id"] != record["match_id"]
            ):
                raise ValueError("Match identity/revision/event provenance differs")
        content = extract(
            source.decode("utf-8"),
            extraction["method"],
            tuple(tuple(pair) for pair in extraction["ranges"]),
            extraction.get("match_id"),
        )
        body = (
            extraction["preface"]
            + content
            + "\nAttribution and licence\n"
            + extraction["attribution"]
            + "\n"
            + notice.decode("utf-8")
        ).encode("utf-8")
        if digest(body) != record["derived_sha256"] or body.decode() != library.text(document):
            raise ValueError("Derived text differs from reproducible extraction")
        if (
            document.captured_at is None
            or (
                cutoff is not None
                and (
                    document.published_at is None
                    or document.published_at > cutoff
                    or document.captured_at <= cutoff
                )
            )
            or document.asset_sha256 != record["derived_sha256"]
            or document.captured_at.isoformat() != record["acquisition"]["captured_at"]
        ):
            raise ValueError("Historical/capture provenance differs")
    if captured_originals:
        for record in records:
            if record.get("capture_filename"):
                if (
                    digest((captured_originals / record["capture_filename"]).read_bytes())
                    != record["original_sha256"]
                ):
                    raise ValueError("Original HTTP payload/match bytes differ")
            if record.get("capture_archive_filename"):
                if (
                    digest((captured_originals / record["capture_archive_filename"]).read_bytes())
                    != record["archive"]["sha256"]
                ):
                    raise ValueError("Original archive differs")
                if record.get("archive_member"):
                    with zipfile.ZipFile(
                        captured_originals / record["capture_archive_filename"]
                    ) as archive:
                        if (
                            digest(archive.read(record["archive_member"]))
                            != record["original_sha256"]
                        ):
                            raise ValueError("Original archive member differs")
    return {
        "valid": True,
        "release_sha256": library.digest,
        "admitted": len(admitted),
        "blocked": [r["id"] for r in records if r["status"] == "BLOCKED"],
        "complete": ledger["complete"],
        "original_payloads_checked": bool(captured_originals),
    }


def rebuild(destination: Path, root: Path = ROOT, manifest: str = "ingestion-manifest.json") -> str:
    """Delegate registration/freeze to the existing CLI in a genuinely new directory."""
    verified = verify(root, manifest=manifest)
    if destination.exists():
        raise ValueError("Reproduction destination must be new; existing libraries are preserved")
    library = SnapshotLibrary(root, str(verified["release_sha256"]))
    for document in library.release.documents:
        if curate(
            [
                "--root",
                str(destination),
                "create",
                "--metadata",
                str(root / "drafts" / f"{document.version_id}.json"),
                "--content",
                str(root / "assets" / f"{document.asset_sha256}.txt"),
            ]
        ):
            raise ValueError("CLI registration failed; preserve reproduction directory")
    if curate(
        [
            "--root",
            str(destination),
            "freeze",
            "--ids",
            *(d.version_id for d in library.release.documents),
        ]
    ):
        raise ValueError("CLI freeze failed; preserve reproduction directory")
    reproduced = SnapshotLibrary(destination, library.digest)
    reproduced.validate()
    return reproduced.digest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--captured-originals", type=Path)
    parser.add_argument("--manifest", default="ingestion-manifest.json")
    parser.add_argument(
        "--rebuild", type=Path, help="New output directory; existing CLI create/freeze"
    )
    args = parser.parse_args()
    print(json.dumps(verify(args.root, args.captured_originals, args.manifest), indent=2))
    if args.rebuild:
        print(
            json.dumps(
                {"reproduced_release_sha256": rebuild(args.rebuild, args.root, args.manifest)}
            )
        )
