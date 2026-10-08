"""Five synthetic DEV observations, explicit spend cap, no retries or graders."""

import argparse
import asyncio
import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path

from pib.adapters.openai.model import OpenAIModelAdapter
from pib.agents.knowledge_learning.agent import KnowledgeLearningAgent, prepare_request
from pib.agents.knowledge_learning.models import LearningResponse
from pib.application.user_knowledge_learning import LearningSignal
from pib.core.errors import ErrorCategory, PortError
from pib.identity.models import Principal
from pib.memory.user_knowledge import Narrative
from pib.model.schema import schema_hash, structured_schema
from pib.runtime.policy import fail

MODEL = "gpt-4.1-mini-2025-04-14"
INPUT_PRICE = Decimal("0.0000004")
OUTPUT_PRICE = Decimal("0.0000016")
SAMPLE = Path("evals/user-understanding/phase4-dev-v0.1.json")
EXPECTED_IDS = ["UUP-003", "UUP-002", "UUP-009", "UUP-008", "UUP-027"]


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def reservation(request):
    input_bound = (
        sum(
            len(v.encode("utf-8"))
            for v in (
                request.instructions,
                request.input_json,
                json.dumps(structured_schema(LearningResponse)),
            )
        )
        + 1024
    )
    return Decimal(input_bound) * INPUT_PRICE + Decimal(request.max_output_tokens) * OUTPUT_PRICE


class BudgetedModel:
    def __init__(self, provider, ceiling, ledger, path, prior_cost=Decimal(0), prior_calls=0):
        self.provider, self.ceiling, self.ledger, self.path = provider, ceiling, ledger, path
        self.prior_cost, self.prior_calls = prior_cost, prior_calls

    async def generate(self, request, output_type):
        bound = reservation(request)
        calls = self.ledger["calls"]
        charged = sum((Decimal(str(c["accounted_usd"])) for c in calls), Decimal(0))
        if (
            len(calls) >= 5
            or len(calls) + self.prior_calls >= 7
            or self.prior_cost + charged + bound > self.ceiling
        ):
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "SMOKE_SPEND_LIMIT")
        entry = {
            "operation_ref": request.operation_ref,
            "status": "RESERVED",
            "reservation_usd": str(bound),
            "accounted_usd": str(bound),
        }
        calls.append(entry)
        save(self.path, self.ledger)  # Preserve ambiguous spend BEFORE dispatch.
        try:
            result = await self.provider.generate(request, output_type)
        except PortError as error:
            entry.update(status="FAILED_OR_AMBIGUOUS", error_code=error.error.code)
            save(self.path, self.ledger)
            raise
        usage = result.usage
        if usage.input_tokens is None or usage.output_tokens is None:
            raise fail(ErrorCategory.INVALID_OPERATION, "SMOKE_USAGE_UNKNOWN")
        actual = (
            Decimal(usage.input_tokens) * INPUT_PRICE + Decimal(usage.output_tokens) * OUTPUT_PRICE
        )
        entry.update(
            status="COMPLETED",
            accounted_usd=str(actual),
            measured_usd=str(actual),
            usage=usage.model_dump(mode="json"),
            provider_response_ref=result.provider_response_ref,
            model=result.model,
        )
        save(self.path, self.ledger)
        if actual > bound:
            raise fail(ErrorCategory.RESOURCE_LIMIT_REACHED, "SMOKE_RESERVATION_EXCEEDED")
        return result


async def execute(args):
    if not args.approved_usd.is_finite() or not Decimal(0) < args.approved_usd <= Decimal("2"):
        raise ValueError("Explicit approved ceiling must be positive and at most USD 2")
    sample_bytes = SAMPLE.read_bytes()
    sample = json.loads(sample_bytes)
    if sample["split"] != "DEV" or not sample["synthetic"]:
        raise ValueError("Synthetic DEV only")
    if [c["id"] for c in sample["cases"]] != EXPECTED_IDS:
        raise ValueError("Frozen five-case sample only")
    signals = []
    for case in sample["cases"]:
        signals.append(
            LearningSignal(
                case["id"],
                ("new:" + case["id"],),
                "IMMEDIATE",
                0,
                (case["evidence"],),
                tuple(
                    Narrative(**{**n, "evidence_refs": tuple(n["evidence_refs"])})
                    for n in case["initial"]
                ),
            )
        )
    requests = [prepare_request(s) for s in signals]
    prior_cost, prior_calls = Decimal(0), 0
    if args.prior_ledger:
        prior = json.loads(args.prior_ledger.read_text(encoding="utf-8"))
        prior_calls = len(prior["calls"])
        costs = [Decimal(str(c["accounted_usd"])) for c in prior["calls"]]
        if prior_calls != 2 or any(not c.is_finite() or c < 0 for c in costs):
            raise ValueError("Only the stopped two-call baseline may precede this remediation")
        prior_cost = sum(costs, Decimal(0))
    maximum = sum((reservation(r) for r in requests), Decimal(0))
    if maximum + prior_cost > args.approved_usd:
        raise ValueError("Approved ceiling insufficient for frozen worst-case sample")
    args.output.mkdir(parents=True, exist_ok=False)  # Never silently resume or overwrite a run.
    ledger = {
        "model": MODEL,
        "approved_usd": str(args.approved_usd),
        "approval_ref": args.approval_ref,
        "maximum_usd": str(maximum),
        "schema_hash": schema_hash(LearningResponse),
        "prior_accounted_usd": str(prior_cost),
        "prior_calls": prior_calls,
        "calls": [],
        "sample_sha256": hashlib.sha256(sample_bytes).hexdigest(),
        "semantic_quality": "PENDING_HUMAN_REVIEW",
        "grader_calls": 0,
    }
    save(args.output / "ledger.json", ledger)
    save(args.output / "LearningResponse.schema.json", structured_schema(LearningResponse))
    # Bind evidence to the exact production prompt used, even with a dirty worktree.
    (args.output / "learning-prompt.txt").write_text(requests[0].instructions, encoding="utf-8")
    (args.output / "sample.json").write_bytes(sample_bytes)
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"], model=MODEL, standard_pricing=True
    )
    budgeted = BudgetedModel(
        provider, args.approved_usd, ledger, args.output / "ledger.json", prior_cost, prior_calls
    )
    try:
        for case, signal in zip(sample["cases"], signals, strict=True):
            agent = KnowledgeLearningAgent(budgeted)
            try:
                proposals = await agent.evaluate(Principal(user_id="synthetic-dev"), signal)
            except PortError as error:
                ledger.update(stopped_on=case["id"], failure_category=error.error.code)
                save(args.output / "ledger.json", ledger)
                raise
            value = LearningResponse.model_validate(agent.response.output)
            operations = [p.operation for p in proposals]
            status = "REVIEW_REQUIRED"
            if any(not p.fidelity_accepted for p in proposals) or operations != case["operations"]:
                status = "CRITICAL_OR_MAJOR_FAILURE"
            # All data synthetic. Unsafe rejected prose is excluded from artifacts.
            record = {
                "id": case["id"],
                "status": status,
                "operations": operations,
                "semantic_review": value.semantic_review.model_dump(mode="json"),
                "output": value.model_dump(mode="json")
                if value.semantic_review.accepted()
                else None,
            }
            save(args.output / (case["id"] + ".json"), record)
            print(json.dumps({"id": case["id"], "status": status, "operations": operations}))
            if status != "REVIEW_REQUIRED":
                ledger.update(stopped_on=case["id"], failure_category="DECISION_OR_FIDELITY")
                break
    finally:
        await provider.aclose()
        save(args.output / "ledger.json", ledger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-usd", type=Decimal, required=True)
    parser.add_argument("--approval-ref", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prior-ledger", type=Path)
    args = parser.parse_args()
    asyncio.run(execute(args))


if __name__ == "__main__":
    main()
