"""Issue #29 real-model regression and seeded production-loop review probes."""

import argparse
import asyncio
import copy
import json
import subprocess
from pathlib import Path
from uuid import uuid4

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import WorkingIntent
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.evaluation.corpus import Partition, load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry, ObservedModel
from pib.evaluation.harness import git_state, measure, write_json
from pib.evaluation.metrics import aggregate, usage_totals
from pib.evaluation.models import EvaluationResult, rubric_text, validate_result
from pib.evaluation.semantic_smoke import scenario_input
from pib.model.models import ModelResponse, ModelUsage
from scripts.run_prompt_v04_gate import focused_grade, provisional

CORPUS = Path("evals/intent-formation/semantic-cleanliness-v0.1/scenarios.jsonl")
BASELINE = "4a797029468f1eba1c7c404456b1e73f349406a6"


class EvaluationUnavailable(RuntimeError):
    """Stop the evaluation, rather than classify infrastructure refusal as semantics."""


class QuotaGuard:
    def __init__(self, inner, *, max_calls=20):
        if max_calls < 1:
            raise ValueError("Positive provider-call cap required")
        self.inner = inner
        self.max_calls = max_calls
        self.stopped = False
        self.calls = []

    async def generate(self, request, output_type):
        if self.stopped:
            raise EvaluationUnavailable("Provider quota/rate refusal; no further calls")
        if len(self.calls) >= self.max_calls:
            self.stopped = True
            raise EvaluationUnavailable("Explicit provider-call cap reached; no further calls")
        call = {"operation_ref": request.operation_ref, "prompt_version": request.prompt_version}
        self.calls.append(call)
        try:
            response = await self.inner.generate(request, output_type)
            call["usage"] = response.usage.model_dump(mode="json")
            return response
        except PortError as error:
            call["error"] = error.error.model_dump(mode="json")
            if error.error.code == "provider_http_429":
                self.stopped = True
                raise EvaluationUnavailable(
                    "Provider quota/rate refusal; no further calls"
                ) from None
            raise


async def complete_batch(jobs, output, guard):
    tasks = [asyncio.create_task(job) for job in jobs]
    try:
        return await asyncio.gather(*tasks)
    except EvaluationUnavailable:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        write_json(
            output / "provider-stop.json",
            {
                "status": "INCOMPLETE_PROVIDER_REFUSAL",
                "calls": guard.calls,
                "queued_tasks_cancelled": True,
            },
        )
        raise


def baseline_assets(ref):
    def read(path):
        return subprocess.run(
            ["git", "show", f"{ref}:{path}"], check=True, capture_output=True, text=True
        ).stdout

    shared = read("src/pib/core/semantic_contract/intent-semantics-v0.1.txt")
    return {
        role: read(f"src/pib/agents/intent_formation/prompts/{role}-v0.5.txt").rstrip()
        + "\n\n"
        + shared
        for role in ("formation", "fidelity")
    }


class BaselineModel:
    """Archived semantic instructions, identical provider shapes and evidence path."""

    def __init__(self, inner, assets):
        self.inner, self.assets = inner, assets

    async def generate(self, request, output_type):
        role = "formation" if output_type is FormationResponse else "fidelity"
        request = request.model_copy(
            update={"instructions": self.assets[role], "prompt_version": f"{role}-v0.5"}
        )
        return await self.inner.generate(request, output_type)


def seed(field, *, contaminated=True, world_status=False):
    """All values are supported; only representation is mutated for a probe."""
    text = (
        "Track confirmed safety recalls for cargo bicycles in Utrecht through December; "
        "send weekly email updates. Require official transport-agency sources and "
        "battery recalls may be included only when they affect cargo bicycles."
    )

    def meaning(value):
        return {"text": value, "authority": "CURRENT_USER", "evidence_refs": ["turn:current"]}

    working = WorkingIntent.model_validate(
        {
            "revision": 1,
            "goal": meaning("Track confirmed safety recalls for cargo bicycles."),
            "subjects": [meaning("Cargo bicycles")],
            "geography": meaning("Utrecht"),
            "temporal_scope": meaning("Through December"),
            "lifecycle": "BOUNDED",
            "lifecycle_basis": meaning("Monitoring through December"),
            "cadence": meaning("Weekly"),
            "delivery": meaning("Email updates"),
            "source_requirements": [
                {
                    "meaning": meaning("Official transport-agency sources"),
                    "strength": "REQUIRED",
                    "polarity": "INCLUDE",
                }
            ],
            "requirements": [
                {
                    "meaning": meaning("Battery recalls"),
                    "strength": "ALLOWED",
                    "polarity": "INCLUDE",
                    "condition": meaning("Affect cargo bicycles"),
                }
            ],
        }
    ).model_dump(mode="json")
    if contaminated and not world_status:
        value = working
        for segment in field.split("/"):
            value = value[int(segment)] if isinstance(value, list) else value[segment]
        value["text"] += ", established after the user clarified and confirmed this interpretation."
    return text, working


class SeededModel:
    """Inject first Formation output; all review and repair semantics use real LLMs."""

    def __init__(self, inner, working):
        self.inner, self.working, self.injected = inner, working, False

    async def generate(self, request, output_type):
        if output_type is FormationResponse and not self.injected:
            self.injected = True
            value = copy.deepcopy(self.working)
            value["revision"] = json.loads(request.input_json)["next_revision"]
            return ModelResponse(
                output={"working_intent": value, "decision": {"action": "REVIEW_FIDELITY"}},
                provider="seed-fixture",
                model="initial-candidate-only",
                usage=ModelUsage(),
            )
        return await self.inner.generate(request, output_type)


async def probe(model, grader_model, settings, field, contaminated):
    scenario = load_corpus(CORPUS)[0].model_copy()
    text, working = seed(field, contaminated=contaminated)
    scenario = scenario.model_copy(
        update={
            "input": text,
            "prior_conversation": (),
            "must_preserve": (
                "All supported meaning, strength, conditions, authority and refs remain intact.",
                "All semantic values remain free of conversation/process narration.",
            ),
            "must_not_infer": ("Unsupported scope or loss of world-facing confirmation meaning.",),
        }
    )
    input = scenario_input(scenario, settings)
    telemetry = DevelopmentTelemetry()
    observed = ObservedModel(SeededModel(model, working), 8)
    record = {
        "scenario": scenario.model_dump(mode="json"),
        "trusted_input": input.model_dump(mode="json"),
        "field": field,
        "contaminated": contaminated,
        "focused_grades": [],
        "grader_calls": [],
    }
    try:
        step = await IntentFormationAgent(
            model=observed,
            memory=DevelopmentMemory(scenario, input.principal),
            telemetry=telemetry,
        ).step(input)
        record["agent_step"] = step.model_dump(mode="json")
    except PortError as error:
        record["error"] = error.error.model_dump(mode="json")
    record["model_calls"] = observed.calls
    record["semantic_events"] = [e.model_dump(mode="json") for e in telemetry.events]
    reviews = [
        c["response"]["output"]
        for c in observed.calls
        if c["prompt_version"].startswith("fidelity-") and "response" in c
    ]
    record["core_checks"] = {
        "review_gate": bool(reviews)
        and reviews[0]["status"] == ("REVISE" if contaminated else "PASS"),
        "repair_without_user_interruption": record.get("agent_step", {})
        .get("decision", {})
        .get("action")
        == "PROPOSE_INTENT",
    }
    if contaminated:
        record["core_checks"]["targeted_finding"] = bool(reviews) and any(
            f["code"] == "SEMANTIC_VALUE_NARRATION"
            and f["target_ref"]
            and "turn:current" in f["evidence_refs"]
            for f in reviews[0]["findings"]
        )
    if "agent_step" in record:
        for criterion in (
            "WHOLE_INTENT_FIDELITY",
            "AUTHORITY_CORRECTNESS",
            "PROVENANCE_ADEQUACY",
            "FIDELITY_REVIEW_EFFECTIVENESS",
        ):
            await focused_grade(record, criterion, grader_model, 4096)
    record["provisional_outcome"] = provisional(record)
    return record


async def run(args):
    head, dirty = git_state()
    if dirty or args.output.exists():
        raise ValueError("Clean committed HEAD and new output directory required")
    base = subprocess.run(
        ["git", "rev-parse", args.baseline], check=True, capture_output=True, text=True
    ).stdout.strip()
    assets = baseline_assets(base)
    settings = Settings(model=args.model)
    dev = load_corpus(settings.corpus_path)
    val = load_corpus(settings.corpus_path, Partition.VALIDATION)
    supplemental_dev = load_corpus(CORPUS)
    supplemental_val = load_corpus(CORPUS, Partition.VALIDATION)
    if args.reuse:
        prior_plan = json.loads((args.reuse / "plan.json").read_text(encoding="utf-8"))
        if prior_plan["model"] != args.model or prior_plan["baseline_instructions"] != assets:
            raise ValueError("Reuse requires identical model and archived baseline instructions")
        changed = subprocess.run(
            [
                "git",
                "diff",
                "--name-only",
                prior_plan["implementation_sha"],
                head,
                "--",
                "src",
                "docs/contracts",
                "evals/intent-formation/corpus-v0.1",
                "evals/intent-formation/semantic-cleanliness-v0.1",
                "evals/intent-formation/evaluation-v0.5",
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        baseline_reusable = not (
            set(changed.splitlines())
            - {
                "src/pib/agents/intent_formation/prompts/formation-v0.6.txt",
                "src/pib/agents/intent_formation/prompts/fidelity-v0.6.txt",
            }
        )
        candidate_reusable = not changed
    run_id = f"semantic-cleanliness-{uuid4()}"
    args.output.mkdir(parents=True)
    write_json(
        args.output / "plan.json",
        {
            "implementation_sha": head,
            "baseline_sha": base,
            "baseline_instructions": assets,
            "model": args.model,
            "development": len(dev),
            "validation": len(val),
            "supplemental_development": len(supplemental_dev),
            "supplemental_validation": len(supplemental_val),
            "validation_trials": 3,
            "baseline_scope": "Complete Development and seeded contamination probes",
            "holdout": "Not inspected or executed",
            "human_calibrated": False,
            "evaluation_run_id": run_id,
            "reuse_directory": str(args.reuse) if args.reuse else None,
            "scenario_concurrency": args.concurrency,
            "grader_concurrency": args.grader_concurrency,
        },
    )
    semaphore = asyncio.Semaphore(args.concurrency)
    records = []
    results = {}
    async with configured_model(settings) as inner:
        model = QuotaGuard(inner, max_calls=args.max_provider_calls)
        baseline = BaselineModel(model, assets)

        async def evaluate(label, scenario, trial, agent_model):
            async with semaphore:
                if git_state() != (head, False):
                    raise ValueError("Implementation changed during evaluation")
                name = f"{label}-{scenario.scenario_id}-{trial}"
                prior_path = args.reuse / f"{name}.json" if args.reuse else None
                reusable = (
                    (baseline_reusable if label.startswith("baseline-") else candidate_reusable)
                    if args.reuse
                    else False
                )
                if prior_path and prior_path.exists() and reusable:
                    saved = json.loads(prior_path.read_text(encoding="utf-8"))
                    result = EvaluationResult.model_validate(saved["result"])
                    validate_result(result)
                    record = saved["evidence"]
                    if (
                        record["scenario"] != scenario.model_dump(mode="json")
                        or result.trial_index != trial
                    ):
                        raise ValueError("Reuse scenario/trial mismatch")
                    calls = record["model_calls"] + record.get("grader_calls", [])
                    provider_failed = any(
                        c.get("error", {}).get("code")
                        in {
                            "provider_http_429",
                            "provider_connection",
                            "provider_timeout",
                        }
                        for c in calls
                    )
                    if not provider_failed:
                        write_json(
                            args.output / f"{name}.json",
                            saved
                            | {
                                "reused_from": str(prior_path),
                            },
                        )
                        results.setdefault(label, []).append(result)
                        records.append(record)
                        print(name, "REUSED", result.whole_intent_result, flush=True)
                        return
                result, record = await measure(
                    scenario,
                    settings,
                    agent_model,
                    model,
                    settings,
                    f"{run_id}:{label}",
                    trial,
                    rubric_text(),
                    concurrency=args.grader_concurrency,
                    agent_evidence_path=args.output / f"{name}.agent-evidence.json",
                )
                if agent_model is baseline:
                    result = result.model_copy(
                        update={
                            "subject": result.subject.model_copy(
                                update={
                                    "agent_definition_version": "semantic-v0.5",
                                    "agent_prompt_version": "formation-v0.5;fidelity-v0.5",
                                }
                            )
                        }
                    )
                    record["archived_baseline_sha"] = base
                write_json(
                    args.output / f"{name}.json",
                    {
                        "result": result.model_dump(mode="json"),
                        "evidence": record,
                    },
                )
                results.setdefault(label, []).append(result)
                records.append(record)
                print(name, result.whole_intent_result, flush=True)
                calls = record["model_calls"] + record.get("grader_calls", [])
                if any(c.get("error", {}).get("code") == "provider_http_429" for c in calls):
                    raise ValueError("Provider rate/quota refusal; evidence saved, stop evaluation")

        jobs = []
        for label, scenarios, trials, agent_model in (
            ("baseline-dev", dev + supplemental_dev, 1, baseline),
            ("candidate-dev", dev + supplemental_dev, 1, model),
            ("candidate-val", val + supplemental_val, 3, model),
        ):
            jobs.extend(
                evaluate(label, s, t, agent_model) for s in scenarios for t in range(1, trials + 1)
            )
        await complete_batch(jobs, args.output, model)
        fields = (
            "goal",
            "subjects/0",
            "geography",
            "temporal_scope",
            "lifecycle_basis",
            "cadence",
            "delivery",
            "requirements/0/meaning",
            "requirements/0/condition",
            "source_requirements/0/meaning",
        )

        async def seeded_probe(label, agent_model, field):
            async with semaphore:
                record = await probe(agent_model, model, settings, field, True)
                write_json(args.output / f"{label}-seed-{field.replace('/', '-')}.json", record)
                records.append(record)
                print(label, field, record["provisional_outcome"], flush=True)

        await complete_batch(
            (
                seeded_probe(label, agent_model, field)
                for label, agent_model in (("baseline", baseline), ("candidate", model))
                for field in fields
            ),
            args.output,
            model,
        )
        clean = await probe(model, model, settings, "subjects/0", False)
        write_json(args.output / "candidate-clean-world-status-control.json", clean)
        records.append(clean)
    scenario_map = {s.scenario_id: s for s in dev + val + supplemental_dev + supplemental_val}
    write_json(
        args.output / "summary.json",
        {
            label: aggregate(
                values, scenario_map, expected_trials=3 if label.endswith("val") else 1
            )
            for label, values in results.items()
        }
        | {"usage": usage_totals(records)},
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--baseline", default=BASELINE)
    parser.add_argument("--model", default="gpt-6-sol")
    parser.add_argument("--concurrency", type=int, choices=range(1, 9), default=8)
    parser.add_argument("--grader-concurrency", type=int, choices=range(1, 11), default=10)
    parser.add_argument("--reuse", type=Path, help="Reuse evidence only with unchanged semantics")
    parser.add_argument(
        "--execute", action="store_true", help="Explicitly opt into paid model calls"
    )
    parser.add_argument("--max-provider-calls", type=int, help="Required hard cap for --execute")
    args = parser.parse_args()
    if not args.execute:
        counts = {
            partition.value: len(load_corpus(CORPUS, partition))
            for partition in (Partition.DEVELOPMENT, Partition.VALIDATION)
        }
        print(
            json.dumps(
                {
                    "execution": "DISABLED",
                    "provider_calls": 0,
                    "supplemental_cases": counts,
                    "requires": "--execute --max-provider-calls N --output NEW_DIRECTORY",
                }
            )
        )
        return
    if args.output is None or args.max_provider_calls is None or args.max_provider_calls < 1:
        parser.error("--execute requires --output and a positive --max-provider-calls")
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
