"""Deterministic safety tests; not semantic/provider quality evidence."""
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from pilot import Ledger, Pilot, sha


class Controls(unittest.TestCase):
    def test_cap_and_ambiguous_fence(self):
        with tempfile.TemporaryDirectory() as tmp, Ledger(Path(tmp)) as ledger:
            ledger.reserve("first", Decimal("0.43"), "hash")
            with self.assertRaisesRegex(ValueError, "unresolved"):
                ledger.reserve("second", Decimal("0.43"), "hash")
            ledger.reconcile("first", Decimal("0.01"), {}, "test")
            with self.assertRaisesRegex(ValueError, "replay"):
                ledger.reserve("first", Decimal("0.43"), "hash")
            with self.assertRaisesRegex(ValueError, "budget"):
                ledger.reserve("too-big", Decimal("5"), "hash", "comparison")
            ledger.reserve("second", Decimal("0.43"), "hash")
            self.assertEqual(ledger.exposure(), Decimal("0.44"))

    def test_lock_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            with Ledger(Path(tmp)) as ledger:
                with self.assertRaises(FileExistsError):
                    with Ledger(Path(tmp)):
                        pass
                ledger.reserve("op", Decimal("0.01"), "hash")
                ledger.path.write_bytes(ledger.path.read_bytes().replace(b"0.01", b"0.02"))
                with self.assertRaisesRegex(ValueError, "integrity"):
                    ledger.rows()

    def test_torn_write_and_usage_breach(self):
        with tempfile.TemporaryDirectory() as tmp, Ledger(Path(tmp)) as ledger:
            ledger.reserve("op", Decimal("0.01"), "hash")
            with self.assertRaisesRegex(ValueError, "breached"):
                ledger.reconcile("op", Decimal("0.02"), {}, "test")
            ledger.path.write_bytes(ledger.path.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError, "torn"):
                ledger.rows()

    def test_reservation_precedes_network_and_failure_retains_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with patch("pilot.ROOT", directory), Ledger(directory / "state") as ledger:
                pilot = Pilot(ledger, "SYNTHETIC", "smoke")
                def failed(*_):
                    self.assertEqual(ledger.exposure(), Decimal("0.005"))
                    raise TimeoutError("synthetic transport timeout")
                with patch("pilot.request", failed), self.assertRaises(RuntimeError):
                    pilot.call("perplexity", "/search", {"query": "owned synthetic fixture"})
                self.assertEqual(ledger.exposure(), Decimal("0.005"))
                self.assertEqual(len(ledger.rows()), 1)

    def test_source_gate_denies_before_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with patch("pilot.ROOT", directory), Ledger(directory / "state") as ledger:
                pilot = Pilot(ledger, "SYNTHETIC", "smoke")
                with patch("pilot.request") as network:
                    for url in ("http://www.postgresql.org/", "https://127.0.0.1/", "https://www.postgresql.org:444/", "https://user@www.postgresql.org/", "https://www.postgresql.org/?secret=foo"):
                        self.assertIn("error", pilot.inspect(url, {"www.postgresql.org": "license"}))
                    network.assert_not_called()

    def test_successful_fixed_request_preserves_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            with patch("pilot.ROOT", directory), Ledger(directory / "state") as ledger:
                pilot = Pilot(ledger, "SYNTHETIC", "smoke")
                body = json.dumps({"results": [{"title": "Fixture", "url": "https://example.org/", "snippet": "not retained"}]}).encode()
                with patch("pilot.request", return_value=(200, body, 0.01, "application/json")):
                    result = pilot.call("perplexity", "/search", {"query": "owned synthetic fixture"})
                self.assertNotIn("snippet", result["results"][0])
                manifest = json.loads(next(pilot.folder.glob("*/manifest.json")).read_text())
                self.assertEqual(manifest["response_wire_sha256"], sha(body))
                self.assertEqual(len(ledger.rows()), 2)


if __name__ == "__main__":
    unittest.main()
