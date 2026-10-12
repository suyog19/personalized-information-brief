"""Offline activation rejects replay, altered requests and financial authority."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core_remaining as core
from campaign import CampaignLedger
from controls import digest, encode
from fixture_pages import ORIGIN, bind_cases


class RemainingCore(unittest.TestCase):
    def test_fixed_partition_and_replay(self) -> None:
        cases = bind_cases(ORIGIN)
        with tempfile.TemporaryDirectory() as directory:
            ledger = CampaignLedger(Path(directory) / "ledger.jsonl", "18", "0")
            for case in cases:
                ledger.reserve(case["id"], digest(encode(case)), case["reserve_credits"], "0")
                ledger.observed(case["id"], "0", ambiguous=False)
            self.assertEqual(str(ledger.exposure(ledger.events(), "credits")), "18")
            with self.assertRaises(ValueError):
                ledger.reserve("extra", "1" * 64, "1", "0")
            with self.assertRaises(ValueError):
                ledger.reserve(cases[0]["id"], digest(encode(cases[0])), "1", "0")
            ledger.close_campaign()
            with self.assertRaises(ValueError):
                ledger.reserve("extra", "2" * 64, "0", "0")

    def test_alternate_activation_rejected_before_credential_or_network(self) -> None:
        with (
            patch.object(core, "credential", side_effect=AssertionError("credential")),
            patch.object(core, "once", side_effect=AssertionError("network")),
        ):
            with self.assertRaises(ValueError):
                core.run(Path("unreviewed"), "extract-basic")

    def test_owned_content_only_and_secret_redaction(self) -> None:
        result = {
            "results": [
                {"url": ORIGIN + "/atlas/a", "raw_content": "CC0 fixture"},
                {"url": "https://unlicensed.example/a", "raw_content": "DO NOT RETAIN"},
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            core.bundle(
                base,
                "fixture",
                {"method": "POST", "path": "/extract"},
                200,
                encode(result),
                {},
                "0" * 64,
                0.0,
                "private-fixture-secret",
            )
            stored = json.loads((base / "fixture/owned-fixture-observations.json").read_bytes())
            self.assertEqual(len(stored["owned_cc0_results"]), 1)
            self.assertNotIn("DO NOT RETAIN", json.dumps(stored))


if __name__ == "__main__":
    unittest.main()
