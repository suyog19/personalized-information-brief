"""Explicit funded Development attention study; no default dispatch or synthetic IAM."""

import argparse
import asyncio
import json
import os
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.model.local_acceptance_budget import (
    LocalAcceptanceBudget,
    LocalBudgetContinuation,
)
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.agents.research.attention import (
    ATTENTION_INSTRUCTIONS,
    ATTENTION_REVIEW_INSTRUCTIONS,
    assess_attention,
    semantic_attention_input,
)
from pib.core.attention import AttentionContext, AttentionProposal, AttentionReview, fingerprint
from pib.core.errors import PortError
from pib.identity.models import AuthorizationRequest, Principal
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import schema_hash

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "local-dev-private/cluster4-semantic-20261016"
MANIFEST = ROOT / "evals/attention/manifest.json"


def save_once(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())


def frozen(control_revision: str = "v0.1") -> tuple[dict[str, Any], dict[str, Any]]:
    import hashlib

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if control_revision in {"v0.2", "v0.3"}:
        amendment = json.loads(
            (ROOT / f"evals/attention/amendments/control-{control_revision}.json").read_text(
                encoding="utf-8"
            )
        )
        if amendment["parent_manifest_sha256"] != hashlib.sha256(MANIFEST.read_bytes()).hexdigest():
            raise ValueError("Study amendment parent differs")
        manifest = {**manifest, **amendment["control_versions"]}
        manifest["recheck_case_order"] = amendment["recheck_case_order"]
        for name, digest in amendment["additional_files"].items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise ValueError("Frozen longitudinal admission changed")
    for name, digest in manifest["files"].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT / "evals/attention/development"):
            raise ValueError("Only frozen Development files may be read")
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Frozen study input changed")
    for name, text in (
        ("proposal_prompt_sha256", ATTENTION_INSTRUCTIONS),
        ("review_prompt_sha256", ATTENTION_REVIEW_INSTRUCTIONS),
    ):
        if hashlib.sha256(text.encode()).hexdigest() != manifest[name]:
            raise ValueError("Study prompt changed; preserve evidence and version correction")
    for cls in (AttentionProposal, AttentionReview):
        if schema_hash(cls) != manifest["schemas"][cls.__name__]:
            raise ValueError("Study schema changed")
    corpus = json.loads(
        (ROOT / "evals/attention/development/cluster4-semantic-v0.1.json").read_text(
            encoding="utf-8"
        )
    )
    return manifest, corpus


class ObservedProvider:
    """Observe the existing adapter and calculate standard/cache-read usage exactly."""

    def __init__(self, provider: OpenAIModelAdapter, manifest: dict[str, Any]) -> None:
        self.provider, self.manifest = provider, manifest

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        response = await self.provider.generate(request, output_type)
        metadata = self.provider.last_response_metadata
        save_once(
            OUTPUT / (fingerprint(request.operation_ref) + "-provider.json"),
            {
                "operation_ref": request.operation_ref,
                "metadata": metadata,
                "response": response.model_dump(mode="json"),
            },
        )
        if response.model != self.manifest["model"] or metadata.get("service_tier") not in (
            "default",
            "standard",
        ):
            raise ValueError("Unexpected model/tier; preserve full reservation and stop")
        usage = metadata.get("usage") or {}
        if not isinstance(usage, dict):
            raise ValueError("Invalid provider usage; preserve reservation")
        incoming, outgoing = response.usage.input_tokens, response.usage.output_tokens
        cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
        if (
            not all(
                isinstance(n, int) and not isinstance(n, bool) and n >= 0
                for n in (incoming, outgoing, cached)
            )
            or cached > incoming
        ):
            raise ValueError("Incomplete usage; preserve reservation")
        assert isinstance(incoming, int) and isinstance(outgoing, int)
        cost = (
            Decimal(incoming - cached) * Decimal("2")
            + Decimal(cached) * Decimal("0.2")
            + Decimal(outgoing) * Decimal("10")
        ) / Decimal(1_000_000)
        return response.model_copy(
            update={"usage": response.usage.model_copy(update={"cost_usd": float(cost)})}
        )


class StudyModel:
    def __init__(
        self,
        provider: OpenAIModelAdapter,
        principal: Principal,
        iam: PlatformIAM,
        manifest: dict[str, Any],
    ) -> None:
        self.provider, self.principal, self.iam, self.manifest = provider, principal, iam, manifest
        self.path = OUTPUT / "budget.json"
        marker = OUTPUT / "budget.initialized"
        if self.path.exists() != marker.exists():
            raise ValueError("Lost allowance file or initialization marker; no reset permitted")
        if not self.path.exists():
            save_once(
                self.path,
                {
                    "approval_ref": manifest["approval_ref"],
                    "max_usd": 10,
                    "max_calls": manifest.get("max_calls", 100),
                    "single_attempt_per_operation": True,
                    "input_token_price_ceiling_usd": 0.000002,
                    "output_token_price_ceiling_usd": 0.000010,
                    "calls": [],
                },
            )
            save_once(marker, {"approval_ref": manifest["approval_ref"]})
        ledger = json.loads(self.path.read_text(encoding="utf-8"))
        if (ledger["approval_ref"], ledger["max_usd"], ledger["max_calls"]) != (
            manifest["approval_ref"],
            10,
            manifest.get("max_calls", 100),
        ):
            raise ValueError("Approved immutable allowance differs")
        self.budget = LocalAcceptanceBudget(
            ObservedProvider(provider, manifest),
            self.path,
            0.000002,
            0.000010,
            continuation=LocalBudgetContinuation.model_validate(manifest["budget_continuation"])
            if "budget_continuation" in manifest
            else None,
        )

    async def check(self) -> None:
        for action in ("pii.context.read", "pii.runtime.start", "pii.research.execute"):
            result = await self.iam.authorize(
                AuthorizationRequest(
                    principal=self.principal,
                    action=action,
                    resource_ref="cluster4-semantic-evaluation",
                )
            )
            if not result.allowed or result.policy_version != "pii-authorization-v0.1":
                raise ValueError("Current real DEV authority denied")

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        await self.check()
        ledger = json.loads(self.path.read_text(encoding="utf-8"))
        # A byte is a conservative token upper bound. Include the exact wire schema.
        from pib.model.schema import structured_schema

        incoming_bound = (
            len(request.input_json.encode())
            + len(request.instructions.encode())
            + len(json.dumps(structured_schema(output_type)).encode())
            + 1024
        )
        if incoming_bound > 272_000:
            raise ValueError("Standard short-context tariff bound exceeded; no paid dispatch")
        if sum(
            c.get("input_tokens", 0) for c in ledger["calls"]
        ) + incoming_bound > self.manifest.get("max_input_tokens", 600_000) or sum(
            c.get("output_tokens", 0) for c in ledger["calls"]
        ) + request.max_output_tokens > self.manifest.get("max_output_tokens", 60_000):
            raise ValueError("Frozen aggregate token allowance exhausted")
        target = OUTPUT / (fingerprint(request.operation_ref) + "-request.json")
        save_once(
            target,
            {"request": request.model_dump(mode="json"), "schema_sha256": schema_hash(output_type)},
        )
        self.provider.last_response_metadata = {}
        try:
            return await self.budget.generate(request, output_type)
        except BaseException as error:
            save_once(
                OUTPUT / (fingerprint(request.operation_ref) + "-error.json"),
                {
                    "operation_ref": request.operation_ref,
                    "error_code": error.error.code
                    if isinstance(error, PortError)
                    else type(error).__name__,
                    "provider_metadata": self.provider.last_response_metadata,
                    "reservation_preserved": True,
                },
            )
            raise


async def execute(
    stage: str, limit: int, pilot_attempt: int = 1, control_revision: str = "v0.1"
) -> None:
    manifest, corpus = frozen(control_revision)
    if os.environ.get("AWS_PROFILE") != "pii-dev-workload":
        raise ValueError("Own authorized workload profile required")
    subject = (
        (ROOT / "local-dev-private/research/dev-owner-subject.txt")
        .read_text(encoding="utf-8")
        .strip()
    )
    principal = Principal(user_id=subject)
    authority = json.loads((OUTPUT / "preflight-iam.json").read_text(encoding="utf-8"))
    if authority["owner_hash"] != fingerprint(principal.model_dump(mode="json")):
        raise ValueError("Configured actual owner differs from admission")
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model=manifest["model"],
        standard_pricing=True,
        disable_cache_writes=True,
    )
    model = StudyModel(
        provider, principal, PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1"), manifest
    )
    try:
        await model.check()
        if stage == "pilot":
            pilot_result = OUTPUT / (
                "pilot-v0.2-result.json" if control_revision == "v0.2" else "pilot-result.json"
            )
            if pilot_result.exists():
                raise ValueError("Completed pilot must not dispatch again")
            decision = await assess_attention(
                model,
                AttentionContext.model_validate(corpus["pilot_context"]),
                decision_ref="cluster4-study-pilot"
                if pilot_attempt == 1
                else f"cluster4-study-pilot:attempt:{pilot_attempt}",
                revalidate=model.check,
                now=lambda: datetime.now(UTC),
            )
            save_once(pilot_result, decision.model_dump(mode="json"))
            print("Pilot completed: exact schemas, real IAM and persistent accounting.")
        else:
            if not (
                OUTPUT
                / ("pilot-v0.2-result.json" if control_revision == "v0.2" else "pilot-result.json")
            ).exists():
                raise ValueError("Successful bounded pilot required before expansion")
            completed = 0
            cases = corpus["cases"]
            if stage == "corrective":
                indexed = {case["case_id"]: case for case in cases}
                cases = [indexed[name] for name in manifest["recheck_case_order"]]
            for case in cases:
                suffix = ("-" + control_revision) if stage == "corrective" else ""
                target = OUTPUT / (case["case_id"] + suffix + "-result.json")
                if target.exists():
                    continue
                if completed >= limit:
                    break
                context = AttentionContext.model_validate(case["context"])
                request = ModelRequest(
                    operation_ref="cluster4-calibration:"
                    + ((control_revision + ":") if stage == "corrective" else "")
                    + case["case_id"],
                    instructions=ATTENTION_REVIEW_INSTRUCTIONS,
                    input_json=json.dumps(
                        {
                            "full_context": semantic_attention_input(context),
                            "proposal": case["proposal"],
                        }
                    ),
                    prompt_version=manifest.get("review_prompt_version", "attention-review-v0.1"),
                    output_schema_version="attention-review-v0.1",
                    max_output_tokens=3500,
                )
                response = await model.generate(request, AttentionReview)
                review = AttentionReview.model_validate(response.output)
                accepted = review.verdict == "ACCEPT" and all(
                    o.severity == "MINOR" for o in review.objections
                )
                save_once(
                    target,
                    {
                        "case_id": case["case_id"],
                        "expected": case["independent_expected"],
                        "review": review.model_dump(mode="json"),
                        "effective_accept": accepted,
                        "expected_verdict_observed": accepted
                        == (case["independent_expected"] == "ACCEPT"),
                        "response": response.model_dump(mode="json"),
                    },
                )
                completed += 1
                print(
                    case["case_id"], review.verdict, "effective_accept=" + str(accepted), flush=True
                )
    finally:
        await provider.aclose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("pilot", "calibration", "corrective"), default="pilot")
    parser.add_argument("--limit", type=int, default=4)
    parser.add_argument("--pilot-attempt", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--control-revision", choices=("v0.1", "v0.2", "v0.3"), default="v0.1")
    parser.add_argument("--dispatch", action="store_true")
    args = parser.parse_args()
    manifest, corpus = frozen(args.control_revision)
    if (args.stage == "corrective") != (
        args.control_revision in {"v0.2", "v0.3"}
    ) and args.stage != "pilot":
        raise ValueError("Corrective study operations require their explicit control revision")
    if not 1 <= args.limit <= 24:
        raise ValueError("Bounded case count required")
    if not args.dispatch:
        print(
            json.dumps(
                {
                    "dispatch": False,
                    "model": manifest["model"],
                    "cases": len(corpus["cases"]),
                    "approved_usd_including_uncertain": 10,
                }
            )
        )
        return
    from pib.evaluation.research_live_study import operator_lock

    with operator_lock(OUTPUT):
        asyncio.run(execute(args.stage, args.limit, args.pilot_attempt, args.control_revision))


if __name__ == "__main__":
    main()
