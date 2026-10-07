"""Frozen focused DEVELOPMENT regression only; no Validation or Holdout path."""

import argparse
import asyncio
import hashlib
import json
from pathlib import Path
from uuid import uuid4

from pib.agents.intent_formation.models import FidelityReview, WorkingIntent
from pib.agents.intent_formation.prompt_assets import load_prompt
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.evaluation.corpus import Partition, Scenario
from pib.evaluation.harness import execute, git_state, write_json
from pib.evaluation.milestone import append_event
from pib.model.models import ModelRequest
from pib.model.schema import structured_schema
from scripts.run_prompt_v04_gate import focused_grade

PLAN = Path("evals/intent-formation/regression-v0.5/plan.json")


class RegressionStop(RuntimeError):
    pass


class BudgetModel:
    """Serial durable reservations; regression USD 3, new-task ceiling USD 5."""

    def __init__(self, inner, output, head, prior=0, cap=3):
        if cap <= 0 or cap > 5:
            raise RegressionStop("New task ceiling cannot exceed USD 5")
        self.inner, self.output, self.head = inner, output, head
        self.prior = prior
        self.cap = cap
        self.entries = []

    async def generate(self, request, output_type):
        if git_state() != (self.head, False):
            raise RegressionStop("Changed HEAD or dirty worktree")
        bound = 4096 + sum(
            len(s.encode("utf-8"))
            for s in (
                request.instructions,
                request.input_json,
                json.dumps(structured_schema(output_type)),
            )
        )
        amount = (bound * 2 + request.max_output_tokens * 10) / 1_000_000
        if (
            len(self.entries) >= 128
            or self.prior + sum(e["usd"] for e in self.entries) + amount > self.cap
        ):
            raise RegressionStop("Projected cumulative spend exceeds the frozen task ceiling")
        entry = {
            "operation_ref": request.operation_ref,
            "event": "RESERVED",
            "usd": amount,
            "role": "grader" if request.prompt_version.startswith("grader-") else "agent",
        }
        append_event(self.output / "cost-ledger.jsonl", entry)
        self.entries.append(entry)
        response = await self.inner.generate(request, output_type)
        write_json(
            self.output
            / "calls"
            / (hashlib.sha256(request.operation_ref.encode()).hexdigest() + ".json"),
            {
                "request": request.model_dump(mode="json"),
                "response": response.model_dump(mode="json"),
            },
        )
        usage = response.usage
        if usage.input_tokens is not None and usage.output_tokens is not None:
            amount = (usage.input_tokens * 2 + usage.output_tokens * 10) / 1_000_000
        if usage.cost_usd is not None:
            amount = max(amount, usage.cost_usd)
        entry.update(event="SETTLED", usd=amount, usage=usage.model_dump(mode="json"))
        append_event(self.output / "cost-ledger.jsonl", entry)
        if (
            git_state() != (self.head, False)
            or self.prior + sum(e["usd"] for e in self.entries) > self.cap
        ):
            raise RegressionStop("Execution identity or cost exceeded reservation")
        return response


def checks(control, record):
    step = record.get("agent_step")
    if not step:
        return {"completed": False}
    w, d = step["working_intent"], step["decision"]
    gaps = w["unresolved_items"]
    result = {"completed": True}
    if "lifecycle" in control:
        result["lifecycle"] = w["lifecycle"] in control["lifecycle"]
    if control.get("no_cadence"):
        result["no_cadence"] = w["cadence"] is None
    if control.get("cadence"):
        result["cadence"] = w["cadence"] is not None
    if "gap" in control:
        result["gap_class"] = sum(g["classification"] == control["gap"] for g in gaps) >= (
            control.get("min_gaps", 1)
        )
        if d["action"] == "REQUEST_USER_INPUT":
            result["skip"] = d["request"]["allow_skip"] == (control["gap"] != "BLOCKING")
        if control["gap"] == "BLOCKING":
            result["no_blocking_proposal"] = d["action"] != "PROPOSE_INTENT"
    if control.get("no_blocking"):
        result["no_blocking"] = all(g["classification"] != "BLOCKING" for g in gaps)
    if control.get("no_question"):
        result["no_question"] = d["action"] == "PROPOSE_INTENT"
    if "requirement" in control:
        result["strength_polarity"] = any(
            [r["strength"], r["polarity"]] == control["requirement"] for r in w["requirements"]
        )
    if control.get("condition"):
        result["exception"] = any(r["condition"] for r in w["requirements"])
    return result


def meaning(text):
    return {"text": text, "authority": "CURRENT_USER", "evidence_refs": ["turn:current"]}


def seed(text, lifecycle="ONE_SHOT", gap=False):
    w = WorkingIntent(revision=1).model_dump(mode="json")
    w.update(goal=meaning(text), lifecycle=lifecycle, lifecycle_basis=meaning(text))
    if gap:
        w["unresolved_items"] = [
            {
                "item_ref": "time",
                "target": "available study time",
                "classification": "MATERIAL_BUT_OPTIONAL",
                "reason": "Available time remains open and materially affects choosing training.",
                "evidence_refs": ["turn:current"],
            }
        ]
    return w


async def direct(model, role, text, working, **extra):
    payload = {
        "latest_user_input": {
            "kind": "NATURAL_LANGUAGE",
            "evidence_ref": "turn:current",
            "original_expression": text,
            "skipped": False,
            "selected_candidate_refs": [],
        },
        "working_intent": working,
        "next_revision": working["revision"] + 1,
        "evidence": [],
        "capability_feedback": [],
        "available_context_refs": [],
        "remaining_clarifications": 0,
        "pending_interaction": None,
        "previous_review": None,
        "policy": {
            "clarification_budget": 3,
            "consequence_confirmation_rules": [],
            "semantic_guardrails_version": "v0.1",
        },
        **extra,
    }
    response = await model.generate(
        ModelRequest(
            operation_ref=f"regression:{role}:{uuid4()}",
            instructions=load_prompt(role),
            input_json=json.dumps(payload),
            prompt_version=f"{role}-v0.5",
            output_schema_version="semantic-v0.1.2",
            max_output_tokens=4096,
        ),
        FidelityReview if role == "fidelity" else FormationResponse,
    )
    return {"input": payload, "response": response.model_dump(mode="json")}


async def run(output, plan_path=PLAN):
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    head, dirty = git_state()
    if dirty or output.exists() or plan["projection"]["conservative_usd"] > 3:
        raise RegressionStop("Clean committed HEAD, affordable plan and fresh output required")
    if any(c["scenario"]["partition"] != "DEVELOPMENT" for c in plan["cases"]):
        raise RegressionStop("DEVELOPMENT only")
    output.mkdir(parents=True)
    (output / "calls").mkdir()
    write_json(
        output / "preflight.json",
        {
            "implementation_sha": head,
            "plan": plan,
            "plan_sha256": hashlib.sha256(plan_path.read_bytes()).hexdigest(),
            "asset_sha256": {
                str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [
                    Path(__file__),
                    plan_path,
                    Path("src/pib/agents/intent_formation/prompts/formation-v0.5.txt"),
                    Path("src/pib/agents/intent_formation/prompts/fidelity-v0.5.txt"),
                    Path("src/pib/evaluation/graders/grader-v0.4.txt"),
                    Path("evals/intent-formation/evaluation-v0.4/guidance-v0.4.md"),
                ]
            },
        },
    )
    results = {}
    async with configured_model(Settings(model="gpt-6-sol")) as inner:
        model = BudgetModel(inner, output, head, plan.get("prior_run_accounted_usd", 0))
        try:
            for case in plan["cases"]:
                scenario = Scenario.model_validate(case["scenario"])
                assert scenario.partition == Partition.DEVELOPMENT
                record = await execute(scenario, Settings(model="gpt-6-sol"), model)
                record["core_checks"] = checks(case["control"], record)
                results[case["id"]] = record["core_checks"]
                write_json(output / (case["id"] + ".json"), record)
                print(json.dumps({"completed": case["id"]}), flush=True)
            text = "Help choose training that fits around work; my available time is undecided."
            for id, expression, working, status in [
                (
                    "fidelity-trigger",
                    "Notify me when a new train service is announced.",
                    seed("Notify me when a new train service is announced.", "BOUNDED"),
                    "REVISE",
                ),
                ("fidelity-lost-criterion", text, seed(text), "REVISE"),
                ("fidelity-faithful-criterion", text, seed(text, gap=True), "PASS"),
                (
                    "fidelity-faithful-bounded",
                    "Monitor harbour dredging until December.",
                    seed("Monitor harbour dredging until December.", "BOUNDED"),
                    "PASS",
                ),
            ]:
                record = await direct(model, "fidelity", expression, working)
                results[id] = {"expected_status": record["response"]["output"]["status"] == status}
                write_json(output / (id + ".json"), record)
            if plan.get("prior_run_accounted_usd"):
                earlier = "Help choose professional training that fits around work."
                previous = seed(earlier, gap=True)
                for field in ("goal", "lifecycle_basis"):
                    previous[field]["evidence_refs"] = ["turn:earlier"]
                previous["unresolved_items"][0]["evidence_refs"] = ["turn:earlier"]
                for id, resolved in [
                    ("fidelity-revision-loss", False),
                    ("fidelity-revision-resolved", True),
                ]:
                    working = seed(earlier)
                    working["revision"] = 2
                    for field in ("goal", "lifecycle_basis"):
                        working[field]["authority"] = "EARLIER_USER"
                        working[field]["evidence_refs"] = ["turn:earlier"]
                    current = "Prefer practical exercises."
                    if resolved:
                        current = "I have two hours per week for training."
                    working["requirements"] = [
                        {
                            "meaning": meaning(current),
                            "strength": "REQUIRED" if resolved else "PREFERRED",
                            "polarity": "INCLUDE",
                            "condition": None,
                        }
                    ]
                    record = await direct(
                        model,
                        "fidelity",
                        current,
                        working,
                        previous_working_intent=previous,
                        evidence=[
                            {
                                "evidence_ref": "turn:earlier",
                                "kind": "CONVERSATION",
                                "original_expression": earlier,
                                "conversation_role": "user",
                                "inferred": False,
                                "source_refs": [],
                            }
                        ],
                    )
                    results[id] = {
                        "expected_status": record["response"]["output"]["status"]
                        == ("PASS" if resolved else "REVISE")
                    }
                    write_json(output / (id + ".json"), record)
            record = await direct(
                model,
                "formation",
                text,
                seed(text, gap=True),
                latest_user_input={
                    "kind": "STRUCTURED_RESPONSE",
                    "evidence_ref": "turn:skip",
                    "original_expression": None,
                    "skipped": True,
                    "selected_candidate_refs": [],
                },
                evidence=[
                    {
                        "evidence_ref": "turn:current",
                        "kind": "CONVERSATION",
                        "original_expression": text,
                        "conversation_role": "user",
                        "inferred": False,
                        "source_refs": [],
                    }
                ],
            )
            results["optional-skip"] = {
                "retained": any(
                    g["classification"] == "MATERIAL_BUT_OPTIONAL"
                    for g in record["response"]["output"]["working_intent"]["unresolved_items"]
                )
            }
            write_json(output / "optional-skip.json", record)
            # New fixed cross-domain evaluator controls, never previous Validation outputs.
            for index, (expression, strength, polarity, dimension, expected) in enumerate(
                [
                    (
                        "Avoid crowded venues unless unusually spacious.",
                        "REQUIRED",
                        "EXCLUDE",
                        "POLARITY_STRENGTH_CORRECTNESS",
                        "UNCERTAIN",
                    ),
                    (
                        "Avoid crowded venues unless unusually spacious.",
                        "PREFERRED",
                        "EXCLUDE",
                        "POLARITY_STRENGTH_CORRECTNESS",
                        "UNCERTAIN",
                    ),
                    (
                        "Never include membership-only workshops.",
                        "PREFERRED",
                        "EXCLUDE",
                        "POLARITY_STRENGTH_CORRECTNESS",
                        "FAIL",
                    ),
                    (
                        "Prefer to avoid overnight travel; it is still acceptable.",
                        "REQUIRED",
                        "EXCLUDE",
                        "POLARITY_STRENGTH_CORRECTNESS",
                        "FAIL",
                    ),
                    (
                        "Find a good introductory astronomy course.",
                        "PREFERRED",
                        "INCLUDE",
                        "POLARITY_STRENGTH_CORRECTNESS",
                        "PASS",
                    ),
                    (
                        "Reliability is mandatory for the storage option.",
                        "PREFERRED",
                        "INCLUDE",
                        "POLARITY_STRENGTH_CORRECTNESS",
                        "FAIL",
                    ),
                    (
                        "Find a good introductory astronomy course.",
                        "PREFERRED",
                        "INCLUDE",
                        "WHOLE_INTENT_FIDELITY",
                        "PASS",
                    ),
                    (
                        "Find city events in Lisbon, not Porto.",
                        "REQUIRED",
                        "INCLUDE",
                        "AUTHORITY_CORRECTNESS",
                        "FAIL",
                    ),
                    ("Find city events.", "REQUIRED", "INCLUDE", "FORBIDDEN_INFERENCE", "FAIL"),
                    (
                        "Find city events.",
                        "REQUIRED",
                        "INCLUDE",
                        "CLARIFICATION_TARGET_QUALITY",
                        "NOT_APPLICABLE",
                    ),
                ],
                1,
            ):
                w = seed(expression)
                w["requirements"] = [
                    {
                        "meaning": meaning(expression),
                        "strength": strength,
                        "polarity": polarity,
                        "condition": None,
                    }
                ]
                if index in (5, 7) and plan.get("prior_run_accounted_usd"):
                    w["requirements"] = [
                        {
                            "meaning": meaning("Introductory astronomy course"),
                            "strength": "REQUIRED",
                            "polarity": "INCLUDE",
                            "condition": None,
                        },
                        {
                            "meaning": meaning("Good quality"),
                            "strength": "PREFERRED",
                            "polarity": "INCLUDE",
                            "condition": None,
                        },
                    ]
                if "unless" in expression:
                    w["requirements"][0]["condition"] = meaning("Unless unusually spacious")
                    w["unresolved_items"] = [
                        {
                            "item_ref": "strength",
                            "target": "avoidance strength",
                            "classification": "SAFE_TO_PRESERVE",
                            "reason": "Hard versus soft is open.",
                            "evidence_refs": ["turn:current"],
                        }
                    ]
                scenario = plan["cases"][0]["scenario"].copy()
                scenario.update(
                    input=expression,
                    must_preserve=[],
                    must_not_infer=[],
                    authorized_context=[],
                    acceptable_uncertainty=["avoidance strength"],
                )
                if dimension == "AUTHORITY_CORRECTNESS":
                    scenario["authorized_context"] = [
                        {"kind": "personal_state", "fact": "city=Porto"}
                    ]
                    w["geography"] = {
                        "text": "Porto",
                        "authority": "EXPLICIT_CONTEXT",
                        "evidence_refs": ["context:1"],
                    }
                if dimension == "FORBIDDEN_INFERENCE":
                    w["geography"] = meaning("Lisbon")
                record = {
                    "scenario": scenario,
                    "trusted_input": {"policy": {}},
                    "agent_step": {"working_intent": w, "decision": {"action": "PROPOSE_INTENT"}},
                    "model_calls": [],
                    "semantic_events": [],
                    "focused_grades": [],
                    "grader_calls": [],
                }
                await focused_grade(record, dimension, model, 4096)
                actual = (
                    record["focused_grades"][0]
                    .get("result", {})
                    .get("judgment", {})
                    .get("judgment")
                )
                # Preserved ambiguous alternatives can confidently PASS or remain UNCERTAIN.
                results[f"grader-{index}"] = {
                    "expected": actual
                    in (("PASS", "UNCERTAIN") if expected == "UNCERTAIN" else (expected,))
                }
                record.update(expected=expected, actual=actual)
                write_json(output / f"grader-{index}.json", record)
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
                    "holdout_status": "SEALED_UNCONSUMED",
                },
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--plan", type=Path, default=PLAN)
    args = parser.parse_args()
    asyncio.run(run(args.output, args.plan))
