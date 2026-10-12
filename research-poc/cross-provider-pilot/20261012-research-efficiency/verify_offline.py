"""Offline demonstration reproducibility and byte-preservation checks."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from demo import demonstrate
from run_cp01 import PRIOR, StageLedger, STATE, pilot, prior_closure

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = "a770e740ae280c1a6a5f3e486b9d5d2f6a9c4c85"
PROTECTED = [f"research-poc/cross-provider-pilot/{name}" for name in (
    "20261012", "20261012-context", "20261012-evaluator-calibration",
    "20261012-decision-safety", "20261012-cp01")]


def preservation():
    subprocess.run(["git", "diff", "--exit-code", BASE, "--", *PROTECTED],
                   cwd=REPO, check=True, capture_output=True)
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE, "--", *PROTECTED],
                                    cwd=REPO, text=True).splitlines()
    hashes = {p: hashlib.sha256((REPO / p).read_bytes()).hexdigest() for p in paths}
    prior_closure()
    ledgers = {}
    for name, snapshot in (*PRIOR, (STATE.name, "20261012-cp01/execution/ledger-snapshot-C.jsonl")):
        actual = (pilot.STATE.parent / name / "ledger.jsonl").read_bytes()
        assert actual == (HERE.parent / snapshot).read_bytes()
        ledgers[name] = hashlib.sha256(actual).hexdigest()
    ledger = StageLedger(STATE)  # read only; no entering a lock or appending
    rows = ledger.rows()
    assert {r["id"] for r in rows if r["event"] == "reserve"} == {
        r["id"] for r in rows if r["event"] == "reconcile"}
    assert str(ledger.exposure()) == "0.1511420"
    return {"baseline_commit": BASE, "protected_file_count": len(paths),
            "protected_bytes_manifest_sha256": hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
            "permanent_ledgers_sha256": ledgers, "shared_conservative_usd": "0.1511420",
            "remaining_shared_usd": "4.8488580", "new_paid_calls": 0,
            "new_external_source_acquisitions": 0, "new_spend_usd": "0"}


def verify():
    assert preservation() == json.loads((HERE / "preservation.json").read_text(encoding="utf-8"))
    assert demonstrate() == json.loads((HERE / "demonstration.json").read_text(encoding="utf-8"))
    for path in HERE.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            raw = path.read_bytes()
            for name in ("OPENAI_API_KEY", "PERPLEXITY_API_KEY", "FIRECRAWL_API_KEY"):
                if os.environ.get(name):
                    assert os.environ[name].encode() not in raw
    return {"status": "OFFLINE_DEMONSTRATION_AND_PRESERVATION_PASS", **preservation()}


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
