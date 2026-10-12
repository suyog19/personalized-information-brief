"""Offline exact request/source/financial closure verifier; no dispatch."""
import hashlib
import json
from pathlib import Path

import run_cp01 as runner
from decision_gate import packet_digest, supported_publication_gate
from preflight import require_admission

HERE = Path(__file__).resolve().parent


def verify():
    admission = require_admission(runner.load(runner.LIVE))
    runner.prior_closure()
    folder = HERE / "execution/evidence/CP-01-C"
    result = runner.load(folder / "result.json")
    packet = runner.load(folder / "reviewed-packet.json")
    fixed = runner.model_projection(runner.read_fixture())
    assert runner.load(folder / "fixed-context.json") == fixed == packet["fixed_context"]
    assert result["fixed_context_sha256"] == runner.pilot.sha(runner.pilot.encode(fixed))
    assert result["reviewed_packet_sha256"] == packet_digest(packet)
    assert result["proposal"] == packet["proposal"]
    decisions = [runner.load(p) for p in sorted(folder.glob("decision-*.json"))]
    assert result["decisions"] == decisions and len(decisions) <= 20
    original_sources = [runner.load(p) for p in sorted(folder.glob("source-*.json"))]
    assert original_sources == packet["original_inspected_observations"]
    for observation in original_sources:
        url, rights = runner.admitted_url(observation["url"], admission["source_hosts"])
        assert observation["rights"] == rights
        wire = (folder / observation["original_wire_file"]).read_bytes()
        assert hashlib.sha256(wire).hexdigest() == observation["wire_sha256"]
        text = runner.licensed_text(url.hostname, wire, "text/html")
        assert observation["text"] == text[:24000]
        assert observation["truncated"] == (len(text) > 24000)
        assert hashlib.sha256(observation["text"].encode()).hexdigest() == observation["text_sha256"]
    ledger = runner.StageLedger(runner.STATE)
    assert ledger.path.read_bytes() == (HERE / "execution/ledger-snapshot-C.jsonl").read_bytes()
    rows = ledger.rows()
    reserved = {r["id"]: r for r in rows if r["event"] == "reserve"}
    settled = {r["id"]: r for r in rows if r["event"] == "reconcile"}
    assert set(reserved) == set(settled)
    manifests = [runner.load(p) for p in folder.glob("*/manifest.json")]
    assert {m["id"] for m in manifests} == set(reserved)
    models = [m for m in manifests if m["provider"] == "openai"]
    assert sum(m["role"] == "researcher" for m in models) <= 14
    assert sum(m["role"] == "evaluator" for m in models) <= 3
    assert len(manifests) - len(models) <= 4
    total_input = total_output = cached = 0
    for manifest in models:
        bundle = folder / manifest["id"]
        exact = runner.load(bundle / "exact-request.json")
        assert exact["model"] == admission["model"]
        assert runner.pilot.sha(runner.pilot.encode(exact)) == manifest["request_wire_sha256"]
        assert reserved[manifest["id"]]["request_sha256"] == manifest["request_wire_sha256"]
        serialized = json.dumps(exact)
        assert "adjudicator-only" not in serialized and "human_reviewer_questions" not in serialized
        if manifest["role"] == "evaluator":
            reviewed = json.loads(exact["messages"][1]["content"])
            assert reviewed == packet
        else:
            assert json.loads(exact["messages"][1]["content"])["fixed_context"] == fixed
        response = runner.load(bundle / "response.json")
        usage = response["usage"]
        total_input += usage["prompt_tokens"]
        total_output += usage["completion_tokens"]
        cached += usage.get("prompt_tokens_details", {}).get("cached_tokens", 0)
        expected = (usage["prompt_tokens"] * runner.pilot.INPUT_RATE
                    + usage["completion_tokens"] * runner.pilot.OUTPUT_RATE)
        assert runner.Decimal(settled[manifest["id"]]["usd"]) == expected
    gate = supported_publication_gate(
        accepted_intent=fixed["accepted_intent"], packet=packet,
        reviewed_packet_sha256=packet_digest(packet), evaluation=result["evaluation"],
        controls={"authorization": True, "provenance": True, "publication": True, "rights": True})
    assert result["gate"]["eligible"] == gate.eligible and result["gate"]["reason"] == gate.reason
    assert ledger.exposure() <= runner.FLOOR + runner.Decimal("1.00")
    assert ledger.exposure() == runner.Decimal(result["shared_conservative_debit_usd"])
    integrity = HERE / "execution/integrity.json"
    if integrity.exists():
        for relative, expected in runner.load(integrity)["files_sha256"].items():
            assert hashlib.sha256((HERE / relative).read_bytes()).hexdigest() == expected
    return {"status": "CP01_VERIFIED", "model_calls": len(models),
            "researcher_calls": sum(m["role"] == "researcher" for m in models),
            "evaluator_calls": sum(m["role"] == "evaluator" for m in models),
            "search_calls": len(manifests) - len(models), "source_inspections": len(original_sources),
            "unique_inspected_source_urls": len({s["url"] for s in original_sources}),
            "input_tokens": total_input, "cached_tokens": cached, "output_tokens": total_output,
            "incremental_conservative_usd": str(ledger.exposure() - runner.FLOOR),
            "shared_conservative_usd": str(ledger.exposure()), "unresolved_operations": 0,
            "semantic_warning": "INCONCLUSIVE; no completed balanced comparison. Integrity is not entailment."}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
