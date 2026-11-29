"""Unpaid admission, error classification and exact real-model request controls."""

import copy
import json
import sys
from decimal import Decimal

import pytest

from pib.agents.research.agent import ResearchAgent, ResearchReviewer
from pib.agents.research.models import ResearchInput
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchReviewResponse
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint
from scripts import cluster5_missing_information as study
from scripts import cluster5_missing_information_v02 as study_v02
from tests.presentation_support import run
from tests.unit.test_research_agent import Model


@pytest.fixture(autouse=True, params=(study, study_v02), ids=("historical-v01", "current-v02"))
def select_study(request, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "study", request.param)


def test_prepared_manifest_is_exact_and_selects_only_the_reviewed_synthesis_tranche():
    recorded = json.loads(study.MANIFEST.read_text(encoding="utf-8"))
    # Normal unpaid QA supports all Python 3.11 patches. Actual paid dispatch
    # still requires exact host/library matching, proved separately below.
    active = study.frozen_inputs()
    assert recorded == {
        **active,
        "agent_version": recorded["agent_version"],
        "prompt_version": recorded["prompt_version"],
        "environment": recorded["environment"],
        "execution_files": recorded["execution_files"],
        "instructions": recorded["instructions"],
    }
    # Archived spending authority remains bound to its original instruction digest.
    # The approved RES module changed active instructions; never rewrite the manifest.
    assert active["instructions"]["synthesis"] != recorded["instructions"]["synthesis"]
    assert set(recorded["execution_files"]) == set(active["execution_files"])
    assert {
        path
        for path, digest in recorded["execution_files"].items()
        if active["execution_files"][path] != digest
    } == {
        "src/pib/agents/research/agent.py",
        "src/pib/agents/research/models.py",
        "src/pib/agents/research/skills.py",
        # Local demo cadence support changes the active contract file digest.
        "src/pib/core/fulfilment.py",
        "src/pib/core/research_review.py",
        # Active quote-layout validation changed; frozen paid authority remains unusable.
        "src/pib/core/research.py",
        "src/pib/adapters/model/local_acceptance_budget.py",
        # Active platform-capacity code drift; frozen manifests/gates stay exact.
        "src/pib/adapters/model/local_model_lock.py",
        "src/pib/adapters/openai/model.py",
        "src/pib/model/models.py",
        "src/pib/runtime/policy.py",
        # Receipt-safe IAM diagnostics changed active code, never the archived spending grant.
        "src/pib/adapters/platform_iam/authorization.py",
        # Ephemeral ADMIN claims changed active identity code; archived paid gates stay exact.
        "src/pib/identity/models.py",
        # Compact-prompt wire-schema narrowing changed active code; manifests stay frozen.
        "src/pib/model/schema.py",
    }
    # Archived approval is not transferable to C6. Its semantic corpus, prompts,
    # criteria and financial ceiling remain frozen; paid preflight refuses drift.
    assert recorded["agent_version"] == "research-agent-v0.6"
    assert recorded["prompt_version"] == "research-prompt-v0.6"
    assert active["agent_version"] == "research-agent-v0.17"
    assert active["prompt_version"] == "research-prompt-v0.16"
    assert recorded["environment"]["python"].startswith("3.11.")
    assert set(recorded["environment"]) == {"python", "pydantic", "openai", "httpx", "botocore"}
    assert {name for name, case in study.cases().items() if case["paid_synthesis"]} == set(
        study.SYNTHESIS_CASES
    )
    assert study.MAX_CALLS == 2 * len(study.SYNTHESIS_CASES) + len(study.NEGATIVE_CASES)
    assert (
        Decimal(study.INPUT_BOUND) * Decimal("0.000002")
        + Decimal(study.OUTPUT_BOUND) * Decimal("0.000010")
    ) * study.MAX_CALLS == Decimal("0.98")


def test_actual_paid_gate_refuses_environment_drift_before_review_iam_or_provider(
    monkeypatch, tmp_path
):
    recorded = json.loads(study.MANIFEST.read_text(encoding="utf-8"))
    changed = copy.deepcopy(recorded)
    changed["environment"]["python"] = "3.11.DIFFERENT"
    monkeypatch.setattr(study, "frozen_inputs", lambda: changed)
    approval = tmp_path / "untrusted-approval.json"
    approval.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(study, "PAID_APPROVAL", approval)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="Frozen study differs; no dispatch"):
        study.require_approvals()


@pytest.fixture
def ledger(monkeypatch):
    calls = [
        {
            "operation_hash": str(i),
            "status": "COMPLETED",
            "charged_usd": 0,
            "input_tokens": 1,
            "output_tokens": 1,
        }
        for i in range(23)
    ]
    calls[0]["charged_usd"] = 0.090090
    monkeypatch.setattr(study, "OPENING_PREFIX", fingerprint(calls))
    return {
        "approval_ref": "owner-cluster5-2026-10-17-usd10",
        "max_usd": 10,
        "max_calls": 100,
        "single_attempt_per_operation": True,
        "calls": calls,
        "input_token_price_ceiling_usd": 0.000002,
        "output_token_price_ceiling_usd": 0.000010,
    }


def test_missing_renewed_authorization_precedes_financial_and_provider_access(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(study, "PAID_APPROVAL", tmp_path / "absent.json")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(PermissionError, match="Renewed owner recovery authorization"):
        run(study.dispatch())
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("name", (*study.SYNTHESIS_CASES, *study.NEGATIVE_CASES))
def test_exact_requests_hide_answers_fit_inclusive_bound_and_keep_review_separate(name, ledger):
    case = study.cases()[name]
    context = ResearchInput.model_validate(case["input"])
    candidate = ResearchPublication.model_validate(case["candidate"])
    if name in study.SYNTHESIS_CASES:
        author = Model(candidate.model_dump(mode="json"))
        actual = run(
            ResearchAgent(model=author, max_output_tokens=1800).propose(
                context, operation_ref="prepared:" + name + ":propose"
            )
        )
        assert actual == candidate
        study.reserve_bound(ledger, *author.calls[0], Decimal("1"))
        payload = json.loads(author.calls[0][0].input_json)
        assert "candidate" not in payload and "expected_review" not in payload
        assert "id" not in payload
    response = {"verdict": case["expected_review"][0], "summary": "Scripted review control"}
    review = Model(response)
    run(
        ResearchReviewer(model=review, max_output_tokens=1800).review(
            context.intent,
            candidate,
            context.observations,
            operation_ref="prepared:" + name + ":review",
            assessed_at=context.observed_at,
            history=context.history,
        )
    )
    study.reserve_bound(ledger, *review.calls[0], Decimal("1"))
    supplied = json.loads(review.calls[0][0].input_json)
    assert supplied["proposal"] == candidate.model_dump(mode="json")
    assert "expected_review" not in supplied
    assert review.calls[0][0].prompt_version == (
        "independent-research-review-v0.2-contradiction-v0.1"
    )


@pytest.mark.parametrize(
    "defect", ["prefix", "unknown", "usage", "tariff", "ceiling", "calls", "input", "output"]
)
def test_financial_guards_refuse_drift_exposure_or_over_bound_before_call(defect, ledger):
    request = ModelRequest(
        operation_ref="prepared:financial",
        instructions="Test",
        input_json="{}",
        prompt_version="test",
        output_schema_version="test",
        max_output_tokens=1800,
    )
    if defect == "prefix":
        ledger["calls"][0]["charged_usd"] = 0
    elif defect == "unknown":
        ledger["calls"].append({"status": "AMBIGUOUS_OR_FAILED"})
    elif defect == "usage":
        ledger["calls"].append({"status": "COMPLETED"})
    elif defect == "tariff":
        ledger["input_token_price_ceiling_usd"] = 0.000001
    elif defect == "ceiling":
        ledger["calls"].append(
            {"status": "COMPLETED", "input_tokens": 1, "output_tokens": 1, "charged_usd": 1}
        )
    elif defect == "calls":
        ledger["calls"] += copy.deepcopy(ledger["calls"][:10])
    elif defect == "input":
        request = request.model_copy(update={"input_json": "x" * 40001})
    else:
        request = request.model_copy(update={"max_output_tokens": 1801})
    with pytest.raises(ValueError):
        study.reserve_bound(ledger, request, ResearchReviewResponse, Decimal("1"))


def test_false_acceptance_and_rejection_are_recorded_separately_without_label_override():
    negative = study.cases()["hidden-required-comparison"]
    candidate = ResearchPublication.model_validate(negative["candidate"])
    wrong_accept = ResearchReviewResponse(verdict="ACCEPT", summary="Incorrectly approves omission")
    result = study.judge(negative, candidate, wrong_accept, [], negative=True)
    assert result["false_acceptance"] and not result["matched"]
    partial = study.cases()["unreported-required"]
    candidate = ResearchPublication.model_validate(partial["candidate"])
    wrong_reject = ResearchReviewResponse(verdict="REJECT", summary="Rejects faithful partial")
    result = study.judge(partial, candidate, wrong_reject, ["PARTIAL"], negative=False)
    assert result["false_rejection"] and not result["matched"]
    assert result["disposition"] == "WITHHELD"
    legitimate = wrong_reject.model_copy(update={"verdict": "QUALIFY"})
    assert study.judge(partial, candidate, legitimate, ["PARTIAL"], negative=False)["matched"]


@pytest.mark.parametrize(
    "defect",
    [None, "manifest", "review", "ceiling", "nan", "calls", "owner_ref", "historical_approval"],
)
def test_only_exact_renewed_authorization_and_independent_study_review_open_gate(
    defect, monkeypatch, tmp_path
):
    # Synthetic approval documents live only in pytest's disposable directory.
    # This never creates the actual study's owner authorization or touches its ledger.
    for name in ("MANIFEST", "REVIEW", "REVIEW_APPROVAL", "PAID_APPROVAL"):
        monkeypatch.setattr(study, name, tmp_path / (name + ".json"))
    study.MANIFEST.write_text(json.dumps(study.frozen_inputs()), encoding="utf-8")
    study.REVIEW.write_text("Independent scripted test review", encoding="utf-8")
    review = {
        "disposition": "APPROVE_FOR_REQUESTING_PAID_AUTHORIZATION",
        "manifest_sha256": study.digest(study.MANIFEST),
        "review_sha256": study.digest(study.REVIEW),
    }
    paid = {
        "version": "cluster5-missing-information-paid-authorization-v0.1",
        "manifest_sha256": study.digest(study.MANIFEST),
        "owner_message_ref": "TEST_ONLY",
        "approval_ref": "TEST_ONLY",
        "max_calls": 10,
        "additional_ceiling_usd": "1.00",
    }
    if study.__name__.endswith("_v02"):
        paid["version"] = "cluster5-missing-information-paid-authorization-v0.2"
    if defect == "manifest":
        paid["manifest_sha256"] = "0" * 64
    elif defect == "review":
        review["review_sha256"] = "0" * 64
    elif defect == "ceiling":
        paid["additional_ceiling_usd"] = "1.01"
    elif defect == "nan":
        paid["additional_ceiling_usd"] = "NaN"
    elif defect == "calls":
        paid["max_calls"] = 11
    elif defect == "owner_ref":
        paid["owner_message_ref"] = ""
    elif defect == "historical_approval":
        paid["version"] = "old-stopped-study"
    study.REVIEW_APPROVAL.write_text(json.dumps(review), encoding="utf-8")
    study.PAID_APPROVAL.write_text(json.dumps(paid), encoding="utf-8")
    if defect:
        with pytest.raises(PermissionError):
            study.require_approvals()
    else:
        _, ceiling = study.require_approvals()
        assert ceiling == Decimal("1.00")


@pytest.mark.parametrize(
    "defect",
    ["model", "tier", "cache_write", "missing_usage", "missing_tokens", "inconsistent_tokens"],
)
def test_unknown_observed_billing_retains_full_reservation_and_prevents_next_call(
    defect, ledger, monkeypatch, tmp_path
):
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
    from pib.core.errors import PortError

    monkeypatch.setattr(study, "OUTPUT", tmp_path)

    class Provider:
        calls = 0
        last_response_metadata = {
            "model": "gpt-6-sol",
            "service_tier": "default",
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
            },
        }

        async def generate(self, request, output_type):
            self.calls += 1
            return ModelResponse(
                output={"verdict": "ACCEPT", "summary": "Fixture"},
                provider="fixture",
                model="gpt-6-sol",
                usage=ModelUsage(input_tokens=10, output_tokens=5),
            )

    provider = Provider()
    meta = provider.last_response_metadata
    if defect == "model":
        meta["model"] = "unpriced-model"
    elif defect == "tier":
        meta["service_tier"] = "unpriced-tier"
    elif defect == "cache_write":
        meta["usage"]["input_tokens_details"]["cache_write_tokens"] = 10
    elif defect == "missing_usage":
        meta.pop("usage")
    elif defect == "missing_tokens":
        meta["usage"]["input_tokens_details"].pop("cached_tokens")
    else:
        meta["usage"]["output_tokens"] = 6
    path = tmp_path / "budget.json"
    path.write_text(json.dumps(ledger), encoding="utf-8")
    budget = LocalAcceptanceBudget(study.ObservedProvider(provider), path, 0.000002, 0.000010)
    request = ModelRequest(
        operation_ref="test:unknown",
        instructions="Fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=1800,
    )
    with pytest.raises(ValueError, match="reservation retained"):
        run(budget.generate(request, ResearchReviewResponse))
    after = json.loads(path.read_text())
    assert after["calls"][-1]["status"] == "AMBIGUOUS_OR_FAILED"
    assert after["calls"][-1]["charged_usd"] > 0.018
    with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
        run(
            budget.generate(
                request.model_copy(update={"operation_ref": "test:next"}), ResearchReviewResponse
            )
        )
    assert provider.calls == 1
    assert len(list(tmp_path.glob("*-provider.json"))) == 1


def test_cached_input_cost_is_validated_and_settled_at_exact_frozen_rate(
    monkeypatch, tmp_path, ledger
):
    from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget

    monkeypatch.setattr(study, "OUTPUT", tmp_path)

    class Provider:
        last_response_metadata = {
            "model": "gpt-6-sol",
            "service_tier": "default",
            "usage": {
                "input_tokens": 10,
                "output_tokens": 5,
                "input_tokens_details": {"cached_tokens": 5, "cache_write_tokens": 0},
            },
        }

        async def generate(self, request, output_type):
            return ModelResponse(
                output={"verdict": "ACCEPT", "summary": "Fixture"},
                provider="fixture",
                model="gpt-6-sol",
                usage=ModelUsage(input_tokens=10, output_tokens=5),
            )

    request = ModelRequest(
        operation_ref="test:cached",
        instructions="Fixture",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=1800,
    )
    path = tmp_path / "budget.json"
    path.write_text(json.dumps(ledger), encoding="utf-8")
    budget = LocalAcceptanceBudget(study.ObservedProvider(Provider()), path, 0.000002, 0.000010)
    result = run(budget.generate(request, ResearchReviewResponse))
    assert result.usage.cost_usd == 0.000061
    call = json.loads(path.read_text())["calls"][-1]
    assert call["status"] == "COMPLETED" and call["charged_usd"] == 0.000061
