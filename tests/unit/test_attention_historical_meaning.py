"""History joins are attributed context, not inferred knowledge or current evidence."""

import asyncio
import json
from unittest.mock import AsyncMock

import pytest

from pib.agents.research.attention import HISTORY_GUIDANCE, assess_attention
from pib.application.attention import AttentionIntelligence
from pib.core.attention import AttentionContext, Exposure, candidate_ref
from pib.core.fulfilment import HistoricalResearchContext
from pib.identity.models import Principal
from tests.capability_support import StaticCapabilities
from tests.unit.test_communication_meaning import boundary_case
from tests.unit.test_final_brief import ScriptedModel


def historical(context):
    need = context.needs[0]
    return HistoricalResearchContext(
        run_ref="previous-run",
        canonical_ref=need.brief.intent.canonical_ref,
        canonical_version=need.brief.intent.canonical_version,
        observed_at=context.assembled_at,
        findings=need.brief.outcome.findings,
        limitations=(),
        evidence_refs=(),
        observation_times=(),
        brief_refs=("published-A",),
        published_briefs=(json.dumps({"summary": "Period 42 +/- 2 days; calibration deferred."}),),
        status="COMPLETE:PUBLISHED",
    )


@pytest.mark.parametrize("reject", [False, True])
def test_both_judgments_receive_identical_meaning_and_an_independent_veto(reject):
    context, proposal, review, _ = boundary_case()
    item = historical(context)
    context = context.model_copy(
        update={
            "historical_context": (item,),
            "exposures": (
                Exposure(
                    brief_ref="published-A",
                    run_ref=item.run_ref,
                    finding_refs=(candidate_ref(item.run_ref, item.findings[0].finding_ref),),
                    published_at=context.assembled_at,
                ),
            ),
        }
    )
    if reject:
        review = review.model_copy(update={"verdict": "REJECT"})
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])
    operation = assess_attention(
        model,
        context,
        decision_ref="history-check",
        revalidate=AsyncMock(),
        now=lambda: context.assembled_at,
        semantic_meaning=True,
        requirement_semantics=True,
        obligation_consistency=True,
        reference_ownership=True,
    )
    if reject:
        with pytest.raises(ValueError, match="veto"):
            asyncio.run(operation)
    else:
        asyncio.run(operation)
    proposed, evaluated = [json.loads(r.input_json) for r in model.requests]
    assert proposed == evaluated["full_context"]
    assert proposed["historical_context"][0]["published_briefs"] == list(item.published_briefs)
    assert (
        candidate_ref(item.run_ref, item.findings[0].finding_ref)
        in proposed["historical_candidate_index"]
    )
    assert not proposed["exposure_complete"]
    assert all(r.instructions.count(HISTORY_GUIDANCE) == 1 for r in model.requests)
    assert [r.prompt_version for r in model.requests] == [
        "attention-proposal-v0.14",
        "attention-review-v0.13",
    ]


@pytest.mark.parametrize("missing", [True, False])
def test_application_retrieves_and_revalidates_exact_authorized_history(missing, monkeypatch):
    context, _, _, _ = boundary_case()
    item = historical(context)
    repository = AsyncMock()
    repository.replay.return_value = None
    repository.epoch.return_value = 0
    repository.history.return_value = ((), (), ())
    repository.deadline.return_value = context.expires_at
    history = AsyncMock()
    history.select.return_value = (item.run_ref,)
    history.assemble.return_value = () if missing else (item,)
    authorization = AsyncMock()
    authorization.authorize.return_value.allowed = True
    captured = []

    async def inspect(model, actual, **kwargs):
        captured.append(actual)
        await kwargs["revalidate"]()
        history.assemble.return_value = ()
        await kwargs["revalidate"]()  # A mid-call revocation must stop admission.

    monkeypatch.setattr("pib.application.attention.assess_attention", inspect)
    service = AttentionIntelligence(
        repository,
        authorization,
        AsyncMock(),
        history=history,
        capabilities=StaticCapabilities(
            enable_world_knowledge=True,
            enable_attention_intelligence=True,
            enable_personalized_research=True,
            enable_feedback_adaptation=True,
        ),
    )
    with pytest.raises(ValueError, match="historical meaning"):
        asyncio.run(
            service.evaluate(
                Principal(user_id="owner"),
                context.needs,
                model=AsyncMock(),
                operation_key="history",
                runtime_run_ref="runtime",
                expires_at=context.expires_at,
                semantic_meaning=True,
            )
        )
    assert bool(captured) != missing
    repository.commit.assert_not_called()
    if captured:
        assert captured[0].historical_context == (item,)
        assert captured[0].fingerprint != context.fingerprint


def test_absent_history_preserves_historical_context_fingerprint():
    context, _, _, _ = boundary_case()
    assert "historical_context" not in context.model_dump(mode="json")
    assert (
        AttentionContext.model_validate_json(context.model_dump_json()).fingerprint
        == context.fingerprint
    )


@pytest.mark.parametrize("published", [True, False])
def test_correction_links_only_to_an_actual_exposed_publication(published):
    from pib.core.attention import validate_attention

    context, proposal, review, _ = boundary_case()
    item = historical(context)
    exposure = Exposure(
        brief_ref="published-A",
        run_ref=item.run_ref,
        finding_refs=(candidate_ref(item.run_ref, item.findings[0].finding_ref),),
        published_at=context.assembled_at,
    )
    context = context.model_copy(update={"historical_context": (item,), "exposures": (exposure,)})
    candidate = proposal.candidates[0].model_copy(
        update={
            "correction_of": "published-A" if published else "fabricated-publication",
            "rationale": "The supplied publication has the superseded estimate; "
            "current evidence corrects it.",
        }
    )
    proposal = proposal.model_copy(update={"candidates": (candidate, *proposal.candidates[1:])})
    if published:
        validate_attention(
            context, proposal, review, context.assembled_at, requirement_semantics=True
        )
    else:
        with pytest.raises(ValueError, match="unexposed publication"):
            validate_attention(
                context, proposal, review, context.assembled_at, requirement_semantics=True
            )


@pytest.mark.parametrize("allowed", [True, False])
def test_history_backed_replay_rechecks_old_source_and_task_authority(allowed):
    context, _, _, _ = boundary_case()
    repository = AsyncMock()
    replay = object()
    repository.replay.return_value = replay
    repository.private.return_value = (replay, (("old-task", "old-run"),))
    authorization = AsyncMock()
    from types import SimpleNamespace

    authorization.authorize.side_effect = [
        SimpleNamespace(allowed=True),
        SimpleNamespace(allowed=allowed),
    ]
    rights = AsyncMock()
    service = AttentionIntelligence(
        repository,
        authorization,
        rights,
        history=AsyncMock(),
        capabilities=StaticCapabilities(
            enable_world_knowledge=True,
            enable_attention_intelligence=True,
            enable_personalized_research=True,
            enable_feedback_adaptation=True,
        ),
    )
    operation = service.evaluate(
        Principal(user_id="owner"),
        context.needs,
        model=AsyncMock(),
        operation_key="replay",
        runtime_run_ref="runtime",
        expires_at=context.expires_at,
        semantic_meaning=True,
    )
    # Replayed decisions also retain the existing personalized/world validation path.
    if allowed:
        repository.replay.return_value = SimpleNamespace(personalized=False)
        result = asyncio.run(operation)
        assert result is repository.replay.return_value
        rights.revalidate_evidence.assert_any_await(Principal(user_id="owner"), "old-run")
    else:
        with pytest.raises(ValueError, match="historical authorization denied"):
            asyncio.run(operation)
