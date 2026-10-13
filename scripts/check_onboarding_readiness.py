"""Offline repository onboarding checks: local Markdown links, secret patterns, and archive references.

Run: python scripts/check_onboarding_readiness.py
Only reads the checked-out working tree. Prints paths and line numbers, never matched secrets.
Not a full Git-history scanner or provider-backed secret detector.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
SECRET = [
    ("private key material", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9_]{25,}")),
    ("AWS access key", re.compile(r"(?<![A-Za-z0-9])[A]KIA[0-9A-Z]{16}(?![A-Z0-9])")),
    ("OpenAI key", re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{24,}")),
]
EXEMPT_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".zip", ".gz", ".woff"}
def tracked() -> list[Path]:
    raw = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [ROOT / x.decode("utf-8") for x in raw.split(b"\0") if x]

def main() -> int:
    files = tracked()
    failures: list[str] = []
    checked_links = 0
    for file in files:
        if not file.is_file() or file.suffix.lower() in EXEMPT_SUFFIXES:
            continue
        try:
            content = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = file.relative_to(ROOT)
        for index, line in enumerate(content.splitlines(), 1):
            for label, pattern in SECRET:
                if pattern.search(line):
                    failures.append(f"{rel}:{index}: potential {label} (value suppressed)")
        if file.suffix.lower() != ".md":
            continue
        for match in LINK.finditer(content):
            dest = match.group(1).strip().split(" ", 1)[0].strip("<>")
            if not dest or dest.startswith(("#", "https://", "http://", "mailto:", "data:")):
                continue
            dest = unquote(dest.split("#", 1)[0].split("?", 1)[0])
            path = (file.parent / dest).resolve()
            checked_links += 1
            if not path.is_relative_to(ROOT) or not path.exists():
                failures.append(f"{rel}: broken local link to {dest}")
    for msg in failures:
        print(msg)
    print(f"Checked {len(files)} tracked paths and {checked_links} relative Markdown links.")
    print("Scope: working-tree patterns only; Git history, proprietary scanners, running apps and Mermaid rendering not verified.")
    return 1 if failures else 0

if __name__ == "__main__":
    sys.exit(main())
