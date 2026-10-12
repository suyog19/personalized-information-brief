"""Future capture safeguards using synthetic files/bytes only."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from capture_contract import checksum, response_capture, start_capture


class CaptureTests(unittest.TestCase):
    def test_exact_reviewed_sources_and_request_body_are_frozen(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "adapter.py"
            source.write_bytes(b"# synthetic reviewed source\n")
            digest = checksum(source.read_bytes())
            result = start_capture(
                root / "capture",
                b'{"synthetic":true}',
                {"adapter.py": source},
                {"adapter.py": digest},
            )
            self.assertEqual((root / "capture/adapter.py").read_bytes(), source.read_bytes())
            self.assertEqual(result["request_body_sha256"], checksum(b'{"synthetic":true}'))

    def test_drift_fails_before_snapshot_or_dispatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "adapter.py"
            source.write_bytes(b"changed source")
            with self.assertRaises(ValueError):
                start_capture(
                    root / "capture", b"", {"adapter.py": source}, {"adapter.py": "0" * 64}
                )
            self.assertFalse((root / "capture").exists())

    def test_unparseable_response_keeps_received_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = b"synthetic non-JSON backend error"
            response_capture(root, raw, 502, complete=True)
            observed = json.loads((root / "wire-response.json").read_bytes())
            self.assertEqual(observed["received_sha256"], checksum(raw))
            self.assertTrue(observed["complete_body"])
            self.assertFalse(observed["raw_bytes_retained"])

    def test_partial_prefix_is_not_called_full_wire_body(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            response_capture(root, b"bounded synthetic prefix", 200, complete=False)
            self.assertFalse(
                json.loads((root / "wire-response.json").read_bytes())["complete_body"]
            )

    def test_existing_capture_cannot_be_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            response_capture(root, b"synthetic first", 200, complete=True)
            with self.assertRaises(FileExistsError):
                response_capture(root, b"synthetic second", 200, complete=True)
