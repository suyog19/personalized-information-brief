"""Read-only offline evidence verification; no network or credentials."""

import base64
import json
from decimal import Decimal

from workbench import CASES, OVERALL, ROOT, TRANCHE, Ledger, digest, encode


def verify(root=ROOT):
    ledger = Ledger(root / "evidence/budget-ledger.jsonl")
    events = ledger.events()
    assert events and events[-1]["kind"] == "seal", "tranche must be sealed"
    exposure = ledger.exposure(events)
    assert exposure <= TRANCHE and exposure <= OVERALL
    reservations = {e["operation"]: e for e in events if e["kind"] == "reserve"}
    assert len(reservations) == sum(e["kind"] == "reserve" for e in events)
    assert len({e["fingerprint"] for e in reservations.values()}) == len(reservations)
    outcomes = {e["operation"]: e for e in events if e["kind"] == "outcome"}
    checked = []
    for p in sorted((root / "evidence").glob("*/manifest.json")):
        m = json.loads(p.read_text())
        op = m["evidence_id"]
        admission = reservations[op]
        req = p.parent / "request.json"
        res = p.parent / "response.json"
        assert digest(req.read_bytes()) == m["request_sha256"], op + " request hash"
        assert digest(res.read_bytes()) == m["response_sha256"], op + " response hash"
        assert (
            digest(encode(json.loads(req.read_text())))
            == m["fingerprint"]
            == admission["fingerprint"]
        )
        assert m["ledger"]["reserve_seq"] == admission["seq"]
        assert m["ledger"]["outcome_seq"] == outcomes[op]["seq"]
        assert Decimal(m["ledger"]["reserve_usd"]) == Decimal(admission["reserve_usd"])
        if op.startswith("PAR-EXEC-"):
            name = op.removeprefix("PAR-EXEC-")
            path, body, amount = CASES[name]
            actual = json.loads(req.read_text())
            assert actual["url"] == "https://api.parallel.ai" + path and actual["body"] == body
            assert Decimal(amount) == Decimal(admission["reserve_usd"])
        checked.append(op)
    assert set(checked) == set(reservations) == set(outcomes), "missing evidence/outcome"
    for case in CASES:
        assert "PAR-EXEC-" + case in checked
    archive = json.loads((root / "execution-source/workbench.json").read_text())
    source = base64.b64decode(archive["content"], validate=True)
    execution = json.loads((root / "execution-code.json").read_text())
    assert digest(source) == execution["workbench_sha256"], "executed source checksum"
    index = json.loads((root / "artifact-index.json").read_text())
    for path, h in index["sha256"].items():
        target = (root / path).resolve()
        assert target.is_relative_to(root.resolve()), "unsafe index path"
        assert digest(target.read_bytes()) == h, path + " integrity"
    return {
        "passed": True,
        "operations": len(checked),
        "artifacts": len(index["sha256"]),
        "retained_exposure_usd": str(exposure),
        "sealed": True,
        "network_calls": 0,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
