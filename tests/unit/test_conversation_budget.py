"""Inclusive conversation admission against the existing ledger; no paid dispatch."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.bootstrap.conversation_budget import ConversationAllowance, ConversationFinancialBinding
from pib.core.errors import PortError
from pib.core.types import Contract
from pib.identity.models import Principal
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.policy import fingerprint


class Output(Contract):
    ok: bool


class Provider:
    calls = 0
    ambiguous = False

    async def generate(self, request, output_type):
        self.calls += 1
        if self.ambiguous:
            raise TimeoutError("synthetic uncertain provider acknowledgment")
        return ModelResponse(
            output={"ok": True},
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=10, cost_usd=0.001),
        )


def setup(tmp_path, ceiling=10, operating_limits=None):
    path = tmp_path / "ledger.json"
    path.write_text(
        json.dumps(
            {
                "approval_ref": "fixture-c6-only",
                "max_usd": ceiling,
                "max_calls": 100,
                "single_attempt_per_operation": True,
                "calls": [],
            }
        )
    )
    provider = Provider()
    model = LocalAcceptanceBudget(provider, path, 0.000001, 0.000002)
    privacy = LocalKnowledgePrivacy(model)
    binding = ConversationFinancialBinding(
        operating_limits=operating_limits,
        approval_ref="fixture-c6-only",
        owner=Principal(user_id="fixture-owner"),
        programme_ref="fixture-programme",
        expires_at=datetime.now(UTC) + timedelta(hours=1),
        stage="DEVELOPMENT",
        tariff_ref="fixture-tariff",
        provider="fixture",
        model="fixture",
        input_price_usd=0.000001,
        output_price_usd=0.000002,
        opening_calls=0,
        opening_fingerprint=fingerprint([]),
        total_ceiling_usd=ceiling,
        max_calls=100,
        max_turns=5,
        calls_per_question=28,
        calls_per_investigation=60,
        calls_per_feedback=28,
        max_input_bytes_per_call=16000,
        max_output_tokens_per_call=800,
    )
    allowance = ConversationAllowance(model, privacy, binding)

    async def check(ref):
        await allowance.check(binding.owner, ref)

    model._conversation_pre_dispatch = check
    return allowance, model, provider, binding.owner, path


def request(ref="fixture-operation"):
    return ModelRequest(
        operation_ref=ref,
        instructions="Synthetic operation",
        input_json="{}",
        prompt_version="fixture",
        output_schema_version="fixture",
        max_output_tokens=800,
    )


async def scoped(task):
    from pib.model.guarded import model_dispatch_scope

    async def check():
        pass

    async with model_dispatch_scope(check):
        await task()


def test_whole_activity_ceiling_and_one_activity_barrier(tmp_path):
    allowance, model, provider, owner, path = setup(tmp_path, ceiling=0.5)

    async def exercise():
        with pytest.raises(ValueError, match="whole-activity"):
            await allowance.admit(owner, "turn-a", "INVESTIGATE")
        assert provider.calls == 0
        await allowance.admit(owner, "turn-a", "QUESTION")
        with pytest.raises(ValueError, match="busy"):
            await allowance.admit(owner, "turn-b", "QUESTION")
        await allowance.check(owner, "turn-a")
        await model.generate(request(), Output)
        await allowance.complete(owner, "turn-a")
        await allowance.admit(owner, "turn-b", "QUESTION")
        assert json.loads(path.read_text())["calls"][0]["charged_usd"] == 0.001

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()


def test_ambiguous_provider_reservation_survives_completion_and_duplicate_attempt(tmp_path):
    allowance, model, provider, owner, path = setup(tmp_path)
    provider.ambiguous = True

    async def exercise():
        await allowance.admit(owner, "turn-a", "QUESTION")
        await allowance.check(owner, "turn-a")
        with pytest.raises(TimeoutError):
            await model.generate(request(), Output)
        before = path.read_text()
        with pytest.raises(ValueError, match="unresolved"):
            await allowance.complete(owner, "turn-a")
        with pytest.raises(ValueError, match="unresolved"):
            await allowance.admit(owner, "turn-b", "QUESTION")
        with pytest.raises(ValueError, match="unresolved"):
            await model.generate(request(), Output)
        assert path.read_text() == before and provider.calls == 1
        assert json.loads(before)["calls"][0]["status"] == "AMBIGUOUS_OR_FAILED"

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()


def test_raw_privacy_boundary_revalidates_and_rejects_duplicate_or_unadmitted_calls(tmp_path):
    allowance, model, provider, owner, path = setup(tmp_path)
    valid = True

    async def boundary(ref):
        if not valid:
            raise ValueError("fixture rights revoked")
        await allowance.check(owner, ref)

    model._conversation_pre_dispatch = boundary

    async def exercise():
        nonlocal valid
        with pytest.raises(PortError, match="ACTIVITY_REQUIRED"):
            await model.generate(request(), Output)
        await allowance.admit(owner, "turn-a", "QUESTION")
        await allowance.check(owner, "turn-a")
        await model.generate(request(), Output)
        with pytest.raises(PortError, match="RETRY_DENIED"):
            await model.generate(request(), Output)
        valid = False
        with pytest.raises(ValueError, match="rights revoked"):
            await model.generate(request("another"), Output)
        assert provider.calls == 1

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()


def test_undispatched_rejection_retains_audit_but_frees_only_unspent_barrier(tmp_path):
    allowance, model, provider, owner, path = setup(tmp_path)

    async def exercise():
        await allowance.admit(owner, "stale-revision", "QUESTION")
        await allowance.abandon_unstarted(owner, "stale-revision")
        assert (
            json.loads(path.read_text())["conversation_activities"]["stale-revision"]["status"]
            == "DENIED_UNDISPATCHED"
        )
        await allowance.admit(owner, "valid-revision", "QUESTION")
        await allowance.check(owner, "valid-revision")
        await model.generate(request(), Output)
        await allowance.abandon_unstarted(owner, "valid-revision")
        assert json.loads(path.read_text())["conversation_active"] == "valid-revision"

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()


def test_mismatched_effective_tariff_and_second_writer_are_rejected(tmp_path):
    allowance, model, _, owner, path = setup(tmp_path)
    try:
        with pytest.raises(ValueError, match="writer"):
            ConversationAllowance(model, allowance.privacy, allowance.binding)
        ledger = json.loads(path.read_text())
        ledger["input_token_price_ceiling_usd"] = 0.000002
        path.write_text(json.dumps(ledger))
        with pytest.raises(ValueError, match="unresolved"):
            asyncio.run(allowance.admit(owner, "turn", "QUESTION"))
    finally:
        allowance._writer_lease.close()


def test_specialized_consent_guard_reaches_nested_privacy_dispatch_and_is_task_local(tmp_path):
    from pib.model.guarded import model_dispatch_scope

    allowance, model, provider, owner, path = setup(tmp_path)
    consent = True

    async def guard():
        if not consent:
            raise ValueError("synthetic learning consent revoked")

    async def exercise():
        nonlocal consent
        await allowance.admit(owner, "turn-a", "FEEDBACK")
        await allowance.check(owner, "turn-a")
        async with model_dispatch_scope(guard):
            await model.generate(request(), Output)
            consent = False
            with pytest.raises(ValueError, match="consent revoked"):
                await model.generate(request("second-privacy"), Output)
        assert provider.calls == 1
        await model.generate(request("independent-question"), Output)
        assert provider.calls == 2

    try:
        asyncio.run(scoped(exercise))
    finally:
        allowance._writer_lease.close()


def test_leftover_activity_context_cannot_fund_unscoped_background_work(tmp_path):
    allowance, model, provider, owner, _ = setup(tmp_path)

    async def exercise():
        await allowance.admit(owner, "turn-a", "QUESTION")
        await allowance.check(owner, "turn-a")
        with pytest.raises(PortError, match="ACTIVITY_REQUIRED"):
            await model.generate(request("unrelated-background-privacy"), Output)
        assert provider.calls == 0

    try:
        asyncio.run(exercise())
    finally:
        allowance._writer_lease.close()


@pytest.mark.parametrize(
    "denial", ["paid-discovery", "quarantine", "review-headroom", "attempts", "endpoint"]
)
def test_composition_denies_hidden_tool_cost_quarantine_and_incomplete_envelope(
    tmp_path, denial, monkeypatch
):
    from types import SimpleNamespace

    from pib.adapters.openai.scoped_model import ScopedOpenAIModel
    from pib.bootstrap.conversation_limits import ConversationOperatingLimits
    from pib.bootstrap.conversations import configure_conversations
    from pib.bootstrap.research import AuthorizedResearchTools
    from tests.integration.test_integrated_research_storage import program

    allowance, model, provider, owner, path = setup(tmp_path)
    try:
        p = program().model_copy(update={"model_provider": "openai"})
        scoped_provider = object.__new__(ScopedOpenAIModel)
        scoped_provider.model = p.model
        scoped_provider.standard_pricing = True
        scoped_provider.disable_cache_writes = True
        model.provider = scoped_provider
        binding = allowance.binding.model_copy(
            update={
                "provider": "openai",
                "model": p.model,
                "programme_ref": p.program_ref,
                "approval_ref": p.approval_ref,
                "stage": p.stage,
                "expires_at": p.expires_at,
                "input_price_usd": p.input_token_price_usd,
                "output_price_usd": p.output_token_price_usd,
                "calls_per_question": 1 if denial == "review-headroom" else 28,
                "calls_per_investigation": 1000,
                "calls_per_feedback": 10000,
                "max_output_tokens_per_call": 16000,
            }
        )
        if denial == "quarantine":
            p = p.model_copy(update={"communication_meaning_version": "v0.1"})
        if denial in {"attempts", "endpoint"}:
            binding = binding.model_copy(update={"operating_limits": ConversationOperatingLimits()})
            p = p.model_copy(update={"limits": p.limits.model_copy(update={"max_attempts": 2})})
        if denial == "endpoint":
            monkeypatch.setenv("OPENAI_BASE_URL", "https://unsupported.example/v1")
        tools = object.__new__(AuthorizedResearchTools)
        tools.configuration = SimpleNamespace(
            discovery_mode="PAID" if denial == "paid-discovery" else "DISABLED"
        )
        api = SimpleNamespace(
            application=SimpleNamespace(model=model),
            feedback=None,
            product=SimpleNamespace(
                conversations=object(), research=SimpleNamespace(rights=tools, program=p)
            ),
        )
        expected = {
            "review-headroom": "full-chain",
            "attempts": "single-attempt",
            "endpoint": "default OpenAI endpoint",
        }.get(denial, "zero-paid-tool")
        with pytest.raises(ValueError, match=expected):
            configure_conversations(api, allowance.privacy, binding)
        assert provider.calls == 0 and not json.loads(path.read_text())["calls"]
    finally:
        allowance._writer_lease.close()
