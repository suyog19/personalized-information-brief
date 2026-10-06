"""Compare fixed recorded Sol runs; no model calls or label updates."""

import hashlib
import json
from pathlib import Path

from pib.evaluation.calibration import import_labels
from pib.evaluation.graders.semantic import validate_grading
from pib.evaluation.harness import load_results
from pib.evaluation.models import Criterion, GraderResponse

ROOT = Path("evals/intent-formation/results")
OUT = ROOT / "final-fixed-sample-calibration-v0.3.2"
RUN = ROOT / "shared-semantics-sol-v0.3.2"
OLD = ROOT / "shared-semantics-sol-v0.3.1"
LABELS = ROOT / "calibration-human-adjudication-v0.3.2/labels.jsonl"
ACCEPTED = ROOT / "calibration-v0.2.2"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if not (OUT / "human-comparison").exists():
        import_labels(RUN, LABELS, OUT / "human-comparison")
    comparison = read(OUT / "human-comparison/comparison.json")
    rows = {r.scenario_id: r.model_dump(mode="json") for r in load_results(RUN)}
    old = {r.scenario_id: r.model_dump(mode="json") for r in load_results(OLD)}
    accepted = {r.scenario_id: r.model_dump(mode="json") for r in load_results(ACCEPTED)}
    identity = read(RUN / "run.json")
    old_identity = read(OLD / "run.json")
    for field in (
        "source_results_sha256",
        "selection_sha256",
        "source_evidence_sha256",
        "intent_semantics_version",
        "shared_semantic_instructions_sha256",
        "grader_schema_version",
    ):
        assert identity[field] == old_identity[field], field
    changes = []
    errors = []
    calls = []
    reconciled_changes = []
    for i, r in rows.items():
        previous = {g["criterion"]: g["judgment"] for g in old[i]["semantic_graders"]}
        for g in r["semantic_graders"]:
            if previous[g["criterion"]] != g["judgment"]:
                changes.append(
                    {
                        "case": i,
                        "criterion": g["criterion"],
                        "before": previous[g["criterion"]],
                        "after": g["judgment"],
                    }
                )
        if old[i]["whole_intent_result"] != r["whole_intent_result"]:
            changes.append(
                {
                    "case": i,
                    "criterion": "WHOLE",
                    "before": old[i]["whole_intent_result"],
                    "after": r["whole_intent_result"],
                }
            )
        record = read(RUN / f"{i}-trial-1.evidence.json")
        calls.extend(record["grader_calls"])
        raw = {
            g["judgment"]["criterion"]: g["judgment"]["judgment"]
            for g in record["independent_grader_outputs"]
        }
        for g in record["grader_outputs"]:
            if raw[g["judgment"]["criterion"]] != g["judgment"]["judgment"]:
                reconciled_changes.append(
                    {
                        "case": i,
                        "criterion": g["judgment"]["criterion"],
                        "raw": raw[g["judgment"]["criterion"]],
                        "reconciled": g["judgment"]["judgment"],
                    }
                )
        for call in record["grader_calls"]:
            try:
                validate_grading(
                    GraderResponse.model_validate(call["response"]["output"]),
                    Criterion(call["input"]["criterion"]),
                    record["grader_evidence_sources"],
                )
            except (ValueError, KeyError) as error:
                errors.append(
                    {"case": i, "criterion": call["input"]["criterion"], "error": str(error)}
                )
    perfect = (
        comparison["whole_result_agreement"]["numerator"] == 12
        and all(v["agreement_count"] == 12 for v in comparison["criterion_agreement"].values())
        and not errors
        and all(
            set(r["hard_violation_codes"]) == set(accepted[i]["hard_violation_codes"])
            and set(r["failure_classes"]) == set(accepted[i]["failure_classes"])
            for i, r in rows.items()
        )
    )
    report = {
        "grader_prompt_version": "grader-v0.3.2",
        "model": "gpt-6-sol",
        "intent_semantics_version": "v0.1",
        "implementation_sha": identity["implementation_sha"],
        "new_agent_calls": 0,
        "new_grader_calls": len(calls),
        "human_labels_path": str(LABELS),
        "human_labels_sha256": sha(LABELS),
        "whole_result_agreement": comparison["whole_result_agreement"],
        "criterion_agreement": comparison["criterion_agreement"],
        "total_criterion_agreement": sum(
            v["agreement_count"] for v in comparison["criterion_agreement"].values()
        ),
        "changed_verdicts": changes,
        "validation_errors": errors,
        "reconciliation_changes": reconciled_changes,
        "hard_code_set_agreement_with_accepted": sum(
            set(r["hard_violation_codes"]) == set(accepted[i]["hard_violation_codes"])
            for i, r in rows.items()
        ),
        "failure_class_set_agreement_with_accepted": sum(
            set(r["failure_classes"]) == set(accepted[i]["failure_classes"])
            for i, r in rows.items()
        ),
        "diagnostic_changes": [
            {
                "case": i,
                "before_hard": old[i]["hard_violation_codes"],
                "after_hard": r["hard_violation_codes"],
                "before_failures": old[i]["failure_classes"],
                "after_failures": r["failure_classes"],
            }
            for i, r in rows.items()
            if old[i]["hard_violation_codes"] != r["hard_violation_codes"]
            or old[i]["failure_classes"] != r["failure_classes"]
        ],
        "human_calibrated": perfect,
        "calibration_scope": (
            "Only the fixed 12 calibration-v0.1-r2 Agent records against unchanged "
            "calibration-human-adjudication-v0.3.2 labels. No broader DEV generalization, "
            "Validation accuracy, repeated-trial evaluator reliability or HOLDOUT claim."
        ),
        "run_sha256": sha(RUN / "run.json"),
        "results_sha256": sha(RUN / "results.jsonl"),
        "usage": read(RUN / "aggregate.json")["regrade_usage"],
        "elapsed_seconds": read(RUN / "completion.json")["elapsed_seconds"],
    }
    assert len(rows) == 12 and len(calls) == 120
    (OUT / "calibration-status.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    # The raw measured run retains its at-execution pending status. This derived
    # fixed-scope comparison can record the user's conditional acceptance.
    comparison["human_calibrated"] = perfect
    comparison["calibration_scope"] = report["calibration_scope"]
    comparison["note"] = (
        "Fixed-sample conditional human acceptance recorded only if the complete "
        "unchanged-label comparison meets all stated gates."
    )
    (OUT / "human-comparison/comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
