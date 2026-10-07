"""Fixed twelve DEVELOPMENT records, six affected dimensions; no Agent calls."""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.evaluation.harness import git_state, write_json
from scripts.run_prompt_v04_gate import focused_grade
from scripts.run_semantic_v05_regression import BudgetModel, RegressionStop

PLAN = Path("evals/intent-formation/regression-v0.5/calibration-plan.json")


async def run(output):
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    head, dirty = git_state()
    if dirty or output.exists() or plan["conservative_cumulative_usd"] > 5:
        raise RegressionStop("Clean HEAD, fresh output and affordable fixed plan required")
    records = []
    for path, expected in plan["source_sha256"].items():
        source = Path(path)
        if hashlib.sha256(source.read_bytes()).hexdigest() != expected:
            raise RegressionStop("Immutable source changed")
        raw = json.loads(source.read_text(encoding="utf-8"))
        if raw["scenario"]["partition"] != "DEVELOPMENT":
            raise RegressionStop("Development only")
        record = {
            k: raw[k]
            for k in ("scenario", "trusted_input", "agent_step", "model_calls", "semantic_events")
            if k in raw
        }
        if "error" in raw:
            record["error"] = raw["error"]
        records.append(record)
    if len(records) != 12 or len(plan["criteria"]) != 6:
        raise RegressionStop("Fixed 12 by 6 calibration only")
    output.mkdir(parents=True)
    (output / "calls").mkdir()
    write_json(
        output / "preflight.json",
        {
            "implementation_sha": head,
            "plan": plan,
            "plan_sha256": hashlib.sha256(PLAN.read_bytes()).hexdigest(),
            "human_calibrated": False,
        },
    )
    results = []
    async with configured_model(Settings(model="gpt-6-sol")) as inner:
        model = BudgetModel(inner, output, head, prior=plan["prior_task_usd"], cap=5)
        try:
            for record in records:
                name = record["scenario"]["scenario_id"]
                write_json(output / (name + ".source.json"), record)
                record.update(focused_grades=[], grader_calls=[])
                for criterion in plan["criteria"]:
                    await focused_grade(record, criterion, model, 4096)
                results.append({"scenario_id": name, "grades": record["focused_grades"]})
                write_json(output / (name + ".json"), record)
                print(json.dumps({"completed": name}), flush=True)
        finally:
            write_json(
                output / "summary.json",
                {
                    "implementation_sha": head,
                    "results": results,
                    "cost_usd": sum(e["usd"] for e in model.entries),
                    "cumulative_cost_usd": model.prior + sum(e["usd"] for e in model.entries),
                    "ledger": model.entries,
                    "human_calibrated": False,
                    "scope": "Six affected/dependent dimensions; not full ten-dimension acceptance",
                    "holdout_status": "SEALED_UNCONSUMED",
                },
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(run(parser.parse_args().output))
