"""Single seeded review through the production Agent; no corpus or grader calls."""

import argparse
import asyncio
import copy
import json
import time
from pathlib import Path

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import FidelityReview
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.evaluation.dev_adapters import DevelopmentTelemetry, ObservedModel
from pib.evaluation.harness import git_state, write_json
from pib.evaluation.semantic_smoke import scenario_input
from pib.memory.models import ContextResult
from pib.model.models import ModelResponse, ModelUsage
from scripts.run_context_progress_smoke import (
    CostGuard,
    cost,
    seeded_feedback_payload,
    smoke_scenario,
)


def plan():
    return {
        "seeded_cases": 1,
        "trials": 1,
        "paid_formation_calls": 0,
        "paid_fidelity_calls": 2,
        "paid_grader_calls": 0,
        "estimated_input_tokens": 24000,
        "maximum_output_tokens": 8192,
        "estimated_usd": cost(24000, 8192),
        "hard_estimated_budget_usd": 0.25,
        "pricing": "Archived same-day uncached Sol assumptions: $2/M input, $10/M output",
        "optional_empty_case": "Not run: narrow evidence gap only; preserve budget headroom",
        "scope": (
            "Scripted Formation injects the existing seed and supported correction; "
            "two real Fidelity calls traverse the unmodified production Agent validator. "
            "Negative controls replay the same responses without paid calls."
        ),
    }


class EmptyMemory:
    def __init__(self):
        self.calls = []

    async def lookup(self, principal, request):
        self.calls.append(request.model_dump(mode="json"))
        return ContextResult(evidence=(), truncated=False)


class SeededModel:
    """Inject a seeded candidate through normal Formation, not around review validation."""

    def __init__(self, fidelity, *, world_ref=None):
        self.fidelity = fidelity
        self.world_ref = world_ref
        self.formations = []

    async def generate(self, request, output_type):
        if output_type is FidelityReview:
            return await self.fidelity.generate(request, output_type)
        assert output_type is FormationResponse
        payload = json.loads(request.input_json)
        self.formations.append(payload)
        seed = seeded_feedback_payload()
        candidate = copy.deepcopy(seed["working_intent"])
        revision = payload["next_revision"]
        candidate["revision"] = revision
        decision = {"action": "REVIEW_FIDELITY"}
        if revision <= 2:
            decision = {
                "action": "SEEK_AUTHORIZED_CONTEXT",
                "request": seed["capability_feedback"][0]["request"],
            }
        if revision == 4:
            candidate["unresolved_items"][0].update(
                classification="MATERIAL_BUT_OPTIONAL",
                reason="A qualified general overview can proceed without saved jurisdiction.",
            )
            candidate["lifecycle"] = "ONE_SHOT"
            candidate["lifecycle_basis"] = {
                "text": "A single general explanation, with no monitoring requested.",
                "authority": "CURRENT_USER",
                "evidence_refs": ["turn:current"],
            }
        if self.world_ref and revision == 2:
            candidate["goal"]["evidence_refs"] = [self.world_ref]
        return ModelResponse(
            output={"working_intent": candidate, "decision": decision},
            provider="seed-fixture",
            model="deterministic-injection-not-paid-formation",
            usage=ModelUsage(),
        )


class Replay:
    def __init__(self, responses):
        self.responses = iter(responses)

    async def generate(self, request, output_type):
        return ModelResponse.model_validate(next(self.responses))


def input_fixture(settings):
    seed = seeded_feedback_payload()
    case = {
        "id": "seeded-fidelity-feedback",
        "domain": "general information",
        "input": seed["latest_user_input"]["original_expression"],
        "must_preserve": ["General scope; absent saved context cannot block qualified explanation"],
        "must_not_infer": ["Guessed jurisdiction", "Dependence on repeating empty saved context"],
        "grade_uncertainty": False,
    }
    return scenario_input(smoke_scenario(case), settings)


def support_refs(value):
    if isinstance(value, dict):
        return {
            ref
            for key, child in value.items()
            for ref in (child if key == "evidence_refs" else support_refs(child))
        }
    if isinstance(value, list):
        return {ref for child in value for ref in support_refs(child)}
    return set()


async def negative_control(input, responses, *, invented=False, world_ref=None):
    replay = copy.deepcopy(responses)
    if invented:
        replay[0]["output"]["findings"][0]["evidence_refs"] = ["capability_feedback:invented"]
    model = SeededModel(Replay(replay), world_ref=world_ref)
    agent = IntentFormationAgent(
        model=model, memory=EmptyMemory(), telemetry=DevelopmentTelemetry()
    )
    try:
        await agent.step(input)
    except PortError as error:
        return {
            "rejected": error.error.code == "unknown_evidence_reference",
            "error": error.error.code,
        }
    return {"rejected": False}


async def verify(output):
    projected = plan()
    if projected["estimated_usd"] > 0.25:
        raise ValueError("Projection exceeds $0.25: no paid call permitted")
    head, dirty = git_state()
    if dirty or output.exists():
        raise ValueError("Verification requires clean committed HEAD and new output directory")
    settings = Settings(model="gpt-6-sol")
    input = input_fixture(settings)
    output.mkdir(parents=True)
    write_json(output / "preflight.json", {**projected, "implementation_sha": head})
    record = {"implementation_sha": head, "trusted_input": input.model_dump(mode="json")}
    memory = EmptyMemory()
    telemetry = DevelopmentTelemetry()
    started = time.monotonic()
    async with configured_model(settings) as inner:
        guard = CostGuard(inner, cap=0.25)
        observed = ObservedModel(guard, 2)
        model = SeededModel(observed)
        try:
            step = await IntentFormationAgent(model=model, memory=memory, telemetry=telemetry).step(
                input
            )
            record["agent_step"] = step.model_dump(mode="json")
        except (PortError, ValueError) as error:
            record["error"] = error.error.code if isinstance(error, PortError) else str(error)
        record.update(
            formations=model.formations,
            paid_calls=observed.calls,
            memory_calls=memory.calls,
            events=[e.model_dump(mode="json") for e in telemetry.events],
            budget_ledger=guard.ledger,
        )
    calls = record["paid_calls"]
    first = calls[0] if calls else {}
    review = first.get("response", {}).get("output", {})
    supplied = {f["feedback_ref"] for f in first.get("input", {}).get("capability_feedback", [])}
    emitted = {
        ref
        for finding in review.get("findings", [])
        for ref in finding.get("evidence_refs", [])
        if ref.startswith("capability_feedback:")
    }
    codes = {f["code"] for f in review.get("findings", [])}
    after_review = next((f for f in model.formations if f["next_revision"] == 4), {})
    working = record.get("agent_step", {}).get("working_intent", {})
    proposal = record.get("agent_step", {}).get("decision", {}).get("proposal", {})
    responses = [c["response"] for c in calls if "response" in c]
    negatives = {}
    if responses and review.get("findings"):
        negatives["invented_review_ref"] = await negative_control(input, responses, invented=True)
        negatives["feedback_as_world_ref"] = await negative_control(
            input, responses, world_ref="capability_feedback:0"
        )
    checks = {
        "seeded_review_revise": review.get("status") == "REVISE",
        "intended_findings": bool(
            codes & {"CONTEXT_FEEDBACK_IGNORED", "UNCERTAINTY_CLASSIFICATION_DRIFT"}
        ),
        "actual_feedback_cited": bool(emitted) and emitted.issubset(supplied),
        "production_validator_accepted": bool(review)
        and after_review.get("previous_review")
        == FidelityReview.model_validate(review).model_dump(mode="json"),
        "invented_review_feedback_rejected": negatives.get("invented_review_ref", {}).get(
            "rejected", False
        ),
        "world_feedback_rejected": negatives.get("feedback_as_world_ref", {}).get(
            "rejected", False
        ),
        "working_intent_excludes_feedback": bool(working)
        and not any(r.startswith("capability_feedback:") for r in support_refs(working)),
        "proposal_excludes_feedback": bool(proposal)
        and not any(r.startswith("capability_feedback:") for r in proposal["provenance_refs"]),
        "normal_proposal_completed": bool(proposal),
        "one_empty_lookup": len(memory.calls) == 1,
    }
    record.update(
        checks=checks,
        supplied_feedback_refs=sorted(supplied),
        emitted_feedback_refs=sorted(emitted),
        negative_controls=negatives,
        elapsed_ms=round((time.monotonic() - started) * 1000),
        input_tokens=sum(c["reported_input_tokens"] or 0 for c in guard.ledger),
        output_tokens=sum(c["reported_output_tokens"] or 0 for c in guard.ledger),
        estimated_usd=sum(c["accounted_estimated_usd"] for c in guard.ledger),
        provider_reported_usd=None,
        recommendation="READY_FOR_TARGETED_REGRESSION"
        if all(checks.values())
        else "NEEDS_MORE_REVISION",
        optional_empty_fixture="NOT_RUN",
    )
    assert git_state() == (head, False)
    write_json(output / "verification.json", record)
    print(json.dumps({k: record[k] for k in ("checks", "recommendation", "estimated_usd")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.plan_only:
        print(json.dumps(plan(), indent=2))
    elif args.output:
        asyncio.run(verify(args.output))
    else:
        parser.error("--output required")
