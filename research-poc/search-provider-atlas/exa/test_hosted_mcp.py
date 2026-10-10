"""Offline financial admission tests; these prove no hosted Exa capabilities."""

import contextlib
import io
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import hosted_mcp as h
import workbench as w


class HostedAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.book = h.TrancheLedger(self.root / "ledger.jsonl")
        self.book.record(
            kind="reserve", operation="historical", fingerprint="old", reserve_usd="0.232"
        )
        self.book.record(kind="seal", reason="sealed initial tranche")
        self.prefix = self.book.path.read_bytes()

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, operation="EXA-HMCP-one", amount="0.01", fingerprint="one"):
        return self.book.reserve(operation, fingerprint, Decimal(amount))

    def test_authorization_required(self):
        with self.assertRaises(ValueError):
            self.reserve()

    def test_initial_seal_required(self):
        with self.assertRaises(ValueError):
            h.TrancheLedger(self.root / "empty.jsonl").authorize()

    def test_authorization_and_sealing_are_idempotent(self):
        self.book.authorize()
        before = self.book.path.read_bytes()
        self.book.authorize()
        self.assertEqual(before, self.book.path.read_bytes())
        self.book.seal()
        before = self.book.path.read_bytes()
        self.book.seal()
        self.assertEqual(before, self.book.path.read_bytes())

    def test_seal_requires_authorization(self):
        with self.assertRaises(ValueError):
            self.book.seal()

    def test_history_preserved_and_new_ceiling_independent(self):
        self.book.authorize()
        self.reserve(amount="0.15")
        self.assertTrue(self.book.path.read_bytes().startswith(self.prefix))
        self.assertEqual(self.book.exposure(self.book.events()), Decimal("0.382"))
        with self.assertRaises(ValueError):
            self.reserve("EXA-HMCP-two", "0.001", "two")

    def test_overall_ceiling_independent(self):
        self.book.authorize()
        with patch.object(w, "OVERALL", Decimal("0.24")), self.assertRaises(ValueError):
            self.reserve(amount="0.01")

    def test_initial_tranche_stays_sealed(self):
        self.book.authorize()
        with self.assertRaises(ValueError):
            w.Ledger(self.book.path).reserve("old-next", "old-next", Decimal("0.01"))

    def test_new_seal_blocks_even_zero_reservations(self):
        self.book.authorize()
        self.book.seal()
        with self.assertRaises(ValueError):
            self.reserve(amount="0")

    def test_ambiguous_replay_is_skipped(self):
        self.book.authorize()
        self.reserve(amount="0.15")
        self.assertIsNone(self.reserve(fingerprint="changed"))
        self.assertIsNone(self.reserve("EXA-HMCP-changed"))
        self.assertEqual(self.book.tranche_exposure(self.book.events()), Decimal("0.15"))

    def test_low_estimate_does_not_release_exposure(self):
        self.book.authorize()
        self.reserve(amount="0.15")
        self.book.record(kind="outcome", operation="EXA-HMCP-one", estimated_usd="0.001")
        with self.assertRaises(ValueError):
            self.reserve("EXA-HMCP-two", "0.001", "two")

    def test_invalid_reservations(self):
        self.book.authorize()
        for amount in ("-1", "NaN", "Infinity"):
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                self.reserve(amount=amount)
        with self.assertRaises(ValueError):
            self.reserve("EXA-EXEC-wrong-scope")

    def test_cost_breach_fences_calls(self):
        self.book.authorize()
        self.book.record(kind="outcome", cost_bound_breached=True)
        with self.assertRaises(ValueError):
            self.reserve()

    def test_corruption_and_divergence_block(self):
        self.book.authorize()
        seed = self.root / "snapshot.jsonl"
        seed.write_bytes(self.book.path.read_bytes())
        other = h.TrancheLedger(self.root / "other.jsonl", seed)
        other.path.write_bytes(self.prefix)
        with self.assertRaises(ValueError):
            other.authorize()
        self.book.path.write_bytes(self.book.path.read_bytes().replace(b"0.232", b"0.200"))
        with self.assertRaises(ValueError):
            self.book.authorize()

    def test_export_and_restart_preserve_history(self):
        self.book.authorize()
        self.book.seal()
        snapshot = self.root / "snapshot.jsonl"
        summary = self.book.export(snapshot)
        self.assertEqual(summary["new_exposure_usd"], "0")
        self.assertEqual(summary["total_exposure_usd"], "0.232")
        self.assertTrue(summary["initial_sealed"] and summary["new_sealed"])
        restarted = h.TrancheLedger(self.root / "restart.jsonl", snapshot)
        restarted.authorize()
        self.assertEqual(restarted.path.read_bytes(), snapshot.read_bytes())

    def test_unknown_bounds_block_all_operations(self):
        for tool in (None, *[case[0] for case in h.CASES.values()]):
            with self.subTest(tool=tool), self.assertRaises(h.CostBlocked):
                h.maximum(h.policy(), tool)

    def test_source_retry_count_cannot_authorize(self):
        source_only = {
            "endpoint": h.ENDPOINT,
            "classification": "SOURCE_ONLY",
            "metadata_maximum_usd": "0",
            "metadata_bound_source": "3 retries",
        }
        with self.assertRaises(h.CostBlocked):
            h.maximum(source_only)

    def test_discovery_blocks_before_credentials_network_or_reservation(self):
        self.book.authorize()
        before = self.book.path.read_bytes()
        with (
            patch.object(h, "ledger", return_value=self.book),
            patch.object(w, "exchange", side_effect=AssertionError("network forbidden")),
            patch.dict("os.environ", {"EXA_API_KEY": "DO-NOT-EXPOSE"}),
            contextlib.redirect_stdout(io.StringIO()),
            self.assertRaises(h.CostBlocked),
        ):
            h.main(["discover", "--advanced"])
        self.assertEqual(before, self.book.path.read_bytes())

    def test_plan_is_explicitly_not_evidence(self):
        plan = h.planned_requests()
        self.assertEqual(plan["classification"], "PLANNED_NOT_EXECUTED")
        self.assertFalse(plan["hypothetical_only"]["admissible"])
        self.assertNotIn("agent_run", json.dumps(plan))


if __name__ == "__main__":
    unittest.main()
