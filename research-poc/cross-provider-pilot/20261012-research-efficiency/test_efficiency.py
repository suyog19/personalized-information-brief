"""Offline synthetic and frozen-capture tests; no network or model calls."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from inspection import Inspector, MAX_WIRE, candidate_eligibility, digest, extract
from research_tools import ResearchTools

HERE = Path(__file__).resolve().parent
CP01 = HERE.parent / "20261012-cp01"
HOSTS = {"docs.example.org": {"path_regex": "/public/.*", "license": "authored synthetic CC0",
                            "license_url": "https://example.org/license", "author": "Test author"}}
URL = "https://docs.example.org/public/report"
DOCUMENT = ("<html><nav>" + "menu " * 7000 + "</nav><main><article>"
            "<div class='toc'><h2>Later findings</h2>title-only TOC</div>"
            "<h1>Comparative report</h1><p>" + "Early background. " * 4000 +
            "</p><h2>Later findings</h2><p>The second measurement was 27 units &amp; stable.</p>"
            "<h3>Limitations</h3><p>Allocation was observational.</p>"
            "<h2>Empty heading</h2><h2>Conclusion</h2><p>No causal estimate established.</p>"
            "</article></main><footer>menu copyright links</footer></html>").encode()


def make_inspector(wire=DOCUMENT, mime="text/html", hosts=HOSTS, url=URL):
    fetch = Mock(side_effect=lambda target: {"url": target, "wire": wire, "mime": mime,
                                           "http_status": 200, "observed_at": "2026-10-12T15:00:00+00:00"})
    authorize = Mock(return_value=True)
    rights = Mock(return_value={"retain": True, "license": "synthetic CC0", "author": "Test author"})
    return Inspector(hosts, authorize, fetch, rights), fetch, authorize, rights


def fixed_context():
    return {"accepted_intent": {"version": 1, "original_expression": "Compare measurement and limitations",
            "semantic_payload": {"goal": {"text": "Compare the findings"},
             "requirements": [
                 {"meaning": {"text": "Measurement comparison"}, "strength": "REQUIRED", "polarity": "INCLUDE"},
                 {"meaning": {"text": "Uncertainty"}, "strength": "REQUIRED", "polarity": "INCLUDE"},
                 {"meaning": {"text": "Do not implement"}, "strength": "REQUIRED", "polarity": "EXCLUDE"}]}},
            "working_state": {"observations": [], "findings": []},
            "research_methodology_skill": "UNCHANGED SYNTHETIC METHODOLOGY"}


class EligibilityTests(unittest.TestCase):
    def test_candidate_annotations_and_no_mutation(self):
        row = {"url": URL, "title": "Report"}
        before = copy.deepcopy(row)
        result = candidate_eligibility(row, HOSTS)["inspection_eligibility"]
        self.assertTrue(result["inspectable_under_current_admission"])
        self.assertFalse(result["final_fetch_and_retention_authorized"])
        self.assertEqual(before, row)

    def test_host_path_transport_and_rights_denials(self):
        for url in ("https://docs.example.org/private/x", "https://docs.example.org.evil.org/public/x",
                    "http://docs.example.org/public/x", "https://user@docs.example.org/public/x",
                    URL + "?token=x", URL + "#later", "https://docs.example.org:444/public/x"):
            with self.subTest(url=url):
                self.assertFalse(candidate_eligibility({"url": url}, HOSTS)
                                 ["inspection_eligibility"]["inspectable_under_current_admission"])
        hosts = copy.deepcopy(HOSTS)
        del hosts["docs.example.org"]["license"]
        self.assertFalse(candidate_eligibility({"url": URL}, hosts)
                         ["inspection_eligibility"]["inspectable_under_current_admission"])

    def test_cp01_eight_denials_visible_without_inspection(self):
        hosts = json.loads((CP01 / "execution/admission.json").read_text(encoding="utf-8"))["source_hosts"]
        directory = CP01 / "execution/evidence/CP-01-C"
        choices = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(directory.glob("decision-*.json"))]
        inspections = [c for c in choices if c["action"] == "inspect_source"]
        annotations = [candidate_eligibility({"url": c["url"]}, hosts) for c in inspections]
        self.assertEqual(8, sum(not a["inspection_eligibility"]["inspectable_under_current_admission"]
                                for a in annotations))
        self.assertEqual(2, sum(a["inspection_eligibility"]["inspectable_under_current_admission"]
                               for a in annotations))
        self.assertFalse(candidate_eligibility(
            {"url": "https://docs.cloud.google.com/endpoints/docs/openapi/authentication-method"}, hosts
        )["inspection_eligibility"]["inspectable_under_current_admission"])
        self.assertTrue(candidate_eligibility(
            {"url": "https://developers.google.com/identity"}, hosts
        )["inspection_eligibility"]["inspectable_under_current_admission"])


class InspectionTests(unittest.TestCase):
    def test_ineligible_url_never_authorizes_or_fetches(self):
        inspector, fetch, authorize, _ = make_inspector()
        self.assertIn("error", inspector.inspect("https://evil.org/public/report"))
        authorize.assert_not_called()
        fetch.assert_not_called()

    def test_eligible_url_can_fail_final_authorization(self):
        inspector, fetch, authorize, _ = make_inspector()
        authorize.return_value = False
        self.assertTrue(candidate_eligibility({"url": URL}, HOSTS)
                        ["inspection_eligibility"]["inspectable_under_current_admission"])
        self.assertEqual("FINAL_AUTHORIZATION_DENIED", inspector.inspect(URL)["error"])
        fetch.assert_not_called()

    def test_content_retention_denial_never_caches_or_returns_text(self):
        inspector, _, _, rights = make_inspector()
        rights.return_value = {"retain": False}
        result = inspector.inspect(URL)
        self.assertEqual("CONTENT_RETENTION_DENIED", result["error"])
        self.assertNotIn("text", result)
        self.assertEqual({}, inspector.documents)

    def test_later_section_and_passage_provenance(self):
        inspector, fetch, _, _ = make_inspector()
        index = inspector.inspect(URL, index_only=True)
        self.assertFalse(index["index_is_evidence"])
        self.assertNotIn("text", index)
        later = next(s for s in index["sections"] if s["title"] == "Later findings")
        result = inspector.inspect(URL, section=later["section_ref"], limit=500)
        self.assertIn("27 units & stable", result["text"])
        self.assertNotIn("title-only TOC", result["text"])
        self.assertNotIn("menu", inspector.documents[URL]["text"])
        self.assertEqual(digest(DOCUMENT), result["artifact_sha256"])
        self.assertEqual(digest(result["text"].encode()), result["passage_sha256"])
        self.assertEqual(inspector.documents[URL]["text"][result["rendered_start"]:result["rendered_end"]],
                         result["text"])
        self.assertEqual("2026-10-12T15:00:00+00:00", result["observed_at"])
        self.assertEqual(URL, result["url"])
        self.assertTrue(result["truncated"])
        self.assertTrue(result["cache_reused"])
        self.assertEqual(1, fetch.call_count)

    def test_repeat_normalized_url_returns_same_ref_without_fetch(self):
        inspector, fetch, authorize, _ = make_inspector()
        first = inspector.inspect(URL, limit=100)
        second = inspector.inspect("https://DOCS.EXAMPLE.ORG:443/public/report", limit=100)
        self.assertEqual(first["id"], second["id"])
        self.assertTrue(second["observation_reused"])
        self.assertEqual(0, second["new_evidence_characters"])
        self.assertEqual(1, fetch.call_count)
        self.assertEqual(["fetch", "reuse"], [call.args[1] for call in authorize.call_args_list])

    def test_overlap_does_not_count_seen_characters_as_progress(self):
        inspector, _, _, _ = make_inspector()
        first = inspector.inspect(URL, start=0, limit=100)
        second = inspector.inspect(URL, start=10, limit=40)
        third = inspector.inspect(URL, start=50, limit=100)
        self.assertGreater(first["new_evidence_characters"], 0)
        self.assertEqual(0, second["new_evidence_characters"])
        self.assertGreater(third["new_evidence_characters"], 0)
        self.assertLess(third["new_evidence_characters"], 100)

    def test_authorization_and_rights_revocation_block_cache_reuse(self):
        inspector, fetch, authorize, rights = make_inspector()
        inspector.inspect(URL)
        authorize.return_value = False
        self.assertNotIn("text", inspector.inspect(URL))
        authorize.return_value = True
        rights.return_value = {"retain": False}
        self.assertEqual("CONTENT_RETENTION_DENIED", inspector.inspect(URL)["error"])
        self.assertEqual(1, fetch.call_count)

    def test_heading_alone_is_not_evidence(self):
        inspector, _, _, _ = make_inspector()
        index = inspector.inspect(URL, index_only=True)
        empty = next(s for s in index["sections"] if s["title"] == "Empty heading")
        self.assertFalse(empty["has_body"])
        self.assertIn("error", inspector.inspect(URL, section=empty["section_ref"]))

    def test_size_http_redirect_mime_and_bounds_fail_safely(self):
        for wire, mime in ((b"x" * (MAX_WIRE + 1), "text/plain"), (b"PDF", "application/pdf")):
            inspector, _, _, _ = make_inspector(wire, mime)
            self.assertIn("error", inspector.inspect(URL))
        for field, value in (("http_status", 302), ("url", "https://evil.org/public/report")):
            inspector, fetch, _, _ = make_inspector()
            fetch.side_effect = None
            fetch.return_value = {"url": URL, "wire": DOCUMENT, "mime": "text/html",
                                  "http_status": 200, "observed_at": "2026-10-12"} | {field: value}
            self.assertIn("error", inspector.inspect(URL))
            self.assertEqual({}, inspector.documents)
        inspector, _, _, _ = make_inspector()
        for changes in ({"limit": 24001}, {"start": -1}, {"limit": True},
                        {"section": "invented"}, {"start": 10**8}):
            self.assertIn("error", inspector.inspect(URL, **changes))

    def test_plain_text_later_section_not_toc_entry(self):
        doc = ("Table of Contents\n1. Background ........... 1\n2. Findings ........ 8\n"
               "1. Background\n" + "background " * 3000 + "\n2. Findings\nNew measurement: 42.\n").encode()
        inspector, _, _, _ = make_inspector(doc, "text/plain")
        index = inspector.inspect(URL, index_only=True)
        self.assertEqual(2, len(index["sections"]))
        section = next(s for s in index["sections"] if s["title"] == "2. Findings")
        self.assertIn("42", inspector.inspect(URL, section=section["section_ref"])["text"])

    def test_cached_snapshot_does_not_claim_current_world_freshness(self):
        inspector, fetch, _, _ = make_inspector()
        first = inspector.inspect(URL)
        fetch.side_effect = AssertionError("unchanged captured snapshot must not fetch")
        second = inspector.inspect(URL)
        self.assertEqual(first["observed_at"], second["observed_at"])
        self.assertIn("not current-world", second["snapshot_freshness"])

    def test_document_count_limit_preserves_cache_reuse(self):
        inspector, fetch, _, _ = make_inspector()
        inspector.max_documents = 1
        inspector.inspect(URL)
        self.assertEqual("DOCUMENT_CEILING", inspector.inspect(URL + "-second")["error"])
        self.assertNotIn("error", inspector.inspect(URL))
        self.assertEqual(1, fetch.call_count)

    def test_authorization_error_and_header_only_document_fail_closed(self):
        inspector, fetch, authorize, _ = make_inspector()
        authorize.side_effect = RuntimeError("cannot authorize")
        self.assertNotIn("text", inspector.inspect(URL))
        fetch.assert_not_called()
        inspector, _, _, _ = make_inspector(b"<article><h1>Only a title</h1></article>")
        self.assertIn("error", inspector.inspect(URL))
        self.assertEqual({}, inspector.observations)

    def test_result_mutation_cannot_change_cached_source_or_receipts(self):
        inspector, _, _, _ = make_inspector()
        index = inspector.inspect(URL, index_only=True)
        index["sections"][0]["title"] = "Tampered"
        self.assertNotEqual("Tampered", inspector.inspect(URL, index_only=True)["sections"][0]["title"])
        passage = inspector.inspect(URL, limit=100)
        passage["rights"]["retain"] = False
        self.assertTrue(inspector.observations[passage["id"]]["rights"]["retain"])

    def test_retained_cp01_source_later_section_offline_without_network(self):
        from demo import demonstrate
        with patch("socket.create_connection", side_effect=AssertionError("No network permitted")):
            result = demonstrate()
        after = result["document_inspection"]["after_offline"]
        self.assertEqual(1, after["local_fixture_reads"])
        self.assertGreater(after["body_start"], 24000)
        self.assertEqual(600, after["passage_characters"])
        self.assertEqual(0, after["duplicate_new_evidence_characters"])
        self.assertTrue(after["duplicate_observation_ref_reused"])
        self.assertEqual(6, result["progress"]["required_dimensions_unresolved"])
        self.assertEqual(0, result["new_external_acquisitions"])

    def test_index_is_bounded_metadata_and_not_progress(self):
        wire = ("<article>" + "".join(f"<h2>Topic {i}</h2><p>Observed body {i}.</p>"
                                     for i in range(205)) + "</article>").encode()
        inspector, fetch, _, _ = make_inspector(wire)
        first = inspector.inspect(URL, index_only=True)
        second = inspector.inspect(URL, index_only=True, start=200)
        self.assertEqual(200, len(first["sections"]))
        self.assertEqual(5, len(second["sections"]))
        self.assertTrue(first["index_has_more"])
        self.assertFalse(second["index_has_more"])
        self.assertEqual(0, first["new_evidence_characters"])
        self.assertEqual(1, fetch.call_count)


class StateAndIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.inspector, self.fetch, _, _ = make_inspector()
        self.search = Mock(return_value=[{"url": URL, "title": "Report"},
                                        {"url": "https://evil.org/x", "title": "Denied candidate"}])
        self.fixed = fixed_context()
        self.tools = ResearchTools(self.fixed, self.inspector, self.search)

    def test_discovery_annotation_and_unresolved_meaning(self):
        result = self.tools.execute({"action": "discover", "provider": "chosen", "query": "chosen question"})
        self.search.assert_called_once_with("chosen", "chosen question")
        self.assertFalse(result["result"]["search_results_are_evidence"])
        self.assertEqual(1, len(result["advisory_research_state"]["eligible_candidates"]))
        self.assertEqual(3, len(result["advisory_research_state"]["aspects"]))  # goal + two includes
        self.assertTrue(all(a["status"] == "UNRESOLVED" for a in result["advisory_research_state"]["aspects"]))
        self.fetch.assert_not_called()

    def test_unresolved_record_and_inspected_ref_validation(self):
        self.tools.execute({"action": "record_finding", "aspect_id": "requirement-2",
                            "summary": "No uncertainty evidence yet", "evidence_ids": []})
        row = self.tools.advisory()["aspects"][2]
        self.assertEqual("UNRESOLVED", row["status"])
        bad = self.tools.execute({"action": "record_finding", "aspect_id": "requirement-1",
                                  "summary": "Invented support", "evidence_ids": ["TOC-only"]})
        self.assertIn("error", bad["result"])
        passage = self.tools.execute({"action": "inspect_source", "url": URL, "limit": 100})["result"]
        self.tools.execute({"action": "record_finding", "aspect_id": "requirement-1",
                            "summary": "Agent sees a candidate basis", "evidence_ids": [passage["id"]]})
        self.assertEqual("EVIDENCE_LINKED_UNVERIFIED", self.tools.advisory()["aspects"][1]["status"])

    def test_zero_value_actions_vs_new_passage_progress(self):
        self.tools.execute({"action": "inspect_source", "url": URL, "limit": 100})
        for action in ({"action": "inspect_source", "url": URL, "limit": 100},
                       {"action": "inspect_source", "url": "https://evil.org/x"},
                       {"action": "discover", "provider": "chosen", "query": "repeat question"}):
            self.tools.execute(action)
        self.assertEqual(3, self.tools.advisory()["actions_without_new_inspected_evidence"])
        self.assertEqual(1, self.tools.advisory()["last_actions"][-1]["new_eligible_candidates"])
        self.tools.execute({"action": "inspect_source", "url": URL, "start": 100, "limit": 100})
        self.assertEqual(0, self.tools.advisory()["actions_without_new_inspected_evidence"])
        self.assertEqual(1, self.fetch.call_count)

    def test_agent_can_change_strategy_or_finish_early_without_forced_sequence(self):
        before = copy.deepcopy(self.fixed)
        self.tools.execute({"action": "inspect_source", "url": URL, "index_only": True})  # no search required
        self.tools.execute({"action": "discover", "provider": "independently-chosen", "query": "new strategy"})
        self.tools.execute({"action": "discover", "provider": "same-provider", "query": "refined question"})
        proposal = {"status": "INCONCLUSIVE", "answer": "Evidence insufficient", "claims": [],
                    "gaps": ["Measurement and uncertainty unresolved"], "stop_reason": "No useful next action"}
        result = self.tools.execute({"action": "finish", "outcome": proposal})["result"]
        self.assertEqual(proposal, result["proposal"])
        self.assertFalse(result["publication_authorized"])
        partial = {**proposal, "status": "PARTIAL"}
        partial_result = self.tools.execute({"action": "finish", "outcome": partial})["result"]
        self.assertEqual(partial, partial_result["proposal"])
        self.assertFalse(partial_result["publication_authorized"])
        self.assertEqual(before, self.fixed)
        self.assertEqual(before, self.tools.model_input()["fixed_context"])
        self.assertEqual(before, self.tools.review_packet(proposal)["fixed_context"])
        self.assertEqual(2, self.search.call_count)
        self.assertEqual(1, self.fetch.call_count)

    def test_all_three_capabilities_together(self):
        self.tools.execute({"action": "discover", "provider": "chosen", "query": "question"})
        index = self.tools.execute({"action": "inspect_source", "url": URL, "index_only": True})["result"]
        section = next(s for s in index["sections"] if s["title"] == "Later findings")
        passage = self.tools.execute({"action": "inspect_source", "url": URL, "section": section["section_ref"]})["result"]
        self.tools.execute({"action": "record_finding", "aspect_id": "requirement-1",
                            "summary": "Observed 27-unit measurement; comparison remains an agent judgment",
                            "evidence_ids": [passage["id"]]})
        repeated = self.tools.execute({"action": "inspect_source", "url": URL,
                                       "section": section["section_ref"]})["result"]
        self.assertEqual(0, repeated["new_evidence_characters"])
        self.assertEqual(passage["id"], repeated["id"])
        self.assertEqual(1, self.fetch.call_count)
        self.assertEqual(1, len(self.tools.review_packet({"status": "PARTIAL"})["original_inspected_observations"]))
        self.assertEqual("UNRESOLVED", self.tools.advisory()["aspects"][2]["status"])


if __name__ == "__main__":
    unittest.main()
