"""Unpaid regression checks for a fixed, production-shaped research input.

These tests intentionally do not import or execute the original pilot runner.
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from validate_context import read_fixture, validated_projection  # noqa: E402


class ResearchContextFixtureTest(unittest.TestCase):
    def test_schema_and_advisory_projection(self) -> None:
        payload = validated_projection(read_fixture())
        self.assertEqual(payload["accepted_intent"]["version"], 1)
        self.assertEqual(payload["accepted_intent"]["intent_semantics_version"], "v0.1")
        self.assertEqual(payload["task_context"]["advisory_personalization"]["authority"], "ADVISORY_ONLY")
        self.assertEqual(payload["task_context"]["advisory_personalization"]["outcome"], "EMPTY")
        self.assertEqual(payload["task_context"]["world_knowledge"]["status"], "NOT_IMPLEMENTED_IN_THIS_PILOT")

    def test_same_context_can_be_reused_without_provider_bias(self) -> None:
        data = read_fixture()
        one = validated_projection(data)
        two = validated_projection(data)
        self.assertEqual(one, two)
        encoded = json.dumps(one, sort_keys=True)
        for forbidden in ("perplexity_search", "firecrawl_search", "OPENAI_API_KEY", "SF-01-A",
                          "SF-01-B", "SF-01-C"):
            self.assertNotIn(forbidden, encoded)
        self.assertNotIn("PostgreSQL 15", encoded)  # adjudicator answer is not model input

    def test_cannot_silently_downgrade_required_official_source(self) -> None:
        data = copy.deepcopy(read_fixture())
        data["canonical_intent"]["semantic_payload"]["source_requirements"][0]["strength"] = "PREFERRED"
        with self.assertRaises(AssertionError):
            validated_projection(data)

    def test_invalid_canonical_semantics_version_rejected(self) -> None:
        data = copy.deepcopy(read_fixture())
        data["canonical_intent"]["intent_semantics_version"] = "v999"
        with self.assertRaises(ValueError):
            validated_projection(data)

    def test_unexpected_memory_not_accepted_as_same_fixed_context(self) -> None:
        data = copy.deepcopy(read_fixture())
        data["advisory_personalization"]["outcome"] = "AVAILABLE"
        data["advisory_personalization"]["narratives"] = [{"prose": "invented"}]
        with self.assertRaises(AssertionError):
            validated_projection(data)

    def test_projection_working_state_cannot_mutate_fixture_or_other_variant(self) -> None:
        data = read_fixture()
        original = copy.deepcopy(data)
        one = validated_projection(data)
        two = validated_projection(data)
        one["working_state"]["findings"].append({"prose": "local scratch"})
        one["task_context"]["world_knowledge"]["records"].append({"ref": "local"})
        self.assertEqual(data, original)
        self.assertEqual(two, validated_projection(original))


if __name__ == "__main__":
    unittest.main()
