"""Regression tests for frozen-byte and dated-scope separation."""

from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from verify import ATTRIBUTES_CAPTURE, MANIFEST, WORKFLOW, WORKFLOW_CAPTURE, verify_current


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

    def workflow_manifest(self) -> bytes:
        original = b"original historical workflow\n"
        archive = self.root / WORKFLOW_CAPTURE
        archive.parent.mkdir(parents=True)
        archive.write_bytes(original)
        active = self.root / WORKFLOW
        active.parent.mkdir(parents=True)
        active.write_bytes(b"active workflow delegates to reviewed replay\n")
        frozen = json.dumps({WORKFLOW: hashlib.sha256(original).hexdigest()}).encode()
        (self.root / MANIFEST).write_bytes(frozen)
        return frozen

    def test_active_workflow_can_evolve_while_original_bytes_are_verified(self) -> None:
        frozen = self.workflow_manifest()
        self.assertEqual(verify_current(self.root, frozen), 1)

    def test_modified_archived_workflow_is_rejected(self) -> None:
        frozen = self.workflow_manifest()
        (self.root / WORKFLOW_CAPTURE).write_bytes(b"tampered archive")
        with self.assertRaises(ValueError):
            verify_current(self.root, frozen)

    def attributes_manifest(self) -> bytes:
        original = b"original captured attributes\r\n"
        archive = self.root / ATTRIBUTES_CAPTURE
        archive.parent.mkdir(parents=True)
        archive.write_bytes(original)
        (self.root / ".gitattributes").write_bytes(b"current repository attributes\n")
        frozen = json.dumps({".gitattributes": hashlib.sha256(original).hexdigest()}).encode()
        (self.root / MANIFEST).write_bytes(frozen)
        return frozen

    def test_active_attributes_can_evolve_while_capture_remains_verified(self) -> None:
        frozen = self.attributes_manifest()
        self.assertEqual(verify_current(self.root, frozen), 1)

    def test_modified_captured_attributes_are_rejected(self) -> None:
        frozen = self.attributes_manifest()
        (self.root / ATTRIBUTES_CAPTURE).write_bytes(b"tampered attributes")
        with self.assertRaises(ValueError):
            verify_current(self.root, frozen)

    def test_missing_attributes_capture_cannot_fall_back_to_active_file(self) -> None:
        frozen = self.attributes_manifest()
        (self.root / ATTRIBUTES_CAPTURE).unlink()
        with self.assertRaises(ValueError):
            verify_current(self.root, frozen)


if __name__ == "__main__":
    unittest.main()
