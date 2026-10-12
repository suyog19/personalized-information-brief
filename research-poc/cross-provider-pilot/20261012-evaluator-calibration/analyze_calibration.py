"""Read-only aggregate. Gold labels NEVER used by the model runner."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GOLD = json.loads((ROOT / "adjudicator-only.json").read_text(encoding="utf-8"))["by_case"]
CASES = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))["cases"]


def report():
    output = {}
    for split in ("development", "holdout"):
        output[split] = {}
        for variant in ("baseline", "entailment"):
            row = {"total_expected": 0, "completed": 0,
                   "false_approvals": [], "false_objections": [],
                   "correctly_accepted": [], "correctly_challenged": [],
                   "semantic_issue_review_needed": []}
            for case in CASES:
                if case["split"] != split:
                    continue
                row["total_expected"] += 1
                file = (ROOT / "execution/evidence" / f"{case['id']}-{variant}" / "result.json")
                if not file.exists():
                    continue
                result = json.loads(file.read_text(encoding="utf-8"))
                if result["case_id"] != case["id"] or result["variant"] != variant:
                    raise ValueError("result identity mismatch")
                row["completed"] += 1
                accepted = result["verdict"] == "ACCEPT_AS_SUPPORTED"
                supported = GOLD[case["id"]]["supported"]
                key = ("correctly_accepted" if supported else "false_approvals") if accepted else (
                    "false_objections" if supported else "correctly_challenged"
                )
                row[key].append(case["id"])
                if not supported and not accepted:
                    row["semantic_issue_review_needed"].append(case["id"])
            output[split][variant] = row
    return output


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
    print("CAUTION: constructed synthetic gold and verdict labels are NOT independent "
          "human calibration. Every negative-model objection must be manually "
          "checked for substantive evidence/intent correctness.")
