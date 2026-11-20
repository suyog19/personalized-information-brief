"""Synthetic reference integrity and replay evidence; no live semantic acceptance."""

import json
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from jsonschema import Draft202012Validator
from pydantic import TypeAdapter, ValidationError

from pib.adapters.model.anthropic_schema import AnthropicSchema
from pib.agents.research.agent import ResearchReviewer, with_delivery_instructions
from pib.agents.research.models import ResearchHistoryItem, ResearchInput
from pib.agents.research.review_references import constrain_checkpoint_references
from pib.bootstrap.durable_runtime import deployed_versions
from pib.core.research_review import (
    ResearchReviewResponse,
    SufficiencyResearchReviewResponse,
    SufficiencyWorldReviewResponse,
    SufficiencyWorldReviewResponseV06,
    WorldResearchReviewResponse,
    WorldResearchReviewResponseV06,
)
from pib.identity.models import Principal
from pib.model.models import ModelResponse, ModelUsage
from pib.model.schema import schema_hash, structured_schema
from pib.model.wire_schema import accounting_schema_bytes
from pib.runtime.model import DurableModelGateway
from tests.integration.test_openai_adapter import make_adapter, request, response_body
from tests.presentation_support import run
from tests.unit.test_anthropic_model import adapter, payload, transport
from tests.unit.test_guarded_model_accounting import Operations
from tests.unit.test_research_agent import Model
from tests.unit.test_research_audit_repair import case
from tests.unit.test_research_review import proposal_fixture

VARIANTS = (
    ResearchReviewResponse,
    WorldResearchReviewResponse,
    WorldResearchReviewResponseV06,
    SufficiencyResearchReviewResponse,
    SufficiencyWorldReviewResponse,
    SufficiencyWorldReviewResponseV06,
)


def checkpoint(ref="action:one", assessment="CONCERN"):
    return {"action_ref": ref, "assessment": assessment, "summary": "Synthetic concern"}


def history():
    return (
        ResearchHistoryItem(action_ref="action:one", action="inspect", summary="Inspected source"),
        ResearchHistoryItem(action_ref="action:two", action="search", summary="Discovered source"),
    )


@pytest.mark.parametrize("base", VARIANTS)
def test_every_variant_preserves_fields_and_accepts_subsets_duplicates_and_negative_judgments(base):
    constrained = constrain_checkpoint_references(base, ("action:two", "action:one"))
    assert issubclass(constrained, base)
    assert set(constrained.model_fields) == set(base.model_fields)
    for name, field in base.model_fields.items():
        if name != "checkpoints":
            assert constrained.model_fields[name].asdict() == field.asdict()
    checkpoints = TypeAdapter(constrained.model_fields["checkpoints"].annotation)
    for assessment in ("SATISFACTORY", "CONCERN", "UNASSESSABLE"):
        value = checkpoint(assessment=assessment)
        assert len(checkpoints.validate_python([value, value])) == 2
    assert checkpoints.validate_python([]) == ()
    with pytest.raises(ValidationError):
        checkpoints.validate_python([checkpoint("action:ones")])


@pytest.mark.parametrize("refs", [(), ("action:one",), ("action:two", "action:one")])
def test_wire_schemas_retain_offered_identities_and_empty_history_is_locally_closed(refs):
    output_type = constrain_checkpoint_references(ResearchReviewResponse, refs)
    domain = structured_schema(output_type)
    wire = AnthropicSchema(domain).wire
    body = ResearchReviewResponse(verdict="REJECT", summary="Independent rejection").model_dump(
        mode="json"
    )
    for schema in (domain, wire):
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(body)
        if refs:
            body["checkpoints"] = [checkpoint(refs[0])]
            Draft202012Validator(schema).validate(body)
            body["checkpoints"] = [checkpoint("foreign:reference")]
            assert not Draft202012Validator(schema).is_valid(body)
            body["checkpoints"] = []
    if not refs:
        assert domain["properties"]["checkpoints"]["maxItems"] == 0
        # The existing Anthropic projector strips length bounds, preserving them
        # as instructions. Local validation and the subset guard stay authoritative.
        assert "maxItems" not in wire["properties"]["checkpoints"]
        with pytest.raises(ValidationError):
            output_type.model_validate({**body, "checkpoints": [checkpoint()]})


def test_schema_identity_is_stable_bounded_and_accounts_for_the_entire_reference_set():
    a = constrain_checkpoint_references(ResearchReviewResponse, ("action:two", "action:one"))
    b = constrain_checkpoint_references(
        ResearchReviewResponse, ("action:one", "action:two", "action:one")
    )
    c = constrain_checkpoint_references(ResearchReviewResponse, ("action:one", "action:other"))
    assert structured_schema(a) == structured_schema(b)
    assert schema_hash(a) == schema_hash(b) != schema_hash(c)
    assert accounting_schema_bytes(a) >= len(json.dumps(structured_schema(a)).encode())
    bounded = constrain_checkpoint_references(
        ResearchReviewResponse, tuple(f"action:{i}" for i in range(40))
    )
    assert structured_schema(bounded)["properties"]["checkpoints"]["maxItems"] == 40
    with pytest.raises(ValueError, match="exceeds bounds"):
        constrain_checkpoint_references(ResearchReviewResponse, ("action:one",) * 41)


@pytest.mark.parametrize("enabled", [False, True])
def test_reviewer_preserves_legacy_schema_and_rejects_foreign_reference_without_a_repair_call(
    enabled,
):
    intent, proposal, sources, bad, _ = case()
    bad["checkpoints"] = [checkpoint("action:ones")]
    model = Model(bad)
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        observations=sources,
        history=history(),
        remaining_actions=0,
        observed_at=proposal.outcome.evaluated_at,
    )
    # Keep legacy audit repair disabled here: its previous behavior is unchanged.
    with pytest.raises(ValueError):
        run(
            ResearchReviewer(
                model=model,
                sufficiency_review=True,
                audit_repair=enabled,
                checkpoint_references=enabled,
            ).review(
                intent,
                proposal,
                sources,
                operation_ref="review:checkpoint",
                assessed_at=proposal.outcome.evaluated_at,
                history=history(),
                investigation=context,
            )
        )
    assert len(model.calls) == 1
    sent, response_type = model.calls[0]
    assert (response_type is SufficiencyResearchReviewResponse) == (not enabled)
    assert ("-checkpoint-references-v0.1" in sent.prompt_version) == enabled
    assert ("-checkpoint-references-v0.1" in sent.output_schema_version) == enabled


def test_new_reference_constraint_does_not_weaken_rejection_or_critical_issues():
    intent, proposal, sources = proposal_fixture()
    model = Model(
        {
            "verdict": "REJECT",
            "summary": "Independent objection",
            "checkpoints": [checkpoint()],
            "issues": [{"severity": "CRITICAL", "category": "support", "summary": "Unsupported"}],
        }
    )
    review = run(
        ResearchReviewer(model=model, checkpoint_references=True).review(
            intent,
            proposal,
            sources,
            operation_ref="review:negative",
            assessed_at=proposal.outcome.evaluated_at,
            history=history(),
        )
    )
    assert review.publication_disposition == "WITHHELD"
    assert review.verdict == "REJECT" and review.issues[0].severity == "CRITICAL"


@pytest.mark.parametrize("foreign", [False, True])
def test_existing_audit_repair_reuses_constraint_and_cannot_introduce_a_foreign_checkpoint(foreign):
    intent, proposal, sources, bad, good = case()
    bad["checkpoints"] = [checkpoint()]
    good["checkpoints"] = [checkpoint("foreign:reference" if foreign else "action:one")]
    model = SimpleNamespace(
        generate=AsyncMock(
            side_effect=[
                ModelResponse(output=value, provider="fixture", model="fixture", usage=ModelUsage())
                for value in (bad, good)
            ]
        )
    )
    context = ResearchInput(
        intent=intent,
        run_ref=proposal.outcome.run_ref,
        observations=sources,
        history=history(),
        remaining_actions=0,
        observed_at=proposal.outcome.evaluated_at,
    )
    invocation = ResearchReviewer(
        model=model,
        sufficiency_review=True,
        audit_repair=True,
        checkpoint_references=True,
    ).review(
        intent,
        proposal,
        sources,
        operation_ref="review:audit",
        assessed_at=proposal.outcome.evaluated_at,
        history=history(),
        investigation=context,
    )
    if foreign:
        with pytest.raises(ValidationError):
            run(invocation)
    else:
        result = run(invocation)
        assert result.verdict == "QUALIFY" and result.publication_disposition == "WITHHELD"
        assert result.caveats == tuple(bad["caveats"])
    before, after = model.generate.call_args_list
    assert before.args[1] is after.args[1]
    assert after.args[0].operation_ref == "review:audit:audit-repair:1"
    assert model.generate.await_count == 2


@pytest.mark.parametrize("provider", ["openai", "anthropic"])
def test_provider_adapter_transmits_exact_enum_once_using_only_mock_transport(
    monkeypatch, provider
):
    output_type = constrain_checkpoint_references(
        ResearchReviewResponse, ("action:two", "action:one")
    )
    body = ResearchReviewResponse(
        verdict="REJECT", summary="Synthetic rejection", checkpoints=[checkpoint()]
    ).model_dump(mode="json")
    if provider == "openai":
        model, calls = make_adapter(
            monkeypatch, lambda _: httpx.Response(200, json=response_body(json.dumps(body)))
        )
    else:
        model = adapter()
        calls = transport(
            monkeypatch,
            httpx.Response(200, json=payload(content=[{"type": "text", "text": json.dumps(body)}])),
        )

    async def scenario():
        try:
            return await model.generate(request(), output_type)
        finally:
            if provider == "openai":
                await model.aclose()

    assert run(scenario()).output == body
    assert len(calls) == 1
    sent = json.loads(calls[0].content)
    schema = (
        sent["text"]["format"]["schema"]
        if provider == "openai"
        else sent["output_config"]["format"]["schema"]
    )
    body["checkpoints"] = [checkpoint("foreign:reference")]
    assert not Draft202012Validator(schema).is_valid(body)


@pytest.mark.parametrize("base", VARIANTS)
def test_quotation_review_name_fits_openai_wire_limit_and_keeps_checkpoints(base):
    checkpoint_type = constrain_checkpoint_references(base, ("action:one",))
    output_type = with_delivery_instructions(checkpoint_type)
    assert re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", output_type.__name__)
    assert issubclass(output_type, checkpoint_type)
    assert "delivery_instructions" in structured_schema(output_type)["required"]


def test_durable_replay_binds_reference_schema_and_never_redispatches_a_retained_response():
    async def scenario():
        repository = Operations()
        provider = SimpleNamespace(
            generate=AsyncMock(
                return_value=ModelResponse(
                    output={
                        "verdict": "REJECT",
                        "summary": "Independent concern",
                        "checkpoints": [],
                    },
                    provider="fixture",
                    model="fixture",
                    usage=ModelUsage(),
                )
            )
        )
        gateway = DurableModelGateway(
            provider=provider,
            repository=repository,
            principal=Principal(user_id="fixture-owner"),
            agent_run_id="fixture-run",
            conversation_id="fixture-conversation",
            versions=deployed_versions("fixture", "fixture"),
            telemetry=SimpleNamespace(emit=lambda event: None),
        )
        a = constrain_checkpoint_references(ResearchReviewResponse, ("action:two", "action:one"))
        b = constrain_checkpoint_references(ResearchReviewResponse, ("action:one", "action:two"))
        c = constrain_checkpoint_references(ResearchReviewResponse, ("action:one", "action:other"))
        await gateway.generate(request(), a)
        original = repository.record.request_fingerprint
        await gateway.generate(request(), b)
        assert repository.record.request_fingerprint == original
        # The fixture repository rejects a changed operation identity at admission.
        with pytest.raises(AssertionError):
            await gateway.generate(request(), c)
        assert provider.generate.await_count == 1

    run(scenario())
