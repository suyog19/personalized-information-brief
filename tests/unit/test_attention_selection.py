"""Versioned selection preserves the legacy invariant and full qualifications."""

import asyncio

import pytest

from pib.agents.brief_composer import BriefComposer
from pib.core.brief_selection import BriefSelection, validate_selection
from pib.core.final_brief import (
    fingerprint,
    validate_composition,
    validate_content,
    validate_selected_content,
)
from tests.unit.test_final_brief import ScriptedModel, fixture


def selected_fixture():
    input, content = fixture()
    second = input.outcome.findings[0].model_copy(
        update={
            "finding_ref": "finding:2",
            "uncertainty": "The second estimate remains uncertain.",
        }
    )
    input = input.model_copy(
        update={
            "outcome": input.outcome.model_copy(
                update={
                    "findings": (*input.outcome.findings, second),
                }
            )
        }
    )
    selection = BriefSelection(
        decision_ref="atd_fixture",
        context_fingerprint="a" * 64,
        outcome_fingerprint=fingerprint(input.outcome.model_dump(mode="json")),
        communicate=True,
        protected_finding_refs=("finding:1",),
        coverage=(
            {"finding_ref": "finding:1", "action": "SEND"},
            {"finding_ref": "finding:2", "action": "DEFER"},
        ),
    )
    return input, content, selection


def test_selection_is_exhaustive_and_does_not_relax_legacy_validator():
    input, content, selection = selected_fixture()
    with pytest.raises(ValueError, match="omits"):
        validate_content(input, content)
    with pytest.raises(ValueError, match="complete-input qualifications"):
        validate_selected_content(input, content, selection)
    content = content.model_copy(
        update={"uncertainties": ("The second estimate remains uncertain.",)}
    )
    validate_selected_content(input, content, selection)


@pytest.mark.parametrize(
    "change",
    [
        {"coverage": [{"finding_ref": "finding:1", "action": "SEND"}]},
        {"protected_finding_refs": ("finding:2",)},
        {"outcome_fingerprint": "b" * 64},
        {"communicate": False},
    ],
)
def test_invalid_coverage_cannot_authorize_filtering(change):
    input, _, selection = selected_fixture()
    with pytest.raises(ValueError):
        validate_selection(
            input.outcome, BriefSelection.model_validate({**selection.model_dump(), **change})
        )


def test_selected_composition_has_its_own_prompt_schema_and_fidelity_fingerprints():
    input, content, selection = selected_fixture()
    content = content.model_copy(
        update={"uncertainties": ("The second estimate remains uncertain.",)}
    )
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Fixed fixture.", "objections": []},
        ]
    )
    composition = asyncio.run(
        BriefComposer(model).compose(
            input,
            selection=selection,
            operation_ref="selected",
            now=lambda: input.outcome.evaluated_at,
        )
    )
    assert composition.schema_version == "selected-brief-content-v0.1"
    assert composition.fidelity_version == "brief-fidelity-v0.5"
    assert validate_composition(input, composition) == content
    changed = selection.model_copy(update={"decision_ref": "different-decision"})
    with pytest.raises(ValueError, match="stale"):
        validate_composition(input, composition.model_copy(update={"selection": changed}))


def test_cross_intent_group_association_preserves_coverage_without_retaining_group_prose():
    from pib.core.attention import (
        AttentionDecision,
        attention_selection,
        validate_attention_decision,
    )
    from tests.unit.test_attention import attention_fixture, proposal_for, review_for

    context, _ = attention_fixture()
    first = context.needs[0]
    second = first.model_copy(
        update={
            "tracking_ref": "another-authorized-task",
            "brief": first.brief.model_copy(
                update={
                    "outcome": first.brief.outcome.model_copy(
                        update={"run_ref": "another-evaluated-run"}
                    )
                }
            ),
        }
    )
    context = context.model_copy(update={"needs": (first, second)})
    proposal = proposal_for(context)
    label = "Private contextual grouping explanation"
    proposal = proposal.model_copy(
        update={
            "candidates": tuple(
                c.model_copy(update={"group_ref": label}) for c in proposal.candidates
            )
        }
    )
    decision = AttentionDecision(
        decision_ref="atd_grouping",
        context_fingerprint=context.fingerprint,
        review_fingerprint=fingerprint(
            [context.model_dump(mode="json"), proposal.model_dump(mode="json")]
        ),
        proposal=proposal,
        review=review_for(context),
        operation_refs=("atd_grouping:propose", "atd_grouping:review"),
        provider_models=("fixture", "fixture"),
        decided_at=context.assembled_at,
    )
    validate_attention_decision(context, decision)
    a, b = attention_selection(first, decision), attention_selection(second, decision)
    assert a.coverage[0].group_ref == b.coverage[0].group_ref
    assert a.selected_refs == b.selected_refs == {"finding:1"}
    assert label not in a.model_dump_json() and label not in b.model_dump_json()
