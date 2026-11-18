"""Exact-record metadata correction, unchanged raw semantic/privacy request."""

import copy
import hashlib
import json
from dataclasses import replace

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.agents.research.models import ResearchHistoryItem, WorldResearchSynthesis
from pib.application.task_privacy_outputs import research_output_document
from pib.core.research import ResearchPublication
from pib.core.research_review import ResearchReviewResponse
from pib.memory.task_privacy import TaskPrivacyBuilder
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data
from pib.memory.user_knowledge import KnowledgeDenied
from pib.runtime.policy import fingerprint
from tests.presentation_support import OWNER, run
from tests.unit.test_local_privacy_policy import Provider
from tests.unit.test_research_agent import context
from tests.unit.test_research_contracts import fixture_objects


def collision():
    for index in range(100000):
        value = "res_" + hashlib.sha256(f"metadata-regression:{index}".encode()).hexdigest()[:32]
        if contains_obvious_secret_or_payment_data(value):
            return value
    raise AssertionError("Synthetic identifier collision not found")


def publication(output_type=ResearchPublication, run_ref=None):
    observation, assessment, outcome, briefing = fixture_objects()
    data = output_type(outcome=outcome, briefing=briefing, assessments=(assessment,)).model_dump(
        mode="json"
    )
    run_ref = run_ref or collision()
    data["outcome"]["run_ref"] = data["briefing"]["run_ref"] = run_ref
    selected = context(observations=(observation,)).model_copy(
        update={
            "run_ref": run_ref,
            "intent": context().intent.model_copy(
                update={"canonical_ref": outcome.intent.canonical_ref}
            ),
        }
    )
    return data, selected


@pytest.mark.parametrize("output_type", [ResearchPublication, WorldResearchSynthesis])
def test_admitted_metadata_collision_preserves_raw_review_and_does_not_pollute_raw_cache(
    output_type,
):
    data, selected = publication(output_type)
    original = copy.deepcopy(data)
    text = json.dumps(data)
    assert contains_obvious_secret_or_payment_data(text)
    document = research_output_document(output_type, data, selected, preserve_original=True)
    model = Provider()
    policy = LocalKnowledgePrivacy(model)

    async def exercise():
        assert not await policy.permit_task_output(OWNER, text)
        assert not model.requests
        assert await policy.permit_task_output(OWNER, text, document=document)
        assert await policy.permit_task_output(OWNER, text, document=document)
        assert len(model.requests) == 1
        assert json.loads(model.requests[0].input_json)["text"] == text
        assert not await policy.permit_task_output(OWNER, text)
        # Removing attestations cannot inherit a cached metadata-aware PERMIT.
        builder = TaskPrivacyBuilder()
        builder.add("MODEL_OUTPUT", data)
        unbound = builder.build("TASK_RESPONSE", fingerprint(data))
        assert not await policy.permit_task_output(OWNER, text, document=unbound)

    run(exercise())
    assert data == original


def test_projection_changes_no_semantic_request_bytes_or_operation_identity():
    data, selected = publication(run_ref="res_" + "a" * 32)
    text = json.dumps(data)
    document = research_output_document(ResearchPublication, data, selected, preserve_original=True)
    legacy, projected = Provider(), Provider()
    assert run(LocalKnowledgePrivacy(legacy).permit_task_output(OWNER, text))
    assert run(LocalKnowledgePrivacy(projected).permit_task_output(OWNER, text, document=document))
    assert legacy.requests[0].model_dump_json() == projected.requests[0].model_dump_json()


@pytest.mark.parametrize(
    "unsafe",
    [
        "4111 1111 1111 1111",
        "password=synthetic-secret",
        "-----BEGIN PRIVATE KEY-----",
        "https://example.test/?card=4111111111111111",
        pytest.param(collision(), id="opaque-reference-in-prose"),
    ],
)
def test_metadata_never_exempts_unsafe_nested_narrative(unsafe):
    data, selected = publication()
    data["briefing"]["findings"][0]["text"] = unsafe
    document = research_output_document(ResearchPublication, data, selected, preserve_original=True)
    model = Provider()
    assert not run(
        LocalKnowledgePrivacy(model).permit_task_output(OWNER, json.dumps(data), document=document)
    )
    assert not model.requests


def test_model_generated_reference_and_foreign_run_are_not_attested():
    data, selected = publication()
    forged = copy.deepcopy(data)
    forged["outcome"]["run_ref"] = "res_" + "b" * 32
    with pytest.raises(ValueError, match="outside admitted resources"):
        research_output_document(ResearchPublication, forged, selected, preserve_original=True)
    data["outcome"]["findings"][0]["finding_ref"] = "finding:" + collision()
    document = research_output_document(ResearchPublication, data, selected, preserve_original=True)
    assert document.technical_denied()


def test_stale_projection_and_semantic_privacy_veto_remain_denied():
    data, selected = publication()
    document = research_output_document(ResearchPublication, data, selected, preserve_original=True)
    text = json.dumps(data)
    provider = Provider()
    policy = LocalKnowledgePrivacy(provider)
    for invalid in (
        replace(document, source_fingerprint="0" * 64),
        replace(document, purpose="FOCUSED_CONTEXT"),
        replace(document, version="forged"),
    ):
        with pytest.raises(KnowledgeDenied, match="differs from original"):
            run(policy.permit_task_output(OWNER, text, document=invalid))
    assert not provider.requests
    veto = Provider({"decision": "DENY", "minimized_excerpt": ""})
    assert not run(LocalKnowledgePrivacy(veto).permit_task_output(OWNER, text, document=document))
    assert len(veto.requests) == 1


def test_only_exact_admitted_checkpoint_references_are_structural():
    action_ref = collision() + ":research-action:2"
    selected = context().model_copy(
        update={
            "history": (
                ResearchHistoryItem(action_ref=action_ref, action="inspect", summary="Synthetic"),
            )
        }
    )
    body = {
        "verdict": "ACCEPT",
        "summary": "Synthetic review",
        "checkpoints": [
            {"action_ref": action_ref, "assessment": "SATISFACTORY", "summary": "Synthetic"}
        ],
    }
    document = research_output_document(
        ResearchReviewResponse, body, selected, preserve_original=True
    )
    assert not document.technical_denied()
    assert run(
        LocalKnowledgePrivacy(Provider()).permit_task_output(
            OWNER, json.dumps(body), document=document
        )
    )
    body["checkpoints"][0]["action_ref"] = "another-task:" + action_ref
    with pytest.raises(ValueError, match="outside admitted resources"):
        research_output_document(ResearchReviewResponse, body, selected, preserve_original=True)


@pytest.mark.parametrize("unsafe", ["4111111111111111", "password=synthetic-secret"])
def test_even_a_resolved_record_cannot_attest_a_card_or_credential(unsafe):
    body, selected = publication(run_ref=unsafe)
    with pytest.raises(ValueError, match="unsafe structural identity"):
        research_output_document(ResearchPublication, body, selected, preserve_original=True)
