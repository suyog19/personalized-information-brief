"""Actual frozen projection validation and corruption checks; no provider calls."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from verify_execution import verify


class ExecutionIntegrityTests(unittest.TestCase):
    def test_preserved_actual_projection(self) -> None:
        verify()

    def test_tampered_response_cannot_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(__file__).parent / "executed-20261012-v3"
            copy = Path(temporary) / "bundle"
            shutil.copytree(source, copy)
            response = copy / "request-response.json"
            response.write_bytes(
                response.read_bytes().replace(b'"http_status":403', b'"http_status":404')
            )
            with self.assertRaises(ValueError):
                verify(copy)

    def test_undocumented_capture_file_cannot_pass(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(__file__).parent / "executed-20261012-v3"
            copy = Path(temporary) / "bundle"
            shutil.copytree(source, copy)
            (copy / "extra.txt").write_text("synthetic unreviewed artifact")
            with self.assertRaises(ValueError):
                verify(copy)
