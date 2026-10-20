"""Provider fixtures and enforced bounds, never real-model semantic acceptance."""

import asyncio
import json

import httpx
import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import PrivacyDecision
from pib.bootstrap.conversation_budget import ConversationAllowance
from pib.bootstrap.conversation_limits import ConversationOperatingLimits
from pib.core.errors import PortError
from pib.core.research_review import ResearchReviewResponse
from pib.model.capacity import OperationCapacity, OutputCapacityPolicy, input_bytes
from pib.runtime.models import ResourceLimits
from tests.integration.test_openai_adapter import make_adapter, request, response_body
from tests.unit.test_conversation_budget import scoped, setup


def profiled(tmp_path, ceiling=10):
    old, model, provider, owner, path = setup(tmp_path, ceiling=ceiling)
    old._writer_lease.close()
    # A new synthetic allowance, not a mutation of any historical campaign.
    ledger = json.loads(path.read_text())
    path.write_text(
        json.dumps({k: v for k, v in ledger.items() if not k.startswith("conversation_")})
    )
    policy = OutputCapacityPolicy(
        privacy=OperationCapacity(max_input_bytes=16000, max_output_tokens=1024)
    )
    model.output_capacity_policy = policy
    model.input_price, model.output_price = 0.000002, 0.000010
    operating = ConversationOperatingLimits(max_outcomes=1, max_handoffs=1)
    plans = operating.capacity_plans(4, 3, None)
    binding = old.binding.model_copy(
        update={
            "input_price_usd": 0.000002,
            "output_price_usd": 0.000010,
            "operating_limits": operating,
            "output_capacity_policy": policy,
            "calls_per_question": 6,
            "calls_per_investigation": 24,
            "calls_per_feedback": 6,
        }
    )
    allowance = ConversationAllowance(model, old.privacy, binding, capacity_plans=plans)

    async def check(ref):
        await allowance.check(owner, ref)

    model._conversation_pre_dispatch = check
    return allowance, model, provider, owner, path, policy


def test_legacy_limits_and_requests_remain_byte_compatible():
    limits = ResourceLimits(max_output_tokens=1600)
    assert "output_capacity_policy" not in limits.model_dump()
    assert ResourceLimits.model_validate_json(limits.model_dump_json()) == limits
    assert "capacity_policy_ref" not in request().model_dump()


@pytest.mark.parametrize("long", [False, True])
def test_reviewer_headroom_and_concise_or_long_valid_response(monkeypatch, long):
    value = ResearchReviewResponse(
        verdict="QUALIFY",
        summary="Bounded review.",
        issues=tuple(
            {
                "severity": "MINOR",
                "category": "Attribution",
                "summary": f"Claim {i}: " + "Scoped evidence qualification. " * 35,
            }
            for i in range(12)
        )
        if long
        else (),
    )
    body = response_body(value.model_dump_json())
    body["usage"]["output_tokens"] = 4000 if long else 20
    body["usage"]["output_tokens_details"]["reasoning_tokens"] = 40 if long else 0
    adapter, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=body))
    limits = ResourceLimits(max_output_tokens=1600, output_capacity_policy=OutputCapacityPolicy())
    req = limits.output_capacity_policy.prepare(
        request().model_copy(update={"max_output_tokens": limits.max_output_tokens}),
        ResearchReviewResponse,
    )

    async def run():
        try:
            return await adapter.generate(req, ResearchReviewResponse)
        finally:
            await adapter.aclose()

    result = asyncio.run(run())
    assert result.output == value.model_dump(mode="json")
    assert json.loads(calls[0].content)["max_output_tokens"] == 6144
    assert result.usage.output_tokens == (4000 if long else 20)
    assert result.usage.reasoning_tokens == (40 if long else 0)
    assert len(calls) == 1  # Short is accepted without padding or another attempt.


@pytest.mark.parametrize("usage", [True, False])
def test_scoped_incomplete_keeps_safe_diagnostics_and_unknown_money(monkeypatch, tmp_path, usage):
    import pib.adapters.openai.scoped_model as scoped_module

    body = response_body("secret-model-content", status="incomplete")
    body.update(incomplete_details={"reason": "max_output_tokens"})
    if usage:
        body["usage"]["output_tokens_details"]["reasoning_tokens"] = 1
    else:
        body["usage"] = None
    adapter, calls = make_adapter(monkeypatch, lambda _: httpx.Response(200, json=body))
    monkeypatch.setattr(scoped_module, "OpenAIModelAdapter", lambda **kw: adapter)
    provider = scoped_module.ScopedOpenAIModel(api_key="test-secret", model="configured-model")
    path = tmp_path / "ledger.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture",
                "max_usd": 1,
                "max_calls": 3,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    budget = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)

    async def run():
        with pytest.raises(PortError, match="provider_incomplete") as error:
            await budget.generate(request(), ResearchReviewResponse)
        diagnostic = error.value.error.diagnostics
        assert diagnostic.completion_status == "incomplete"
        assert diagnostic.incomplete_reason == "max_output_tokens"
        assert diagnostic.max_output_tokens == 20
        assert diagnostic.output_tokens == (1 if usage else None)
        assert diagnostic.reasoning_tokens == (1 if usage else None)
        assert diagnostic.financial_exposure == "UNCERTAIN"
        safe = diagnostic.model_dump_json()
        assert all(
            secret not in safe
            for secret in ["secret-model-content", "test-secret", "resp_fixture", "op:fixture"]
        )
        with pytest.raises(PortError, match="LOCAL_ACCEPTANCE_UNSETTLED"):
            await budget.generate(
                request().model_copy(update={"operation_ref": "different"}), ResearchReviewResponse
            )

    asyncio.run(run())
    ledger = json.loads(path.read_text())
    assert ledger["calls"][0]["status"] == "AMBIGUOUS_OR_FAILED"
    assert ledger["calls"][0]["charged_usd"] > 0
    assert ledger["calls"][0]["diagnostics"]["completion_status"] == "incomplete"
    assert provider.last_response_metadata["completion_status"] == "incomplete"
    assert len(calls) == 1


def test_whole_activity_reserve_uses_enforced_profiles_and_counts(tmp_path):
    allowance, model, provider, owner, path, policy = profiled(tmp_path)
    report = allowance.preflight("INVESTIGATE")
    assert report["calls_bound"] == 24
    assert report["reserve_usd"] == pytest.approx(1.78688)
    assert report["feasible"]

    async def run():
        await allowance.admit(owner, "child", "INVESTIGATE")

    asyncio.run(run())
    entry = json.loads(path.read_text())["conversation_activities"]["child"]
    assert entry["amount_bound"] == report["reserve_usd"]
    assert entry["calls_bound"] == 24
    assert provider.calls == 0


def test_profile_change_parallel_role_quota_and_retry_fail_before_dispatch(tmp_path):
    allowance, model, provider, owner, path, policy = profiled(tmp_path)

    async def run():
        await allowance.admit(owner, "question", "QUESTION")
        await allowance.check(owner, "question")

        async def dispatch(i):
            req = policy.prepare(
                request().model_copy(update={"operation_ref": f"review:{i}"}),
                ResearchReviewResponse,
            )
            return await model.generate(req, ResearchReviewResponse)

        async def overlap():
            results = await asyncio.gather(dispatch(1), dispatch(2), return_exceptions=True)
            assert sum(isinstance(v, PortError) for v in results) == 1

        await scoped(overlap)
        assert provider.calls == 1  # Only one review slot in the QUESTION plan.
        model.output_capacity_policy = policy.model_copy(
            update={"evaluation": OperationCapacity(max_output_tokens=8192)}
        )
        with pytest.raises(ValueError, match="Profile accounting"):
            await allowance.check(owner, "question")

    asyncio.run(run())
    assert len(json.loads(path.read_text())["calls"]) == 1


def test_clear_preflight_insufficient_and_unsettled_without_reserve_release(tmp_path):
    allowance, model, provider, owner, path, policy = profiled(tmp_path, ceiling=0.01)
    ledger = json.loads(path.read_text())
    ledger["max_usd"] = 0.01
    path.write_text(json.dumps(ledger))
    report = allowance.preflight("INVESTIGATE")
    assert not report["feasible"] and "WHOLE_ACTIVITY_EXPENDITURE" in report["reasons"]
    ledger["calls"] = [{"status": "AMBIGUOUS_OR_FAILED", "charged_usd": 0.001}]
    path.write_text(json.dumps(ledger))
    report = allowance.preflight("INVESTIGATE")
    assert not report["feasible"] and report["unsettled_operations"] == 1
    assert json.loads(path.read_text())["calls"][0]["charged_usd"] == 0.001
    assert provider.calls == 0


def test_profiled_input_limit_is_enforced_not_an_average(tmp_path):
    allowance, model, provider, owner, path, policy = profiled(tmp_path)
    req = policy.prepare(
        request().model_copy(update={"input_json": json.dumps({"text": "x" * 17000})}),
        PrivacyDecision,
    )
    assert input_bytes(req, PrivacyDecision) > 16000
    with pytest.raises(PortError, match="MODEL_INPUT_CAPACITY"):
        model.preflight_bounds(req, PrivacyDecision)
    assert provider.calls == 0 and json.loads(path.read_text())["calls"] == []


def test_profile_continuation_not_reinterpreted_as_uniform_proof(tmp_path):
    allowance, model, provider, owner, path, policy = profiled(tmp_path)
    from pib.adapters.model.local_acceptance_budget import conversation_spend

    ledger = json.loads(path.read_text())
    ledger["conversation_continuation"] = {"version": "conversation-continuation-v0.1"}
    with pytest.raises(PortError, match="PROFILE_CONTINUATION_UNSUPPORTED"):
        conversation_spend(ledger)


def test_independent_budget_instances_share_os_reservation_lock(tmp_path):
    from tests.unit.test_conversation_budget import Output, Provider

    provider = Provider()
    path = tmp_path / "parallel.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture",
                "max_usd": 1,
                "max_calls": 1,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    first = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)
    second = LocalAcceptanceBudget(provider, path, 0.000002, 0.000010)

    async def run():
        results = await asyncio.gather(
            first.generate(request(), Output),
            second.generate(request().model_copy(update={"operation_ref": "parallel"}), Output),
            return_exceptions=True,
        )
        assert sum(isinstance(result, PortError) for result in results) == 1

    asyncio.run(run())
    assert provider.calls == 1
    assert len(json.loads(path.read_text())["calls"]) == 1


def test_deleted_or_altered_profile_proof_cannot_fall_back_to_uniform_admission(tmp_path):
    allowance, model, provider, owner, path, policy = profiled(tmp_path)
    ledger = json.loads(path.read_text())
    del ledger["conversation_capacity_policy"]
    path.write_text(json.dumps(ledger))

    async def run():
        with pytest.raises(ValueError, match="proof is missing"):
            await allowance.admit(owner, "unpriced", "INVESTIGATE")

    asyncio.run(run())
    assert provider.calls == 0


def test_cold_start_preflight_explains_unknown_charge_without_constructing_allowance(tmp_path):
    from pib.bootstrap.conversation_budget import conversation_preflight

    allowance, model, provider, owner, path, policy = profiled(tmp_path)
    ledger = json.loads(path.read_text())
    ledger["calls"] = [{"status": "AMBIGUOUS_OR_FAILED", "charged_usd": 0.1}]
    before = json.dumps(ledger, sort_keys=True)
    report = conversation_preflight(
        allowance.binding, ledger, "INVESTIGATE", allowance.capacity_plans
    )
    assert not report["feasible"]
    assert "UNSETTLED_OPERATIONS" in report["reasons"]
    assert report["unsettled_operations"] == 1
    assert report["groups"][1]["operations"]["composition"]["max_output_tokens"] == 6144
    assert report["groups"][0]["operations"]["conversation"]["output_bound_usd"] > 0
    assert json.dumps(ledger, sort_keys=True) == before
    assert provider.calls == 0


def test_runtime_preflight_exposes_total_limits_independent_of_role_headroom():
    from pib.runtime.policy import model_capacity_preflight

    policy = OutputCapacityPolicy()
    tight = ResourceLimits(max_output_tokens=1600, output_capacity_policy=policy)
    report = model_capacity_preflight(tight, 0.000002, 0.000010)
    assert report["operations"]["evaluation"]["max_output_tokens"] == 6144
    assert "RUNTIME_MAXIMUM_TOKENS" in report["reasons"]
    assert not report["maximum_envelope_fits"]
    funded = tight.model_copy(update={"max_total_tokens": 800000, "max_cost_usd": 10})
    assert model_capacity_preflight(funded, 0.000002, 0.000010)["maximum_envelope_fits"]


def test_direct_privacy_prepares_profile_before_funded_dispatch(tmp_path):
    from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
    from pib.identity.models import Principal
    from pib.model.models import ModelResponse, ModelUsage

    class Provider:
        async def generate(self, req, output_type):
            assert req.capacity_role == "privacy"
            assert req.max_output_tokens == 1024
            return ModelResponse(
                output={"decision": "DENY", "minimized_excerpt": ""},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(input_tokens=10, output_tokens=10),
            )

    path = tmp_path / "privacy.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture",
                "max_usd": 1,
                "max_calls": 1,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    model = LocalAcceptanceBudget(
        Provider(), path, 0.000002, 0.000010, output_capacity_policy=OutputCapacityPolicy()
    )
    privacy = LocalKnowledgePrivacy(model)
    result = asyncio.run(
        privacy._screen(
            Principal(user_id="fixture-owner"), "NARRATIVE", "I prefer concise summaries."
        )
    )
    assert result.decision == "DENY"  # Headroom does not turn a veto into approval.
    receipt = json.loads(path.read_text())["calls"][0]
    assert receipt["capacity_role"] == "privacy"
    assert receipt["reserved_output_tokens"] == 1024
