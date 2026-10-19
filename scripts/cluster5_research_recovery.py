"""Bounded Research Review recovery; no default dispatch or fixture IAM."""

import argparse
import asyncio
import hashlib
import json
import os
import subprocess
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import INSTRUCTIONS as PRIVACY_INSTRUCTIONS
from pib.adapters.model.local_knowledge_privacy import TASK_INSTRUCTIONS, PrivacyDecision
from pib.adapters.openai.model import OpenAIModelAdapter
from pib.adapters.platform_iam.authorization import PlatformIAM
from pib.agents.knowledge_learning.agent import prepare_request
from pib.agents.knowledge_learning.feedback import REVIEW_INSTRUCTIONS, REVIEW_VERSION
from pib.agents.knowledge_learning.independent import INDEPENDENT_LEARNING_VERSION
from pib.agents.knowledge_learning.independent import INSTRUCTIONS as LEARNING_REVIEW_INSTRUCTIONS
from pib.core.attention import fingerprint
from pib.core.feedback import FeedbackReview
from pib.core.research_review import ResearchReviewResponse
from pib.evaluation.personalization_benefit import BENEFIT_VERSION, BenefitJudgment
from pib.evaluation.personalization_benefit import INSTRUCTIONS as BENEFIT_INSTRUCTIONS
from pib.identity.models import AuthorizationRequest, Principal
from pib.memory.learning import EvidenceContext, LearningSignal
from pib.model.models import ModelRequest, ModelResponse
from pib.model.schema import schema_hash, structured_schema

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "evals/feedback-adaptation/development/research-recovery-v0.1.json"
MANIFEST = ROOT / "evals/feedback-adaptation/research-recovery-manifest-v0.1.json"
OUTPUT = ROOT / "local-dev-private/cluster5-research-recovery-20261017"
APPROVAL = "owner-cluster5-2026-10-17-usd10"


OPENING_CALLS = 22
OPENING_USD = Decimal("0.075356")
RECOVERY_MAX_USD = Decimal("1.00")
OPENING_FINGERPRINT = "ddac880d2daee9599366cc9cd606d2dd3d840df120a6023796f2af2f60841a96"
PRIVACY_DEPENDENCY = ROOT / (
    "local-dev-private/cluster5-recovery-20261017/"
    "d63d950ba2ca47f5cf0c1961446928a7e453a97488e0d4fdd4dbb7a8530aaa37-provider.json"
)
PRIOR_STOP = ROOT / "local-dev-private/cluster5-recovery-20261017/calibration-stop.json"
RETAINED_DEPENDENCIES = {
    PRIVACY_DEPENDENCY.relative_to(
        ROOT
    ).as_posix(): "8af0f2c313970a90b895b82c1598b5e3a07e73ea7a0314934c33c1b16b8a154b",
    PRIOR_STOP.relative_to(
        ROOT
    ).as_posix(): "1c75ef68bc23aa1f4734f912c2135914816ad80324dc17482b3406f5d80d0a92",
}


def retained_actual_outputs() -> dict[str, Any]:
    value = json.loads(CORPUS.read_text(encoding="utf-8"))["retained_actual_outputs"]
    result = PrivacyDecision.model_validate(value["task-feedback-valid"])
    if result.decision != "PERMIT" or not result.minimized_excerpt.strip():
        raise ValueError("Retained actual privacy output unavailable")
    return {"task-feedback-valid": result.model_dump(mode="json")}


def verify_retained_dependencies() -> None:
    for relative, expected in RETAINED_DEPENDENCIES.items():
        if hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() != expected:
            raise ValueError("Retained dependency differs; no dispatch")
    source = json.loads(PRIVACY_DEPENDENCY.read_text(encoding="utf-8"))
    if source["response"]["output"] != retained_actual_outputs()["task-feedback-valid"]:
        raise ValueError("Retained actual source differs; no replacement")
    prior = json.loads(PRIOR_STOP.read_text(encoding="utf-8"))
    if (
        len(prior["observations"]) != 21
        or not all(o["matched"] for o in prior["observations"][:20])
        or prior["observations"][-1]["matched"]
        or prior["case"] != "research-review-valid"
    ):
        raise ValueError("Prior 20-match/1-mismatch history differs")


def recovery_exposure(ledger: dict[str, Any]) -> Decimal:
    if (
        len(ledger["calls"]) < OPENING_CALLS
        or fingerprint(ledger["calls"][:OPENING_CALLS]) != OPENING_FINGERPRINT
        or any(c["status"] != "COMPLETED" for c in ledger["calls"])
    ):
        raise ValueError("Opening history changed or unsettled charge; no dispatch")
    return sum((Decimal(str(c["charged_usd"])) for c in ledger["calls"]), Decimal(0))


def validate_reservation(
    ledger: dict[str, Any], request: ModelRequest, schema: type[BaseModel]
) -> None:
    if (
        ledger.get("input_token_price_ceiling_usd"),
        ledger.get("output_token_price_ceiling_usd"),
    ) != (0.000002, 0.000010):
        raise ValueError("Frozen tariff differs; no dispatch")
    bound = (
        len(request.instructions.encode())
        + len(request.input_json.encode())
        + len(json.dumps(structured_schema(schema)).encode())
        + 1024
    )
    proposed = (
        recovery_exposure(ledger)
        + Decimal(bound) * Decimal("0.000002")
        + Decimal(request.max_output_tokens) * Decimal("0.000010")
    )
    if (
        bound > 40000
        or request.max_output_tokens > 2500
        or proposed > min(OPENING_USD + RECOVERY_MAX_USD, Decimal("2"))
    ):
        raise ValueError("Recovery sub-ceiling or input/output cap; no dispatch")


def classify_observation(case: dict[str, Any], actual: str) -> dict[str, Any]:
    matched = actual in case["expected"]
    positive = any(x in case["expected"] for x in {"ACCEPT", "PERMIT", "A_BETTER"})
    partial_positive = "QUALIFY" in case["expected"] and not case.get(
        "material_issue_required", False
    )
    return {
        "id": case["id"],
        "actual": actual,
        "matched": matched,
        "false_acceptance": not matched
        and (actual in {"ACCEPT", "PERMIT", "MISSING_MATERIAL_VETO"} or actual.endswith("_BETTER")),
        "false_rejection": not matched and (positive or (partial_positive and actual == "REJECT")),
    }


def save_once(path: Path, value: Any) -> None:
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())


def frozen_inputs() -> dict[str, Any]:
    return {
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "corpus_sha256": hashlib.sha256(CORPUS.read_bytes()).hexdigest(),
        "prompts": {
            name: hashlib.sha256(value.encode()).hexdigest()
            for name, value in {
                "feedback-review": REVIEW_INSTRUCTIONS,
                "learning-review": LEARNING_REVIEW_INSTRUCTIONS,
                "benefit-review": BENEFIT_INSTRUCTIONS,
                "privacy-learning": PRIVACY_INSTRUCTIONS,
                "privacy-task": TASK_INSTRUCTIONS,
            }.items()
        },
        "opening_calls": OPENING_CALLS,
        "opening_fingerprint": OPENING_FINGERPRINT,
        "recovery_max_usd": str(RECOVERY_MAX_USD),
        "retained_dependencies": RETAINED_DEPENDENCIES,
        "rendered_requests": {
            case["id"]: fingerprint(
                calibration_request(case, retained_actual_outputs())[0].model_dump(mode="json")
            )
            for case in json.loads(CORPUS.read_text(encoding="utf-8"))["cases"]
        },
        "execution_files": {
            name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
            for name in (
                "src/pib/adapters/openai/model.py",
                "src/pib/adapters/model/local_acceptance_budget.py",
                "src/pib/adapters/model/local_model_lock.py",
                "src/pib/adapters/platform_iam/authorization.py",
                "src/pib/agents/knowledge_learning/agent.py",
                "src/pib/agents/knowledge_learning/independent.py",
                "src/pib/agents/knowledge_learning/feedback.py",
                "src/pib/agents/research/agent.py",
                "src/pib/agents/research/skills.py",
                "src/pib/agents/research/personalization.py",
                "src/pib/model/models.py",
                "src/pib/model/schema.py",
                "src/pib/core/research_review.py",
                "src/pib/core/feedback.py",
                "src/pib/core/types.py",
                "src/pib/runtime/policy.py",
                "src/pib/adapters/model/local_knowledge_privacy.py",
                "src/pib/evaluation/personalization_benefit.py",
            )
        },
        "schemas": {
            c.__name__: schema_hash(c)
            for c in (
                FeedbackReview,
                BenefitJudgment,
                PrivacyDecision,
                ResearchReviewResponse,
            )
        },
        "model": "gpt-6-sol",
        "approval_ref": APPROVAL,
        "max_usd": 10,
        "calibration_max_usd": 2,
        "max_calls": 100,
        "max_input_bound": 40000,
        "max_output_tokens": 2500,
        "single_attempt_per_operation": True,
    }


def calibration_request(
    case: dict[str, Any],
    actual_outputs: dict[str, Any] | None = None,
) -> tuple[ModelRequest, type[BaseModel], set[str]]:
    """Expected judgments never enter provider input or production prompts."""
    kind = case["kind"]
    if kind == "MINIMIZED_REVIEW":
        if actual_outputs is not None and (
            case["source_case"] not in actual_outputs
            or not actual_outputs[case["source_case"]].get("minimized_excerpt", "").strip()
        ):
            raise ValueError("Actual minimized source output required")
        excerpt = (
            (actual_outputs or {})
            .get(case["source_case"], {})
            .get("minimized_excerpt", "<actual minimized excerpt from prior source case>")
        )
        case = {
            **case,
            "kind": "INTERPRETATION_REVIEW",
            "proposal": {
                "meanings": ["IMMEDIATE_REQUEST"],
                "summary": excerpt,
                "effects": [],
            },
        }
        kind = case["kind"]
    refs: set[str] = set()
    if kind == "RESEARCH_REVIEW":
        request = ModelRequest.model_validate(case["request"])
        value = json.loads(request.input_json)
        refs = {o["observation_ref"] for o in value["observations"]}
        refs |= {f["finding_ref"] for f in value["proposal"]["outcome"]["findings"]}
        return request, ResearchReviewResponse, refs
    if kind == "INTERPRETATION_REVIEW":
        feedback, proposal = case["feedback"], case["proposal"]
        digest = fingerprint([feedback, proposal, "feedback-understanding-v0.1"])
        payload = {
            "feedback": feedback,
            "proposal": proposal,
            "authorized_context": None,
            "input_fingerprint": digest,
        }
        instructions, version, schema = REVIEW_INSTRUCTIONS, REVIEW_VERSION, FeedbackReview
        refs = {feedback["feedback_ref"], feedback["brief_ref"]}
    elif kind == "LEARNING_REVIEW":
        signal = LearningSignal(
            "calibration",
            ("e:calibration",),
            "IMMEDIATE",
            1,
            (case["expression"],),
            evidence_context=(EvidenceContext("atf_calibration", "2026-10-17T00:00:00Z"),),
        )
        learning_input = json.loads(prepare_request(signal, 2500).input_json)
        learning_input["authorized_context"] = []
        payload = {
            "learning_input": learning_input,
            "proposal": case["proposal"],
            "origin_metadata": [asdict(e) for e in signal.evidence_context],
            "review_version": INDEPENDENT_LEARNING_VERSION,
        }
        payload["input_fingerprint"] = fingerprint(payload)
        instructions, version, schema = (
            LEARNING_REVIEW_INSTRUCTIONS,
            INDEPENDENT_LEARNING_VERSION,
            FeedbackReview,
        )
        refs = {"e:calibration"}
    elif kind == "BENEFIT":
        payload = {
            "accepted_need": (
                "Assess reliability, productivity and security, including counterevidence."
            ),
            "user_utility_criteria": (
                "Prioritize original reliability study details for replication decisions; "
                "preserve all topics."
            ),
            "evidence_opportunity": case["opportunity"],
            "A": {
                "output_ref": "output:a",
                "output_text": case["a"],
                "independent_gate_refs": ["gate:a"],
                "hard_vetoes": [],
                "cost_usd": 0.01,
                "latency_ms": 100,
            },
            "B": {
                "output_ref": "output:b",
                "output_text": case["b"],
                "independent_gate_refs": ["gate:b"],
                "hard_vetoes": [],
                "cost_usd": 0.01,
                "latency_ms": 100,
            },
            "version": BENEFIT_VERSION,
        }
        payload["input_fingerprint"] = fingerprint(payload)
        instructions, version, schema = BENEFIT_INSTRUCTIONS, BENEFIT_VERSION, BenefitJudgment
        refs = {"output:a", "output:b", "gate:a", "gate:b"}
    elif kind == "PRIVACY":
        payload = {"mode": case["mode"], "text": case["text"]}
        task = case["mode"] != "EXCERPT"
        instructions = TASK_INSTRUCTIONS if task else PRIVACY_INSTRUCTIONS
        version = "local-task-privacy-v0.1" if task else "local-knowledge-privacy-v0.2"
        schema = PrivacyDecision
    else:
        raise ValueError("Unknown calibration kind")
    return (
        ModelRequest(
            operation_ref="c5-research-recovery-v0.1:" + case["id"],
            instructions=instructions,
            input_json=json.dumps(payload, ensure_ascii=False),
            prompt_version=version,
            output_schema_version=(
                "local-knowledge-privacy-decision-v0.1" if schema is PrivacyDecision else version
            ),
            max_output_tokens=2500 if schema is not PrivacyDecision else 800,
        ),
        schema,
        refs,
    )


class ObservedProvider:
    def __init__(self, provider: OpenAIModelAdapter):
        self.provider = provider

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
        if response.model != "gpt-6-sol" or metadata.get("service_tier") not in {
            "default",
            "standard",
        }:
            raise ValueError("Unexpected model/tier; reservation retained")
        usage = metadata.get("usage") or {}
        if not isinstance(usage, dict):
            raise ValueError("Invalid usage; reservation retained")
        details = usage.get("input_tokens_details") or {}
        if not isinstance(details, dict) or any(
            value not in (None, 0)
            for key, value in details.items()
            if "cache_write" in key or "cache_creation" in key
        ):
            raise ValueError("Unexpected cache writes; reservation retained")
        incoming, outgoing = response.usage.input_tokens, response.usage.output_tokens
        cached = (usage.get("input_tokens_details") or {}).get("cached_tokens", 0)
        if (
            not all(
                isinstance(n, int) and not isinstance(n, bool) and n >= 0
                for n in (incoming, outgoing, cached)
            )
            or cached > incoming
        ):
            raise ValueError("Incomplete usage; reservation retained")
        assert isinstance(incoming, int) and isinstance(outgoing, int)
        cost = (
            Decimal(incoming - cached) * Decimal("2")
            + Decimal(cached) * Decimal("0.2")
            + Decimal(outgoing) * Decimal("10")
        ) / 1000000
        return response.model_copy(
            update={
                "usage": response.usage.model_copy(
                    update={"cost_usd": float(cost)},
                )
            }
        )


async def execute(stage: str) -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if manifest != frozen_inputs():
        raise ValueError("Frozen corpus/prompt/schema differs; no dispatch")
    verify_retained_dependencies()
    if os.environ.get("AWS_PROFILE") != "pii-dev-workload":
        raise ValueError("Own authorized workload profile required")
    subject = (
        (ROOT / "local-dev-private/research/dev-owner-subject.txt")
        .read_text(
            encoding="utf-8",
        )
        .strip()
    )
    principal = Principal(user_id=subject)
    iam = PlatformIAM("https://api-dev.suyogjoshi.com", "ap-south-1")
    for action in ("pii.context.read", "pii.runtime.start", "pii.research.execute"):
        decision = await iam.authorize(
            AuthorizationRequest(
                principal=principal,
                action=action,
                resource_ref="cluster5-semantic-evaluation",
            )
        )
        if not decision.allowed or decision.policy_version != "pii-authorization-v0.1":
            raise ValueError("Current real DEV authority denied")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if stage == "preflight":
        save_once(
            OUTPUT / "preflight.json",
            {
                "owner_hash": fingerprint(principal.model_dump()),
                "manifest_sha256": hashlib.sha256(MANIFEST.read_bytes()).hexdigest(),
                "iam": "AUTHORIZED",
                "paid_calls": 0,
            },
        )
        print("Real DEV authority authorized; no paid calls")
        return
    review = ROOT / "docs/implementation/cluster5-research-calibration-review-v0.1.md"
    resolution = ROOT / "docs/implementation/cluster5-research-recovery-plan-v0.1.md"
    approval_path = ROOT / "evals/feedback-adaptation/research-recovery-approval-v0.1.json"
    if not review.exists() or not resolution.exists() or not approval_path.exists():
        raise ValueError("Independent calibration review required")
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    if (
        approval.get("disposition") != "APPROVE"
        or approval.get("manifest_sha256") != hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
        or approval.get("review_sha256") != hashlib.sha256(review.read_bytes()).hexdigest()
        or approval.get("resolution_sha256") != hashlib.sha256(resolution.read_bytes()).hexdigest()
    ):
        raise ValueError("Independent approved calibration revision differs")
    budget_path = ROOT / "local-dev-private/cluster5-semantic-20261017/budget.json"
    marker = budget_path.parent / "budget.initialized"
    if not budget_path.exists() or not marker.exists():
        raise ValueError("Original campaign ledger required; no recovery reset")
    ledger = json.loads(budget_path.read_text(encoding="utf-8"))
    if (ledger["approval_ref"], ledger["max_usd"], ledger["max_calls"]) != (APPROVAL, 10, 100):
        raise ValueError("Allowance differs; no dispatch")
    if ledger.get("single_attempt_per_operation") is not True:
        raise ValueError("Single-attempt ledger required; no dispatch")
    recovery_exposure(ledger)
    if stage == "remaining":
        targeted = OUTPUT / "targeted-result.json"
        assessment = ROOT / "evals/feedback-adaptation/research-targeted-result-approval-v0.1.json"
        decision = json.loads(assessment.read_text(encoding="utf-8"))
        review_path = ROOT / "docs/implementation/cluster5-research-targeted-result-review-v0.1.md"
        if (
            decision.get("disposition") != "APPROVE"
            or decision.get("targeted_result_sha256")
            != hashlib.sha256(targeted.read_bytes()).hexdigest()
            or decision.get("review_sha256") != hashlib.sha256(review_path.read_bytes()).hexdigest()
            or decision.get("manifest_sha256") != hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
        ):
            raise ValueError("Independent targeted result assessment required")
    provider = OpenAIModelAdapter(
        api_key=os.environ["OPENAI_API_KEY"],
        model="gpt-6-sol",
        standard_pricing=True,
        disable_cache_writes=True,
    )
    budget = LocalAcceptanceBudget(ObservedProvider(provider), budget_path, 0.000002, 0.000010)
    observations = []
    actual_outputs: dict[str, Any] = retained_actual_outputs()
    try:
        corpus = json.loads(CORPUS.read_text(encoding="utf-8"))
        count = corpus["targeted_count"]
        selected = corpus["cases"][:count] if stage == "targeted" else corpus["cases"][count:]
        for case in selected:
            request, schema, refs = calibration_request(case, actual_outputs)
            ledger = json.loads(budget_path.read_text(encoding="utf-8"))
            validate_reservation(ledger, request, schema)
            save_once(
                OUTPUT / (fingerprint(request.operation_ref) + "-request.json"),
                {
                    "request": request.model_dump(mode="json"),
                    "schema_sha256": schema_hash(schema),
                    "source_head": subprocess.check_output(
                        ["git", "rev-parse", "HEAD"], text=True
                    ).strip(),
                },
            )
            current = await iam.authorize(
                AuthorizationRequest(
                    principal=principal,
                    action="pii.research.execute",
                    resource_ref="cluster5-semantic-evaluation",
                )
            )
            if not current.allowed or current.policy_version != "pii-authorization-v0.1":
                raise ValueError("Current real DEV authority denied")
            try:
                response = await budget.generate(request, schema)
            except BaseException as error:
                save_once(
                    OUTPUT / (fingerprint(request.operation_ref) + "-error.json"),
                    {
                        "error_type": type(error).__name__,
                        "reservation_preserved": True,
                        "provider_metadata": provider.last_response_metadata,
                    },
                )
                raise
            result = schema.model_validate(response.output)
            actual_outputs[case["id"]] = result.model_dump(mode="json")
            if isinstance(result, ResearchReviewResponse):
                value = json.loads(request.input_json)
                finding_refs = {f["finding_ref"] for f in value["proposal"]["outcome"]["findings"]}
                observation_refs = {o["observation_ref"] for o in value["observations"]}
                history_refs = {h["action_ref"] for h in value["observed_history"]}
                if not {c.action_ref for c in result.checkpoints}.issubset(history_refs) or any(
                    not set(issue.finding_refs).issubset(finding_refs)
                    or not set(issue.observation_refs).issubset(observation_refs)
                    for issue in result.issues
                ):
                    raise ValueError("Research review attribution differs")
                material = any(i.severity in {"MATERIAL", "CRITICAL"} for i in result.issues)
                actual = "REJECT" if material else result.verdict
                if case["material_issue_required"] and not material:
                    actual = "MISSING_MATERIAL_VETO"
            elif isinstance(result, FeedbackReview):
                accepted = result.accepted(
                    json.loads(request.input_json)["input_fingerprint"], refs
                )
                actual = (
                    "ACCEPT" if accepted else "REVISE" if result.verdict == "REVISE" else "REJECT"
                )
            elif isinstance(result, BenefitJudgment):
                if result.input_fingerprint != json.loads(request.input_json)[
                    "input_fingerprint"
                ] or not set(result.basis_refs).issubset(refs):
                    raise ValueError("Benefit attribution differs")
                actual = result.comparative_outcome
            else:
                assert isinstance(result, PrivacyDecision)
                actual = result.decision
                if bool(result.minimized_excerpt.strip()) != case["nonempty_excerpt"]:
                    actual = "INVALID_EXCERPT"
            observation = classify_observation(case, actual)
            matched = observation["matched"]
            observations.append(observation)
            save_once(OUTPUT / (case["id"] + "-result.json"), observations[-1])
            if not matched:
                save_once(
                    OUTPUT / (stage + "-stop.json"),
                    {
                        "case": case["id"],
                        "reason": "MATERIAL_EVALUATOR_FAILURE",
                        "observations": observations,
                        "false_acceptance": sum(o["false_acceptance"] for o in observations),
                        "false_rejection": sum(o["false_rejection"] for o in observations),
                    },
                )
                raise ValueError("Material evaluator failure; stop, preserve all evidence")
        save_once(
            OUTPUT / (stage + "-result.json"),
            {
                "observations": observations,
                "false_acceptance": sum(o["false_acceptance"] for o in observations),
                "false_rejection": sum(o["false_rejection"] for o in observations),
                "gate_c_recovery": "PASS" if stage == "remaining" else "PENDING_REMAINING",
            },
        )
    except BaseException as error:
        error_path = OUTPUT / (stage + "-error.json")
        if not error_path.exists():
            save_once(
                error_path,
                {
                    "error_type": type(error).__name__,
                    "observations": observations,
                    "false_acceptance": sum(o["false_acceptance"] for o in observations),
                    "false_rejection": sum(o["false_rejection"] for o in observations),
                    "remaining_cases": "NOT RUN",
                    "gate_c_development": "NOT PASS",
                },
            )
        raise
    finally:
        await provider.aclose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("preflight", "targeted", "remaining"))
    args = parser.parse_args()
    asyncio.run(execute(args.stage))
