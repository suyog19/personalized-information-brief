"""Characterize scoped feedback versus durable personal-context authority.

These unpaid controls preserve the failed live reviewer verdict; they do not
claim that semantic evaluation has been corrected.
"""

import asyncio
import json
from pathlib import Path

import pytest

from pib.core.attention import AttentionFeedback, validate_attention
from tests.unit.test_communication_meaning import boundary_case
from tests.unit.test_final_brief import ScriptedModel


@pytest.mark.parametrize("placement", ["basis", "personalization", "user_knowledge"])
def test_scoped_feedback_is_a_basis_not_durable_personal_knowledge(placement):
    context, proposal, review, _ = boundary_case("A")
    feedback = AttentionFeedback(
        feedback_ref="scoped-feedback",
        brief_ref="previous-publication",
        kind="USEFULNESS",
        expression="Avoid unnecessary repetition; retain uncertainty.",
        scope="BRIEF",
        recorded_at=context.assembled_at,
    )
    context = context.model_copy(update={"feedback": (feedback,)})
    need = proposal.needs[0]
    changes = {"basis_refs": (*need.basis_refs, feedback.feedback_ref)}
    if placement == "personalization":
        changes["personalization_refs"] = (feedback.feedback_ref,)
    proposal = proposal.model_copy(update={"needs": (need.model_copy(update=changes),)})
    if placement == "user_knowledge":
        candidate = proposal.candidates[0].model_copy(
            update={"user_knowledge_refs": (feedback.feedback_ref,)}
        )
        proposal = proposal.model_copy(update={"candidates": (candidate, *proposal.candidates[1:])})
    assert review.verdict == "ACCEPT"  # A reviewer cannot grant either authority.
    if placement == "basis":
        validate_attention(
            context, proposal, review, context.assembled_at, requirement_semantics=True
        )
    else:
        with pytest.raises(
            ValueError, match="unauthorized personal context|unauthorized knowledge"
        ):
            validate_attention(
                context, proposal, review, context.assembled_at, requirement_semantics=True
            )


def test_authorized_narrative_can_support_personalization_without_becoming_world_evidence():
    context, proposal, review, _ = boundary_case("A")
    need = context.needs[0].model_copy(
        update={
            "advisory": {
                "authority": "ADVISORY_ONLY",
                "narratives": [
                    {"id": "authorized-preference", "prose": "Prefer concise uncertainty."}
                ],
            }
        }
    )
    context = context.model_copy(update={"needs": (need,)})
    proposal = proposal.model_copy(
        update={
            "needs": (
                proposal.needs[0].model_copy(
                    update={"personalization_refs": ("authorized-preference",)}
                ),
            )
        }
    )
    validate_attention(context, proposal, review, context.assembled_at, requirement_semantics=True)


@pytest.mark.parametrize("false_rejection", [False, True])
def test_production_reference_guidance_is_shared_and_review_veto_remains_independent(
    false_rejection,
):
    from pib.agents.research.attention import assess_attention
    from pib.core.attention import REFERENCE_OWNERSHIP_GUIDANCE

    context, proposal, review, _ = boundary_case("A")
    if false_rejection:
        review = review.model_copy(update={"verdict": "REJECT"})
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])

    async def revalidate():
        pass

    operation = assess_attention(
        model,
        context,
        decision_ref="reference-ownership",
        revalidate=revalidate,
        now=lambda: context.assembled_at,
        semantic_meaning=True,
        requirement_semantics=True,
        obligation_consistency=True,
        reference_ownership=True,
    )
    if false_rejection:
        with pytest.raises(ValueError, match="veto"):
            asyncio.run(operation)
    else:
        asyncio.run(operation)
    assert [r.prompt_version for r in model.requests] == [
        "attention-proposal-v0.13",
        "attention-review-v0.12",
    ]
    assert all(r.instructions.count(REFERENCE_OWNERSHIP_GUIDANCE) == 1 for r in model.requests)


@pytest.mark.parametrize(
    "freeze",
    [
        "qualification-execution-v0.2.json",
        "qualification-execution-v0.13.json",
        "obligation-consistency-v0.2.json",
    ],
)
def test_reference_clarification_preserves_the_historical_wire_schema_fingerprint(freeze):
    from pib.core import attention
    from pib.model.schema import schema_hash

    path = Path(__file__).resolve().parents[2] / "evals/attention/amendments" / freeze
    original = json.loads(path.read_text(encoding="utf-8"))["schemas"]
    for name, expected in original.items():
        if name.startswith("Attention"):
            assert schema_hash(getattr(attention, name)) == expected
