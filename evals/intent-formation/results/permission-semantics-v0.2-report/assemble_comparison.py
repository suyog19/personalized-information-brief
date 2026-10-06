"""Read-only comparison of frozen runs; never changes judgments or human labels."""

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path("evals/intent-formation/results")
OUTPUT = ROOT / "permission-semantics-v0.2-report"
PAIRS = {
    "development": ("development-corpus-v0.2-r3", "permission-semantics-v0.2-development"),
    "validation": ("validation-corpus-v0.2", "permission-semantics-v0.2-validation"),
}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def partition_comparison(old_path, new_path):
    old, new = read_json(old_path / "aggregate.json"), read_json(new_path / "aggregate.json")
    old_run, new_run = read_json(old_path / "run.json"), read_json(new_path / "run.json")
    methodology_keys = [
        "corpus_sha256",
        "rubric_sha256",
        "result_schema_sha256",
        "grader_prompt_version",
        "grader_schema_version",
        "grader_concurrency",
        "trials",
        "scenario_ids",
    ]
    methodology = {key: old_run[key] == new_run[key] for key in methodology_keys}
    assert all(methodology.values()), methodology
    assert old_run["agent_configuration"] == new_run["agent_configuration"]
    assert old_run["grader_configuration"] == new_run["grader_configuration"]
    metrics = [
        "whole_intent_pass_rate",
        "whole_intent_consistent_pass_rate",
        "hard_semantic_violation_rate",
        "hard_violation_codes",
        "criterion_rates",
        "failure_classes",
        "whole_intent_results",
        "fidelity_review_catch_rate",
        "unnecessary_clarification_rate",
        "missed_blocking_clarification_rate",
        "review_required_count",
        "usage",
        "wall_time_ms",
    ]
    scenario_changes = {
        scenario: {"before": before, "after": new["scenario_trial_results"][scenario]}
        for scenario, before in old["scenario_trial_results"].items()
        if before != new["scenario_trial_results"][scenario]
    }
    regressions = []
    improvements = []
    for scenario, change in scenario_changes.items():
        old_pass, new_pass = change["before"].count("PASS"), change["after"].count("PASS")
        if new_pass < old_pass:
            regressions.append(scenario)
        elif new_pass > old_pass:
            improvements.append(scenario)
    diagnoses = []
    for result_path in sorted(new_path.glob("*.result.json")):
        result = read_json(result_path)
        if result["whole_intent_result"] != "PASS":
            diagnoses.append(
                {
                    "scenario": result["scenario_id"],
                    "trial": result["trial_index"],
                    "whole": result["whole_intent_result"],
                    "hard_codes": result["hard_violation_codes"],
                    "failure_classes": result["failure_classes"],
                    "notes": result["notes"],
                    "checks": [
                        c for c in result["deterministic_checks"] if c["judgment"] == "FAIL"
                    ],
                    "grades": [
                        g
                        for g in result["semantic_graders"]
                        if g["judgment"] in ("FAIL", "UNCERTAIN")
                    ],
                }
            )
    records = [read_json(p) for p in sorted(new_path.glob("*.evidence.json"))]
    decisions = Counter(
        r.get("agent_step", {}).get("decision", {}).get("action", "ERROR") for r in records
    )
    old_records = [read_json(p) for p in sorted(old_path.glob("*.evidence.json"))]
    old_decisions = Counter(
        r.get("agent_step", {}).get("decision", {}).get("action", "ERROR") for r in old_records
    )
    review_statuses = Counter(
        call["response"]["output"]["status"]
        for r in records
        for call in r["model_calls"]
        if call["prompt_version"].startswith("fidelity-") and "response" in call
    )
    validation_groups = {}
    for label in ("before", "after"):
        source = old if label == "before" else new
        patterns = list(source["scenario_trial_results"].values())
        validation_groups[label] = {
            "PASS3": sum(p == ["PASS"] * 3 for p in patterns),
            "FAIL3": sum(p == ["FAIL"] * 3 for p in patterns),
            "REVIEW_REQUIRED3": sum(p == ["REVIEW_REQUIRED"] * 3 for p in patterns),
            "mixed": sum(len(set(p)) > 1 for p in patterns),
        }
    return {
        "methodology_unchanged": methodology,
        "implementation_sha": new_run["implementation_sha"],
        "metrics": {key: {"before": old[key], "after": new[key]} for key in metrics},
        "scenario_changes": scenario_changes,
        "pass_count_regressions": regressions,
        "pass_count_improvements": improvements,
        "three_trial_groups": validation_groups,
        "decisions": {"before": dict(old_decisions), "after": dict(decisions)},
        "review_statuses": dict(review_statuses),
        "diagnoses": diagnoses,
    }


def main():
    report = {
        name: partition_comparison(ROOT / before, ROOT / after)
        for name, (before, after) in PAIRS.items()
    }
    write_json(OUTPUT / "comparison.json", report)
    ledger = {}
    for name, (_, path) in PAIRS.items():
        aggregate = read_json(ROOT / path / "aggregate.json")
        ledger[name] = {"usage": aggregate["usage"], "wall_time_ms": aggregate["wall_time_ms"]}
    ledger["smoke"] = read_json(ROOT / "permission-semantics-v0.2-smoke" / "summary.json")
    write_json(OUTPUT / "usage-ledger.json", ledger)
    hashes = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for _, path in PAIRS.values()
        for p in sorted((ROOT / path).glob("*"))
        if p.is_file()
    }
    write_json(OUTPUT / "evidence-sha256.json", hashes)
    for name, item in report.items():
        print(
            name,
            json.dumps(
                {
                    "pass": item["metrics"]["whole_intent_pass_rate"],
                    "hard": item["metrics"]["hard_semantic_violation_rate"],
                    "changes": item["scenario_changes"],
                    "groups": item["three_trial_groups"],
                }
            ),
        )


if __name__ == "__main__":
    main()
