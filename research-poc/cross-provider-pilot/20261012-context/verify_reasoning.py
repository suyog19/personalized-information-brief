"""Offline audit of the exact model bodies, fixed inputs and new ledger."""
import json
from decimal import Decimal

from reasoning_check import ORIGINAL, ROOT, original, load
from validate_context import HERE, read_fixture, validated_projection


def main():
    folder = HERE / "reasoning-check"
    admission = load(folder / "admission.json")
    for name, expected in admission["pins"].items():
        assert original.sha((ROOT / name).read_bytes()) == expected, name
    rows = [json.loads(line) for line in (folder / "ledger-snapshot.jsonl").read_text(encoding="utf-8").splitlines()]
    previous = "0" * 64
    holds, costs = {}, {}
    for row in rows:
        content = {k: v for k, v in row.items() if k != "hash"}
        assert content["previous"] == previous and original.sha(original.encode(content)) == row["hash"]
        previous = row["hash"]
        if row["event"] == "reserve":
            assert set(holds) == set(costs)
            assert row["id"] not in holds
            holds[row["id"]] = Decimal(row["usd"])
            assert Decimal("0.0620056") + sum(costs.values()) + holds[row["id"]] <= Decimal("1")
        else:
            assert row["event"] == "reconcile" and row["id"] in holds and row["id"] not in costs
            costs[row["id"]] = Decimal(row["usd"])
            assert costs[row["id"]] <= holds[row["id"]]
    assert len(holds) == len(costs) == 2
    fixed = validated_projection(read_fixture())
    run = folder / "evidence/SF-01-fixed-context-syntax-only-v1"
    assert load(run / "fixed-context.json") == fixed
    source = load(ORIGINAL / "evidence/SF-01-C/source-1.json")
    assert original.sha(source["text"].encode()) == source["text_sha256"]
    researcher_body = load(run / "researcher-exact-request.json")
    evaluator_body = load(run / "evaluator-exact-request.json")
    assert json.loads(researcher_body["messages"][1]["content"])["fixed_context"] == fixed
    inspected = json.loads(researcher_body["messages"][2]["content"].split(": ", 1)[1])
    assert inspected == source
    packet = json.loads(evaluator_body["messages"][1]["content"])
    assert packet["fixed_context"] == fixed and packet["original_inspected_observations"] == [source]
    result = load(run / "result.json")
    assert packet["proposal"] == result["researcher"]
    manifests = sorted(run.glob("*/manifest.json"))
    assert len(manifests) == 2
    for manifest_path, body in zip(manifests, [researcher_body, evaluator_body]):
        manifest = load(manifest_path)
        assert manifest["provider"] == "openai" and manifest["http_status"] == 200
        assert manifest["request_wire_sha256"] == original.sha(original.encode(body))
        response = load(manifest_path.parent / "response.json")
        usage = response["usage"]
        estimate = Decimal(usage["prompt_tokens"]) * original.INPUT_RATE + Decimal(usage["completion_tokens"]) * original.OUTPUT_RATE
        assert estimate == costs[manifest["id"]]
    assert result["provider_search_calls"] == result["new_source_acquisitions"] == 0
    assert Decimal(result["shared_conservative_debit_usd"]) == Decimal("0.0620056") + sum(costs.values())
    for filename, expected in load(folder / "integrity.json").items():
        assert original.sha((folder / filename).read_bytes()) == expected, filename
    print(json.dumps({"status": "FOLLOWUP_VERIFIED", "model_calls": 2, "search_calls": 0,
                      "new_source_acquisitions": 0, "new_estimated_debit_usd": str(sum(costs.values())),
                      "shared_conservative_debit_usd": result["shared_conservative_debit_usd"],
                      "semantic_warning": "Researcher and evaluator repeated unsupported first-introduction approval."}))


if __name__ == "__main__":
    main()
