"""Offline Tavily documentation integrity and local Markdown link check."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    index = json.loads((ROOT / "sources/integrity.json").read_bytes())
    for name, checksum in index.items():
        path = ROOT / "sources" / name
        if (
            not path.resolve().is_relative_to(ROOT)
            or hashlib.sha256(path.read_bytes()).hexdigest() != checksum
        ):
            raise ValueError(f"source integrity: {name}")
    for path in ROOT.glob("*.md"):
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            if link.startswith(("https://", "http://", "#")):
                continue
            target = path.parent / link.split("#")[0]
            if not target.exists():
                raise ValueError(f"missing local link: {path.name}: {link}")
    operations = json.loads((ROOT / "sources/operations.json").read_bytes())
    assert len(operations) == 10
    print(f"Verified {len(index)} source snapshots, ten main operations and local links")


if __name__ == "__main__":
    main()
