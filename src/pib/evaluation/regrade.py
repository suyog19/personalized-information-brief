"""Regrade a fixed Development selection without executing or changing the Agent."""

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.evaluation.classification import classify, preserve_summary
from pib.evaluation.corpus import Scenario
from pib.evaluation.graders.deterministic import deterministic_checks, terminal
from pib.evaluation.graders.semantic import (
    GRADER_SCHEMA_VERSION,
    PROMPT_VERSION,
    grade,
    prompt_identity,
)
from pib.evaluation.harness import evidence_sources, git_state, load_results, write_json
from pib.evaluation.metrics import aggregate, usage_totals
from pib.evaluation.models import (
    GUIDANCE_PATH,
    RUBRIC_PATH,
    GraderIdentity,
    GraderResponse,
    rubric_text,
    validate_result,
)
from pib.evaluation.reconciliation import reconcile
from pib.model.schema import schema_hash, structured_schema


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


async def regrade(
    source: Path, selection: Path, output: Path, settings: Settings, *, concurrency: int = 4
) -> None:
    """Selection supplies IDs only. Human labels are never read by this path."""
    started = time.monotonic()
    commit, dirty = git_state()
    if dirty:
        raise ValueError("commit implementation first: regrade requires clean HEAD")
    if output.exists():
        raise ValueError("output must be new")
    if concurrency not in range(1, 11):
        raise ValueError("grader concurrency between 1 and 10 required")
    selected = json.loads(selection.read_text(encoding="utf-8"))
    ids = selected["scenario_ids"]
    baseline = load_results(source)
    by_id = {r.scenario_id: r for r in baseline if r.trial_index == 1}
    if (
        not ids
        or len(set(ids)) != len(ids)
        or any(i not in by_id for i in ids)
        or selected["evaluation_run_id"] != baseline[0].evaluation_run_id
    ):
        raise ValueError("selection must identify distinct existing Development trials")
    originals = [by_id[i] for i in ids]
    records = []
    inputs = {}
    for original in originals:
        path = source / f"{original.scenario_id}-trial-1.evidence.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        scenario = Scenario.model_validate(record["scenario"])
        if scenario.scenario_id != original.scenario_id or scenario.partition != original.partition:
            raise ValueError("source scenario identity mismatch")
        inputs[str(path)] = digest(path)
        # Never carry old verdicts into new independent grading evidence.
        record = {
            k: v
            for k, v in record.items()
            if not k.startswith("grader_") and k != "independent_grader_outputs"
        }
        records.append(record)
    rubric = rubric_text()
    run_id = f"calibration-regrade-{datetime.now(UTC):%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}"
    results = []
    async with configured_model(settings) as model:
        output.mkdir(parents=True, exist_ok=False)
        write_json(
            output / "run.json",
            {
                "evaluation_run_id": run_id,
                "implementation_sha": commit,
                "worktree_dirty": False,
                "source_run": str(source),
                "source_results_sha256": digest(source / "results.jsonl"),
                "selection_sha256": digest(selection),
                "source_evidence_sha256": inputs,
                "scenario_ids": ids,
                "partition": "DEVELOPMENT",
                "trials": 1,
                "agent_calls": 0,
                "grader_configuration": settings.model_dump(mode="json"),
                "grader_prompt_version": PROMPT_VERSION,
                **prompt_identity(),
                "grader_schema_version": GRADER_SCHEMA_VERSION,
                "rubric_base_sha256": digest(RUBRIC_PATH),
                "guidance_sha256": digest(GUIDANCE_PATH),
                "combined_rubric_sha256": hashlib.sha256(rubric.encode()).hexdigest(),
                "human_calibrated": False,
            },
        )
        write_json(
            output / "GraderResponse.schema.json",
            {
                "sha256": schema_hash(GraderResponse),
                "schema": structured_schema(GraderResponse),
            },
        )
        with (output / "results.jsonl").open("x", encoding="utf-8") as target:
            for original, record in zip(originals, records, strict=True):
                if git_state() != (commit, False) or any(
                    digest(Path(p)) != h for p, h in inputs.items()
                ):
                    raise ValueError("implementation or source evidence changed during regrade")
                sources = evidence_sources(record)
                raw, calls, notes = await grade(
                    model,
                    sources,
                    rubric,
                    f"{run_id}:{original.scenario_id}:1",
                    concurrency=concurrency,
                    max_output_tokens=settings.limits.max_output_tokens,
                )
                grades, reconciled_notes = reconcile(raw, sources)
                scenario = Scenario.model_validate(record["scenario"])
                checks = deterministic_checks(scenario, record)
                hard, failures, verdict, bases = classify(
                    checks,
                    grades,
                    asks=terminal(record) == "NEEDS_USER_INPUT",
                    proposed=terminal(record) == "PROPOSAL_READY",
                    expected_clarification=scenario.clarification_for(terminal(record)),
                )
                result = type(original).model_validate(
                    {
                        **original.model_dump(),
                        "evaluation_run_id": run_id,
                        "timestamp": datetime.now(UTC).isoformat(),
                        "grader": GraderIdentity(
                            grader_prompt_version=PROMPT_VERSION,
                            provider=settings.model_provider,
                            model=settings.model or "unconfigured",
                        ),
                        "deterministic_checks": checks,
                        "semantic_graders": tuple(g.judgment for g in grades),
                        "must_preserve_summary": preserve_summary(grades),
                        "hard_violation": bool(hard),
                        "hard_violation_codes": hard,
                        "failure_classes": failures,
                        "whole_intent_result": verdict,
                        "notes": tuple(notes)
                        + reconciled_notes
                        + bases
                        + ("Frozen Agent evidence regraded; human acceptance pending",),
                        "human_adjudication": None,
                    }
                )
                validate_result(result)
                record.update(
                    grader_calls=calls,
                    independent_grader_outputs=[g.model_dump(mode="json") for g in raw],
                    grader_outputs=[g.model_dump(mode="json") for g in grades],
                    grader_evidence_sources=sources,
                )
                name = f"{original.scenario_id}-trial-1"
                write_json(output / f"{name}.evidence.json", record)
                write_json(output / f"{name}.result.json", result.model_dump(mode="json"))
                target.write(result.model_dump_json() + "\n")
                target.flush()
                results.append(result)
                print(
                    json.dumps(
                        {
                            "scenario_id": original.scenario_id,
                            "result": verdict,
                            "grader_errors": len(notes),
                        }
                    ),
                    flush=True,
                )
        report = aggregate(
            results,
            {r["scenario"]["scenario_id"]: Scenario.model_validate(r["scenario"]) for r in records},
        )
        # Source Agent usage is historical, not newly incurred.
        report["regrade_usage"] = usage_totals([{**r, "model_calls": []} for r in records])
        write_json(output / "aggregate.json", report)
        write_json(
            output / "completion.json",
            {
                "implementation_sha": commit,
                "result_count": len(results),
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "agent_calls": 0,
                "grader_errors": sum(
                    any("Grader unavailable" in n for n in r.notes) for r in results
                ),
                "human_calibrated": False,
            },
        )
