"""Offline checks of tracked Markdown links and credential patterns.

Run: python scripts/check_onboarding_readiness.py
Only reads the checked-out working tree. Prints paths and line numbers, never matched secrets.
Not a full Git-history scanner or provider-backed secret detector.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
SECRET = [
    (
        "private key material",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----"),
    ),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9_]{25,}")),
    ("AWS access key", re.compile(r"(?<![A-Za-z0-9])[A]KIA[0-9A-Z]{16}(?![A-Z0-9])")),
    ("OpenAI key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{24,}")),
]
EXEMPT_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".zip", ".gz", ".woff"}


def digest(content: str) -> str:
    return hashlib.sha256(content.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def tracked() -> list[Path]:
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [ROOT / x.decode("utf-8") for x in raw.split(b"\0") if x]


def archive_failures() -> list[str]:
    """Relocated links may change; all other historical wording must survive."""
    baseline = "fb6997d05934fbc5e693792931da6e60ecf40a44"
    failures = []
    for name in (
        "integrated-research-workbench-iteration0.md",
        "iteration0-complete-build-codex-handoff-v1.md",
        "research-workbench-checkpoint1.md",
    ):
        original = subprocess.check_output(
            ["git", "show", f"{baseline}:docs/implementation/{name}"], cwd=ROOT
        ).decode("utf-8")
        archived = (ROOT / "archive/implementation-handoffs" / name).read_text("utf-8")

        def relocate(match: re.Match[str]) -> str:
            return match.group(0).replace(match.group(1), "relocated target")

        if LINK.sub(relocate, original) != LINK.sub(relocate, archived):
            failures.append(f"archive/implementation-handoffs/{name}: historical body changed")
    return failures


def main() -> int:
    files = tracked()
    policy = json.loads((ROOT / "scripts/onboarding-scan-review.json").read_text("utf-8"))
    failures = archive_failures()
    checked_links = 0
    snapshot_links = 0
    reviewed_patterns = 0
    for file in files:
        if not file.is_file() or file.suffix.lower() in EXEMPT_SUFFIXES:
            continue
        rel = file.relative_to(ROOT)
        name = rel.as_posix()
        snapshot = policy["copied_document_links"].get(name)
        try:
            # Raw snapshots pin historical bytes, including line endings. Keep
            # legacy normalized snapshots and all credential checks unchanged.
            if snapshot and "raw_sha256" in snapshot:
                if hashlib.sha256(file.read_bytes()).hexdigest() != snapshot["raw_sha256"]:
                    failures.append(f"{rel}: copied document changed; review its links again")
                    snapshot = None
            content = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            if snapshot and "raw_sha256" in snapshot:
                failures.append(f"{rel}: raw copied document unreadable")
            continue
        if snapshot and "raw_sha256" not in snapshot and digest(content) != snapshot["sha256"]:
            failures.append(f"{rel}: copied document changed; review its links again")
            snapshot = None
        for index, line in enumerate(content.splitlines(), 1):
            for label, pattern in SECRET:
                for match in pattern.finditer(line):
                    reviewed = any(
                        entry["path"] == name
                        and entry["label"] == label
                        and entry["match_sha256"] == digest(match.group())
                        and entry["line_sha256"] == digest(line)
                        for entry in policy["non_secret_patterns"]
                    )
                    if reviewed:
                        reviewed_patterns += 1
                    else:
                        failures.append(f"{rel}:{index}: potential {label} (value suppressed)")
        if file.suffix.lower() != ".md":
            continue
        for match in LINK.finditer(content):
            raw_dest = match.group(1).strip()
            dest = (
                raw_dest[1:].split(">", 1)[0]
                if raw_dest.startswith("<")
                else raw_dest.split(" ", 1)[0]
            )
            if not dest or dest.startswith(("#", "https://", "http://", "mailto:", "data:")):
                continue
            dest = unquote(dest.split("#", 1)[0].split("?", 1)[0])
            path = (file.parent / dest).resolve()
            checked_links += 1
            if snapshot:
                snapshot_links += 1
            elif not path.is_relative_to(ROOT) or not path.exists():
                failures.append(f"{rel}: broken local link to {dest}")
    for msg in failures:
        print(msg)
    print(f"Checked {len(files)} tracked paths and {checked_links} relative Markdown links.")
    print(
        f"Reviewed: {reviewed_patterns} non-secret patterns; {snapshot_links} copied-source links."
    )
    print("Scope: tracked working-tree patterns only; not a privacy or Git-history clearance.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
