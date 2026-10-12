"""Regression tests for frozen-byte and dated-scope separation."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from verify import MANIFEST, verify_current


class IntegrityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.artifact = self.root / "evidence.txt"
        self.artifact.write_bytes(b"frozen evidence\r\n")
        self.manifest = json.dumps(
            {"evidence.txt": hashlib.sha256(self.artifact.read_bytes()).hexdigest()}
        ).encode()
        target = self.root / MANIFEST
        target.parent.mkdir(parents=True)
        target.write_bytes(self.manifest)

    def test_current_frozen_bytes_pass(self) -> None:
        self.assertEqual(verify_current(self.root, self.manifest), 1)

    def test_later_provider_files_do_not_rewrite_dated_scope(self) -> None:
        (self.root / "later-provider.txt").write_bytes(b"new legitimate evidence")
        self.assertEqual(verify_current(self.root, self.manifest), 1)

    def test_modified_artifact_rejected(self) -> None:
        self.artifact.write_bytes(b"tampered")
        with self.assertRaises(ValueError):
            verify_current(self.root, self.manifest)

    def test_rehashing_working_manifest_cannot_mask_tampering(self) -> None:
        self.artifact.write_bytes(b"tampered")
        replacement = json.dumps({"evidence.txt": hashlib.sha256(b"tampered").hexdigest()}).encode()
        (self.root / MANIFEST).write_bytes(replacement)
        with self.assertRaises(ValueError):
            verify_current(self.root, self.manifest)

    def test_line_ending_change_rejected(self) -> None:
        self.artifact.write_bytes(b"frozen evidence\n")
        with self.assertRaises(ValueError):
            verify_current(self.root, self.manifest)

    def test_missing_artifact_rejected(self) -> None:
        self.artifact.unlink()
        with self.assertRaises(ValueError):
            verify_current(self.root, self.manifest)

    def test_path_escape_rejected(self) -> None:
        malicious = json.dumps({"../escape.txt": "0" * 64}).encode()
        (self.root / MANIFEST).write_bytes(malicious)
        with self.assertRaises(ValueError):
            verify_current(self.root, malicious)


if __name__ == "__main__":
    unittest.main()
