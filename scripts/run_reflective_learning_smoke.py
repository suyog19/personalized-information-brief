"""Small Phase 5 synthetic DEV sample, shared runner accounting, no retries/graders."""

import argparse
import asyncio
import hashlib
import json
import os
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent, invalid, prepare_request
from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.learning import EvidenceContext, LearningSignal
from pib.memory.user_knowledge import Narrative
from pib.model.schema import schema_hash, structured_schema
from scripts.run_knowledge_learning_smoke import (
    INPUT_PRICE,
    MODEL,
    OUTPUT_PRICE,
    BudgetedModel,
    failure_record,
    reservation,
    save,
)

ROOT = Path("evals/user-understanding/evidence")
SAMPLE = Path("evals/user-understanding/phase5-dev-v0.1.json")
IDS = [
    "P5-STABLE",
    "P5-TASKS",
    "P5-CONFLICT",
    "P5-STALE",
    "P5-UNCHANGED",
    "P5-PRIVACY",
    "P5-IMMEDIATE-REFINE",
    "P5-IMMEDIATE-TASK",
]


async def execute(args):
    if not args.approved_usd.is_finite() or not Decimal(0) < args.approved_usd <= Decimal("0.10"):
        raise ValueError("Phase 5 requires its own approved ceiling, at most USD 0.10")
    if args.output.parent != ROOT or not args.output.name.startswith("phase5-dev-"):
        raise ValueError("Discoverable Phase 5 evidence directory required")
    sample_bytes = SAMPLE.read_bytes()
    sample = json.loads(sample_bytes)
    if (
        sample["split"] != "DEV"
        or not sample["synthetic"]
        or [c["id"] for c in sample["cases"]] != IDS
    ):
        raise ValueError("Frozen synthetic DEV sample only")
    chosen = args.cases.split(",") if args.cases else IDS
    if not chosen or len(set(chosen)) != len(chosen) or not set(chosen) <= set(IDS):
        raise ValueError("Only unique cases from the frozen authorized sample")
    cases = [next(c for c in sample["cases"] if c["id"] == id) for id in chosen]
    signals = [
        LearningSignal(
            c["id"],
            tuple(e["ref"] for e in c["evidence"]),
            c["mode"],
            0,
            tuple(e["excerpt"] for e in c["evidence"]),
            tuple(
                Narrative(**{**n, "evidence_refs": tuple(n["evidence_refs"])}) for n in c["initial"]
            ),
            evidence_context=tuple(
                EvidenceContext(e["source_ref"], e["occurred_at"]) for e in c["evidence"]
            )
            if c["mode"] == "REFLECTIVE"
            else (),
            reflection_as_of=sample["reflection_as_of"] if c["mode"] == "REFLECTIVE" else None,
        )
        for c in cases
    ]
    requests = [prepare_request(s) for s in signals]
    if any(
        (reservation(r) - Decimal(r.max_output_tokens) * OUTPUT_PRICE) / INPUT_PRICE > 12000
        for r in requests
    ):
        raise ValueError("Approved 12,000 input-token conservative envelope exceeded")
    prior_cost, prior_calls = Decimal(0), 0
    for path in sorted(ROOT.glob("phase5-dev-*/ledger.json")):
        prior = json.loads(path.read_text())
        costs = [Decimal(str(c["accounted_usd"])) for c in prior["calls"]]
        if any(not c.is_finite() or c < 0 for c in costs):
            raise ValueError("Invalid prior Phase 5 spend")
        prior_cost += sum(costs, Decimal(0))
        prior_calls += len(costs)
    maximum = sum((reservation(r) for r in requests), Decimal(0))
    if prior_cost + maximum > args.approved_usd or prior_calls + len(requests) > 16:
        raise ValueError("Phase 5 aggregate spend or sixteen-call authorization exceeded")
    args.output.mkdir(parents=True, exist_ok=False)
    ledger = dict(
        model=MODEL,
        approved_usd=str(args.approved_usd),
        approval_ref=args.approval_ref,
        prior_accounted_usd=str(prior_cost),
        prior_calls=prior_calls,
        maximum_usd=str(maximum),
        schema_hash=schema_hash(LearningResponse),
        calls=[],
        max_total_calls=16,
        sample_sha256=hashlib.sha256(sample_bytes).hexdigest(),
        selected_cases=chosen,
        grader_calls=0,
        semantic_quality="PENDING_OUTPUT_REVIEW",
    )
    save(args.output / "ledger.json", ledger)
    save(args.output / "LearningResponse.schema.json", structured_schema(LearningResponse))
    (args.output / "sample.json").write_bytes(sample_bytes)
    for request in requests:
        (args.output / (request.prompt_version + ".txt")).write_text(
            request.instructions, encoding="utf-8"
        )
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"], model=MODEL, standard_pricing=True
    )
    budgeted = BudgetedModel(
        provider,
        args.approved_usd,
        ledger,
        args.output / "ledger.json",
        prior_cost,
        prior_calls,
        max_calls=len(cases),
        max_total_calls=16,
    )
    try:
        for case, signal in zip(cases, signals, strict=True):
            agent = KnowledgeLearningAgent(budgeted)
            try:
                proposals = await agent.evaluate(Principal(user_id="synthetic-phase5"), signal)
            except PortError as error:
                save(args.output / (case["id"] + ".json"), failure_record(agent, signal, error))
                ledger.update(stopped_on=case["id"], failure_category=error.error.code)
                raise
            assert agent.response is not None
            value = LearningResponse.model_validate(agent.response.output)
            operations = [p.operation for p in proposals]
            failed = operations != case["operations"] or not value.semantic_review.accepted()
            record = dict(
                id=case["id"],
                operations=operations,
                assessment=value.assessment,
                status="FAIL" if failed else "REVIEW_REQUIRED",
                semantic_review=value.semantic_review.model_dump(mode="json"),
                output=value.model_dump(mode="json") if not failed else None,
                normalized_proposals=[asdict(p) for p in proposals] if not failed else [],
                prompt_version=prepare_request(signal).prompt_version,
            )
            if failed:
                record["diagnostics"] = failure_record(
                    agent, signal, invalid("DECISION_OR_FIDELITY")
                )
            save(args.output / (case["id"] + ".json"), record)
            print(json.dumps(dict(id=case["id"], status=record["status"], operations=operations)))
            if failed:
                ledger.update(stopped_on=case["id"], failure_category="DECISION_OR_FIDELITY")
                break
            verdict = input("Review actual output; PASS to continue, STOP to stop: ").strip()
            record["operator_review"] = "PASS" if verdict == "PASS" else "STOP"
            save(args.output / (case["id"] + ".json"), record)
            if verdict != "PASS":
                ledger.update(stopped_on=case["id"], failure_category="OPERATOR_REVIEW_STOP")
                break
    finally:
        ledger["semantic_quality"] = (
            "FAILED" if "stopped_on" in ledger else "CODEX_REVIEW_PASS_PENDING_HUMAN_REVIEW"
        )
        await provider.aclose()
        save(args.output / "ledger.json", ledger)
    if "stopped_on" in ledger:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-usd", type=Decimal, required=True)
    parser.add_argument("--approval-ref", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--cases", help="Comma-separated narrow continuation/retest, no automatic retry"
    )
    asyncio.run(execute(parser.parse_args()))


if __name__ == "__main__":
    main()
