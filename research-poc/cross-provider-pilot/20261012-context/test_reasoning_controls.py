"""Offline continuation controls; no model/provider invocation."""
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from reasoning_check import FollowupLedger


class FollowupControls(unittest.TestCase):
    def test_original_debit_is_floor_not_new_charge(self):
        with tempfile.TemporaryDirectory() as tmp, FollowupLedger(Path(tmp)) as ledger:
            self.assertEqual(ledger.exposure(), Decimal("0.0620056"))
            self.assertEqual(ledger.rows(), [])
            ledger.reserve("synthetic-new", Decimal("0.43"), "fixture-hash")
            self.assertEqual(ledger.exposure(), Decimal("0.4920056"))
            ledger.reconcile("synthetic-new", Decimal("0.003"), {}, "synthetic")
            self.assertEqual(ledger.exposure(), Decimal("0.0650056"))

    def test_unknown_operation_blocks_new_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp, FollowupLedger(Path(tmp)) as ledger:
            ledger.reserve("synthetic-first", Decimal("0.43"), "fixture-hash")
            with self.assertRaisesRegex(ValueError, "unresolved"):
                ledger.reserve("synthetic-next", Decimal("0.43"), "fixture-hash")

    def test_global_ceiling_includes_previous_experiment(self):
        with tempfile.TemporaryDirectory() as tmp, FollowupLedger(Path(tmp)) as ledger:
            with self.assertRaisesRegex(ValueError, "budget"):
                ledger.reserve("synthetic-too-large", Decimal("4.94"), "fixture-hash", "comparison")


if __name__ == "__main__":
    unittest.main()
