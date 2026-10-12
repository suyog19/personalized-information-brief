"""Functional failure and evidence distinction checks, without provider dispatch."""

from __future__ import annotations

import unittest

from analyze_core import analyze, classify


class AnalysisTests(unittest.TestCase):
    def test_http_success_does_not_mask_failed_urls(self) -> None:
        self.assertEqual(
            classify(
                {
                    "http_status": 200,
                    "response_structure": {"results": {"count": 0}, "failed_results": {"count": 1}},
                }
            ),
            "EXTRACTION_FAILED",
        )
        self.assertEqual(
            classify({"http_status": 200, "response_structure": {"results": {"count": 0}}}),
            "INCONCLUSIVE_EMPTY",
        )

    def test_historical_findings_and_no_refunds(self) -> None:
        result = analyze()
        findings = {item["id"]: item["classification"] for item in result["operations"]}
        self.assertEqual(findings["extract-multi-query"], "PARTIAL_SUCCESS")
        self.assertEqual(findings["extract-advanced"], "EXTRACTION_FAILED")
        self.assertEqual(findings["crawl-basic"], "INCONCLUSIVE_EMPTY")
        self.assertEqual(result["billing"]["reserved_credits"], "29")
        self.assertEqual(result["billing"]["released_credits"], 0)
        self.assertFalse(result["billing"]["individual_debits_verified"])

    def test_graph_and_nonidentical_mcp_requests(self) -> None:
        result = analyze()
        for link in result["fixture_graph"]:
            self.assertTrue(link["same_origin"] and link["robots_allowed"])
            self.assertTrue(link["selected_domain"] and link["selected_path"])
            self.assertFalse(link["excluded_path"])
        self.assertEqual(
            set(result["rest_mcp_body_differences"]),
            {"include_images", "include_usage", "timeout"},
        )


if __name__ == "__main__":
    unittest.main()
