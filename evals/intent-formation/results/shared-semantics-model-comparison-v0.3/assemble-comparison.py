"""Reproduce a fixed-output comparison; makes no model calls and changes no labels."""

import hashlib
import json
from pathlib import Path
from statistics import median

from pib.evaluation.calibration import import_labels
from pib.evaluation.graders.semantic import resolve_reference, validate_grading
from pib.evaluation.harness import load_results
from pib.evaluation.models import Criterion, GraderResponse

ROOT = Path("evals/intent-formation/results")
OUT = ROOT / "shared-semantics-model-comparison-v0.3"
LABELS = ROOT / "calibration-v0.1-r2/labels.jsonl"
ACCEPTED = ROOT / "calibration-v0.2.2"
PRICING = Path("docs/implementation/evaluator-pricing-2026-10-06.json")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(model):
    path = ROOT / f"shared-semantics-{model}-v0.3"
    human = path / "human-comparison"
    if not human.exists():
        import_labels(path, LABELS, human)
    comparison = read(human / "comparison.json")
    rows = {r.scenario_id: r.model_dump(mode="json") for r in load_results(path)}
    accepted = {r.scenario_id: r.model_dump(mode="json") for r in load_results(ACCEPTED)}
    records = {i: read(path / f"{i}-trial-1.evidence.json") for i in rows}
    calls = [c for r in records.values() for c in r["grader_calls"]]
    invalid_refs = []
    invalid_calls = []
    ref_count = 0
    for i, record in records.items():
        sources = record["grader_evidence_sources"]
        for call in record["grader_calls"]:
            criterion = call["input"]["criterion"]
            if "response" not in call:
                invalid_calls.append(
                    {"case": i, "criterion": criterion, "error": call.get("error")}
                )
                continue
            raw = call["response"]["output"]
            grade = GraderResponse.model_validate(raw)
            refs = list(grade.judgment.evidence) + list(grade.specification_evidence)
            refs += [ref for f in grade.findings for ref in f.evidence]
            refs += [ref for a in grade.judgment.assertion_results for ref in a.evidence]
            for ref in refs:
                ref_count += 1
                try:
                    resolve_reference(ref, sources)
                except (ValueError, KeyError, IndexError, TypeError) as error:
                    invalid_refs.append(
                        {
                            "case": i,
                            "criterion": criterion,
                            "reference": ref.model_dump(mode="json"),
                            "error": str(error),
                        }
                    )
            try:
                validate_grading(grade, Criterion(criterion), sources)
            except ValueError as error:
                invalid_calls.append({"case": i, "criterion": criterion, "error": str(error)})
    usage = read(path / "aggregate.json")["regrade_usage"]["grader"]
    latencies = [c["response"]["usage"]["latency_ms"] for c in calls if "response" in c]
    rates = read(PRICING)["models"][f"gpt-6-{model}"]
    estimate = (
        usage["input_tokens"] * rates["input_usd_per_million"]
        + usage["output_tokens"] * rates["output_usd_per_million"]
    ) / 1_000_000
    review_changes = []
    for i, record in records.items():
        raw = {
            g["judgment"]["criterion"]: g["judgment"]["judgment"]
            for g in record["independent_grader_outputs"]
        }
        for g in record["grader_outputs"]:
            c = g["judgment"]["criterion"]
            v = g["judgment"]["judgment"]
            if raw[c] != v:
                review_changes.append({"case": i, "criterion": c, "raw": raw[c], "reconciled": v})
    human_by_id = {c["scenario_id"]: c for c in comparison["comparisons"]}
    raw_agreement = sum(
        c["response"]["output"]["judgment"]["judgment"]
        == human_by_id[i]["criteria"][c["input"]["criterion"]]["human"]
        for i, record in records.items()
        for c in record["grader_calls"]
        if "response" in c
    )
    return {
        "raw_judgment_agreement_count": raw_agreement,
        "comparison": comparison,
        "results": rows,
        "run": read(path / "run.json"),
        "usage": usage,
        "wall_seconds": read(path / "completion.json")["elapsed_seconds"],
        "median_call_ms": median(latencies),
        "mean_call_ms": sum(latencies) / len(latencies),
        "invalid_references": invalid_refs,
        "reference_count": ref_count,
        "invalid_grader_calls": invalid_calls,
        "reconciliation_changes": review_changes,
        "hard_code_agreement_with_accepted": sum(
            set(r["hard_violation_codes"]) == set(accepted[i]["hard_violation_codes"])
            for i, r in rows.items()
        ),
        "failure_class_agreement_with_accepted": sum(
            set(r["failure_classes"]) == set(accepted[i]["failure_classes"])
            for i, r in rows.items()
        ),
        "hard_code_changes_from_accepted": [
            {
                "case": i,
                "accepted": accepted[i]["hard_violation_codes"],
                "new": r["hard_violation_codes"],
            }
            for i, r in rows.items()
            if set(r["hard_violation_codes"]) != set(accepted[i]["hard_violation_codes"])
        ],
        "failure_class_changes_from_accepted": [
            {"case": i, "accepted": accepted[i]["failure_classes"], "new": r["failure_classes"]}
            for i, r in rows.items()
            if set(r["failure_classes"]) != set(accepted[i]["failure_classes"])
        ],
        "estimated_usd": estimate,
        "projected_710_calls_usd": estimate * 710 / len(calls),
    }


def main():
    sol, luna = summarize("sol"), summarize("luna")
    for key in (
        "implementation_sha",
        "source_results_sha256",
        "selection_sha256",
        "source_evidence_sha256",
        "grader_prompt_version",
        "intent_semantics_version",
        "shared_semantic_instructions_sha256",
        "grader_instructions_sha256",
        "grader_schema_version",
        "combined_rubric_sha256",
    ):
        assert sol["run"][key] == luna["run"][key], key
    inputs_verified = 0
    for i in sol["results"]:
        a = read(ROOT / f"shared-semantics-sol-v0.3/{i}-trial-1.evidence.json")
        b = read(ROOT / f"shared-semantics-luna-v0.3/{i}-trial-1.evidence.json")
        for ca, cb in zip(a["grader_calls"], b["grader_calls"], strict=True):
            assert ca["input"] == cb["input"] and ca["schema_sha256"] == cb["schema_sha256"]
            assert ca["max_output_tokens"] == cb["max_output_tokens"]
            inputs_verified += 1
    dimensions = []
    for a, b in zip(
        sol["comparison"]["comparisons"], luna["comparison"]["comparisons"], strict=True
    ):
        assert a["scenario_id"] == b["scenario_id"]
        for c in ["WHOLE"] + list(Criterion):
            h, s, luna_verdict = (
                (a["human"], a["model"], b["model"])
                if c == "WHOLE"
                else (
                    a["criteria"][c]["human"],
                    a["criteria"][c]["model"],
                    b["criteria"][c]["model"],
                )
            )
            status = (
                "both agree with each other"
                if s == luna_verdict == h
                else (
                    "both differ from human"
                    if s != h and luna_verdict != h
                    else ("Sol matches human" if s == h else "Luna matches human")
                )
            )
            dimensions.append(
                {
                    "case": a["scenario_id"],
                    "dimension": c,
                    "human": h,
                    "sol": s,
                    "luna": luna_verdict,
                    "classification": status,
                    "sol_luna_disagree": s != luna_verdict,
                }
            )
    result = {
        "agent_calls": 0,
        "grader_calls": 240,
        "identical_call_inputs_verified": inputs_verified,
        "human_labels_sha256": sha(LABELS),
        "pricing": read(PRICING),
        "pricing_sha256": sha(PRICING),
        "sol": sol,
        "luna": luna,
        "all_dimensions": dimensions,
        "disagreements_or_joint_human_mismatches": [
            d for d in dimensions if d["sol"] != d["luna"] or d["sol"] != d["human"]
        ],
        "sol_luna_estimated_cost_ratio": sol["estimated_usd"] / luna["estimated_usd"],
    }
    (OUT / "comparison.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(
        json.dumps(
            {
                k: {
                    "whole": v["comparison"]["whole_result_agreement"],
                    "hard": v["hard_code_agreement_with_accepted"],
                    "failure": v["failure_class_agreement_with_accepted"],
                    "usage": v["usage"],
                    "seconds": v["wall_seconds"],
                    "estimate": v["estimated_usd"],
                    "invalid_refs": len(v["invalid_references"]),
                }
                for k, v in [("sol", sol), ("luna", luna)]
            },
            indent=2,
        )
    )
    print(json.dumps(result["disagreements_or_joint_human_mismatches"], indent=2))


if __name__ == "__main__":
    main()
