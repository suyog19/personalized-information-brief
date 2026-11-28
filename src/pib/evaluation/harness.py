"""Fixed-HEAD Development execution, evidence capture, grading and aggregation."""

import hashlib
import json
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pib.agents.intent_formation.agent import IntentFormationAgent
from pib.agents.intent_formation.models import FidelityReview
from pib.agents.intent_formation.prompt_assets import (
    AGENT_VERSION,
    COMPACT_AGENT_VERSION,
    COMPACT_PROMPT_VERSION,
    PROMPT_VERSION,
    SCHEMA_VERSION,
)
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.core.errors import PortError
from pib.evaluation.classification import classify, preserve_summary
from pib.evaluation.corpus import Partition, Scenario, load_corpus
from pib.evaluation.dev_adapters import DevelopmentMemory, DevelopmentTelemetry, ObservedModel
from pib.evaluation.graders.deterministic import deterministic_checks, terminal
from pib.evaluation.graders.semantic import GRADER_SCHEMA_VERSION, grade
from pib.evaluation.graders.semantic import PROMPT_VERSION as GRADER_PROMPT
from pib.evaluation.metrics import aggregate, usage_totals
from pib.evaluation.models import (
    SCHEMA_PATH,
    Criterion,
    EvaluationResult,
    GraderIdentity,
    GraderResponse,
    Subject,
    rubric_text,
    validate_result,
)
from pib.evaluation.reconciliation import reconcile
from pib.evaluation.semantic_smoke import scenario_input
from pib.model.ports import ModelPort
from pib.model.schema import schema_hash, structured_schema


def git_state() -> tuple[str, bool]:
    def command(*args: str) -> str:
        result = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
        return result.stdout.strip()

    return command("rev-parse", "HEAD"), bool(command("status", "--porcelain"))


def write_json(path: Path, value: Any) -> None:
    """Exclusive bounded normalized evidence; no provider diagnostics or secret fields."""
    blocked = {
        "api_key",
        "authorization",
        "chain_of_thought",
        "hidden_reasoning",
        "raw_provider_response",
        "provider_diagnostics",
    }

    def inspect(item: Any) -> None:
        if isinstance(item, dict):
            if blocked.intersection(k.lower() for k in item):
                raise ValueError("unsafe evidence field")
            for child in item.values():
                inspect(child)
        elif isinstance(item, (list, tuple)):
            for child in item:
                inspect(child)

    inspect(value)
    data = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if len(data.encode("utf-8")) > 8_000_000:
        raise ValueError("evidence artifact exceeds bound")
    with path.open("x", encoding="utf-8") as target:
        target.write(data)


def select_scenarios(
    settings: Settings, ids: list[str] | None, partition: Partition = Partition.DEVELOPMENT
) -> tuple[Scenario, ...]:
    if partition not in (Partition.DEVELOPMENT, Partition.VALIDATION):
        raise ValueError("no HOLDOUT execution")
    if partition == Partition.VALIDATION and ids is not None:
        raise ValueError("Validation requires the complete frozen partition")
    scenarios = load_corpus(settings.corpus_path, partition)
    by_id = {s.scenario_id: s for s in scenarios}
    if ids is not None:
        if not ids or len(ids) != len(set(ids)) or any(i not in by_id for i in ids):
            raise ValueError("select distinct Development scenario IDs")
        scenarios = tuple(by_id[i] for i in sorted(ids))
    prefix = "DEV" if partition == Partition.DEVELOPMENT else "VAL"
    if any(not re.fullmatch(rf"IF-{prefix}-\d{{3}}", s.scenario_id) for s in scenarios):
        raise ValueError("unsafe/wrong-partition scenario identifier")
    return scenarios


INTENT_PROMPT_AGENTS = {
    PROMPT_VERSION: AGENT_VERSION,
    COMPACT_PROMPT_VERSION: COMPACT_AGENT_VERSION,
}


async def execute(
    scenario: Scenario,
    settings: Settings,
    model: ModelPort,
    intent_prompt: str = PROMPT_VERSION,
) -> dict[str, Any]:
    input = scenario_input(scenario, settings)
    if intent_prompt != PROMPT_VERSION:
        # Evaluate a supported alternative prompt pair on the same scenario input.
        input = input.model_copy(
            update={
                "versions": input.versions.model_copy(
                    update={
                        "agent_definition": INTENT_PROMPT_AGENTS[intent_prompt],
                        "prompt": intent_prompt,
                    }
                )
            }
        )
    # Match configured resource policy without changing semantic instructions.
    input = type(input).model_validate(
        {
            **input.model_dump(),
            "policy": {
                **input.policy.model_dump(),
                "clarification_budget": settings.limits.max_clarifications,
            },
        }
    )
    observed = ObservedModel(model, settings.limits.max_model_calls)
    telemetry = DevelopmentTelemetry()
    agent = IntentFormationAgent(
        model=observed,
        memory=DevelopmentMemory(scenario, input.principal),
        telemetry=telemetry,
        max_cycles=min(4, settings.limits.max_steps),
        max_output_tokens=settings.limits.max_output_tokens,
    )
    record: dict[str, Any] = {
        "scenario": scenario.model_dump(mode="json"),
        "trusted_input": input.model_dump(mode="json"),
    }
    started = time.monotonic()
    try:
        record["agent_step"] = (await agent.step(input)).model_dump(mode="json")
    except PortError as error:
        # Only controlled category/code; arbitrary exception/provider detail is excluded.
        record["error"] = {"category": error.error.category.value, "code": error.error.code}
    record["agent_wall_time_ms"] = round((time.monotonic() - started) * 1000)
    record["model_calls"] = observed.calls
    record["semantic_events"] = [e.model_dump(mode="json") for e in telemetry.events]
    return record


def evidence_sources(record: dict[str, Any]) -> dict[str, Any]:
    scenario = record["scenario"]
    reviews: list[dict[str, Any]] = []
    candidate: Any = None
    for call in record["model_calls"]:
        output = call.get("response", {}).get("output")
        if output and call["prompt_version"].startswith("formation-"):
            candidate = output.get("working_intent")
        elif output and call["prompt_version"].startswith("fidelity-"):
            reviews.append({"candidate": candidate, "review": output})
    return {
        "SCENARIO": scenario,
        "USER_INPUT": {"text": scenario["input"]},
        "PRIOR_CONVERSATION": scenario["prior_conversation"],
        "AUTHORIZED_CONTEXT": scenario["authorized_context"],
        "AGENT_OUTPUT": record.get("agent_step", {}),
        "SEMANTIC_TRACE": record["semantic_events"],
        "FIDELITY_REVIEW": reviews,
        "RUNTIME_TRACE": {
            "error": record.get("error"),
            "policy": record["trusted_input"]["policy"],
            "runtime": "development-nondurable",
        },
    }


async def measure(
    scenario: Scenario,
    settings: Settings,
    agent_model: ModelPort,
    grader_model: ModelPort,
    grader_settings: Settings,
    run_id: str,
    trial: int,
    rubric: str,
    *,
    concurrency: int = 4,
    agent_evidence_path: Path | None = None,
    intent_prompt: str = PROMPT_VERSION,
) -> tuple[EvaluationResult, dict[str, Any]]:
    record = await execute(scenario, settings, agent_model, intent_prompt)
    if agent_evidence_path is not None:
        write_json(agent_evidence_path, record)
    sources = evidence_sources(record)
    checks = deterministic_checks(scenario, record)
    grades, calls, notes = await grade(
        grader_model,
        sources,
        rubric,
        f"{run_id}:{scenario.scenario_id}:{trial}",
        concurrency=concurrency,
        max_output_tokens=grader_settings.limits.max_output_tokens,
    )
    raw_grades = grades
    grades, reconciliation_notes = reconcile(grades, sources)
    notes.extend(reconciliation_notes)
    hard, failures, outcome, bases = classify(
        checks,
        grades,
        asks=terminal(record) == "NEEDS_USER_INPUT",
        proposed=terminal(record) == "PROPOSAL_READY",
        expected_clarification=scenario.clarification_for(terminal(record)),
    )
    result = EvaluationResult(
        evaluation_run_id=run_id,
        scenario_id=scenario.scenario_id,
        partition=scenario.partition,
        trial_index=trial,
        agent_run_id=record["trusted_input"]["agent_run_id"],
        timestamp=datetime.now(UTC).isoformat(),
        subject=Subject(
            agent_definition_version=INTENT_PROMPT_AGENTS[intent_prompt],
            agent_prompt_version=f"formation-{intent_prompt};fidelity-{intent_prompt}",
            model_provider=settings.model_provider,
            model=settings.model or "unconfigured",
            output_schema_version=SCHEMA_VERSION,
            model_configuration={"max_output_tokens": settings.limits.max_output_tokens},
            runtime_version="development-nondurable",
            runtime_configuration={
                "limits": settings.limits.model_dump(mode="json"),
                "max_cycles": min(4, settings.limits.max_steps),
                "retries": 0,
                "canonical_commit": False,
            },
            tool_capability_versions={"memory": "development-fixture-v0.1"},
        ),
        grader=GraderIdentity(
            grader_prompt_version=GRADER_PROMPT,
            provider=grader_settings.model_provider,
            model=grader_settings.model or "unconfigured",
        ),
        deterministic_checks=checks,
        semantic_graders=tuple(g.judgment for g in grades),
        must_preserve_summary=preserve_summary(grades),
        hard_violation=bool(hard),
        hard_violation_codes=hard,
        failure_classes=failures,
        whole_intent_result=outcome,
        notes=tuple(notes)
        + bases
        + (
            "Generalization beyond accepted fixed 12-case calibration; "
            "new judgments not human-validated",
        ),
    )
    validate_result(result)
    record["grader_calls"] = calls
    record["independent_grader_outputs"] = [g.model_dump(mode="json") for g in raw_grades]
    record["grader_outputs"] = [g.model_dump(mode="json") for g in grades]
    record["grader_evidence_sources"] = sources
    return result, record


async def run(
    settings: Settings,
    grader_settings: Settings,
    output: Path,
    *,
    ids: list[str] | None = None,
    trials: int = 1,
    concurrency: int = 4,
    partition: Partition = Partition.DEVELOPMENT,
    intent_prompt: str = PROMPT_VERSION,
) -> None:
    if intent_prompt not in INTENT_PROMPT_AGENTS:
        raise ValueError("unsupported intent prompt version")
    scenarios = select_scenarios(settings, ids, partition)
    if partition == Partition.VALIDATION and trials != 3:
        raise ValueError("Validation requires exactly three trials per scenario")
    if trials < 1 or concurrency not in range(1, 11):
        raise ValueError("positive trials and grader concurrency between 1 and 10 required")
    commit, dirty = git_state()
    if dirty:
        raise ValueError("commit implementation first: run requires a clean committed HEAD")
    if output.exists():
        raise ValueError("output must be new; overwrite/resume is deliberately unsupported")
    rubric = rubric_text()
    if any(s.corpus_version == "v0.2" for s in scenarios):
        rubric += "\n" + Path(
            "evals/intent-formation/corpus-v0.2/outcome-guidance-v0.2.md"
        ).read_text(encoding="utf-8")
    schema = SCHEMA_PATH.read_bytes()
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{partition.value.lower()}-{stamp}-{uuid4().hex[:8]}"
    started = time.monotonic()
    records: list[dict[str, Any]] = []
    results: list[EvaluationResult] = []
    # Both explicit provider configurations validated before creating output.
    async with (
        configured_model(settings) as agent_model,
        configured_model(grader_settings) as grader,
    ):
        output.mkdir(parents=True, exist_ok=False)
        write_json(
            output / "run.json",
            {
                "evaluation_run_id": run_id,
                "implementation_sha": commit,
                "worktree_dirty": False,
                "partition": partition,
                "corpus_support_version": "v0.2",
                "calibration_scope": "Human-accepted grader-v0.2.2 on calibration-v0.1-r2 only",
                "scenario_ids": [s.scenario_id for s in scenarios],
                "trials": trials,
                "agent_configuration": settings.model_dump(mode="json"),
                "grader_configuration": grader_settings.model_dump(mode="json"),
                "grader_concurrency": concurrency,
                "grader_prompt_version": GRADER_PROMPT,
                "grader_schema_version": GRADER_SCHEMA_VERSION,
                "rubric_sha256": hashlib.sha256(rubric.encode()).hexdigest(),
                "result_schema_sha256": hashlib.sha256(schema).hexdigest(),
                "corpus_sha256": hashlib.sha256(settings.corpus_path.read_bytes()).hexdigest(),
                "estimated_agent_calls": {
                    "typical": len(scenarios) * trials * 2,
                    "ceiling": len(scenarios) * trials * min(8, settings.limits.max_model_calls),
                },
                "estimated_grader_calls": len(scenarios) * trials * len(Criterion),
                "human_calibrated": False,
            },
        )
        for schema_type in (FormationResponse, FidelityReview, GraderResponse):
            write_json(
                output / f"{schema_type.__name__}.schema.json",
                {
                    "sha256": schema_hash(schema_type),
                    "schema": structured_schema(schema_type),
                },
            )
        with (output / "results.jsonl").open("x", encoding="utf-8") as target:
            for scenario in scenarios:
                for trial in range(1, trials + 1):
                    if git_state() != (commit, False):
                        raise ValueError("implementation HEAD/worktree changed during run")
                    name = f"{scenario.scenario_id}-trial-{trial}"
                    result, record = await measure(
                        scenario,
                        settings,
                        agent_model,
                        grader,
                        grader_settings,
                        run_id,
                        trial,
                        rubric,
                        concurrency=concurrency,
                        agent_evidence_path=output / f"{name}.agent-evidence.json",
                        intent_prompt=intent_prompt,
                    )
                    # Evidence precedes judgments and is independently reviewable.
                    write_json(output / f"{name}.evidence.json", record)
                    write_json(output / f"{name}.result.json", result.model_dump(mode="json"))
                    target.write(result.model_dump_json() + "\n")
                    target.flush()
                    results.append(result)
                    records.append(record)
                    print(
                        json.dumps(
                            {
                                "scenario_id": scenario.scenario_id,
                                "trial": trial,
                                "result": result.whole_intent_result,
                                "agent_calls": len(record["model_calls"]),
                                "grader_calls": len(record["grader_calls"]),
                            }
                        ),
                        flush=True,
                    )
        report = aggregate(results, {s.scenario_id: s for s in scenarios}, expected_trials=trials)
        report["usage"] = usage_totals(records)
        report["fidelity_review_catch_rate"] = report["usage"]["fidelity_review_catch_rate"]
        report["wall_time_ms"] = round((time.monotonic() - started) * 1000)
        write_json(output / "aggregate.json", report)
        write_json(
            output / "completion.json",
            {
                "evaluation_run_id": run_id,
                "implementation_sha": commit,
                "completed_at": datetime.now(UTC).isoformat(),
                "result_count": len(results),
                "grader_errors": sum(
                    any("Grader unavailable or invalid" in n for n in r.notes) for r in results
                ),
            },
        )


def load_results(directory: Path) -> list[EvaluationResult]:
    results = [
        EvaluationResult.model_validate_json(line)
        for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    if not results or any(r.partition != Partition.DEVELOPMENT for r in results):
        raise ValueError("Development results only")
    keys = [(r.scenario_id, r.trial_index) for r in results]
    if len(set(keys)) != len(keys) or len({r.evaluation_run_id for r in results}) != 1:
        raise ValueError("results must identify one run with unique scenario/trials")
    for result in results:
        validate_result(result)
    return results
