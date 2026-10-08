"""One DEV regression and fresh Validation, sharing the existing Phase 8 ledger."""

import argparse
import asyncio
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent
from pib.agents.knowledge_learning.models import LearningResponse
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.learning import EvidenceContext, LearningSignal
from pib.memory.user_knowledge import Narrative
from pib.model.schema import structured_schema
from scripts.run_product_integration_demo import BudgetedModel, save


async def execute(args):
    path = args.output / "ledger.json"
    ledger = json.loads(path.read_text())
    if (
        ledger.get("phase") != 8
        or ledger["approval_ref"] != args.approval_ref
        or ledger["approved_usd"] != "0.50"
        or not args.extension_ref.strip()
        or args.approved_calls != 32
        or len(ledger["calls"]) > 22
    ):
        raise ValueError("Approved Phase 8 extension and original cumulative ledger required")
    directory = args.output / "regression"
    directory.mkdir(exist_ok=False)  # Never repeat a reserved or failed regression.
    for name in ("learning-v0.8.txt", "reflection-v0.7.txt"):
        prompt = Path("src/pib/agents/knowledge_learning/prompts") / name
        (directory / name).write_bytes(prompt.read_bytes())
    save(directory / "LearningResponse.schema.json", structured_schema(LearningResponse))
    ledger["regression_source_sha256"] = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [Path("src/pib/agents/knowledge_learning/agent.py")]
        + sorted(directory.glob("*.txt"))
    }
    ledger.update(max_calls=32, extension_ref=args.extension_ref)
    save(path, ledger)
    inputs = [
        ("development-regression", Path("evals/user-understanding/phase5-dev-v0.1.json")),
        ("fresh-validation", Path("evals/user-understanding/phase8/validation-revisions.json")),
    ]
    model = BudgetedModel(None, ledger, path)
    principal = Principal(user_id="synthetic-phase8:regression")
    for stage, source in inputs:
        data = source.read_bytes()
        sample = json.loads(data)
        (directory / (stage + "-sample.json")).write_bytes(data)
        ledger["current_stage"] = stage
        ledger.setdefault("regression_samples", {})[stage] = hashlib.sha256(data).hexdigest()
        save(path, ledger)
        for case in sample["cases"]:
            refs = tuple(e["ref"] for e in case["evidence"])
            signal = LearningSignal(
                case["id"],
                refs,
                case["mode"],
                0,
                tuple(e["excerpt"] for e in case["evidence"]),
                tuple(
                    Narrative(**{**n, "evidence_refs": tuple(n["evidence_refs"])})
                    for n in case["initial"]
                ),
                evidence_context=tuple(
                    EvidenceContext(e["source_ref"], e["occurred_at"]) for e in case["evidence"]
                )
                if case["mode"] == "REFLECTIVE"
                else (),
                reflection_as_of=sample["reflection_as_of"]
                if case["mode"] == "REFLECTIVE"
                else None,
            )
            observation = {"partition": stage, "case": case, "human_review": "PENDING"}
            agent = KnowledgeLearningAgent(model)
            try:
                observation["proposals"] = [
                    asdict(p) for p in await agent.evaluate(principal, signal)
                ]
            except PortError as error:
                observation["error"] = error.error.model_dump(mode="json")
            save(directory / (case["id"] + ".json"), observation)
    ledger["regression_status"] = "OBSERVATIONS_COMPLETE_PENDING_REVIEW"
    save(path, ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--approval-ref", required=True)
    parser.add_argument("--extension-ref", required=True)
    parser.add_argument("--approved-calls", type=int, required=True)
    args = parser.parse_args()
    with asyncio.Runner(loop_factory=asyncio.SelectorEventLoop) as runner:
        runner.run(execute(args))


if __name__ == "__main__":
    main()
