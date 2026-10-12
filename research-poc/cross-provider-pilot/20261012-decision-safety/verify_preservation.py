"""Read-only byte integrity check, including the three permanent local ledgers."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASE = "e5c9a6fe258a2bb7aa4c3ebce3053479182bfc90"
PROTECTED = [f"research-poc/cross-provider-pilot/{name}" for name in (
    "20261012", "20261012-context", "20261012-evaluator-calibration")]


def snapshot():
    subprocess.run(["git", "diff", "--exit-code", BASE, "--", *PROTECTED],
                   cwd=REPO, check=True, capture_output=True)
    paths = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE,
                                     "--", *PROTECTED], cwd=REPO, text=True).splitlines()
    hashes = {path: hashlib.sha256((REPO / path).read_bytes()).hexdigest() for path in paths}
    state = Path(os.environ["LOCALAPPDATA"]) / "PII-Research-Budgets"
    ledgers = {}
    for name, saved in (
        ("cross-provider-pilot-20261012", "20261012/ledger-snapshot.jsonl"),
        ("cross-provider-pilot-20261012-context-reasoning-v1",
         "20261012-context/reasoning-check/ledger-snapshot.jsonl"),
        ("cross-provider-pilot-20261012-evaluator-calibration-v1",
         "20261012-evaluator-calibration/execution/ledger-snapshot.jsonl"),
    ):
        actual = (state / name / "ledger.jsonl").read_bytes()
        if actual != (HERE.parent / saved).read_bytes():
            raise ValueError(f"permanent ledger differs from frozen snapshot: {name}")
        ledgers[name] = hashlib.sha256(actual).hexdigest()
    return {"baseline_commit": BASE, "tracked_protected_file_count": len(paths),
            "protected_byte_hash_manifest_sha256": hashlib.sha256(json.dumps(
                hashes, sort_keys=True).encode()).hexdigest(),
            "permanent_ledgers_sha256": ledgers,
            "conservative_debit_usd": "0.0785380", "remaining_usd": "4.9214620",
            "new_paid_calls": 0, "new_experimental_spend_usd": "0"}


if __name__ == "__main__":
    actual = snapshot()
    expected = json.loads((HERE / "preservation.json").read_text(encoding="utf-8"))
    if actual != expected:
        raise ValueError("preservation snapshot changed")
    print(json.dumps({"preservation": "PASS", **actual}, indent=2))
