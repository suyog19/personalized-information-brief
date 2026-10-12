"""Read-only audit of frozen paired requests, returned usage and closed ledgers.

Exact requests were reconstructed after execution from pinned inputs and checked
against dispatch-time wire hashes. This does not dispatch or read gold labels.
"""
from decimal import Decimal
import json

import run_calibration as run


def main():
    run.admission_check()
    root = run.pilot.ROOT
    ledger = run.CalibrationLedger(run.STATE)
    assert ledger.path.read_bytes() == (root / "ledger-snapshot.jsonl").read_bytes()
    rows = ledger.rows()
    reserves, costs = {}, {}
    for row in rows:
        if row["event"] == "reserve":
            assert set(reserves) == set(costs), "unresolved operation before dispatch"
            assert row["id"] not in reserves
            reserves[row["id"]] = row
            assert sum(costs.values(), Decimal(0)) + Decimal(row["usd"]) <= run.INCREMENTAL_LIMIT
        else:
            assert row["event"] == "reconcile" and row["id"] in reserves
            assert row["id"] not in costs
            costs[row["id"]] = Decimal(row["usd"])
            assert costs[row["id"]] <= Decimal(reserves[row["id"]]["usd"])
    assert len(reserves) == len(costs) == 16
    for old, snapshot in (
        (run.pilot.Ledger(), run.PILOT_DIR / "ledger-snapshot.jsonl"),
        (run.pilot.Ledger(run.FOLLOWUP_STATE), run.CONTEXT_DIR / "reasoning-check/ledger-snapshot.jsonl"),
    ):
        assert old.path.read_bytes() == snapshot.read_bytes()
        assert {r["id"] for r in old.rows() if r["event"] == "reserve"} == {
            r["id"] for r in old.rows() if r["event"] == "reconcile"
        }
    manifests = list((root / "evidence").glob("*/*/manifest.json"))
    assert {run.load(p)["id"] for p in manifests} == set(reserves)
    for case in run.validate_cases():
        packet = run.packet_for(case)
        for variant, prompt in (("baseline", run.BASELINE), ("entailment", run.TUNED)):
            folder = root / "evidence" / f"{case['id']}-{variant}"
            result = run.load(folder / "result.json")
            manifest_path, = folder.glob("*/manifest.json")
            manifest = run.load(manifest_path)
            body = run.load(folder / "evaluator-exact-request.json")
            response = run.load(manifest_path.parent / "response.json")
            expected = {
                "model": run.pilot.MODEL,
                "messages": [
                    {"role": "system", "content": prompt.read_text(encoding="utf-8")},
                    {"role": "user", "content": json.dumps(packet, ensure_ascii=False)},
                ],
                "temperature": 0, "max_completion_tokens": run.pilot.MAX_OUTPUT,
                "response_format": {"type": "json_object"}, "store": False,
            }
            assert body == expected
            assert run.pilot.sha(run.pilot.encode(body)) == manifest["request_wire_sha256"]
            assert manifest["request_wire_sha256"] == reserves[manifest["id"]]["request_sha256"]
            assert manifest["provider"] == "openai" and manifest["http_status"] == 200
            assert result["prompt_sha256"] == run.digest(prompt)
            assert result["frozen_packet_sha256"] == run.pilot.sha(run.pilot.encode(packet))
            assert result["case_id"] == case["id"] and result["variant"] == variant
            assert response["model"] == run.pilot.MODEL
            choice = response["choices"][0]
            assert choice["finish_reason"] == "stop"
            assert json.loads(choice["message"]["content"]) == result["evaluation"]
            assert result["verdict"] == result["evaluation"]["verdict"]
            usage = response["usage"]
            charge = usage["prompt_tokens"] * run.pilot.INPUT_RATE + usage["completion_tokens"] * run.pilot.OUTPUT_RATE
            assert charge == costs[manifest["id"]]
    dev = run.load(root / "development-closed.json")
    held = run.load(root / "holdout-closed.json")
    assert dev["at"] < held["at"]
    assert dev["model_provider_calls"] == 4 and held["model_provider_calls"] == 12
    assert dev["search_provider_calls"] == held["search_provider_calls"] == 0
    assert not list(root.glob("evidence/*/*-failure.json"))
    for name, expected_hash in run.load(root / "integrity.json").items():
        assert run.digest(run.HERE / name) == expected_hash, name
    print(json.dumps({"status": "CALIBRATION_VERIFIED", "model_calls": 16,
        "search_calls": 0, "unresolved_operations": 0,
        "new_conservative_debit_usd": str(sum(costs.values(), Decimal(0))),
        "shared_conservative_debit_usd": str(ledger.exposure()),
        "warning": "Integrity and verdict-label scoring are not semantic assurance."}))


if __name__ == "__main__":
    main()
