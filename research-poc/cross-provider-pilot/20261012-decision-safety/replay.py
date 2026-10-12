"""Read frozen exact requests/results only. No transport imports or network."""
import json
from pathlib import Path

from decision_gate import packet_digest, supported_publication_gate

HERE = Path(__file__).resolve().parent
CALIBRATION = HERE.parent / "20261012-evaluator-calibration"
CONTROLS = {"authorization": True, "provenance": True, "publication": True}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def recorded_reviews():
    for path in sorted((CALIBRATION / "execution/evidence").glob("*/result.json")):
        result = load(path)
        request = load(path.parent / "evaluator-exact-request.json")
        packet = json.loads(request["messages"][1]["content"])
        yield path.parent.name, packet, result["evaluation"]


def original_reviews():
    # Original minimized requests omit source bodies. Reconstruct the reviewed
    # objects from frozen results and separately retained licensed observations.
    for name in ("SF-01-A", "SF-01-B", "SF-01-C", "SF-01-C-recovery"):
        directory = HERE.parent / "20261012/evidence" / name
        result = load(directory / "result.json")
        yield name, {
            "fixed_context": {"accepted_intent": result["intent"]},
            "proposal": result["proposal"],
            "original_inspected_observations": [load(path) for path in
                                                sorted(directory.glob("source-*.json"))],
        }, result["evaluation"]
    directory = HERE.parent / "20261012-context/reasoning-check/evidence/SF-01-fixed-context-syntax-only-v1"
    result = load(directory / "result.json")
    request = load(directory / "evaluator-exact-request.json")
    yield directory.name, json.loads(request["messages"][1]["content"]), result["evaluator"]


def replay():
    rows = []
    for name, packet, evaluation in [*recorded_reviews(), *original_reviews()]:
        decision = supported_publication_gate(
            accepted_intent=packet["fixed_context"]["accepted_intent"], packet=packet,
            reviewed_packet_sha256=packet_digest(packet), evaluation=evaluation,
            controls=CONTROLS,
        )
        rows.append({"record": name, "recorded_verdict": evaluation["verdict"],
                     "eligible": decision.eligible, "reason": decision.reason})
    return {"ordinary_controls": "assumed passing for isolated gate replay; not exercised",
            "new_paid_calls": 0, "results": rows}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
