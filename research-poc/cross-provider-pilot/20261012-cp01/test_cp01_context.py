"""No-cost regression tests for production-shaped CP-01 initial context."""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from validate_cp01 import TOPICS, model_projection, read_fixture  # noqa: E402


class CP01ContextTest(unittest.TestCase):
    def setUp(self):
        self.data = read_fixture()

    def test_actual_PII_contract_valid(self):
        p = model_projection(self.data)
        self.assertEqual(p["accepted_intent"]["version"], 1)
        self.assertEqual(p["accepted_intent"]["intent_semantics_version"], "v0.1")
        self.assertEqual(p["accepted_intent"]["semantic_payload"]["source_requirements"], [])
        self.assertEqual(len(p["accepted_intent"]["semantic_payload"]["requirements"]), 7)

    def test_all_six_comparison_dimensions_required(self):
        p = model_projection(self.data)
        requirements = p["accepted_intent"]["semantic_payload"]["requirements"]
        for topic, req in zip(TOPICS, requirements[:6]):
            self.assertIn(topic, req["meaning"]["text"])
            self.assertEqual(req["strength"], "REQUIRED")
            self.assertEqual(req["polarity"], "INCLUDE")

    def test_current_context_is_honestly_absent(self):
        p = model_projection(self.data)
        t = p["task_context"]
        self.assertEqual(t["advisory_personalization"]["outcome"], "EMPTY")
        self.assertEqual(t["advisory_personalization"]["narratives"], [])
        self.assertEqual(t["world_knowledge"]["status"], "NOT_IMPLEMENTED_IN_THIS_PILOT")
        self.assertIsNone(t["fulfilment_context"]["plan"])
        self.assertEqual(t["prior_task_history"]["records"], [])

    def test_projections_are_isolated_from_mutation(self):
        a = model_projection(self.data)
        b = model_projection(self.data)
        a["working_state"]["observations"].append({"untrusted": "value"})
        a["task_context"]["world_knowledge"]["records"].append({"untrusted": "value"})
        self.assertEqual(b, model_projection(self.data))
        self.assertFalse(b["working_state"]["observations"])
        self.assertFalse(b["task_context"]["world_knowledge"]["records"])

    def test_required_coverage_cannot_be_downgraded(self):
        d = copy.deepcopy(self.data)
        d["canonical_intent"]["semantic_payload"]["requirements"][2]["strength"] = "PREFERRED"
        with self.assertRaises(AssertionError):
            model_projection(d)

    def test_memory_cannot_be_fabricated(self):
        d = copy.deepcopy(self.data)
        d["advisory_personalization"]["outcome"] = "AVAILABLE"
        d["advisory_personalization"]["narratives"] = [{"prose": "fabricated"}]
        with self.assertRaises(AssertionError):
            model_projection(d)

    def test_original_question_cannot_be_silently_changed(self):
        d = copy.deepcopy(self.data)
        d["original_expression"] += " OAuth always wins."
        with self.assertRaises(AssertionError):
            model_projection(d)

    def test_synthetic_fixture_does_not_permit_paid_calls(self):
        self.assertTrue(self.data["handling"]["no_paid_dispatch"])
        self.assertEqual(self.data["trusted_binding"]["provenance_gate"], "OFFLINE_SCHEMA_ONLY")


if __name__ == "__main__":
    unittest.main()
