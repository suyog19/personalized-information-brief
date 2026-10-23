"""Specific bounded-readiness corrections; synthetic decisions are not calibration."""

import asyncio
import json
import logging

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.agents.conversation.semantic import understanding_request
from pib.core.conversation import ConversationProposal
from pib.core.conversation_context import canonical_conversation_view
from pib.core.errors import PortError
from pib.identity.models import Principal
from pib.memory.research_privacy import contains_research_secret_or_payment_data
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.runtime.policy import fingerprint
from tests.presentation_support import canonical
from tests.unit.test_conversation import context_fixture
from tests.unit.test_conversation_budget import Output, request, setup
from tests.unit.test_local_privacy_policy import Provider


def test_purpose_view_preserves_meaning_and_full_authority_without_account_metadata():
    intent = canonical()
    original = intent.model_dump_json()
    view = canonical_conversation_view(intent)
    assert view["semantic_payload"] == intent.semantic_payload.model_dump(mode="json")
    assert view["authority_fingerprint"] == fingerprint(intent.model_dump(mode="json"))
    assert (
        view["canonical_ref"] == intent.canonical_ref
        and view["canonical_version"] == intent.version
    )
    assert not {"committed_by", "conversation_id", "operation_ref"} & view.keys()
    assert intent.model_dump_json() == original


def test_exact_understanding_renderer_communicates_two_outcomes_without_trimming():
    _, context = context_fixture()
    command = understanding_request(
        "Explain and investigate",
        context,
        operation_ref="offline",
        max_outcomes=2,
        max_handoffs=1,
        max_output_tokens=2048,
    )
    assert command.prompt_version == "conversation-understanding-v0.3"
    assert json.loads(command.input_json)["funded_availability"] == {
        "max_outcomes": 2,
        "max_handoffs": 1,
    }
    assert ConversationProposal.model_fields["outcomes"].metadata  # generic plural schema retained


def test_unpaid_bounds_preflight_does_not_reserve_or_dispatch(tmp_path):
    finance, model, provider, _, path = setup(tmp_path)
    before = path.read_bytes()
    try:
        model.preflight_bounds(request(), Output)
        with pytest.raises(PortError, match="CONVERSATION_CALL_BOUND"):
            model.preflight_bounds(request().model_copy(update={"input_json": "x" * 16000}), Output)
        assert provider.calls == 0 and path.read_bytes() == before
    finally:
        finance._writer_lease.close()


@pytest.mark.parametrize(
    "decision,code",
    [
        ("PERMIT", "TASK_PRIVACY_MODEL_PERMIT"),
        ("DENY", "TASK_PRIVACY_MODEL_DENY_UNEXPLAINED"),
    ],
)
def test_content_free_diagnostics_preserve_closed_privacy_contract(caplog, decision, code):
    caplog.set_level(logging.INFO, logger="pib.adapters.model.local_knowledge_privacy")
    model = Provider({"decision": decision, "minimized_excerpt": ""})
    text = "An authorized public measurement, not a personal narrative."
    result = asyncio.run(
        LocalKnowledgePrivacy(model).permit_task_output(Principal(user_id="offline-owner"), text)
    )
    assert result is (decision == "PERMIT")
    record = caplog.records[-1]
    assert record.privacy_reason_code == code and len(record.privacy_operation_hash) == 64
    assert record.privacy_operation_hash == fingerprint(model.requests[0].operation_ref)
    assert code in record.getMessage()
    assert text not in caplog.text and "offline-owner" not in caplog.text


def test_technical_denial_logs_only_safe_code_and_no_provider_call(caplog):
    caplog.set_level(logging.INFO, logger="pib.adapters.model.local_knowledge_privacy")
    model = Provider()
    assert not asyncio.run(
        LocalKnowledgePrivacy(model).permit_task_output(
            Principal(user_id="offline-owner"), "password=fixture-not-a-credential"
        )
    )
    assert not model.requests
    assert caplog.records[-1].privacy_reason_code == "TASK_PRIVACY_TECHNICAL_DENIED"
    assert "fixture-not-a-credential" not in caplog.text


def test_documented_blocker_unstructured_task_guard_confuses_issued_hex_refs_with_cards():
    # An ordinary SHA-shaped reference can contain a Luhn-valid digit run. This
    # is a diagnostic reproduction, NOT desired readiness or an exemption from
    # the payment guard. Keep the production deny; do not tune generated IDs.
    value = {"origin_refs": ["a" * 16 + "4111111111111111" + "b" * 16]}
    assert not contains_research_secret_or_payment_data(value)
    text = json.dumps(value)
    assert contains_obvious_secret_or_payment_data(text)
    model = Provider()
    assert not asyncio.run(
        LocalKnowledgePrivacy(model).permit_task_output(Principal(user_id="offline-owner"), text)
    )
    assert not model.requests


@pytest.mark.parametrize("mode", ["large", "secret", "narrative", "package", "wire"])
def test_structured_evidence_bound_preserves_full_content_and_smaller_narrative_limits(
    tmp_path, mode
):
    from pydantic import ValidationError

    from pib.agents.conversation.semantic import SelectedContext
    from pib.memory.task_privacy import TaskPrivacyBuilder

    _, original = context_fixture()
    text = json.dumps(
        {
            "observation": {"excerpt": "Evidence passage. " * (3500 if mode == "wire" else 600)},
            "attribution": {"notice": "Required rights notice"},
        },
        ensure_ascii=False,
    )
    if mode == "secret":
        text = json.dumps(
            {"observation": {"excerpt": "Evidence passage. " * 600 + " password=fixture-secret"}}
        )
    if mode == "package":
        text = "\U0001f600" * 33000
    content = {**original.content, "support": text}
    entry = original.manifest.entries[0].model_copy(
        update={
            "content_sha256": fingerprint(text),
            "information_class": "USER_EXPRESSION" if mode == "narrative" else "RESEARCH_EVIDENCE",
        }
    )
    manifest = original.manifest.model_copy(
        update={"entries": (entry, *original.manifest.entries[1:])}
    )
    if mode in {"narrative", "package"}:
        with pytest.raises((ValueError, ValidationError)):
            SelectedContext(manifest=manifest, content=content)
        return
    selected = SelectedContext(manifest=manifest, content=content)
    builder = TaskPrivacyBuilder()
    builder.add("RESEARCH_EVIDENCE", json.loads(text))
    selected._privacy_document = builder.build(
        "CONVERSATION_CONTEXT", fingerprint(selected.model_dump(mode="json"))
    )
    if mode == "secret":
        with pytest.raises(ValueError, match="technical privacy"):
            understanding_request("Explain", selected, operation_ref="offline")
        return
    command = understanding_request(
        "Explain", selected, operation_ref="offline", max_output_tokens=2048
    )
    assert json.loads(command.input_json)["authorized_context"]["content"]["support"] == text
    if mode == "wire":
        finance, budget, provider, _, path = setup(tmp_path)
        before = path.read_bytes()
        try:
            with pytest.raises(PortError, match="CONVERSATION_CALL_BOUND"):
                budget.preflight_bounds(command, ConversationProposal)
            assert path.read_bytes() == before and provider.calls == 0
        finally:
            finance._writer_lease.close()
