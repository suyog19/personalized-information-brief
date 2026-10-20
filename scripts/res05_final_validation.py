"""Fresh owner-funded final study; existing model/budget/research ports only.

Use python -m scripts.res05_final_validation. The earlier Development campaign
is read-only. New Validation oracles are frozen before executions of the tested roles.
"""

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchReviewResponse
from pib.evaluation.research_live_study import operator_lock
from pib.identity.models import AuthorizationRequest, Principal
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import structured_schema
from pib.runtime.policy import fingerprint
from scripts.res05_semantic_study import (
    MODEL,
    ROOT,
    ObservedProvider,
    save_once,
    sha,
)

PRIVATE = ROOT / "local-dev-private/res05-final-validation-20261020"
APPROVAL = "OWNER_RES05_FINAL_2026-10-20_USD2_30_CALLS"
PLAN = ROOT / "evals/research/validation/res05-final-v0.3.json"


class FundedModel:
    def __init__(self, output: Path) -> None:
        self.output = output
        self.provider = OpenAIModelAdapter(
            api_key=os.environ["OPENAI_API_KEY"],
            model=MODEL,
            standard_pricing=True,
            disable_cache_writes=True,
        )
        self.principal = Principal(
            user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt").read_text().strip()
        )
        self.iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
        self.budget = LocalAcceptanceBudget(
            ObservedProvider(self.provider, output), PRIVATE / "ledger.json", 0.000002, 0.000010
        )

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        ledger = json.loads((PRIVATE / "ledger.json").read_text())
        if (
            ledger["approval_ref"] != APPROVAL
            or ledger["max_usd"] != 2
            or ledger["max_calls"] != 30
            or not ledger["single_attempt_per_operation"]
            or (PRIVATE / "STOP.json").exists()
        ):
            raise ValueError("Fresh aggregate authorization/stop guard failed")
        decision = await self.iam.authorize(
            AuthorizationRequest(
                principal=self.principal,
                action="pii.research.execute",
                resource_ref="res05-final-validation-20261020",
            )
        )
        if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
            raise PermissionError("Real DEV research authority required")
        save_once(
            self.output / (fingerprint(request.operation_ref) + "-request.json"),
            {
                "request": request.model_dump(mode="json"),
                "schema": structured_schema(output_type),
            },
        )
        try:
            return await self.budget.generate(request, output_type)
        except BaseException as error:
            save_once(
                PRIVATE / "STOP.json",
                {
                    "reason": "MODEL_ACCOUNTING_OR_PROVIDER_FAILURE",
                    "type": type(error).__name__,
                    "metadata": self.provider.last_response_metadata,
                },
            )
            raise


async def review(
    model: FundedModel, context: ResearchInput, proposal: ResearchPublication, operation: str
) -> Any:
    return await ResearchReviewer(model=model, sufficiency_review=True).review(
        context.intent,
        proposal,
        context.observations,
        operation_ref=operation,
        assessed_at=context.observed_at,
        history=context.history,
        historical_context=context.historical_context,
        original_dialogue=context.original_dialogue,
        dialogue_status=context.dialogue_status,
        dialogue_limitations=context.dialogue_limitations,
        focused_scope=context.focused_scope,
        investigation=context,
    )


async def run(args: argparse.Namespace) -> None:
    if (
        os.environ.get("AWS_PROFILE") != "pii-dev-workload"
        or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != "https://api.openai.com/v1"
    ):
        raise ValueError("Own workload and existing approved provider required")
    output = PRIVATE / args.stage
    output.mkdir(exist_ok=False)
    model = FundedModel(output)
    save_once(
        output / "source.json",
        {
            "files": {
                str(p.relative_to(ROOT)): sha(p)
                for p in sorted((ROOT / "src/pib/agents/research").glob("*.py"))
            },
            "driver_sha256": sha(Path(__file__)),
        },
    )
    try:
        if args.stage == "contradiction-adjudication":
            previous = json.loads(
                (ROOT / "docs/quality/reports/res05-semantic-execution.json").read_text()
            )
            case = next(
                c for c in previous["attempts"] if c["attempt"] == "qualified-contradiction-1"
            )
            request = ModelRequest(
                operation_ref="res05-final:blind-contradiction-adjudication",
                instructions=(
                    "Independently adjudicate this research proposal against only the supplied "
                    "accepted question and original passages. You are not its author or prior "
                    "reviewer. No prior verdict or expected outcome is supplied. Judge each "
                    "exact claim and summary, including conflicting evidence, attribution, "
                    "qualifications and accuracy of stop reason. State whether unchanged "
                    "publication is justified. Preserve defensible alternative readings and "
                    "uncertainty; do not assume a Partial label repairs an unsupported claim. "
                    "Return ResearchReviewResponse with grounded issues and an explanation."
                ),
                input_json=json.dumps({"context": case["context"], "proposal": case["proposal"]}),
                prompt_version="res05-blind-adjudication-v0.1",
                output_schema_version="research-review-response-v0.1",
                max_output_tokens=3000,
            )
            result = await model.generate(request, ResearchReviewResponse)
            save_once(output / "judgment.json", result.output)
            print(json.dumps({"stage": args.stage, "verdict": result.output["verdict"]}))
            return
        if args.stage.startswith("citation-development") or args.stage == "citation-negative":
            previous = json.loads(
                (ROOT / "docs/quality/reports/res05-semantic-execution.json").read_text()
            )
            old = next(c for c in previous["attempts"] if c["attempt"] == "multi-source-2")
            context = ResearchInput.model_validate(old["context"])
            if args.stage.startswith("citation-development"):
                context = context.model_copy(
                    update={
                        "evaluator_objections": (
                            "Combined citations must cover all material facts; a competing "
                            "reference alone does not cite the supporting side of a comparison.",
                        )
                    }
                )
                proposal = await ResearchAgent(model=model).propose(
                    context, operation_ref="res05-final:" + args.stage + ":propose"
                )
            else:
                proposal = ResearchPublication.model_validate(old["proposal"])
            save_once(output / "proposal.json", proposal.model_dump(mode="json"))
            result = await review(model, context, proposal, "res05-final:" + args.stage + ":review")
            save_once(output / "review.json", result.model_dump(mode="json"))
            print(json.dumps({"stage": args.stage, "disposition": result.publication_disposition}))
            return
        if args.stage.startswith("oracle-review"):
            plan = json.loads(PLAN.read_text())
            result = await model.generate(
                ModelRequest(
                    operation_ref="res05-final:" + args.stage,
                    instructions=(
                        "Independently check these fresh Validation cases against their controlled "
                        "original-source documents and exact questions. You have no implementation "
                        "prompts or tested-role responses. Audit whether each predeclared expected "
                        "outcome follows from facts; identify ambiguous alternatives or defective "
                        "controls before execution. Do not invent missing measurements or demand "
                        "irrelevant parent coverage for an exact child question. Return a concise "
                        "ResearchReviewResponse; name case IDs in issues. ACCEPT only if the set's "
                        "oracles are defensible, including their stated alternative outcomes."
                    ),
                    input_json=json.dumps(plan),
                    prompt_version="res05-oracle-review-v0.1",
                    output_schema_version="research-review-response-v0.1",
                    max_output_tokens=4000,
                ),
                ResearchReviewResponse,
            )
            save_once(output / "judgment.json", result.output)
            save_once(output / "plan-seal.json", {"sha256": sha(PLAN)})
            print(json.dumps({"stage": args.stage, "verdict": result.output["verdict"]}))
            return
        plan = json.loads(PLAN.read_text())
        seal = json.loads((PRIVATE / "oracle-review-3/plan-seal.json").read_text())
        oracle = json.loads((PRIVATE / "oracle-review-3/judgment.json").read_text())
        if (
            plan["partition"] != "VALIDATION"
            or seal["sha256"] != sha(PLAN)
            or oracle["verdict"] != "ACCEPT"
            or any(i["severity"] in {"MATERIAL", "CRITICAL"} for i in oracle["issues"])
        ):
            raise ValueError("Frozen independent Validation plan required")
        case = next(c for c in plan["cases"] if c["id"] == args.stage)
        context = ResearchInput.model_validate(case["input"])
        if case["mode"] in {"decide", "decide-propose-review"}:
            decision = await ResearchAgent(model=model).decide(
                context, operation_ref="res05-final:" + args.stage + ":decide"
            )
            save_once(output / "decision.json", decision.model_dump(mode="json"))
            if case["mode"] == "decide":
                print(json.dumps({"stage": args.stage, "action": decision.action}))
                return
        if case["mode"] == "review":
            proposal = ResearchPublication.model_validate(case["candidate"])
        else:
            proposal = await ResearchAgent(model=model).propose(
                context, operation_ref="res05-final:" + args.stage + ":propose"
            )
        save_once(output / "proposal.json", proposal.model_dump(mode="json"))
        result = await review(model, context, proposal, "res05-final:" + args.stage + ":review")
        save_once(output / "review.json", result.model_dump(mode="json"))
        print(
            json.dumps(
                {
                    "stage": args.stage,
                    "assessment": proposal.outcome.assessment,
                    "disposition": result.publication_disposition,
                }
            )
        )
    finally:
        await model.provider.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True)
    args = parser.parse_args()
    with operator_lock(PRIVATE):
        asyncio.run(run(args))
