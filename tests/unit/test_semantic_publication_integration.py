"""Version selection and complete public metadata projection, no model quality claim."""

import json
from types import SimpleNamespace

import pytest

from pib.application.services.briefs import brief_projection
from pib.bootstrap.research_execution import research_versions
from pib.core.attention import attention_selection
from pib.persistence.final_briefs import publication_source_catalog
from pib.persistence.research_execution import ResearchProgram, SourcePermit
from tests.integration.test_integrated_research_storage import program
from tests.unit.test_communication_meaning import boundary_case, decision_for


def test_new_program_explicitly_selects_meaning_without_changing_legacy_serialization():
    old = program().model_dump(mode="json")
    old.update(attention_approval_ref="fixture", brief_composition_approval_ref="fixture")
    legacy = ResearchProgram.model_validate(old)
    assert "communication_meaning_version" not in legacy.model_dump(mode="json")
    assert research_versions(legacy).capability_versions["attention"] == "v0.1"
    new = ResearchProgram.model_validate({**old, "communication_meaning_version": "v0.1"})
    caps = research_versions(new).capability_versions
    assert (caps["attention"], caps["attention-review"], caps["brief-rendering"]) == (
        "v0.4",
        "v0.6",
        "v0.3",
    )
    assert caps["attention-proposal-prompt"] == "attention-proposal-v0.13"
    assert caps["attention-review-prompt"] == "attention-review-v0.12"
    assert caps["attention-reference-ownership"] == "v0.1"
    assert caps["brief-fidelity"] == "brief-fidelity-v0.12"
    with pytest.raises(ValueError, match="approved Attention"):
        ResearchProgram.model_validate(
            {**old, "attention_approval_ref": None, "communication_meaning_version": "v0.1"}
        )


def test_public_sources_match_selected_evidence_and_do_not_expose_deferred_metadata():
    context, proposal, review, content = boundary_case()
    original = context.needs[0].brief
    selection = attention_selection(context.needs[0], decision_for(context, proposal, review))
    extra = original.observations[0].model_copy(
        update={
            "observation_ref": "deferred-only-source",
            "source_title": "PRIVATE deferred calibration",
        }
    )
    selected_assessments = {
        r
        for f in original.outcome.findings
        if f.finding_ref in selection.selected_refs
        for r in f.assessment_refs
    }
    assessments = tuple(
        a
        if a.assessment_ref in selected_assessments
        else a.model_copy(update={"observation_ref": extra.observation_ref})
        for a in original.assessments
    )
    observations = (*original.observations, extra)
    permits = tuple(
        SourcePermit(
            observation_ref=o.observation_ref,
            rights_ref="owned-fixture",
            expires_at=context.expires_at,
            display_excerpt=True,
            offset=0,
            source_type="text/html",
            truncated=False,
        )
        for o in observations
    )
    catalog = publication_source_catalog(observations, permits)
    assert len(catalog) == len(observations)
    with pytest.raises(ValueError, match="exact source permits"):
        publication_source_catalog(observations, permits[:-1])
    with pytest.raises(ValueError, match="exact source permits"):
        publication_source_catalog(observations, (*permits, permits[0]))
    # Exercise the public projection of an otherwise private, full research snapshot.
    brief = SimpleNamespace(
        brief_ref="brief-fixture",
        content=content,
        published_at=context.assembled_at,
        observed_through=original.observed_through,
        expires_at=context.expires_at,
        intent=original.intent,
        outcome=original.outcome,
        observations=observations,
        assessments=assessments,
        permits=permits,
        composition=SimpleNamespace(selection=selection),
    )
    record = SimpleNamespace(
        state="saved",
        canonical_ref=original.intent.canonical_ref,
        canonical_version=original.intent.canonical_version,
    )
    view = brief_projection(brief, record)
    assert "PRIVATE deferred calibration" not in json.dumps(view)
    assert "deferred-only-source" not in {s["observation_ref"] for s in view["sources"]}
    brief.composition.selection = None
    legacy = brief_projection(brief, record)
    assert len(legacy["sources"]) == len(observations)  # Legacy all-findings stays unchanged.
