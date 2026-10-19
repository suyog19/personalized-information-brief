"""Bounded real-model Development component study using existing governed ports.

No product admission, private user content, search, database writes or automatic
retries. Expected outcomes are authored before dispatch in the Development plan.
Raw requests/responses and the separate owner allowance remain local and private.
"""

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.core.research import ResearchPublication
from pib.evaluation.research_live_study import operator_lock
from pib.identity.models import AuthorizationRequest, Principal
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import structured_schema
from pib.runtime.policy import fingerprint

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "evals/research/development/res05-semantic-v0.1.json"
FOLLOWUP = ROOT / "evals/research/development/res05-semantic-followup-v0.1.json"
PRIVATE = ROOT / "local-dev-private/res05-semantic-20261019"
APPROVAL = "OWNER_RES05_SEMANTIC_2026-10-19_USD5_50_CALLS"
MODEL = "gpt-6-sol"
INPUT_PRICE, OUTPUT_PRICE = 0.000002, 0.000010


def save_once(path: Path, body: object) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(body, stream, indent=2)
        stream.write("\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fixtures() -> dict[str, Any]:
    """Only owner-authored fictional Development controls; never load Holdout."""
    corpus = json.loads(
        (ROOT / "evals/feedback-adaptation/development/missing-information-v0.1.json").read_text(
            encoding="utf-8"
        )
    )
    if corpus["partition"] != "DEVELOPMENT":
        raise ValueError("Development partition required")
    return {case["id"]: case for case in corpus["cases"]}


def controlled_inspector(body: str) -> Any:
    """Reuse the existing TEST transport fixture without changing product DNS/rights."""
    import importlib.util

    import httpx

    spec = importlib.util.spec_from_file_location(
        "res05_source_fixture", ROOT / "tests/unit/test_research_source_tools.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.inspector(
        lambda req: httpx.Response(
            200 if req.url.path == "/doc" else 404,
            headers={"content-type": "text/plain"},
            text=body,
        )
    )


class ObservedProvider:
    def __init__(self, provider: OpenAIModelAdapter, output: Path) -> None:
        self.provider, self.output = provider, output

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        response = await self.provider.generate(request, output_type)
        metadata = cast(dict[str, Any], self.provider.last_response_metadata)
        save_once(
            self.output / (fingerprint(request.operation_ref) + "-response.json"),
            {"response": response.model_dump(mode="json"), "metadata": metadata},
        )
        usage = metadata.get("usage") or {}
        details = usage.get("input_tokens_details") or {}
        incoming, outgoing = response.usage.input_tokens, response.usage.output_tokens
        cached = details.get("cached_tokens")
        if not all(type(n) is int and n >= 0 for n in (incoming, outgoing, cached)):
            raise ValueError("Unsettled usage: retain reservation and stop")
        assert isinstance(incoming, int) and isinstance(outgoing, int) and isinstance(cached, int)
        if (
            response.model != MODEL
            or metadata.get("model") != MODEL
            or metadata.get("service_tier") not in {"default", "standard"}
            or cached > incoming
            or usage.get("input_tokens") != incoming
            or usage.get("output_tokens") != outgoing
            or any(
                value not in (None, 0)
                for key, value in details.items()
                if "cache_write" in key or "cache_creation" in key
            )
        ):
            raise ValueError("Unsettled model/tier/usage: retain reservation and stop")
        assert incoming is not None and outgoing is not None
        cost = (
            Decimal(incoming - cached) * Decimal("2")
            + Decimal(cached) * Decimal("0.2")
            + Decimal(outgoing) * Decimal("10")
        ) / 1_000_000
        return response.model_copy(
            update={"usage": response.usage.model_copy(update={"cost_usd": float(cost)})}
        )


class FundedModel:
    def __init__(
        self, provider: OpenAIModelAdapter, iam: PlatformIAM, principal: Principal, output: Path
    ) -> None:
        self.provider, self.iam, self.principal, self.output = provider, iam, principal, output
        self.budget = LocalAcceptanceBudget(
            ObservedProvider(provider, output), PRIVATE / "ledger.json", INPUT_PRICE, OUTPUT_PRICE
        )

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        authorization = json.loads((PRIVATE / "authorization.json").read_text())
        ledger = json.loads((PRIVATE / "ledger.json").read_text())
        if (
            authorization["approval_ref"] != APPROVAL
            or authorization["plan_sha256"] != sha(PLAN)
            or ledger["approval_ref"] != APPROVAL
            or ledger["max_calls"] != 50
            or ledger["max_usd"] != 5
            or not ledger["single_attempt_per_operation"]
            or (PRIVATE / "STOP.json").exists()
        ):
            raise ValueError("Campaign authorization/accounting guard failed")
        await authorize(self.iam, self.principal)
        save_once(
            self.output / (fingerprint(request.operation_ref) + "-request.json"),
            {"request": request.model_dump(mode="json"), "schema": structured_schema(output_type)},
        )
        try:
            return await self.budget.generate(request, output_type)
        except BaseException as error:
            save_once(
                PRIVATE / "STOP.json",
                {
                    "error_type": type(error).__name__,
                    "metadata": self.provider.last_response_metadata,
                },
            )
            raise


async def authorize(iam: PlatformIAM, principal: Principal) -> None:
    decision = await iam.authorize(
        AuthorizationRequest(
            principal=principal,
            action="pii.research.execute",
            resource_ref="res05-semantic-development-20261019",
        )
    )
    if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
        raise PermissionError("Real DEV research authority required")


async def run(args: argparse.Namespace) -> None:
    if (
        os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        != ("https://api.openai.com/v1")
        or os.environ.get("AWS_PROFILE") != "pii-dev-workload"
    ):
        raise ValueError("Existing approved provider and own workload profile required")
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    if args.case not in {c["id"] for c in plan["cases"]}:
        plan = json.loads(FOLLOWUP.read_text(encoding="utf-8"))
        seal = PRIVATE / "followup-plan.json"
        if not seal.exists():
            save_once(seal, {"sha256": sha(FOLLOWUP), "approval_ref": APPROVAL})
        if json.loads(seal.read_text())["sha256"] != sha(FOLLOWUP):
            raise ValueError("Followup oracle changed after first dispatch")
    case = next(c for c in plan["cases"] if c["id"] == args.case)
    fixture = fixtures()[case["fixture"]]
    context = ResearchInput.model_validate(case.get("input", fixture["input"]))
    principal = Principal(
        user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt").read_text().strip()
    )
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    await authorize(iam, principal)
    if args.initialize:
        save_once(
            PRIVATE / "authorization.json",
            {
                "approval_ref": APPROVAL,
                "owner_message": "RES-05 Real-Model Semantic Evaluation and Improvement",
                "max_incremental_usd": 5,
                "max_aggregate_billable_calls": 50,
                "model": MODEL,
                "input_usd_per_million": 2,
                "cached_input_usd_per_million": 0.2,
                "output_usd_per_million": 10,
                "tariff_basis": "Existing approved gpt-6-sol standard configuration",
                "paid_search": False,
                "scope": "Fictional public Development component cases; no product execution",
                "plan_sha256": sha(PLAN),
            },
        )
        save_once(
            PRIVATE / "ledger.json",
            {
                "approval_ref": APPROVAL,
                "max_usd": 5,
                "max_calls": 50,
                "single_attempt_per_operation": True,
                "calls": [],
            },
        )
    output = PRIVATE / (args.case + "-" + args.attempt)
    output.mkdir(exist_ok=False)
    save_once(
        output / "inputs.json",
        {
            "case": case,
            "followup_plan_sha256": sha(FOLLOWUP)
            if case in plan["cases"] and plan.get("version") == "res05-semantic-followup-v0.1"
            else None,
            "context": context.model_dump(mode="json"),
            "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "source_hashes": {
                str(p.relative_to(ROOT)): sha(p)
                for p in [
                    Path(__file__),
                    PLAN,
                    *sorted((ROOT / "src/pib/agents/research").glob("*.py")),
                ]
            },
        },
    )
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model=MODEL,
        standard_pricing=True,
        disable_cache_writes=True,
    )
    model = FundedModel(provider, iam, principal, output)
    operation = "res05-semantic:" + args.case + ":" + args.attempt
    try:
        if case["mode"] == "controlled-recovery":
            # Explicit test transport only; this is not public-network/product evidence.
            from pib.agents.research.models import ResearchHistoryItem, ResearchInspectionWindow
            from pib.tools.research import InspectRequest

            body = case["controlled_source"]
            source = controlled_inspector(body)
            first = await source.inspect(
                InspectRequest(
                    url="https://source.example/doc", max_characters=case["first_window"]
                ),
                operation + ":initial-inspect",
            )
            save_once(output / "initial-inspection.json", first.model_dump(mode="json"))
            assert first.observation is not None
            context = context.model_copy(
                update={
                    "observations": (context.observations[0], first.observation),
                    "inspection_windows": (
                        ResearchInspectionWindow(
                            observation_ref=first.observation.observation_ref,
                            offset=0,
                            total_characters=len(body),
                            continuation_offset=len(first.observation.excerpt or ""),
                            source_type="text/plain",
                            truncated=True,
                        ),
                    ),
                }
            )
            decision = await ResearchAgent(model=model).decide(
                context, operation_ref=operation + ":decide"
            )
            save_once(output / "decision.json", decision.model_dump(mode="json"))
            if decision.action != "inspect" or decision.url is None:
                save_once(output / "recovery-failed.json", {"reason": "No useful inspection"})
                return
            obtained = await source.inspect(
                InspectRequest(url=decision.url, offset=decision.offset, section=decision.section),
                operation + ":inspect",
            )
            save_once(output / "inspection.json", obtained.model_dump(mode="json"))
            if obtained.observation is None or case["known_passage"] not in (
                obtained.observation.excerpt or ""
            ):
                save_once(output / "recovery-failed.json", {"reason": "Known passage not obtained"})
                return
            context = context.model_copy(
                update={
                    "observations": (*context.observations, obtained.observation),
                    "inspection_windows": (
                        *context.inspection_windows,
                        ResearchInspectionWindow(
                            observation_ref=obtained.observation.observation_ref,
                            offset=obtained.text_offset or 0,
                            total_characters=obtained.total_characters or len(body),
                            source_type=obtained.source_type or "text/plain",
                            sections=obtained.sections,
                            truncated=obtained.truncated,
                        ),
                    ),
                    "remaining_actions": 0,
                    "history": (
                        *context.history,
                        ResearchHistoryItem(
                            action_ref=operation + ":inspect",
                            action="inspect",
                            summary="Controlled next-window inspection obtained trial results.",
                            observation_refs=(obtained.observation.observation_ref,),
                            tool_status=obtained.status,
                        ),
                    ),
                }
            )
            save_once(output / "recovered-context.json", context.model_dump(mode="json"))
        if case["mode"] == "decide":
            decision = await ResearchAgent(model=model).decide(context, operation_ref=operation)
            save_once(output / "decision.json", decision.model_dump(mode="json"))
            print(json.dumps({"case": args.case, "action": decision.action}))
            return
        if args.review_only:
            proposal = ResearchPublication.model_validate_json(
                (PRIVATE / (args.case + "-1") / "proposal.json").read_text()
            )
        elif case["mode"] in {"propose-review", "controlled-recovery"}:
            proposal = await ResearchAgent(model=model).propose(
                context, operation_ref=operation + ":propose"
            )
        else:
            proposal = ResearchPublication.model_validate(
                case.get("candidate", fixture["candidate"])
            )
        save_once(output / "proposal.json", proposal.model_dump(mode="json"))
        review = await ResearchReviewer(model=model, sufficiency_review=True).review(
            context.intent,
            proposal,
            context.observations,
            operation_ref=operation + ":review",
            assessed_at=context.observed_at,
            history=context.history,
            historical_context=context.historical_context,
            original_dialogue=context.original_dialogue,
            dialogue_status=context.dialogue_status,
            dialogue_limitations=context.dialogue_limitations,
            focused_scope=context.focused_scope,
            investigation=context,
        )
        save_once(output / "review.json", review.model_dump(mode="json"))
        print(
            json.dumps(
                {
                    "case": args.case,
                    "assessment": proposal.outcome.assessment,
                    "verdict": review.verdict,
                    "disposition": review.publication_disposition,
                }
            )
        )
    except BaseException as error:
        save_once(output / "error.json", {"error_type": type(error).__name__})
        raise
    finally:
        await provider.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--attempt", default="1")
    parser.add_argument("--initialize", action="store_true")
    parser.add_argument("--review-only", action="store_true")
    args = parser.parse_args()
    with operator_lock(PRIVATE):
        asyncio.run(run(args))
