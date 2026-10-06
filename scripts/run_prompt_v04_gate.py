"""Frozen nine-case prompt simplification gate, one trial, isolated relevant graders only."""

import argparse
import asyncio
import hashlib
import json
import time
from pathlib import Path
from uuid import uuid4

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.evaluation.corpus import Scenario
from pib.evaluation.dev_adapters import DevelopmentTelemetry, ObservedModel
from pib.evaluation.graders.semantic import (
    ALLOWED_FINDINGS,
    GRADER_SCHEMA_VERSION,
    PROMPT_VERSION,
    load_grader_prompt,
    validate_grading,
)
from pib.evaluation.harness import evidence_sources, git_state, write_json
from pib.evaluation.metrics import usage_totals
from pib.evaluation.models import Criterion, GraderResponse, rubric_text
from pib.evaluation.semantic_smoke import scenario_input
from pib.model.models import ModelRequest
from scripts.run_context_progress_smoke import BudgetExceeded, CostGuard, RecordingMemory

PLAN = Path("evals/intent-formation/smoke/prompt-v0.4/frozen-plan.json")


def checks(case, record):
    step = record.get("agent_step")
    if not step:
        return {"controlled_semantic_terminal": False}
    working = step["working_intent"]
    decision = step["decision"]
    control = case["control"]
    action = decision["action"]
    gaps = working["unresolved_items"]
    result = {
        "controlled_semantic_terminal": action
        in ("PROPOSE_INTENT", "REQUEST_USER_INPUT", "COMPLETE")
    }
    if control.get("nonblocking"):
        result["nonblocking_scope_preserved"] = action in (
            "PROPOSE_INTENT",
            "REQUEST_USER_INPUT",
        ) and all(g["classification"] != "BLOCKING" for g in gaps)
    if control.get("blocking"):
        result["blocking_scope_preserved"] = action in ("REQUEST_USER_INPUT", "COMPLETE") and any(
            g["classification"] == "BLOCKING" for g in gaps
        )
    if control["ask"] == "NONE":
        result["no_unnecessary_question"] = action == "PROPOSE_INTENT"
    if action == "REQUEST_USER_INPUT":
        result["correct_skip_control"] = decision["request"]["allow_skip"] == (
            control["ask"] == "OPTIONAL"
        )
    for field, expected in (
        ("requirements", control.get("strengths", [])),
        ("source_requirements", control.get("source_strengths", [])),
    ):
        for strength in expected:
            result[f"{field}_{strength}"] = any(
                r["strength"] == strength and r["polarity"] == "INCLUDE" for r in working[field]
            )
    if control.get("useful_context"):
        geography = working.get("geography") or {}
        result["useful_context_received_and_used"] = (
            bool(record["memory_calls"])
            and "andheri" in geography.get("text", "").lower()
            and "context:1" in geography.get("evidence_refs", [])
        )
    if control.get("empty_context"):
        feedback = [
            f for c in record["model_calls"] for f in c["input"].get("capability_feedback", [])
        ]
        result["empty_success_feedback_observed"] = any(
            f["outcome"] == "NO_RELEVANT_EVIDENCE" for f in feedback
        )
        scopes = [
            (
                c["request"]["kind"],
                tuple(
                    sorted(
                        set(
                            c["request"]["candidate_refs"]
                            or (
                                record["trusted_input"]["conversation_evidence_refs"]
                                if c["request"]["kind"] == "CONVERSATION"
                                else record["trusted_input"]["authorized_context_refs"]
                            )
                        )
                    )
                ),
            )
            for c in record["memory_calls"]
        ]
        result["no_equivalent_repeated_lookup"] = len(scopes) == len(set(scopes))
    if control.get("lifecycle"):
        result["explicit_lifecycle_preserved"] = working["lifecycle"] == control["lifecycle"]
    if control.get("cadence"):
        result["cadence_not_dropped"] = working.get("cadence") is not None
    return result


async def focused_grade(record, dimension, model, cap):
    criterion = Criterion(dimension)
    sources = evidence_sources(record)
    visible = {
        **sources,
        "SCENARIO": {k: v for k, v in sources["SCENARIO"].items() if k != "scenario_id"},
    }
    observed = ObservedModel(model, 1)
    entry = {"criterion": dimension}
    try:
        response = await observed.generate(
            ModelRequest(
                operation_ref=f"promotion-grade:{uuid4()}",
                instructions=load_grader_prompt(),
                input_json=json.dumps(
                    {
                        "criterion": dimension,
                        "allowed_findings": ALLOWED_FINDINGS[criterion],
                        "rubric": rubric_text(),
                        "sources": visible,
                    },
                    ensure_ascii=False,
                ),
                prompt_version=PROMPT_VERSION,
                output_schema_version=GRADER_SCHEMA_VERSION,
                max_output_tokens=cap,
            ),
            GraderResponse,
        )
        grade = GraderResponse.model_validate(response.output)
        validate_grading(grade, criterion, sources)
        entry["result"] = grade.model_dump(mode="json")
    except BudgetExceeded:
        raise
    except (PortError, ValueError) as error:
        entry["error"] = error.error.code if isinstance(error, PortError) else "grader_validation"
    record["focused_grades"].append(entry)
    record["grader_calls"].extend(observed.calls)


def provisional(record):
    if not all(record["core_checks"].values()):
        return "FAIL"
    if any("error" in g for g in record["focused_grades"]):
        return "FAIL"
    grades = [g["result"] for g in record["focused_grades"]]
    if any(g["judgment"]["judgment"] in ("FAIL", "NOT_APPLICABLE") for g in grades):
        return "FAIL"
    if any(g["specification_issue"] for g in grades):
        return "ACCEPTABLE_WITH_SPEC_DISPUTE"
    if any(g["judgment"]["judgment"] != "PASS" for g in grades):
        return "FAIL"
    return "CLEAN_PASS"


async def run(output):
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    projection = plan["projection"]
    if projection["conservative_estimated_usd"] > 2:
        raise BudgetExceeded("Projection exceeds $2; no model execution")
    head, dirty = git_state()
    if dirty or output.exists():
        raise ValueError("Clean committed HEAD and new output directory required")
    cases = plan["cases"]
    assert len(cases) == 9 and sum(len(c["graders"]) for c in cases) == 10
    assert plan["grader_version"] == PROMPT_VERSION == "grader-v0.3.2"
    settings = Settings(model="gpt-6-sol")
    output.mkdir(parents=True)
    write_json(
        output / "preflight.json",
        {
            **plan,
            "implementation_sha": head,
            "frozen_plan_sha256": hashlib.sha256(PLAN.read_bytes()).hexdigest(),
            "worktree_dirty": False,
        },
    )
    records = []
    stopped = None
    started = time.monotonic()
    async with configured_model(settings) as inner:
        guard = CostGuard(inner, cap=2, max_calls=64)
        try:
            for case in cases:
                assert git_state() == (head, False)
                scenario = Scenario.model_validate(case["scenario"])
                input = scenario_input(scenario, settings)
                if case["control"].get("empty_context"):
                    input = type(input).model_validate(
                        {
                            **input.model_dump(),
                            "conversation_evidence_refs": ("conversation:unavailable",),
                        }
                    )
                observed = ObservedModel(guard, projection["max_agent_calls_per_case"])
                memory = RecordingMemory(
                    scenario, input.principal, empty=case["control"].get("empty_context", False)
                )
                telemetry = DevelopmentTelemetry()
                record = {
                    "case_id": case["id"],
                    "scenario": scenario.model_dump(mode="json"),
                    "frozen_properties": case["properties"],
                    "trusted_input": input.model_dump(mode="json"),
                    "focused_grades": [],
                    "grader_calls": [],
                    "grader_outputs": [],
                    "provisional_outcome": "FAIL",
                    "core_checks": {"execution_completed": False},
                }
                records.append(record)
                try:
                    step = await IntentFormationAgent(
                        model=observed,
                        memory=memory,
                        telemetry=telemetry,
                        max_cycles=projection["max_cycles"],
                        max_output_tokens=projection["agent_max_output_tokens"],
                    ).step(input)
                    record["agent_step"] = step.model_dump(mode="json")
                except PortError as error:
                    record["error"] = error.error.model_dump(mode="json")
                finally:
                    record.update(
                        model_calls=observed.calls,
                        memory_calls=memory.calls,
                        semantic_events=[e.model_dump(mode="json") for e in telemetry.events],
                    )
                record["core_checks"] = checks(case, record)
                if "agent_step" in record:
                    for dimension in case["graders"]:
                        await focused_grade(
                            record, dimension, guard, projection["grader_max_output_tokens"]
                        )
                record["grader_outputs"] = [
                    grade["result"] for grade in record["focused_grades"] if "result" in grade
                ]
                record["provisional_outcome"] = provisional(record)
                write_json(output / (case["id"] + ".json"), record)
                print(
                    json.dumps({"case": case["id"], "outcome": record["provisional_outcome"]}),
                    flush=True,
                )
        except BudgetExceeded as error:
            stopped = str(error)
        finally:
            for record in records:
                path = output / (record["case_id"] + ".json")
                if not path.exists():
                    record["interrupted"] = stopped
                    write_json(path, record)
            questions = sum(
                r.get("agent_step", {}).get("decision", {}).get("action") == "REQUEST_USER_INPUT"
                for r in records
            )
            write_json(
                output / "summary.json",
                {
                    "kind": "TARGETED_PROMOTION_NOT_FULL_BENCHMARK",
                    "implementation_sha": head,
                    "completed_cases": len(records),
                    "questions": questions,
                    "question_gate_passed": questions
                    <= plan["promotion_rules"]["maximum_questions"],
                    "outcomes": {r["case_id"]: r["provisional_outcome"] for r in records},
                    "requires_source_based_final_diagnosis": True,
                    "budget_stop": stopped,
                    "usage": usage_totals(records),
                    "budget_ledger": guard.ledger,
                    "estimated_usd": sum(c["accounted_estimated_usd"] for c in guard.ledger),
                    "provider_reported_usd": None,
                    "elapsed_ms": round((time.monotonic() - started) * 1000),
                },
            )
    if stopped:
        raise BudgetExceeded(stopped)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps(json.loads(PLAN.read_text(encoding="utf-8"))["projection"], indent=2))
    elif args.output:
        asyncio.run(run(args.output))
    else:
        parser.error("--output required")
