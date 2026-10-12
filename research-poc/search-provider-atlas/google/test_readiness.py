"""Finite-meter exclusions and exact owned-fixture regression checks."""

from __future__ import annotations

import json
import unittest

from contracts import ROOT, validate
from controls import redact
from readiness import generation_bound, validate_owned_origin, verify


class ReadinessTests(unittest.TestCase):
    def test_authorization_key_format_is_redacted(self) -> None:
        synthetic = "AQ." + "synthetic-key-" * 4
        self.assertEqual(redact({"visible_text": synthetic})["visible_text"], "[REDACTED]")

    def test_v2_integrity(self) -> None:
        verify()

    def test_unknown_new_model_grounding_count_excluded(self) -> None:
        with self.assertRaises(ValueError):
            generation_bound(1024, 1024, per_query=True)

    def test_legacy_per_prompt_cost_does_not_multiply_internal_queries(self) -> None:
        self.assertEqual(generation_bound(1_048_576, 1024, grounded_prompts=1), 352_133)

    def test_full_context_full_output_reserved_below_half_dollar(self) -> None:
        self.assertEqual(generation_bound(1_048_576, 65_536), 478_413)
        self.assertLessEqual(generation_bound(1_048_576, 65_536), 500_000)

    def test_credit_is_not_a_bound_input(self) -> None:
        self.assertEqual(generation_bound(100, 100, per_query=True, internal_queries=2), 28_280)

    def test_fixture_placeholders_cannot_be_public_origin(self) -> None:
        for url in [
            "http://owned.example.com",
            "https://example.invalid",
            "https://localhost",
            "https://user:secret@example.com",
            "https://example.com?key=secret",
        ]:
            with self.assertRaises(ValueError):
                validate_owned_origin(url)

    def test_owned_content_has_no_external_assets(self) -> None:
        manifest = json.loads((ROOT / "fixtures-v0.2/manifest.json").read_bytes())
        self.assertFalse(manifest["published"])
        self.assertIsNone(manifest["public_https_origin"])
        texts = [(ROOT / "fixtures-v0.2" / n).read_text() for n in manifest["files"]]
        self.assertTrue(all("http" not in text for text in texts))
        self.assertLessEqual(sum(len(t.encode()) for t in texts), 2048)

    def test_exact_request_shapes_and_excluded_tools(self) -> None:
        schemas = json.loads(
            (ROOT / "contracts/generativelanguage-v1beta-public-discovery.json").read_bytes()
        )["schemas"]
        cases = json.loads((ROOT / "first-tranche-basket-v0.2.json").read_bytes())
        for case in cases:
            validate(case["body"], schemas[case["schema"]], schemas)
            self.assertEqual(case["attempts"], 1)
            self.assertNotIn("googleSearch", json.dumps(case["body"]))
