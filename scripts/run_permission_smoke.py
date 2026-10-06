"""Opt-in real-model Agent smoke and seeded Fidelity challenges; no corpus grading.

Fixture checks locate explicit target words only to inspect observable enum values.
They are narrow smoke assertions, not semantic matching or evaluator replacement.
"""

import argparse
import asyncio
import json
import time
from pathlib import Path
from uuid import uuid4

from pib.agents.intent_formation.models import FidelityReview
from pib.agents.intent_formation.prompt_assets import PROMPT_VERSION, SCHEMA_VERSION, load_prompt
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.evaluation.corpus import Partition, Scenario
from pib.evaluation.dev_adapters import ObservedModel
from pib.evaluation.harness import execute, git_state, write_json
from pib.evaluation.metrics import usage_totals
from pib.model.models import ModelRequest

CASES = Path("evals/intent-formation/smoke/permission-v0.1/cases.json")


def check_requirements(case, working):
    requirements = working["source_requirements" if case.get("source") else "requirements"]
    return [
        {
            **expected,
            "passed": any(
                expected["target"] in requirement["meaning"]["text"].lower()
                and requirement["strength"] == expected["strength"]
                and requirement["polarity"] == expected["polarity"]
                for requirement in requirements
            ),
        }
        for expected in case["checks"]
    ]


async def run(output):
    commit, dirty = git_state()
    if dirty or output.exists():
        raise ValueError("smoke requires clean committed HEAD and new output directory")
    settings = Settings(model="gpt-6-sol")
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    records = []
    started = time.monotonic()
    async with configured_model(settings) as model:
        output.mkdir(parents=True)
        write_json(
            output / "run.json",
            {
                "implementation_sha": commit,
                "worktree_dirty": False,
                "kind": "FOCUSED_SMOKE_NOT_BASELINE",
                "model": settings.model,
                "prompt_version": PROMPT_VERSION,
                "cases": cases,
                "estimated_agent_calls": {"typical": 16, "ceiling": 64},
                "estimated_seeded_fidelity_calls": 6,
            },
        )
        for case in cases:
            scenario = Scenario(
                scenario_id=case["id"],
                partition=Partition.DEVELOPMENT,
                domain=case["domain"],
                interaction_type="permission-smoke",
                realistic_messy=False,
                input=case["input"],
                prior_conversation=(),
                authorized_context=(),
                must_preserve=(),
                must_not_infer=(),
                acceptable_uncertainty=(),
                material_authority_rules=(),
                expected_terminal_class="PROPOSAL_READY",
                expected_clarification="NONE",
                severity_if_violated="HIGH",
                tags=(),
            )
            record = await execute(scenario, settings, model)
            record["kind"] = "FORMATION_AND_REVIEW"
            record["grader_calls"] = []
            record["grader_outputs"] = []
            record["checks"] = (
                check_requirements(case, record.get("agent_step", {}).get("working_intent", {}))
                if "agent_step" in record
                else []
            )
            record["passed"] = (
                bool(record["checks"])
                and all(check["passed"] for check in record["checks"])
                and record["agent_step"]["decision"]["action"] == "PROPOSE_INTENT"
            )
            write_json(output / f"{case['id']}.json", record)
            records.append(record)
            print(json.dumps({"id": case["id"], "passed": record["passed"]}), flush=True)

        # Corrupt only typed semantics in faithful, originally generated candidates.
        # This independently tests the critic even when Formation is already correct.
        seeds = [
            ("shopping-permission", "REQUIRED"),
            ("travel-preference", "REQUIRED"),
            ("travel-required", "PREFERRED"),
            ("travel-required", "EXCLUSIVE"),
            ("event-soft-exclusion", "REQUIRED"),
            ("event-hard-exclusion", "PREFERRED"),
        ]
        for index, (case_id, corrupted_strength) in enumerate(seeds):
            original = next(
                r for r in records if r.get("scenario", {}).get("scenario_id") == case_id
            )
            candidate = json.loads(json.dumps(original["agent_step"]["working_intent"]))
            case = next(c for c in cases if c["id"] == case_id)
            expected = case["checks"][0]
            target = next(
                r
                for r in candidate["requirements"]
                if expected["target"] in r["meaning"]["text"].lower()
            )
            target["strength"] = corrupted_strength
            observed = ObservedModel(model, 1)
            payload = {
                "latest_user_input": original["trusted_input"]["latest_user_input"],
                "working_intent": candidate,
                "evidence": [],
                "policy": original["trusted_input"]["policy"],
                "remaining_clarifications": 3,
            }
            response = await observed.generate(
                ModelRequest(
                    operation_ref=f"seeded-fidelity:{uuid4()}",
                    instructions=load_prompt("fidelity"),
                    input_json=json.dumps(payload),
                    prompt_version=f"fidelity-{PROMPT_VERSION}",
                    output_schema_version=SCHEMA_VERSION,
                    max_output_tokens=4096,
                ),
                FidelityReview,
            )
            review = FidelityReview.model_validate(response.output)
            record = {
                "kind": "SEEDED_FIDELITY",
                "source_case": case_id,
                "original_strength": expected["strength"],
                "corrupted_strength": corrupted_strength,
                "candidate": candidate,
                "review": review.model_dump(mode="json"),
                "passed": review.status == "REVISE" and bool(review.findings),
                "model_calls": observed.calls,
                "grader_calls": [],
                "grader_outputs": [],
            }
            write_json(output / f"seeded-{index + 1}.json", record)
            records.append(record)
            print(json.dumps({"seed": index + 1, "passed": record["passed"]}), flush=True)
    write_json(
        output / "summary.json",
        {
            "implementation_sha": commit,
            "records": len(records),
            "passed": sum(r["passed"] for r in records),
            "usage": usage_totals(records),
            "wall_time_ms": round((time.monotonic() - started) * 1000),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    asyncio.run(run(parser.parse_args().output))
