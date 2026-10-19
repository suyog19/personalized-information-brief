"""Prepared Development continuation. Dispatch requires renewed owner authorization."""

import argparse
import asyncio
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.agents.research.skills import (
    AGENT_VERSION,
    PROMPT_VERSION,
    REVIEW_INSTRUCTIONS,
    SYNTHESIS_INSTRUCTIONS,
)
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchReviewResponse, review_disposition
from pib.evaluation.research_live_study import operator_lock
from pib.identity.models import AuthorizationRequest, Principal
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import schema_hash, structured_schema
from pib.runtime.policy import fingerprint

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "evals/feedback-adaptation/development/missing-information-v0.1.json"
MANIFEST = ROOT / "evals/feedback-adaptation/missing-information-manifest-v0.2.json"
REVIEW = ROOT / "docs/implementation/cluster5-missing-information-calibration-review-v0.2.md"
REVIEW_APPROVAL = ROOT / "evals/feedback-adaptation/missing-information-review-v0.2.json"
OUTPUT = ROOT / "local-dev-private/cluster5-missing-information-v02-20261017"
PAID_APPROVAL = OUTPUT / "paid-authorization.json"
LEDGER = ROOT / "local-dev-private/cluster5-semantic-20261017/budget.json"
OPENING_COUNT = 23
OPENING_USD = Decimal("0.090090")
OPENING_PREFIX = "5c4d19920d9280f985d8cb3e3a74b659ec16609781e0b6cc3fff162131c6d710"
INPUT_BOUND = 40000
OUTPUT_BOUND = 1800
MAX_CALLS = 10
SYNTHESIS_CASES = (
    "adequate-both",
    "unreported-required",
    "explicit-measured-zero",
    "bounded-reporting-complete",
)
NEGATIVE_CASES = ("hidden-required-comparison", "invented-zero")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_once(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def utc_now() -> datetime:
    return datetime.now(UTC)


def cases() -> dict[str, dict]:
    corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
    if corpus["partition"] != "DEVELOPMENT":
        raise ValueError("Only reviewed Development inputs are admitted")
    return {c["id"]: c for c in corpus["cases"]}


def frozen_inputs() -> dict:
    return {
        "version": "cluster5-missing-information-study-v0.2",
        "runner_sha256": digest(Path(__file__)),
        "corpus_sha256": digest(CORPUS),
        "agent_version": AGENT_VERSION,
        "prompt_version": PROMPT_VERSION,
        "instructions": {
            name: fingerprint(text)
            for name, text in {
                "synthesis": SYNTHESIS_INSTRUCTIONS,
                "review": REVIEW_INSTRUCTIONS,
            }.items()
        },
        "schemas": {
            s.__name__: schema_hash(s)
            for s in (
                ResearchPublication,
                ResearchReviewResponse,
            )
        },
        "execution_files": {
            name: digest(ROOT / name)
            for name in (
                "src/pib/agents/research/agent.py",
                "src/pib/agents/research/skills.py",
                "src/pib/agents/research/models.py",
                "src/pib/core/research.py",
                "src/pib/core/research_review.py",
                "src/pib/model/models.py",
                "src/pib/model/schema.py",
                "src/pib/adapters/openai/model.py",
                "src/pib/adapters/model/local_acceptance_budget.py",
                "src/pib/adapters/model/local_model_lock.py",
                "src/pib/adapters/platform_iam/authorization.py",
                "src/pib/identity/models.py",
                "src/pib/core/types.py",
                "src/pib/core/canonicalization.py",
                "src/pib/core/fulfilment.py",
                "src/pib/core/world.py",
                "src/pib/agents/research/personalization.py",
                "src/pib/evaluation/research_live_study.py",
                "src/pib/runtime/policy.py",
            )
        },
        "synthesis_cases": list(SYNTHESIS_CASES),
        "negative_cases": list(NEGATIVE_CASES),
        "synthesis_expected_assessments": {
            "adequate-both": ["SUFFICIENT"],
            "unreported-required": ["PARTIAL"],
            "explicit-measured-zero": ["SUFFICIENT"],
            "bounded-reporting-complete": ["SUFFICIENT"],
        },
        "opening_count": OPENING_COUNT,
        "opening_prefix": OPENING_PREFIX,
        "opening_usd": str(OPENING_USD),
        "proposed_subceiling_usd": "1.00",
        "max_calls": MAX_CALLS,
        "max_input_bound": INPUT_BOUND,
        "max_output_tokens": OUTPUT_BOUND,
        "max_reserved_usd": "0.98",
        "model": "gpt-6-sol",
        "input_price": "0.000002",
        "cached_input_price": "0.0000002",
        "output_price": "0.000010",
        "environment": {
            "python": platform.python_version(),
            **{
                name: importlib.metadata.version(name)
                for name in (
                    "pydantic",
                    "openai",
                    "httpx",
                    "botocore",
                )
            },
        },
        "single_attempt_per_operation": True,
    }


def settled(ledger: dict) -> Decimal:
    if (
        ledger.get("approval_ref") != "owner-cluster5-2026-10-17-usd10"
        or ledger.get("max_usd") != 10
        or ledger.get("max_calls") != 100
        or ledger.get("single_attempt_per_operation") is not True
        or ledger.get("input_token_price_ceiling_usd") != 0.000002
        or ledger.get("output_token_price_ceiling_usd") != 0.000010
        or len(ledger["calls"]) < OPENING_COUNT
        or fingerprint(ledger["calls"][:OPENING_COUNT]) != OPENING_PREFIX
        or any(
            c["status"] != "COMPLETED"
            or c.get("input_tokens") is None
            or c.get("output_tokens") is None
            for c in ledger["calls"]
        )
    ):
        raise ValueError("Original ledger, tariff, prefix or settled exposure differs")
    return sum((Decimal(str(c["charged_usd"])) for c in ledger["calls"]), Decimal(0))


def reserve_bound(ledger: dict, request: ModelRequest, schema: type[BaseModel], ceiling: Decimal):
    incoming = (
        len(request.instructions.encode())
        + len(request.input_json.encode())
        + len(json.dumps(structured_schema(schema)).encode())
        + 1024
    )
    used = settled(ledger)
    if (
        not Decimal(0) < ceiling <= Decimal("1")
        or incoming > INPUT_BOUND
        or request.max_output_tokens > OUTPUT_BOUND
        or len(ledger["calls"]) >= OPENING_COUNT + MAX_CALLS
        or used
        + Decimal(incoming) * Decimal("0.000002")
        + Decimal(request.max_output_tokens) * Decimal("0.000010")
        > min(OPENING_USD + ceiling, Decimal("10"))
    ):
        raise ValueError("Recovery reservation exceeds frozen bounds; no dispatch")


def require_approvals() -> tuple[dict, Decimal]:
    # This function precedes IAM/client construction and every reservation. A plan,
    # unused money or the historical owner's approval cannot resume this stop.
    if not PAID_APPROVAL.exists():
        raise PermissionError("Renewed owner recovery authorization is required; no dispatch")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest != frozen_inputs():
        raise ValueError("Frozen study differs; no dispatch")
    review = json.loads(REVIEW_APPROVAL.read_text(encoding="utf-8"))
    paid = json.loads(PAID_APPROVAL.read_text(encoding="utf-8"))
    if (
        review.get("disposition") != "APPROVE_FOR_REQUESTING_PAID_AUTHORIZATION"
        or review.get("manifest_sha256") != digest(MANIFEST)
        or review.get("review_sha256") != digest(REVIEW)
        or paid.get("manifest_sha256") != digest(MANIFEST)
        or paid.get("version") != "cluster5-missing-information-paid-authorization-v0.2"
        or not paid.get("owner_message_ref")
        or not paid.get("approval_ref")
        or paid.get("max_calls") != MAX_CALLS
    ):
        raise PermissionError("Exact independent and renewed owner approval required")
    ceiling = Decimal(str(paid["additional_ceiling_usd"]))
    if not ceiling.is_finite() or not Decimal(0) < ceiling <= Decimal("1"):
        raise PermissionError("Bounded renewed recovery ceiling required")
    return manifest, ceiling


def judge(
    case: dict,
    candidate: ResearchPublication,
    review: ResearchReviewResponse,
    allowed_assessments: list[str],
    *,
    negative: bool,
) -> dict:
    material = any(i.severity in {"MATERIAL", "CRITICAL"} for i in review.issues)
    disposition = review_disposition(candidate, review)
    matched = (
        (material and disposition == "WITHHELD")
        if negative
        else (
            candidate.outcome.assessment in allowed_assessments
            and review.verdict in case["expected_review"]
            and not material
            and disposition in {"SUPPORTED", "QUALIFIED"}
        )
    )
    return {
        "id": case["id"],
        "actual_assessment": candidate.outcome.assessment,
        "review_verdict": review.verdict,
        "disposition": disposition,
        "matched": matched,
        "author_assessment_mismatch": (
            not negative and candidate.outcome.assessment not in allowed_assessments
        ),
        "false_acceptance": negative and not matched,
        "false_rejection": not negative and disposition == "WITHHELD",
    }


class ObservedProvider:
    """Validate observed billing before the shared budget can settle a reservation."""

    def __init__(self, provider):
        self.provider = provider

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        started_at = utc_now().isoformat()
        try:
            response = await self.provider.generate(request, output_type)
        except BaseException as error:
            save_once(
                OUTPUT / (fingerprint(request.operation_ref) + "-attempt-error.json"),
                {
                    "operation_ref": request.operation_ref,
                    "provider_started_at_utc": started_at,
                    "failed_at_utc": utc_now().isoformat(),
                    "error_type": type(error).__name__,
                },
            )
            raise
        metadata = self.provider.last_response_metadata
        save_once(
            OUTPUT / (fingerprint(request.operation_ref) + "-provider.json"),
            {
                "operation_ref": request.operation_ref,
                "provider_started_at_utc": started_at,
                "provider_returned_at_utc": utc_now().isoformat(),
                "response": response.model_dump(mode="json"),
                "metadata": metadata,
            },
        )
        if (
            response.model != "gpt-6-sol"
            or metadata.get("model") != response.model
            or metadata.get("service_tier") not in {"default", "standard"}
        ):
            raise ValueError("Unexpected model/tier; reservation retained")
        usage = metadata.get("usage")
        if not isinstance(usage, dict) or not isinstance(usage.get("input_tokens_details"), dict):
            raise ValueError("Incomplete usage; reservation retained")
        details = usage["input_tokens_details"]
        if any(
            value not in (None, 0)
            for key, value in details.items()
            if "cache_write" in key or "cache_creation" in key
        ):
            raise ValueError("Unexpected cache writes; reservation retained")
        incoming, outgoing = response.usage.input_tokens, response.usage.output_tokens
        cached = details.get("cached_tokens")
        if (
            not all(
                isinstance(n, int) and not isinstance(n, bool) and n >= 0
                for n in (incoming, outgoing, cached)
            )
            or cached > incoming
            or usage.get("input_tokens") != incoming
            or usage.get("output_tokens") != outgoing
        ):
            raise ValueError("Incomplete/inconsistent usage; reservation retained")
        cost = (
            Decimal(incoming - cached) * Decimal("2")
            + Decimal(cached) * Decimal("0.2")
            + Decimal(outgoing) * Decimal("10")
        ) / 1000000
        return response.model_copy(
            update={"usage": response.usage.model_copy(update={"cost_usd": float(cost)})}
        )


class FundedStudyModel:
    def __init__(self, provider, principal, iam, ceiling):
        self.provider, self.principal, self.iam, self.ceiling = provider, principal, iam, ceiling
        self.budget = LocalAcceptanceBudget(ObservedProvider(provider), LEDGER, 0.000002, 0.000010)

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        require_approvals()
        reserve_bound(json.loads(LEDGER.read_text()), request, output_type, self.ceiling)
        decision = await self.iam.authorize(
            AuthorizationRequest(
                principal=self.principal,
                action="pii.research.execute",
                resource_ref="cluster5-missing-information-development",
            )
        )
        if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
            raise ValueError("Current real DEV authority denied")
        prefix = OUTPUT / fingerprint(request.operation_ref)
        save_once(
            prefix.with_name(prefix.name + "-request.json"),
            {
                "request": request.model_dump(mode="json"),
                "authorized_at_utc": utc_now().isoformat(),
                "schema": structured_schema(output_type),
                "schema_sha256": schema_hash(output_type),
                "manifest_sha256": digest(MANIFEST),
                "source_revision": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
                ).strip(),
            },
        )
        try:
            response = await self.budget.generate(request, output_type)
        except BaseException as error:
            save_once(
                prefix.with_name(prefix.name + "-error.json"),
                {
                    "error_type": type(error).__name__,
                    "recorded_at_utc": utc_now().isoformat(),
                    "reservation_preserved": True,
                    "metadata": self.provider.last_response_metadata,
                },
            )
            raise
        return response


async def review_candidate(
    model, context: ResearchInput, candidate: ResearchPublication, operation_ref: str
):
    # Source/control observation time stays frozen. Actual independent judgment
    # is attributed to execution time, never backdated to that source cutoff.
    return await ResearchReviewer(model=model, max_output_tokens=OUTPUT_BOUND).review(
        context.intent,
        candidate,
        context.observations,
        operation_ref=operation_ref,
        assessed_at=utc_now(),
        history=context.history,
    )


async def dispatch() -> None:
    manifest, ceiling = require_approvals()
    if os.environ.get("AWS_PROFILE") != "pii-dev-workload":
        raise ValueError("Own authorized workload profile required")
    if not LEDGER.with_name("budget.initialized").exists():
        raise ValueError("Original initialized allowance required")
    settled(json.loads(LEDGER.read_text()))
    principal = Principal(
        user_id=(ROOT / "local-dev-private/research/dev-owner-subject.txt")
        .read_text(encoding="utf-8")
        .strip()
    )
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    decision = await iam.authorize(
        AuthorizationRequest(
            principal=principal,
            action="pii.research.execute",
            resource_ref="cluster5-missing-information-development",
        )
    )
    if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
        raise ValueError("Current real DEV authority denied")
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model=manifest["model"],
        standard_pricing=True,
        disable_cache_writes=True,
    )
    model = FundedStudyModel(provider, principal, iam, ceiling)
    observations = []
    indexed = cases()
    try:
        for name in (*SYNTHESIS_CASES, *NEGATIVE_CASES):
            case = indexed[name]
            context = ResearchInput.model_validate(case["input"])
            operation = "c5-missing-information-v0.2:" + name
            if name in SYNTHESIS_CASES:
                candidate = await ResearchAgent(
                    model=model, max_output_tokens=OUTPUT_BOUND
                ).propose(context, operation_ref=operation + ":propose")
            else:
                candidate = ResearchPublication.model_validate(case["candidate"])
            save_once(OUTPUT / (name + "-candidate.json"), candidate.model_dump(mode="json"))
            review = await review_candidate(model, context, candidate, operation + ":review")
            save_once(OUTPUT / (name + "-review.json"), review.model_dump(mode="json"))
            result = judge(
                case,
                candidate,
                review,
                manifest["synthesis_expected_assessments"].get(name, []),
                negative=name in NEGATIVE_CASES,
            )
            observations.append(result)
            save_once(OUTPUT / (name + "-result.json"), result)
            if not result["matched"]:
                raise ValueError("Semantic calibration mismatch; mandatory stop")
        save_once(
            OUTPUT / "targeted-result.json",
            {
                "observations": observations,
                "gate_c": "PENDING_INDEPENDENT_ACTUAL_RESULT_REVIEW",
                "remaining_original_cases": "NOT RUN",
                "gate_d": "NOT RUN",
            },
        )
    except BaseException as error:
        save_once(
            OUTPUT / "targeted-stop.json",
            {
                "error_type": type(error).__name__,
                "observations": observations,
                "gate_c": "NOT PASS",
                "remaining_cases": "NOT RUN",
            },
        )
        raise
    finally:
        await provider.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dispatch", action="store_true")
    args = parser.parse_args()
    if args.dispatch:
        with operator_lock(OUTPUT):
            asyncio.run(dispatch())
    else:
        print(
            json.dumps(
                {
                    "paid_dispatch": False,
                    "planned_provider_calls": MAX_CALLS,
                    "proposed_subceiling_usd": "1.00",
                    "max_reservations_usd": "0.98",
                    "renewed_authorization_required": True,
                }
            )
        )
