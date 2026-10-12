"""Deterministic boundary tests; mocked decisions are not semantic evidence."""
import copy
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import run_cp01 as runner


class RunnerControls(unittest.TestCase):
    def test_stage_ceiling_includes_worst_case_reservation(self):
        with tempfile.TemporaryDirectory() as directory:
            with runner.StageLedger(Path(directory)) as ledger:
                ledger.reserve("one", Decimal("0.43"), "hash")
                ledger.reconcile("one", Decimal("0.43"), {}, "test")
                ledger.reserve("two", Decimal("0.43"), "hash")
                ledger.reconcile("two", Decimal("0.43"), {}, "test")
                with self.assertRaisesRegex(ValueError, "incremental"):
                    ledger.reserve("three", Decimal("0.43"), "hash")
                self.assertEqual(Decimal("0.9385380"), ledger.exposure())

    def test_ambiguous_operation_blocks_next_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            with runner.StageLedger(Path(directory)) as ledger:
                ledger.reserve("ambiguous", Decimal("0.43"), "hash")
                with self.assertRaisesRegex(ValueError, "unresolved"):
                    ledger.reserve("next", Decimal("0.01"), "hash")

    def test_url_gate_denies_before_network(self):
        hosts = {"docs.example.org": {"path_regex": "/public/.*"}}
        for url in ("http://docs.example.org/public/x", "https://evil.org/public/x",
                    "https://docs.example.org/private/x", "https://user@docs.example.org/public/x",
                    "https://docs.example.org/public/x?secret=x", "https://docs.example.org/public/x#x"):
            with self.assertRaises(ValueError):
                runner.admitted_url(url, hosts)

    def test_page_specific_license_notice_required(self):
        with self.assertRaisesRegex(ValueError, "notice"):
            runner.licensed_text("developers.google.com", b"<html>No license</html>", "text/html")
        with self.assertRaisesRegex(ValueError, "notice"):
            runner.licensed_text("www.rfc-editor.org", b"No license", "text/plain")

    def test_context_and_evaluator_packet_preserve_original_intent(self):
        calls = []
        proposal = {"status": "PARTIAL", "answer": "Not enough evidence", "claims": [],
                    "gaps": ["comparison coverage"], "stop_reason": "unavailable evidence"}
        evaluation = dict(verdict="RECOMMEND_INCONCLUSIVE", intent_fidelity="Original need preserved",
                          factual_support="No supporting inspected evidence", research_sufficiency="Insufficient",
                          issues=[], stop_assessment=True)
        def model(messages, role):
            calls.append((copy.deepcopy(messages), role))
            return {"action": "finish", "outcome": proposal} if role == "researcher" else evaluation
        with tempfile.TemporaryDirectory() as directory, patch.object(runner.pilot, "ROOT", Path(directory)):
            with runner.StageLedger(Path(directory) / "state") as ledger:
                experiment = runner.CP01Pilot(ledger, "CP-01-offline", "cp01")
                with patch.object(experiment, "model", side_effect=model):
                    result = experiment.research("C", {"source_hosts": {}})
                import json
                initial = json.loads(calls[0][0][1]["content"])["fixed_context"]
                reviewed = json.loads(calls[1][0][1]["content"])["fixed_context"]
                self.assertEqual(initial, reviewed)
                self.assertEqual(runner.model_projection(runner.read_fixture()), initial)
                self.assertFalse(result["gate"]["eligible"])
                self.assertFalse(result["production_publication"])
                self.assertNotIn("adjudicator-only", json.dumps(calls))

    def test_admission_failure_precedes_dispatch(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(runner.pilot, "ROOT", Path(directory)):
            with runner.StageLedger(Path(directory) / "state") as ledger:
                experiment = runner.CP01Pilot(ledger, "CP-01-offline", "cp01")
                with patch.object(runner, "runtime_admission", side_effect=ValueError("denied")), \
                        patch.object(runner.pilot, "request") as request:
                    with self.assertRaisesRegex(ValueError, "denied"):
                        experiment.call("openai", "/v1/chat/completions", {}, "researcher")
                    request.assert_not_called()
                    self.assertEqual([], ledger.rows())


if __name__ == "__main__":
    unittest.main()
