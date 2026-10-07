"""Explicit Responsibility #1 promotion execution; ordinary harness stays sealed.

python -m pib.evaluation.milestone validation|holdout --execution-head <committed SHA>
Fixed partitions/trials/output paths; deliberately no filtering, resume or overwrite.
"""

import argparse
import asyncio
import hashlib
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel

from pib.agents.intent_formation.models import FidelityReview
from pib.agents.intent_formation.semantic_models import FormationResponse
from pib.bootstrap.model import configured_model
from pib.bootstrap.settings import Settings
from pib.evaluation.corpus import Partition, Scenario, load_corpus
from pib.evaluation.graders.semantic import GRADER_SCHEMA_VERSION, PROMPT_VERSION
from pib.evaluation.harness import git_state, measure, select_scenarios, write_json
from pib.evaluation.metrics import aggregate, usage_totals
from pib.evaluation.models import EvaluationResult, GraderResponse, rubric_text
from pib.model.models import ModelRequest, ModelResponse
from pib.model.ports import ModelPort
from pib.model.schema import schema_hash, structured_schema

PLAN = Path("evals/intent-formation/promotion-v1")
ROOT = Path("evals/intent-formation/results/responsibility-one-final-promotion-v1")
CORPUS_V1 = Path("evals/intent-formation/corpus-v0.1/scenarios-v0.1.jsonl")
CORPUS_V2 = Path("evals/intent-formation/corpus-v0.2/scenarios-v0.2.jsonl")


class MilestoneStop(RuntimeError):
    """Cannot be converted into an uncertain grader judgment and continued."""


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def verify_head(head: str) -> None:
    if git_state() != (head, False):
        raise MilestoneStop("Milestone requires the unchanged clean committed execution HEAD")


def verify_plan() -> dict[str, Any]:
    candidate = read_json(PLAN / "candidate.json")
    preflight = read_json(PLAN / "preflight-20usd.json")
    for name, expected in candidate["file_sha256"].items():
        if digest(Path(name)) != expected:
            raise MilestoneStop("Frozen candidate/corpus/rubric asset changed")
    for name, expected in read_json(PLAN / "semantic-source-sha256.json").items():
        if digest(Path(name)) != expected:
            raise MilestoneStop("Frozen production source changed")
    for field, name in (
        ("candidate_manifest_sha256", "candidate.json"),
        ("policy_sha256", "policy.md"),
        ("usage_snapshot_sha256", "recent-usage.json"),
    ):
        if preflight[field] != digest(PLAN / name):
            raise MilestoneStop("Frozen preflight identity changed")
    if (
        preflight["hard_cap_usd"] != 20
        or preflight["conservative_total_usd"] > 20
        or preflight["decision"] != "PROCEED_WITH_PER_CALL_RESERVATIONS"
        or PROMPT_VERSION != "grader-v0.3.2"
    ):
        raise MilestoneStop("Milestone cost/version preflight rejected")
    return dict(preflight)


def append_event(path: Path, value: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(value, ensure_ascii=False, allow_nan=False) + "\n")
        stream.flush()
        os.fsync(stream.fileno())


class CostLedger:
    """Shared task ledger: reserve before I/O; uncertain calls retain full reservation."""

    def __init__(self, path: Path, head: str) -> None:
        self.path = path
        self.head = head
        self.entries: dict[str, dict[str, Any]] = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                event = json.loads(line)
                key = event["operation_ref"]
                if event["event"] == "RESERVED":
                    if key in self.entries:
                        raise MilestoneStop("Duplicate paid operation reservation")
                    self.entries[key] = event
                else:
                    self.entries[key].update(event)
        self.stopped = False

    @property
    def accounted_usd(self) -> float:
        return sum(float(e["accounted_usd"]) for e in self.entries.values())

    def reserve(self, request: ModelRequest, output_type: type[BaseModel]) -> None:
        verify_head(self.head)
        # Every UTF-8 byte is an input-token upper bound, plus generous framing.
        # Include the exact submitted provider schema; reserve full output ceiling.
        input_bound = 4096 + sum(
            len(s.encode("utf-8"))
            for s in (
                request.instructions,
                request.input_json,
                json.dumps(structured_schema(output_type), ensure_ascii=False),
            )
        )
        reservation = (input_bound * 2 + request.max_output_tokens * 10) / 1_000_000
        if (
            self.stopped
            or request.operation_ref in self.entries
            or self.accounted_usd + reservation > 20
        ):
            self.stopped = True
            raise MilestoneStop("Projected cumulative task spend exceeds USD 20; no call made")
        entry = {
            "event": "RESERVED",
            "operation_ref": request.operation_ref,
            "role": "grader" if request.prompt_version == PROMPT_VERSION else "agent",
            "prompt_version": request.prompt_version,
            "input_token_bound": input_bound,
            "max_output_tokens": request.max_output_tokens,
            "accounted_usd": reservation,
        }
        append_event(self.path, entry)
        self.entries[request.operation_ref] = entry

    def settle(self, request: ModelRequest, response: ModelResponse) -> None:
        usage = response.usage
        entry = self.entries[request.operation_ref]
        amount = entry["accounted_usd"]
        if usage.input_tokens is not None and usage.output_tokens is not None:
            amount = (usage.input_tokens * 2 + usage.output_tokens * 10) / 1_000_000
        if usage.cost_usd is not None:
            amount = max(amount, usage.cost_usd)
        event = {
            "event": "SETTLED",
            "operation_ref": request.operation_ref,
            "accounted_usd": amount,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "provider_reported_usd": usage.cost_usd,
        }
        append_event(self.path, event)
        entry.update(event)
        if self.accounted_usd > 20:
            self.stopped = True
            raise MilestoneStop("Provider usage exceeded reservation; stop all further calls")

    def summary(self) -> dict[str, Any]:
        return {
            "hard_cap_usd": 20,
            "accounted_usd": self.accounted_usd,
            "remaining_usd": 20 - self.accounted_usd,
            "uncertain_reservations": sum(e["event"] == "RESERVED" for e in self.entries.values()),
            "roles": {
                role: {
                    "calls": len(rows := [e for e in self.entries.values() if e["role"] == role]),
                    "input_tokens": sum(e.get("input_tokens") or 0 for e in rows),
                    "output_tokens": sum(e.get("output_tokens") or 0 for e in rows),
                    "estimated_usd": sum(e["accounted_usd"] for e in rows),
                }
                for role in ("agent", "grader")
            },
            "provider_reported_usd": (
                sum(e["provider_reported_usd"] for e in self.entries.values())
                if self.entries
                and all(e.get("provider_reported_usd") is not None for e in self.entries.values())
                else None
            ),
        }


class BudgetModel:
    def __init__(self, inner: ModelPort, ledger: CostLedger, output: Path) -> None:
        self.inner = inner
        self.ledger = ledger
        self.output = output

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        self.ledger.reserve(request, output_type)
        response = await self.inner.generate(request, output_type)
        # Persist every structured response before semantic/grader validation continues.
        name = hashlib.sha256(request.operation_ref.encode()).hexdigest()
        write_json(
            self.output / f"{name}.json",
            {
                "request": request.model_dump(mode="json"),
                "response": response.model_dump(mode="json"),
            },
        )
        self.ledger.settle(request, response)
        verify_head(self.ledger.head)
        return response


def validation_gate(head: str) -> dict[str, Any]:
    directory = ROOT / "validation"
    completion = read_json(directory / "completion.json")
    gate = read_json(ROOT / "validation-gate.json")
    rows = [
        EvaluationResult.model_validate_json(line)
        for line in (directory / "results.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    ids = {s.scenario_id for s in load_corpus(CORPUS_V2, Partition.VALIDATION)}
    expected = {(s, trial) for s in ids for trial in (1, 2, 3)}
    if (
        gate.get("decision") != "PASS_PRE_HOLDOUT_GATE"
        or gate.get("implementation_sha") != head
        or gate.get("policy_sha256") != digest(PLAN / "policy.md")
        or gate.get("results_sha256") != digest(directory / "results.jsonl")
        or gate.get("analysis_sha256") != digest(ROOT / "validation-analysis.md")
        or completion["implementation_sha"] != head
        or completion["result_count"] != 36
        or completion["grader_errors"] != 0
        or len(ids) != 12
        or len(rows) != 36
        or {(r.scenario_id, r.trial_index) for r in rows} != expected
        or any(r.partition != Partition.VALIDATION or r.hard_violation for r in rows)
    ):
        raise MilestoneStop("Fresh complete same-HEAD passing Validation gate required")
    return dict(gate)


async def run(partition: Partition, head: str, *, concurrency: int = 6) -> None:
    if partition not in (Partition.VALIDATION, Partition.HOLDOUT):
        raise MilestoneStop("Only explicit promotion Validation/Holdout milestones are supported")
    if concurrency not in range(1, 11):
        raise MilestoneStop("Grader concurrency must be 1..10")
    verify_head(head)
    preflight = verify_plan()
    output = ROOT / partition.value.lower()
    if output.exists():
        raise MilestoneStop("Fresh output required; no overwrite or resume")
    ROOT.mkdir(parents=True, exist_ok=True)
    ledger = CostLedger(ROOT / "cost-ledger.jsonl", head)
    trials = 3 if partition == Partition.VALIDATION else 1
    settings = Settings(model="gpt-6-sol", corpus_path=CORPUS_V2)
    grader_settings = Settings(model="gpt-6-sol")
    gate = validation_gate(head) if partition == Partition.HOLDOUT else None
    if partition == Partition.HOLDOUT and (
        (ROOT / "holdout-consumed.json").exists()
        or ledger.accounted_usd
        + preflight["partitions"]["holdout"]["conservative"]["estimated_usd"]
        > 20
    ):
        raise MilestoneStop("Holdout already consumed or remaining budget preflight rejected")
    started = time.monotonic()
    run_id = f"promotion-{partition.value.lower()}-{uuid4().hex}"
    results: list[EvaluationResult] = []
    records: list[dict[str, Any]] = []
    # Validate model configuration without making paid calls before unsealing.
    async with (
        configured_model(settings) as inner_agent,
        configured_model(grader_settings) as inner_g,
    ):
        output.mkdir(exist_ok=False)
        calls = output / "calls"
        calls.mkdir()
        write_json(
            output / "preflight.json",
            {
                **preflight,
                "implementation_sha": head,
                "partition": partition.value,
                "trials": trials,
                "budget_before": ledger.summary(),
                "validation_gate": gate,
            },
        )
        if partition == Partition.HOLDOUT:
            # Only this explicit milestone path opts in. Consumption precedes opening rows.
            write_json(
                ROOT / "holdout-consumed.json",
                {
                    "consumed_at": datetime.now(UTC).isoformat(),
                    "implementation_sha": head,
                    "corpus_sha256": digest(CORPUS_V1),
                    "evaluation_run_id": run_id,
                    "rule": "Consumed even on interruption; never resume or claim pristine reuse",
                },
            )
            settings = settings.model_copy(update={"corpus_path": CORPUS_V1})
            scenarios = load_corpus(CORPUS_V1, Partition.HOLDOUT, allow_holdout=True)
        else:
            scenarios = select_scenarios(settings, None, Partition.VALIDATION)
        verify_partition(scenarios, partition)
        rubric = rubric_text()
        if partition == Partition.VALIDATION:
            rubric += "\n" + Path(
                "evals/intent-formation/corpus-v0.2/outcome-guidance-v0.2.md"
            ).read_text(encoding="utf-8")
        write_json(
            output / "run.json",
            {
                "evaluation_run_id": run_id,
                "implementation_sha": head,
                "candidate": read_json(PLAN / "candidate.json"),
                "partition": partition.value,
                "scenario_ids": [s.scenario_id for s in scenarios],
                "trials": trials,
                "agent_configuration": settings.model_dump(mode="json"),
                "grader_configuration": grader_settings.model_dump(mode="json"),
                "grader_prompt_version": PROMPT_VERSION,
                "grader_schema_version": GRADER_SCHEMA_VERSION,
                "grader_concurrency": concurrency,
                "rubric_sha256": hashlib.sha256(rubric.encode()).hexdigest(),
                "corpus_sha256": digest(settings.corpus_path),
                "policy_sha256": digest(PLAN / "policy.md"),
                "calibration_scope": "Accepted grader-v0.3.2 fixed 12-case sample only",
                "human_calibrated": False,
                "worktree_dirty": False,
            },
        )
        for schema_type in (FormationResponse, FidelityReview, GraderResponse):
            write_json(
                output / f"{schema_type.__name__}.schema.json",
                {"sha256": schema_hash(schema_type), "schema": structured_schema(schema_type)},
            )
        agent = BudgetModel(inner_agent, ledger, calls)
        grader = BudgetModel(inner_g, ledger, calls)
        try:
            with (output / "results.jsonl").open("x", encoding="utf-8") as stream:
                for scenario in scenarios:
                    for trial in range(1, trials + 1):
                        verify_head(head)
                        name = f"{scenario.scenario_id}-trial-{trial}"
                        result, record = await measure(
                            scenario,
                            settings,
                            agent,
                            grader,
                            grader_settings,
                            run_id,
                            trial,
                            rubric,
                            concurrency=concurrency,
                            agent_evidence_path=output / f"{name}.agent-evidence.json",
                        )
                        verify_head(head)
                        write_json(output / f"{name}.evidence.json", record)
                        write_json(output / f"{name}.result.json", result.model_dump(mode="json"))
                        stream.write(result.model_dump_json() + "\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                        results.append(result)
                        records.append(record)
                        # Progress reports reveal no judgments or scenario semantics.
                        print(
                            json.dumps(
                                {
                                    "completed_trials": len(results),
                                    "total": len(scenarios) * trials,
                                    "accounted_usd": round(ledger.accounted_usd, 6),
                                }
                            ),
                            flush=True,
                        )
            verify_head(head)
            report = aggregate(
                results, {s.scenario_id: s for s in scenarios}, expected_trials=trials
            )
            report.update(usage=usage_totals(records), budget=ledger.summary())
            write_json(output / "aggregate.json", report)
            write_json(
                output / "completion.json",
                {
                    "implementation_sha": head,
                    "result_count": len(results),
                    "completed_at": datetime.now(UTC).isoformat(),
                    "elapsed_seconds": time.monotonic() - started,
                    "grader_errors": sum(
                        any("Grader unavailable or invalid" in n for n in r.notes) for r in results
                    ),
                    "budget": ledger.summary(),
                },
            )
        finally:
            write_json(output / "cost-summary.json", ledger.summary())


def verify_partition(scenarios: tuple[Scenario, ...], partition: Partition) -> None:
    count = 10 if partition == Partition.HOLDOUT else 12
    if (
        len(scenarios) != count
        or len({s.scenario_id for s in scenarios}) != count
        or any(s.partition != partition for s in scenarios)
    ):
        raise MilestoneStop("Milestone requires the complete exact frozen partition")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("milestone", choices=["validation", "holdout"])
    parser.add_argument("--execution-head", required=True)
    parser.add_argument("--grader-concurrency", type=int, default=6)
    args = parser.parse_args()
    asyncio.run(
        run(
            Partition(args.milestone.upper()),
            args.execution_head,
            concurrency=args.grader_concurrency,
        )
    )


if __name__ == "__main__":
    main()
