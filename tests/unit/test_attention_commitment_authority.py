"""Unpaid coverage of the commitment authority pin and the exact provider schema."""

import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from pib.adapters.model.anthropic_schema import wire_schema
from pib.agents.research.attention import (
    COMMITMENT_AUTHORITY_GUIDANCE,
    assess_attention,
)
from pib.core.attention import (
    AttentionCommitment,
    AttentionDecision,
    attention_refs,
    validate_attention,
    validate_attention_decision,
)
from pib.model.schema import schema_hash, structured_schema
from tests.unit.test_attention import attention_fixture, proposal_for, review_for
from tests.unit.test_communication_meaning import boundary_case
from tests.unit.test_final_brief import ScriptedModel


class SchemaRecordingModel(ScriptedModel):
    def __init__(self, outputs):
        super().__init__(outputs)
        self.output_types = []

    async def generate(self, request, output_type):
        self.output_types.append(output_type)
        return await super().generate(request, output_type)


def model_run(model, context, **settings):
    return asyncio.run(
        assess_attention(
            model,
            context,
            decision_ref="atd_commitment_authority",
            revalidate=AsyncMock(),
            now=lambda: context.assembled_at,
            **settings,
        )
    )


def commitment_context(context):
    need = context.needs[0]
    commitment = AttentionCommitment(
        commitment_ref="outstanding",
        tracking_ref=need.tracking_ref,
        canonical_ref=need.brief.intent.canonical_ref,
        canonical_version=need.brief.intent.canonical_version,
        edit_token=need.edit_token,
        candidate_ref="prior-candidate",
        decision_ref="prior-decision",
        version=1,
        state="OPEN",
        reconsider_at=context.assembled_at,
        expires_at=context.assembled_at + timedelta(minutes=30),
    )
    return context.model_copy(update={"commitments": (commitment,)})


def replacement(context, candidate):
    return (
        proposal_for(context)
        .commitments[0]
        .model_copy(update={"replacement_candidate_ref": candidate})
    )


@pytest.mark.parametrize(
    "version,settings,legacy_hash",
    [
        ("v0.1", {}, "001c57aa54c92d907de444a55f46a6d667acde46edb20a406bffc970edae9b70"),
        (
            "v0.2",
            {"qualifications": True},
            "4be116c1e2bbe87b6abee833b083d089c6ee8ba1847f553780d62cbd6532c8d8",
        ),
        (
            "v0.3",
            {"qualifications": True, "qualification_partitions": True},
            "9c4d3372fadee43c73980e5a9ef111c46d734e5435377f196ac8cc11a4136b9a",
        ),
        (
            "v0.4",
            {"semantic_meaning": True},
            "163d2a6d6740b389e28df715d888d6007dd549db8d74e04abeb21dd70fa820c1",
        ),
    ],
)
def test_new_provider_schema_narrows_only_the_resolution_action(version, settings, legacy_hash):
    context, _ = attention_fixture()
    for pinned in (False, True):
        model = SchemaRecordingModel([{}])
        # Stop at the first response; the recording port deliberately ignores the schema.
        with pytest.raises(ValidationError):
            model_run(model, context, commitment_authority=pinned, **settings)
        (request,) = model.requests
        (output_type,) = model.output_types
        domain = structured_schema(output_type)
        for schema in (domain, wire_schema(domain)):
            item_ref = schema["properties"]["commitments"]["items"]["$ref"].split("/")[-1]
            action = schema["$defs"][item_ref]["properties"]["action"]
            assert (action.get("const"), action.get("enum")) == (
                ("RECONSIDER", None) if pinned else (None, ["RECONSIDER", "CANCEL", "SUPERSEDE"])
            )
        assert request.output_schema_version == f"attention-{version}" + (
            "-commitment-authority-v0.1" if pinned else ""
        )
        if not pinned:
            assert schema_hash(output_type) == legacy_hash


def test_reconsideration_uses_independent_review_and_original_receipt_format():
    context, proposal, review, _ = boundary_case()
    context = commitment_context(context)
    candidate = next(c for c in proposal.candidates if c.action == "SEND")
    proposal = proposal.model_copy(
        update={"commitments": (replacement(context, candidate.candidate_ref),)}
    )
    review = review.model_copy(update={"checked_refs": tuple(sorted(attention_refs(context)))})
    outputs = [proposal.model_dump(mode="json"), review.model_dump(mode="json")]
    old_model, new_model = SchemaRecordingModel(outputs), SchemaRecordingModel(outputs)
    flags = dict(
        semantic_meaning=True,
        requirement_semantics=True,
        obligation_consistency=True,
        reference_ownership=True,
    )
    old = model_run(old_model, context, **flags)
    new = model_run(new_model, context, commitment_authority=True, **flags)
    assert new.model_dump_json() == old.model_dump_json()
    validate_attention_decision(context, new)
    for prior, current in zip(old_model.requests, new_model.requests, strict=True):
        assert current.input_json == prior.input_json
        assert current.operation_ref == prior.operation_ref
        assert current.instructions == prior.instructions + COMMITMENT_AUTHORITY_GUIDANCE
        assert current.prompt_version == prior.prompt_version + "-commitment-authority-v0.1"
    assert old_model.output_types[1] is new_model.output_types[1]
    assert (
        old_model.requests[1].output_schema_version == new_model.requests[1].output_schema_version
    )


@pytest.mark.parametrize("action", ["CANCEL", "SUPERSEDE"])
def test_nonconforming_transport_is_rejected_and_legacy_reader_preserves_invalid_action(action):
    context, _ = attention_fixture()
    context = commitment_context(context)
    proposal = proposal_for(context)
    proposal = proposal.model_copy(
        update={"commitments": (replacement(context, next(iter(context.candidates))),)}
    )
    review = review_for(context)
    valid = model_run(
        ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")]), context
    )
    # Historical receipt parsing and validation are separate. Retain the original action.
    body = valid.model_dump(mode="json")
    body["proposal"]["commitments"][0]["action"] = action
    historical = AttentionDecision.model_validate(body)
    assert historical.model_dump(mode="json") == body
    with pytest.raises(ValueError, match="cannot cancel or supersede"):
        validate_attention(context, historical.proposal, review, context.assembled_at)

    legacy = ScriptedModel([body["proposal"], body["review"]])
    with pytest.raises(ValueError, match="cannot cancel or supersede"):
        model_run(legacy, context, correction=True)
    assert len(legacy.requests) == 2

    model = ScriptedModel([body["proposal"], body["review"]])
    with pytest.raises(ValidationError, match=r"commitments\.0\.action"):
        model_run(model, context, commitment_authority=True, correction=True)
    assert len(model.requests) == 1


@pytest.mark.parametrize(
    "case,error",
    [
        ("cross-intent", "crosses intent boundary"),
        ("suppressed", "resolved by suppression"),
        ("expired", "lacks a future bound"),
        ("omitted", "reconsideration omitted"),
    ],
)
def test_narrowed_proposal_still_requires_valid_continuity_and_coverage(case, error):
    context, _ = attention_fixture(communication="OPTIONAL", protected_finding_refs=())
    context = commitment_context(context)
    if case == "cross-intent":
        need = context.needs[0]
        unrelated = need.model_copy(
            update={
                "tracking_ref": "other-tracking",
                "brief": need.brief.model_copy(
                    update={
                        "outcome": need.brief.outcome.model_copy(update={"run_ref": "other-run"})
                    }
                ),
            }
        )
        context = context.model_copy(update={"needs": (need, unrelated)})
    candidate = list(context.candidates)[-1]
    resolution = replacement(context, candidate)
    if case == "expired":
        resolution = resolution.model_copy(update={"reconsider_at": context.assembled_at})
    proposal = (
        proposal_for(context, "SUPPRESS", "SILENT")
        if case == "suppressed"
        else proposal_for(context)
    )
    proposal = proposal.model_copy(
        update={"commitments": () if case == "omitted" else (resolution,)}
    )
    model = ScriptedModel(
        [proposal.model_dump(mode="json"), review_for(context).model_dump(mode="json")]
    )
    with pytest.raises(ValueError, match=error):
        model_run(model, context, commitment_authority=True, correction=True)
    assert len(model.requests) == 2
