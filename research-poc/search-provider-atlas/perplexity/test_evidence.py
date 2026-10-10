"""Offline integrity tests of executed artifacts; never send requests."""

import shutil
import tempfile
import unittest
from pathlib import Path

from controls import ROOT
from verify_evidence import verify


class Evidence(unittest.TestCase):
    def test_complete_bundles(self):
        self.assertEqual(verify()["retained_usd"], "0.064")

    def test_readable_tamper_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("schemas", "evidence", "execution-source"):
                shutil.copytree(ROOT / name, root / name)
            shutil.copy(ROOT / "artifact-index.json", root / "artifact-index.json")
            path = root / "evidence/PPL-REST-standard/response-readable.md"
            path.write_bytes(path.read_bytes() + b"tampered")
            with self.assertRaises(ValueError):
                verify(root)

    def test_missing_bundle_detected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("schemas", "evidence", "execution-source"):
                shutil.copytree(ROOT / name, root / name)
            shutil.copy(ROOT / "artifact-index.json", root / "artifact-index.json")
            (root / "evidence/PPL-REST-standard/manifest.json").unlink()
            with self.assertRaises(FileNotFoundError):
                verify(root)


if __name__ == "__main__":
    unittest.main()
