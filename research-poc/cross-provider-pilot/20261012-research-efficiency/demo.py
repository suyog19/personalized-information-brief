"""No-network before/after demonstrations; frozen CP-01 remains unchanged."""
import json
from pathlib import Path
from unittest.mock import Mock

from inspection import Inspector, candidate_eligibility, digest
from research_tools import ResearchTools
from run_cp01 import licensed_text
from validate_cp01 import model_projection, read_fixture

HERE = Path(__file__).resolve().parent
CP01 = HERE.parent / "20261012-cp01"


def demonstrate():
    root = CP01 / "execution/evidence/CP-01-C"
    original = json.loads((root / "source-1.json").read_text(encoding="utf-8"))
    wire = (root / original["original_wire_file"]).read_bytes()
    assert digest(wire) == original["wire_sha256"]
    admission = json.loads((CP01 / "execution/admission.json").read_text(encoding="utf-8"))
    hosts = admission["source_hosts"]
    choices = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(root.glob("decision-*.json"))]
    inspections = [a for a in choices if a["action"] == "inspect_source"]
    annotated = [candidate_eligibility({"url": a["url"]}, hosts) for a in inspections]
    acquire = Mock(side_effect=lambda url: {"url": url, "http_status": 200, "wire": wire,
                                           "mime": "text/html", "observed_at": original["observed_at"]})
    def retained_rights(url, raw, mime):
        licensed_text("datatracker.ietf.org", raw, mime)  # unchanged original notice check
        return {**original["rights"], "retain": True,
                "basis": "Previously licensed retained original; offline derivation, not a new fetch"}
    inspector = Inspector(hosts, Mock(return_value=True), acquire, retained_rights)
    index = inspector.inspect(original["url"], index_only=True)
    assert "error" not in index
    # Generic selection by position, not a preferred standard number or OAuth term.
    section = next(s for s in index["sections"] if s["body_start"] > 24000 and s["has_body"])
    passage = inspector.inspect(original["url"], section=section["section_ref"], limit=600)
    repeated = inspector.inspect(original["url"], section=section["section_ref"], limit=600)
    fixed = model_projection(read_fixture())
    tools = ResearchTools(fixed, inspector, Mock(return_value=[]))
    tools.execute({"action": "inspect_source", "url": original["url"],
                   "section": section["section_ref"], "limit": 600})
    tools.execute({"action": "inspect_source", "url": inspections[0]["url"]})
    tools.execute({"action": "record_finding", "aspect_id": "requirement-1",
                   "summary": "Comparison still unresolved; no API-key evidence", "evidence_ids": []})
    finish = tools.execute({"action": "finish", "outcome": {
        "status": "INCONCLUSIVE", "answer": "Offline demonstration only; no new research conclusion.",
        "claims": [], "gaps": ["Requested comparison remains unresolved"], "stop_reason": "Agent-selected early stop"
    }})
    assert tools.fixed_context == fixed
    return {
        "kind": "OFFLINE_TOOL_DEMONSTRATION_NOT_LLM_RECOVERY",
        "model_calls": 0, "provider_calls": 0, "new_external_acquisitions": 0,
        "candidate_selection": {
            "historical_inspection_choices": 10,
            "preliminary_ineligible": sum(not c["inspection_eligibility"]["inspectable_under_current_admission"]
                                           for c in annotated),
            "preliminary_eligible": sum(c["inspection_eligibility"]["inspectable_under_current_admission"]
                                         for c in annotated),
            "interpretation": "Eight denials now visible before selection; whether a model avoids them is untested"},
        "document_inspection": {
            "before": {"source_acquisitions": 2, "same_prefix_twice": True, "prefix_characters": 24000,
                       "historical_prefix_end": "start of section 1.3.4; historical result untouched"},
            "after_offline": {"local_fixture_reads": acquire.call_count, "section_title": section["title"],
                              "section_ref": section["section_ref"], "body_start": section["body_start"],
                              "rendered_start": passage["rendered_start"], "rendered_end": passage["rendered_end"],
                              "artifact_sha256": passage["artifact_sha256"],
                              "rendered_text_sha256": passage["rendered_text_sha256"],
                              "passage_sha256": passage["passage_sha256"], "observed_at": passage["observed_at"],
                              "passage_characters": len(passage["text"]), "truncated": passage["truncated"],
                              "duplicate_observation_ref_reused": passage["id"] == repeated["id"],
                              "duplicate_new_evidence_characters": repeated["new_evidence_characters"]},
            "interpretation": "Later body delivered from retained original; no new source/model outcome or verified comparison"},
        "progress": {
            "required_dimensions_unresolved": sum(a["status"] == "UNRESOLVED" for a in tools.advisory()["aspects"]
                                                   if a["aspect_id"] != "goal"),
            "actions_without_new_inspected_evidence": tools.advisory()["actions_without_new_inspected_evidence"],
            "early_finish_status": finish["result"]["proposal"]["status"],
            "publication_authorized": finish["result"]["publication_authorized"],
            "coverage_basis": "Advisory agent scratch, not automatic entailment",
        },
    }


if __name__ == "__main__":
    print(json.dumps(demonstrate(), indent=2))
