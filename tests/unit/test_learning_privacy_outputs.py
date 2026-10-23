"""Opaque-reference collisions do not exempt narrative or unadmitted metadata."""

import asyncio
import json
from copy import deepcopy
from dataclasses import replace

import pytest

from pib.adapters.model.local_knowledge_privacy import LocalKnowledgePrivacy
from pib.agents.knowledge_learning.agent import prepare_request
from pib.agents.knowledge_learning.models import LearningResponse
from pib.application.learning_privacy_outputs import learning_output_privacy_text
from pib.core.feedback import FeedbackReview
from pib.identity.models import Principal
from pib.memory.technical_privacy import contains_obvious_secret_or_payment_data as denied
from pib.memory.user_knowledge import Narrative
from tests.unit.test_knowledge_learning_agent import output, signal
from tests.unit.test_local_privacy_policy import Provider

HASH = "a4222222222222b" + "a" * 49
REF = "feedback-learning:" + HASH
NARRATIVE_REF = "knowledge:" + HASH[:32]


def project(value, context=None, output_type=LearningResponse, digest=HASH):
    context = context or replace(signal(), evidence_refs=(REF,))
    request = prepare_request(context, 2500)
    if output_type is FeedbackReview:
        request = request.model_copy(
            update={"input_json": json.dumps({"input_fingerprint": digest})}
        )
    return learning_output_privacy_text(request, value, output_type, context)


def proposal():
    value = output()
    value["changes"][0]["supporting_evidence_refs"] = [REF]
    value["changes"][0]["proposed_narratives"][0]["evidence_refs"] = [REF]
    return value


def test_exact_admitted_references_are_aliased_only_in_privacy_view():
    value = proposal()
    original = deepcopy(value)
    assert denied(json.dumps(value))
    projected = project(value)
    assert not denied(projected)
    assert "verified_reference" in projected
    assert "Qualified synthetic context" in projected
    assert value == original


@pytest.mark.parametrize("field", ["prose", "applicability"])
@pytest.mark.parametrize("unsafe", [REF, "Card 4111 1111 1111 1111", "password=private"])
def test_narrative_is_always_scanned_even_when_it_equals_an_admitted_reference(field, unsafe):
    value = proposal()
    value["changes"][0]["proposed_narratives"][0][field] = unsafe
    assert denied(project(value))


def test_unknown_evidence_and_unrelated_dependencies_remain_strict():
    value = proposal()
    context = replace(
        signal(), current_narratives=(Narrative(NARRATIVE_REF, 1, "A", evidence_refs=(REF,)),)
    )
    assert denied(project(value, context))
    value["changes"][0]["supporting_evidence_refs"] = ["e"]
    assert denied(project(value, context))  # Not an affected narrative's dependency.
    value["changes"][0]["affected_refs"] = [{"id": NARRATIVE_REF, "version": 1}]
    assert not denied(project(value, context))
    value["changes"][0]["affected_refs"][0]["version"] = 2
    assert denied(project(value, context))


def test_affected_identity_requires_exact_current_version():
    value = proposal()
    value["changes"][0]["affected_refs"] = [{"id": NARRATIVE_REF, "version": 1}]
    context = replace(
        signal(), evidence_refs=(REF,), current_narratives=(Narrative(NARRATIVE_REF, 1, "A"),)
    )
    assert not denied(project(value, context))
    value["changes"][0]["affected_refs"][0]["version"] = 2
    assert denied(project(value, context))


def test_review_digest_requires_exact_software_request_and_objections_remain_scanned():
    value = {"verdict": "ACCEPT", "input_fingerprint": HASH, "objections": []}
    assert not denied(project(value, output_type=FeedbackReview))
    assert denied(project(value, output_type=FeedbackReview, digest="b" * 64))
    value["objections"] = [
        {"severity": "MATERIAL", "explanation": "Unsupported", "basis_refs": [REF]}
    ]
    assert not denied(project(value, output_type=FeedbackReview))
    value["objections"][0]["explanation"] = REF
    assert denied(project(value, output_type=FeedbackReview))
    value["objections"][0]["explanation"] = "Unsupported"
    assert denied(project(value, context=signal(), output_type=FeedbackReview))
    assert not FeedbackReview.model_validate(value).accepted(HASH, {REF})


@pytest.mark.parametrize("unsafe", ["4111 1111 1111 1111", "password=private"])
def test_even_admitted_structural_slots_never_exempt_literal_cards_or_credentials(unsafe):
    value = proposal()
    value["changes"][0]["supporting_evidence_refs"] = [unsafe]
    assert denied(
        project(
            value, replace(signal(), evidence_refs=(unsafe, REF), sanitized_excerpts=("One", "Two"))
        )
    )


@pytest.mark.parametrize(
    "unexpected",
    [
        REF[:-1],
        REF + "a",
        "prefix " + REF,
        REF + " private medical detail",
        "unknown:" + HASH,
        "https://example.test/" + REF,
        "api_key=sk-proj-synthetic",
        "knowledge:" + HASH,
        "learning-source:" + HASH.upper(),
    ],
)
def test_even_exact_members_with_unrecognized_formats_remain_unaliased(unexpected):
    value = proposal()
    value["changes"][0]["supporting_evidence_refs"] = [unexpected]
    context = replace(signal(), evidence_refs=(unexpected, REF), sanitized_excerpts=("One", "Two"))
    projected = project(value, context)
    assert unexpected in projected
    if denied(unexpected):
        assert denied(projected)


def test_recognized_but_unadmitted_reference_remains_strict():
    assert denied(project(proposal(), signal()))


def test_sensitive_reference_shaped_text_is_not_hidden_from_semantic_review():
    sensitive = "feedback-learning:" + "a" * 64 + " I have a private medical diagnosis"
    value = proposal()
    value["changes"][0]["supporting_evidence_refs"] = [sensitive]
    context = replace(signal(), evidence_refs=(sensitive, REF), sanitized_excerpts=("One", "Two"))
    text = project(value, context)
    assert sensitive in text
    model = Provider({"decision": "DENY", "minimized_excerpt": ""})
    assert not asyncio.run(
        LocalKnowledgePrivacy(model).permit_narrative(Principal(user_id="a"), text)
    )
    assert sensitive in json.loads(model.requests[0].input_json)["text"]


@pytest.mark.parametrize(
    "unsafe",
    [
        "api_key=sk-proj-synthetic-value",
        "access_token=synthetic",
        "password=private",
        "4111 1111 1111 1111",
    ],
)
def test_secrets_embedded_in_reference_like_fields_are_detected(unsafe):
    candidate = REF + ":" + unsafe
    value = proposal()
    value["changes"][0]["supporting_evidence_refs"] = [candidate]
    context = replace(signal(), evidence_refs=(candidate, REF), sanitized_excerpts=("One", "Two"))
    assert denied(project(value, context))


def test_wrong_format_current_narrative_is_not_hidden():
    unexpected = "unknown:" + HASH
    value = proposal()
    value["changes"][0]["affected_refs"] = [{"id": unexpected, "version": 1}]
    context = replace(
        signal(), evidence_refs=(REF,), current_narratives=(Narrative(unexpected, 1, "A"),)
    )
    assert denied(project(value, context))


@pytest.mark.parametrize(
    "unexpected", [REF[:-1], REF + "a", "unknown:" + HASH, REF + " private detail"]
)
def test_unrecognized_current_and_reviewer_reference_members_remain_unaliased(unexpected):
    context = replace(
        signal(), evidence_refs=(REF,), current_narratives=(Narrative(unexpected, 1, "A"),)
    )
    value = proposal()
    value["changes"][0]["affected_refs"] = [{"id": unexpected, "version": 1}]
    assert unexpected in project(value, context)
    review = {
        "verdict": "REJECT",
        "input_fingerprint": HASH,
        "objections": [
            {"severity": "MATERIAL", "explanation": "Unsupported", "basis_refs": [unexpected]}
        ],
    }
    assert unexpected in project(review, context, FeedbackReview)


def test_learning_source_format_also_requires_exact_admitted_membership():
    ref = "learning-source:" + HASH
    value = proposal()
    value["changes"][0]["supporting_evidence_refs"] = [ref]
    context = replace(signal(), evidence_refs=(ref, REF), sanitized_excerpts=("One", "Two"))
    assert not denied(project(value, context))
    assert denied(project(value))
