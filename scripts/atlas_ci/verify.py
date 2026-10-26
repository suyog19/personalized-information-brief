"""Verify frozen evidence now, and replay dated scope assertions at their dated commit.

No provider calls. Original verifier/manifest remain; original workflow is archived.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAPTURE_COMMIT = "6a440cbcfb013819e1ab09aae9bcac97c3afcaef"
MANIFEST = "docs/research/search-provider-atlas/closure-20261010/integrity.json"
VERIFIER = "docs/research/search-provider-atlas/closure-20261010/verify_closure.py"
WORKFLOW = ".github/workflows/atlas-closure-checks.yml"
WORKFLOW_CAPTURE = ".github/atlas-history/atlas-closure-checks-20261010.yml.snapshot"
ATTRIBUTES_CAPTURE = ".github/atlas-history/gitattributes-20261010.snapshot"


def git(root: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)


def verify_current(root: Path, frozen_manifest: bytes) -> int:
    """The immutable commit, not a changeable working-tree manifest, supplies hashes."""
    if (root / MANIFEST).read_bytes() != frozen_manifest:
        raise ValueError("historical manifest bytes changed")
    manifest = json.loads(frozen_manifest)
    for name, expected in manifest.items():
        # Active repository attributes evolve just like the active workflow.
        # Verify their original capture against the immutable manifest, not a
        # rehashed current policy or a weakened frozen-evidence comparison.
        preserved_name = {
            WORKFLOW: WORKFLOW_CAPTURE,
            ".gitattributes": ATTRIBUTES_CAPTURE,
        }.get(name, name)
        path = (root / preserved_name).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            raise ValueError(f"missing/escaping historical artifact: {name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f"historical artifact bytes changed: {name}")
    return len(manifest)


def replay(root: Path) -> None:
    # Git metadata stays connected to the parent object store, so the original
    # verifier can perform its exact original BASE-to-capture add-only assertion.
    with tempfile.TemporaryDirectory(prefix="atlas-scope-replay-") as temporary:
        parent = Path(temporary).resolve()
        snapshot = parent / "capture"
        if snapshot.parent != parent or snapshot.exists():
            raise ValueError("replay target must be a fresh owned temporary directory")
        git(root, "worktree", "add", "--detach", str(snapshot), CAPTURE_COMMIT)
        try:
            subprocess.run(
                [sys.executable, "-I", str(snapshot / VERIFIER)], cwd=snapshot, check=True
            )
        finally:
            # Only the exact worktree created above is removable. Never remove a
            # user checkout or a caller-provided path; no recursive shell deletion.
            if snapshot.resolve().parent != parent:
                raise ValueError("replay cleanup escaped owned temporary parent")
            git(root, "worktree", "remove", "--force", str(snapshot))


def main() -> None:
    frozen = git(ROOT, "show", f"{CAPTURE_COMMIT}:{MANIFEST}")
    count = verify_current(ROOT, frozen)
    replay(ROOT)
    print(f"PASS: {count} preserved immutable artifacts; original scope replay at {CAPTURE_COMMIT}")


if __name__ == "__main__":
    main()
