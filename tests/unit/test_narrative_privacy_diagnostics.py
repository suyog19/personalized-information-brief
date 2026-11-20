"""Unpaid plumbing evidence; scripted verdicts do not prove semantic privacy quality."""

import asyncio
import json

import pytest

from pib.adapters.model.local_acceptance_budget import LocalAcceptanceBudget
from pib.adapters.model.local_knowledge_privacy import (
    INSTRUCTIONS,
    NARRATIVE_POLICY_VERSION,
    LocalKnowledgePrivacy,
    NarrativePrivacyDecision,
    PrivacyDecision,
)
from pib.identity.models import Principal
from pib.memory.user_knowledge import KnowledgeDenied
from pib.model.capacity import operation_role
from pib.model.models import ModelResponse, ModelUsage
from pib.observability.models import TelemetryEvent


class Audit:
    def __init__(self):
        self.events = []

    def emit(self, event):
        self.events.append(event)


class Provider:
    def __init__(self, decision="PERMIT", reason="PERMITTED"):
        self.output = {"decision": decision, "reason": reason, "minimized_excerpt": ""}
        self.requests = []

    async def generate(self, request, output_type):
        self.requests.append((request, output_type))
        return ModelResponse(
            output=self.output,
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=10),
        )


@pytest.mark.parametrize(
    ("text", "decision", "reason"),
    [
        ("I prefer practical engineering explanations.", "PERMIT", "PERMITTED"),
        ("A colleague's private information.", "DENY", "THIRD_PARTY_PRIVATE"),
        ("A private sensitive disclosure.", "DENY", "PRIVATE_SENSITIVE"),
        ("An ambiguous disclosure.", "DENY", "UNCERTAIN"),
    ],
)
def test_reasoned_review_preserves_whole_input_and_only_audits_fixed_control_metadata(
    text, decision, reason
):
    async def exercise():
        model, audit = Provider(decision, reason), Audit()
        policy = LocalKnowledgePrivacy(model, narrative_telemetry=audit)
        owner = Principal(user_id="private-owner-identity")
        assert await policy.permit_narrative(owner, text) == (decision == "PERMIT")
        request, schema = model.requests[0]
        assert json.loads(request.input_json) == {"mode": "NARRATIVE", "text": text}
        assert request.instructions.startswith(INSTRUCTIONS)
        assert request.prompt_version == NARRATIVE_POLICY_VERSION
        assert schema is NarrativePrivacyDecision
        assert operation_role(schema) == "privacy"
        assert audit.events[0].attributes["outcome"] == decision
        assert audit.events[0].attributes["reason"] == reason
        serialized = audit.events[0].model_dump_json()
        assert text not in serialized and owner.user_id not in serialized
        # Same instance caches the verdict, without an extra provider call.
        assert await policy.permit_narrative(owner, text) == (decision == "PERMIT")
        assert len(model.requests) == 1

    asyncio.run(exercise())


@pytest.mark.parametrize(
    "output",
    [
        {"decision": "PERMIT", "reason": "PRIVATE_SENSITIVE", "minimized_excerpt": ""},
        {"decision": "DENY", "reason": "PERMITTED", "minimized_excerpt": ""},
        {"decision": "DENY", "reason": "secret rejected prose", "minimized_excerpt": ""},
        {"decision": "PERMIT", "minimized_excerpt": ""},
        {"decision": "PERMIT", "reason": "PERMITTED", "minimized_excerpt": "rewrite"},
    ],
)
def test_invalid_reason_or_rewrite_fails_closed_without_logging_response(output):
    async def exercise():
        model, audit = Provider(), Audit()
        model.output = output
        policy = LocalKnowledgePrivacy(model, narrative_telemetry=audit)
        with pytest.raises(KnowledgeDenied):
            await policy.permit_narrative(Principal(user_id="owner"), "Original statement.")
        assert not policy._narrative_decisions
        assert audit.events[-1].attributes["outcome"] == "UNAVAILABLE"
        assert audit.events[-1].attributes["reason"] == "INVALID_DECISION"
        assert "secret rejected prose" not in audit.events[-1].model_dump_json()

    asyncio.run(exercise())


def test_technical_secret_denial_never_reaches_provider():
    model, audit = Provider(), Audit()
    policy = LocalKnowledgePrivacy(model, narrative_telemetry=audit)
    assert not asyncio.run(policy.permit_narrative(Principal(user_id="owner"), "password=secret"))
    assert not model.requests
    assert audit.events[0].attributes["reason"] == "SECRET_OR_PAYMENT"
    assert "password" not in audit.events[0].model_dump_json()


def test_legacy_paid_review_identity_still_blocks_redispatch_after_version_change(tmp_path):
    async def exercise():
        path = tmp_path / "ledger.json"
        path.write_text(
            json.dumps(
                {
                    "approval_ref": "fixture",
                    "max_calls": 10,
                    "max_usd": 1,
                    "single_attempt_per_operation": True,
                    "calls": [],
                }
            )
        )
        provider = Provider()
        provider.output = {"decision": "DENY", "minimized_excerpt": ""}
        budget = LocalAcceptanceBudget(provider, path, 2e-6, 1e-5)
        owner = Principal(user_id="owner")
        assert not await LocalKnowledgePrivacy(budget).permit_narrative(owner, "Retained input.")
        frozen = path.read_bytes()
        audit = Audit()
        diagnostic = LocalKnowledgePrivacy(budget, narrative_telemetry=audit)
        with pytest.raises(KnowledgeDenied):
            await diagnostic.permit_narrative(owner, "Retained input.")
        assert len(provider.requests) == 1 and path.read_bytes() == frozen
        assert audit.events[-1].attributes["reason"] == "PRIOR_REVIEW_NO_REPLAY"
        assert audit.events[-1].attributes["outcome"] == "UNAVAILABLE"
        provider.output = {"decision": "PERMIT", "reason": "PERMITTED", "minimized_excerpt": ""}
        assert await diagnostic.permit_narrative(owner, "I prefer technical explanations.")
        assert len(provider.requests) == 2
        assert provider.requests[-1][0].prompt_version == NARRATIVE_POLICY_VERSION
        # Restart does not turn an audit event or completed charge into PERMIT.
        with pytest.raises(KnowledgeDenied):
            await LocalKnowledgePrivacy(budget, narrative_telemetry=Audit()).permit_narrative(
                owner, "I prefer technical explanations."
            )
        assert len(provider.requests) == 2

    asyncio.run(exercise())


def test_owner_cache_isolation_and_legacy_schema_remain_separate():
    async def exercise():
        model, audit = Provider(), Audit()
        policy = LocalKnowledgePrivacy(model, narrative_telemetry=audit)
        for user in ["a", "b"]:
            assert await policy.permit_narrative(Principal(user_id=user), "I prefer detail.")
        assert len(model.requests) == 2
        assert len({e.attributes["operation_hash"] for e in audit.events}) == 2
        assert set(PrivacyDecision.model_fields) == {"decision", "minimized_excerpt"}

    asyncio.run(exercise())


def test_audit_failure_does_not_authorize_or_repeat_model_call():
    class BrokenAudit:
        def emit(self, event: TelemetryEvent):
            raise RuntimeError("fixture storage unavailable")

    async def exercise():
        provider = Provider()
        policy = LocalKnowledgePrivacy(provider, narrative_telemetry=BrokenAudit())
        with pytest.raises(RuntimeError):
            await policy.permit_narrative(Principal(user_id="owner"), "I prefer detail.")
        assert not policy._narrative_decisions and len(provider.requests) == 1

    asyncio.run(exercise())


@pytest.mark.parametrize("flag", [False, None])
def test_dispatch_rechecks_required_single_attempt_guard(tmp_path, flag):
    async def exercise():
        path = tmp_path / "ledger.json"
        ledger = {
            "approval_ref": "fixture",
            "max_calls": 5,
            "max_usd": 1,
            "single_attempt_per_operation": True,
            "calls": [],
        }
        path.write_text(json.dumps(ledger))
        provider = Provider()
        budget = LocalAcceptanceBudget(provider, path, 2e-6, 1e-5)
        policy = LocalKnowledgePrivacy(budget, narrative_telemetry=Audit())
        ledger["single_attempt_per_operation"] = flag
        path.write_text(json.dumps(ledger))
        with pytest.raises(KnowledgeDenied):
            await policy.permit_narrative(Principal(user_id="fixture"), "I prefer detail.")
        assert not provider.requests and json.loads(path.read_text())["calls"] == []

    asyncio.run(exercise())
