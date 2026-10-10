"""Offline evidence corruption/leak checks. No credentials or network required."""

import shutil
import tempfile
import unittest
from pathlib import Path

from controls import ROOT
from verify_evidence import leak_scan, verify


class Integrity(unittest.TestCase):
    def test_committed_bundle(self):
        self.assertTrue(verify()["passed"])

    def clone(self, directory):
        root = Path(directory) / "bundle"
        shutil.copytree(
            ROOT,
            root,
            ignore=shutil.ignore_patterns(
                ".local", ".venv", "__pycache__", ".mypy_cache", ".ruff_cache"
            ),
        )
        return root

    def test_readable_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            root = self.clone(temp)
            p = root / "evidence/BRV-REST-web/response-readable.md"
            p.write_bytes(p.read_bytes() + b"tamper")
            with self.assertRaises(ValueError):
                verify(root)

    def test_response_tamper(self):
        with tempfile.TemporaryDirectory() as temp:
            root = self.clone(temp)
            p = root / "evidence/BRV-REST-llm-get/response.json"
            p.write_bytes(p.read_bytes() + b" ")
            with self.assertRaises(ValueError):
                verify(root)

    def test_missing_outcome(self):
        with tempfile.TemporaryDirectory() as temp:
            root = self.clone(temp)
            p = root / "evidence/budget-ledger.jsonl"
            p.write_bytes(b"\n".join(p.read_bytes().splitlines()[:-2]) + b"\n")
            with self.assertRaises(ValueError):
                verify(root)

    def test_secret_scan_known_value(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "fixture.txt").write_text("offline-fixture-secret", encoding="utf-8")
            with self.assertRaises(ValueError):
                leak_scan(root, "offline-fixture-secret")


if __name__ == "__main__":
    unittest.main()
