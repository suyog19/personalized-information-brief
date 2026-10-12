"""Offline, no-provider regression checks. Requires standard local PII Python dependencies."""
from __future__ import annotations
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from run_calibration import (
    HERE, PREVIOUS_DEBIT, INCREMENTAL_LIMIT, CalibrationLedger,
    context_for, packet_for, validate_cases
)


class EvaluatorCalibrationControls(unittest.TestCase):
    def test_eight_cases_and_blind_package(self):
        cases = validate_cases()
        self.assertEqual(len(cases), 8)
        ids = {c["id"] for c in cases}
        self.assertEqual(len(ids), 8)
        self.assertNotIn("expected_supported", json.dumps(cases))
        self.assertNotIn("gold", json.dumps(cases).lower())

    def test_gold_is_separate_and_balanced(self):
        cases = validate_cases()
        gold = json.loads((HERE / "adjudicator-only.json").read_text())["by_case"]
        self.assertEqual(set(gold), {c["id"] for c in cases})
        self.assertEqual(sum(bool(x["supported"]) for x in gold.values()), 4)
        self.assertEqual(sum(not bool(x["supported"]) for x in gold.values()), 4)

    def test_real_PII_models_and_fixed_packet(self):
        for c in validate_cases():
            p = packet_for(c)
            self.assertEqual(p["fixed_context"]["accepted_intent"]["version"], 1)
            self.assertEqual(p["fixed_context"]["task_context"]["advisory_personalization"]["outcome"], "EMPTY")
            self.assertEqual(p["original_inspected_observations"][0]["id"], "source-1")
            self.assertEqual(p, packet_for(c))

    def test_required_source_is_kept_strong(self):
        for c in validate_cases():
            req = context_for(c)["accepted_intent"]["semantic_payload"]["source_requirements"]
            if c["source_constraint"] is None:
                self.assertEqual(req, [])
            else:
                self.assertEqual(len(req), 1)
                self.assertEqual(req[0]["strength"], "REQUIRED")
                self.assertEqual(req[0]["polarity"], "INCLUDE")

    def test_admission_defaults_to_unpaid(self):
        admission = json.loads((HERE / "admission.json").read_text(encoding="utf-8"))
        self.assertIn(admission["state"], ("PREPARED_NOT_ADMITTED", "ADMITTED_MODEL_ONLY"))
        self.assertEqual(admission["approved_total_budget_usd"], "5.00")
        self.assertEqual(admission["previous_conservative_debit_usd"], "0.0667028")
        self.assertEqual(admission["max_calls"], 16)

    def test_ledger_caps_prior_plus_new(self):
        with tempfile.TemporaryDirectory() as tmp, CalibrationLedger(Path(tmp)) as ledger:
            self.assertEqual(ledger.exposure(), PREVIOUS_DEBIT)
            ledger.reserve("synthetic", Decimal("0.43"), "test-wire", "comparison")
            self.assertEqual(ledger.exposure(), PREVIOUS_DEBIT + Decimal("0.43"))
            ledger.reconcile("synthetic", Decimal("0.001"), {}, "synthetic")
            self.assertEqual(ledger.exposure(), PREVIOUS_DEBIT + Decimal("0.001"))
            with self.assertRaisesRegex(ValueError, "incremental stop"):
                ledger.reserve("too-large", INCREMENTAL_LIMIT, "test-wire", "comparison")


if __name__ == "__main__":
    unittest.main()
