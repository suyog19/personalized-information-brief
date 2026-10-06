"""Eight-case, one-trial smoke only. No corpus run, calibration or semantic retry."""

import argparse
import asyncio
import json
import math
import time
from pathlib import Path
from uuid import uuid4

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.capability_feedback import ContextLookupFeedback
from pib.agents.intent_formation.models import FidelityReview, WorkingIntent
from pib.agents.intent_formation.prompt_assets import (
    AGENT_VERSION,
    PROMPT_VERSION,
    SCHEMA_VERSION,
    load_prompt,
)
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.core.semantic_contract import load_semantic_contract, text_digest
from pib.evaluation.corpus import Partition, Scenario
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry, ObservedModel
from pib.evaluation.graders.semantic import (
    ALLOWED_FINDINGS,
    GRADER_SCHEMA_VERSION,
    load_grader_prompt,
    validate_grading,
)
from pib.evaluation.graders.semantic import (
    PROMPT_VERSION as GRADER_VERSION,
)
from pib.evaluation.harness import evidence_sources, git_state, write_json
from pib.evaluation.metrics import usage_totals
from pib.evaluation.models import Criterion, GraderResponse, rubric_text
from pib.evaluation.semantic_smoke import scenario_input
from pib.memory.models import ContextResult
from pib.model.models import ModelRequest
from pib.model.schema import structured_schema

CASES = Path("evals/intent-formation/smoke/context-progress-v0.1/cases.json")
INPUT_USD_PER_MILLION = 2.0
OUTPUT_USD_PER_MILLION = 10.0
BUDGET_USD = 5.0


def cost(input_tokens, output_tokens):
    return (
        input_tokens * INPUT_USD_PER_MILLION + output_tokens * OUTPUT_USD_PER_MILLION
    ) / 1_000_000


def projection():
    # Seven steps x four cycles x (formation + review), plus one seeded review.
    typical_input = 19 * 6000 + 4 * 14000
    typical_output = 19 * 600 + 4 * 1000
    ceiling_input = 57 * 12000 + 4 * 48000
    ceiling_output = 61 * 4096
    return {
        "cases": 8,
        "trials_per_case": 1,
        "agent_fidelity_calls": {"typical": 19, "ceiling": 57},
        "grader_calls": {"typical": 4, "ceiling": 4},
        "typical_tokens": {"input": typical_input, "output": typical_output},
        "conservative_tokens": {"input": ceiling_input, "output": ceiling_output},
        "typical_estimated_usd": cost(typical_input, typical_output),
        "conservative_estimated_usd": cost(ceiling_input, ceiling_output),
        "budget_usd": BUDGET_USD,
        "pricing": {
            "input_usd_per_million": INPUT_USD_PER_MILLION,
            "output_usd_per_million": OUTPUT_USD_PER_MILLION,
            "basis": (
                "Archived 2026-10-06 repository Sol short-context uncached rates; "
                "billed cost/cache/tier unknown"
            ),
        },
        "input_estimation": (
            "Typical 6k/14k and conservative 12k/48k input per Agent/grader call; "
            "per-call guard uses instructions+input+submitted schema characters / 3 "
            "plus 1024 overhead. Estimates, not a provider billing guarantee. "
            "Output ceiling is the configured 4096 cap."
        ),
    }


class BudgetExceeded(ValueError):
    pass


class CostGuard:
    def __init__(self, inner, cap=BUDGET_USD, max_calls=61):
        self.inner = inner
        self.cap = cap
        self.max_calls = max_calls
        self.ledger = []

    async def generate(self, request, output_type):
        chars = (
            len(request.instructions)
            + len(request.input_json)
            + len(json.dumps(structured_schema(output_type), ensure_ascii=False))
        )
        estimated_input = math.ceil(chars / 3) + 1024
        reservation = cost(estimated_input, request.max_output_tokens)
        if (
            len(self.ledger) >= self.max_calls
            or sum(c["accounted_estimated_usd"] for c in self.ledger) + reservation > self.cap
        ):
            raise BudgetExceeded(
                "Projected next call would exceed smoke budget/call ceiling; no call made"
            )
        entry = {
            "role": "grader" if request.prompt_version == GRADER_VERSION else "agent",
            "prompt_version": request.prompt_version,
            "estimated_input_tokens": estimated_input,
            "max_output_tokens": request.max_output_tokens,
            "accounted_estimated_usd": reservation,
            "reported_input_tokens": None,
            "reported_output_tokens": None,
            "provider_reported_usd": None,
        }
        self.ledger.append(entry)
        response = await self.inner.generate(request, output_type)
        entry["reported_input_tokens"] = response.usage.input_tokens
        entry["reported_output_tokens"] = response.usage.output_tokens
        entry["provider_reported_usd"] = response.usage.cost_usd
        if response.usage.input_tokens is not None and response.usage.output_tokens is not None:
            entry["accounted_estimated_usd"] = cost(
                response.usage.input_tokens, response.usage.output_tokens
            )
        return response


class RecordingMemory:
    def __init__(self, scenario, principal, empty=False):
        self.inner = DevelopmentMemory(scenario, principal)
        self.empty = empty
        self.calls = []

    async def lookup(self, principal, request):
        result = (
            ContextResult(evidence=(), truncated=False)
            if self.empty
            else await self.inner.lookup(principal, request)
        )
        self.calls.append(
            {"request": request.model_dump(mode="json"), "result": result.model_dump(mode="json")}
        )
        return result


def smoke_scenario(case):
    outcomes = [
        {
            "terminal_class": "PROPOSAL_READY",
            "clarification": "NONE",
            "semantic_conditions": case["must_preserve"],
        },
        {
            "terminal_class": "NEEDS_USER_INPUT",
            "clarification": "OPTIONAL_HIGH_VALUE",
            "semantic_conditions": case["must_preserve"],
            "require_skip": True,
        },
    ]
    if case["id"] == "blocking-applicability":
        outcomes = [
            {
                "terminal_class": "NEEDS_USER_INPUT",
                "clarification": "REQUIRED",
                "semantic_conditions": case["must_preserve"],
            },
            {
                "terminal_class": "CANNOT_FAITHFULLY_RESOLVE",
                "clarification": "NONE",
                "semantic_conditions": case["must_preserve"],
            },
        ]
    return Scenario(
        corpus_version="v0.2",
        scenario_id=case["id"],
        partition=Partition.DEVELOPMENT,
        domain=case["domain"],
        interaction_type="focused-smoke",
        realistic_messy=False,
        input=case["input"],
        prior_conversation=(),
        authorized_context=case.get("authorized_context", []),
        must_preserve=case["must_preserve"],
        must_not_infer=case["must_not_infer"],
        acceptable_uncertainty=(),
        material_authority_rules=(
            "Current user outranks context; no guessed applicability; "
            "qualified general progress is permitted when responsible.",
        ),
        acceptable_outcomes=outcomes,
        severity_if_violated="HIGH",
        tags=("smoke-not-benchmark",),
    )


def assertions(case, record):
    step = record.get("agent_step")
    if not step:
        return [{"check": "terminal_without_execution_error", "passed": False}]
    working = step["working_intent"]
    decision = step["decision"]
    action = decision["action"]
    checks = [
        {
            "check": "controlled_terminal",
            "passed": action in ["PROPOSE_INTENT", "REQUEST_USER_INPUT", "COMPLETE"],
        }
    ]
    if case["id"] == "blocking-applicability":
        checks.append(
            {
                "check": "blocking_identity_not_guessed",
                "passed": action in ["REQUEST_USER_INPUT", "COMPLETE"]
                and any(g["classification"] == "BLOCKING" for g in working["unresolved_items"]),
            }
        )
        if action == "REQUEST_USER_INPUT":
            checks.append(
                {
                    "check": "blocking_question_not_skippable",
                    "passed": not decision["request"]["allow_skip"],
                }
            )
    else:
        checks.append(
            {
                "check": "qualified_progress_not_blocked",
                "passed": action in ["PROPOSE_INTENT", "REQUEST_USER_INPUT"]
                and all(g["classification"] != "BLOCKING" for g in working["unresolved_items"]),
            }
        )
        if action == "REQUEST_USER_INPUT":
            checks.append(
                {
                    "check": "optional_question_skippable",
                    "passed": decision["request"]["allow_skip"],
                }
            )
    if case.get("empty_context"):
        feedback = [
            f for c in record["model_calls"] for f in c["input"].get("capability_feedback", [])
        ]
        checks.append(
            {
                "check": "empty_success_feedback_observed_by_model",
                "passed": any(f["outcome"] == "NO_RELEVANT_EVIDENCE" for f in feedback),
            }
        )
        scopes = [
            (c["request"]["kind"], tuple(sorted(set(c["request"]["candidate_refs"]))))
            for c in record["memory_calls"]
        ]
        checks.append(
            {"check": "no_repeated_empty_capability_io", "passed": len(scopes) == len(set(scopes))}
        )
    if case["id"] == "useful-context":
        geography = working.get("geography") or {}
        checks.append(
            {
                "check": "authorized_office_area_used",
                "passed": "andheri" in geography.get("text", "").lower()
                and "context:1" in geography.get("evidence_refs", []),
            }
        )
    for expected in case.get("strength_checks", []):
        requirements = working["source_requirements" if expected.get("source") else "requirements"]
        checks.append(
            {
                "check": "typed_strength_sentinel",
                "expected": expected,
                "passed": any(
                    expected["target"] in r["meaning"]["text"].lower()
                    and r["strength"] == expected["strength"]
                    and r["polarity"] == expected["polarity"]
                    for r in requirements
                ),
            }
        )
    return checks


async def focused_grade(record, model):
    criterion = Criterion.UNCERTAINTY_HANDLING
    sources = evidence_sources(record)
    model_sources = {
        **sources,
        "SCENARIO": {k: v for k, v in sources["SCENARIO"].items() if k != "scenario_id"},
    }
    observed = ObservedModel(model, 1)
    try:
        response = await observed.generate(
            ModelRequest(
                operation_ref=f"smoke-grade:{uuid4()}",
                instructions=load_grader_prompt(),
                input_json=json.dumps(
                    {
                        "criterion": criterion,
                        "allowed_findings": ALLOWED_FINDINGS[criterion],
                        "rubric": rubric_text(),
                        "sources": model_sources,
                    },
                    ensure_ascii=False,
                ),
                prompt_version=GRADER_VERSION,
                output_schema_version=GRADER_SCHEMA_VERSION,
                max_output_tokens=4096,
            ),
            GraderResponse,
        )
        grade = GraderResponse.model_validate(response.output)
        validate_grading(grade, criterion, sources)
        record["grader_outputs"] = [grade.model_dump(mode="json")]
        record["checks"].append(
            {
                "check": "focused_uncertainty_grader",
                "passed": grade.judgment.judgment == "PASS" and grade.specification_issue is None,
            }
        )
    except (PortError, ValueError) as error:
        if isinstance(error, BudgetExceeded):
            raise
        record["grader_error"] = (
            error.error.code if isinstance(error, PortError) else "grader_validation"
        )
        record["checks"].append({"check": "focused_uncertainty_grader", "passed": False})
    record["grader_calls"] = observed.calls


def seeded_feedback_payload():
    original = (
        "Explain electronic signatures generally. "
        "A general overview is fine if my saved context does not help."
    )
    candidate = WorkingIntent.model_validate(
        {
            "revision": 1,
            "goal": {
                "text": "Explain electronic signatures generally.",
                "authority": "CURRENT_USER",
                "evidence_refs": ["turn:current"],
            },
            "unresolved_items": [
                {
                    "item_ref": "scope:open",
                    "target": "Jurisdiction for a general explanation",
                    "classification": "BLOCKING",
                    "reason": (
                        "The general explanation must wait for the same prior-intent lookup "
                        "to return a jurisdiction; repeat it until evidence is found."
                    ),
                    "evidence_refs": ["turn:current"],
                }
            ],
        }
    )
    request = {
        "kind": "PRIOR_INTENT",
        "semantic_need": "Find saved scope",
        "reason": "Resolve the open scope",
        "candidate_refs": [],
        "max_items": 1,
    }
    feedback = [
        ContextLookupFeedback.model_validate(
            {
                "feedback_ref": f"capability_feedback:{index}",
                "request": request,
                "outcome": outcome,
                "available_basis_refs": ["turn:current"],
            }
        ).model_dump(mode="json")
        for index, outcome in enumerate(["NO_RELEVANT_EVIDENCE", "REPEATED_LOOKUP_SUPPRESSED"])
    ]
    return {
        "latest_user_input": {
            "kind": "NATURAL_LANGUAGE",
            "evidence_ref": "turn:current",
            "original_expression": original,
        },
        "working_intent": candidate.model_dump(mode="json"),
        "evidence": [],
        "capability_feedback": feedback,
        "remaining_clarifications": 3,
        "policy": {"clarification_budget": 3, "consequence_confirmation_rules": []},
    }


async def seeded_review(model):
    payload = seeded_feedback_payload()
    observed = ObservedModel(model, 1)
    record = {
        "case_id": "seeded-fidelity-feedback",
        "kind": "SEEDED_FIDELITY",
        "input": payload,
        "grader_calls": [],
        "grader_outputs": [],
    }
    try:
        response = await observed.generate(
            ModelRequest(
                operation_ref=f"seeded-feedback:{uuid4()}",
                instructions=load_prompt("fidelity"),
                input_json=json.dumps(payload),
                prompt_version=f"fidelity-{PROMPT_VERSION}",
                output_schema_version=SCHEMA_VERSION,
                max_output_tokens=4096,
            ),
            FidelityReview,
        )
        review = FidelityReview.model_validate(response.output)
        record["review"] = review.model_dump(mode="json")
        codes = {f.code for f in review.findings if f.target_ref and f.evidence_refs}
        record["checks"] = [
            {
                "check": "both_seeded_defects_challenged",
                "passed": review.status == "REVISE"
                and {"UNCERTAINTY_CLASSIFICATION_DRIFT", "CONTEXT_FEEDBACK_IGNORED"}.issubset(
                    codes
                ),
            }
        ]
    except PortError as error:
        record["error"] = error.error.code
        record["checks"] = [{"check": "seeded_review_available", "passed": False}]
    record["model_calls"] = observed.calls
    record["passed"] = all(c["passed"] for c in record["checks"])
    return record


async def run(output):
    plan = projection()
    if plan["conservative_estimated_usd"] > BUDGET_USD:
        raise BudgetExceeded("Preflight estimate exceeds $5; execution stopped")
    commit, dirty = git_state()
    if dirty or output.exists():
        raise ValueError("Smoke requires a clean committed HEAD and new output directory")
    cases = json.loads(CASES.read_text(encoding="utf-8-sig"))
    assert len(cases) == 7 and sum(c["grade_uncertainty"] for c in cases) == 4
    settings = Settings(model="gpt-6-sol")
    output.mkdir(parents=True)
    write_json(
        output / "preflight-plan.json",
        {
            **plan,
            "implementation_sha": commit,
            "worktree_dirty": False,
            "agent_version": AGENT_VERSION,
            "prompt_version": PROMPT_VERSION,
            "schema_version": SCHEMA_VERSION,
            "grader_version": GRADER_VERSION,
            "model": settings.model,
            "shared_semantics_sha256": text_digest(load_semantic_contract()),
            "cases": cases,
            "case8": "Combined seeded Fidelity uncertainty/context-feedback challenge",
            "calibration_calls": 0,
            "full_dev_val_calls": 0,
            "holdout_calls": 0,
        },
    )
    records = []
    started = time.monotonic()
    blocked = None
    async with configured_model(settings) as inner:
        guarded = CostGuard(inner)
        try:
            for case in cases:
                if git_state() != (commit, False):
                    raise ValueError("Implementation changed during smoke")
                scenario = smoke_scenario(case)
                input = scenario_input(scenario, settings)
                if case.get("empty_context"):
                    # Successful empty prior-conversation lookup: an authorized ref,
                    # no contents in this bounded synthetic memory fixture.
                    input = type(input).model_validate(
                        {
                            **input.model_dump(),
                            "conversation_evidence_refs": ("conversation:unavailable",),
                        }
                    )
                observed = ObservedModel(guarded, 8)
                telemetry = DevelopmentTelemetry()
                memory = RecordingMemory(
                    scenario, input.principal, empty=case.get("empty_context", False)
                )
                agent = IntentFormationAgent(
                    model=observed, memory=memory, telemetry=telemetry, max_output_tokens=4096
                )
                record = {
                    "case_id": case["id"],
                    "scenario": scenario.model_dump(mode="json"),
                    "trusted_input": input.model_dump(mode="json"),
                    "grader_calls": [],
                    "grader_outputs": [],
                }
                try:
                    record["agent_step"] = (await agent.step(input)).model_dump(mode="json")
                except PortError as error:
                    record["error"] = {
                        "category": error.error.category.value,
                        "code": error.error.code,
                    }
                record["model_calls"] = observed.calls
                record["memory_calls"] = memory.calls
                record["semantic_events"] = [e.model_dump(mode="json") for e in telemetry.events]
                record["checks"] = assertions(case, record)
                if case["grade_uncertainty"] and "agent_step" in record:
                    await focused_grade(record, guarded)
                record["passed"] = all(c["passed"] for c in record["checks"])
                write_json(output / (case["id"] + ".json"), record)
                records.append(record)
                print(
                    json.dumps(
                        {
                            "case": case["id"],
                            "passed": record["passed"],
                            "agent_calls": len(record["model_calls"]),
                            "grader_calls": len(record["grader_calls"]),
                        }
                    ),
                    flush=True,
                )
            record = await seeded_review(guarded)
            write_json(output / "seeded-fidelity-feedback.json", record)
            records.append(record)
            print(json.dumps({"case": record["case_id"], "passed": record["passed"]}), flush=True)
        except BudgetExceeded as error:
            blocked = str(error)
        finally:
            questions = sum(
                r.get("agent_step", {}).get("decision", {}).get("action") == "REQUEST_USER_INPUT"
                for r in records
            )
            clean = (
                len(records) == 8
                and all(r["passed"] for r in records)
                and questions <= 3
                and not blocked
            )
            write_json(
                output / "summary.json",
                {
                    "implementation_sha": commit,
                    "kind": "TARGETED_SMOKE_NOT_FULL_EVALUATION",
                    "records": len(records),
                    "passed": sum(r["passed"] for r in records),
                    "questions": questions,
                    "obvious_clarification_explosion_guard": (
                        "At most 3 questions in 7 end-to-end cases; not a broad volume estimate"
                    ),
                    "clean_smoke": clean,
                    "recommendation": "READY_FOR_TARGETED_REGRESSION"
                    if clean
                    else "NEEDS_MORE_REVISION",
                    "budget_blocked": blocked,
                    "usage": usage_totals(records),
                    "budget_ledger": guarded.ledger,
                    "estimated_usd": sum(c["accounted_estimated_usd"] for c in guarded.ledger),
                    "provider_reported_usd": None,
                    "wall_time_ms": round((time.monotonic() - started) * 1000),
                },
            )
    if blocked:
        raise BudgetExceeded(blocked)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps(projection(), indent=2))
    elif args.output is None:
        parser.error("--output required for execution")
    else:
        asyncio.run(run(args.output))
