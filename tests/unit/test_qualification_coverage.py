"""Adversarial coverage contracts; fixture passes do not establish semantic judgment."""

import pytest

from pib.core.brief_qualifications import (
    QualificationCoverage,
    catalog,
    retained_qualifications,
    validate_coverage,
)
from tests.unit.test_final_brief import fixture


def values(shared=False):
    input, content = fixture()
    first = input.outcome.findings[0].model_copy(
        update={"uncertainty": "Primary interval is bounded."}
    )
    second = first.model_copy(
        update={
            "finding_ref": "ancillary",
            "uncertainty": first.uncertainty if shared else "Ancillary calibration is preliminary.",
        }
    )
    input = input.model_copy(
        update={
            "outcome": input.outcome.model_copy(
                update={
                    "findings": (first, second),
                    "limitations": ("No independently measured effective date.",),
                }
            ),
            "review_caveats": ("Controlled simulation only.",),
        }
    )
    coverage = tuple(
        QualificationCoverage(
            qualification_ref=q.qualification_ref,
            scope="GLOBAL"
            if q.global_required
            else "FINDINGS"
            if q.minimum_finding_refs
            else "UNKNOWN",
            finding_refs=q.minimum_finding_refs if not q.global_required else (),
        )
        for q in catalog(input)
    )
    return input, content, coverage


def test_deferred_only_qualification_traceable_but_not_required_in_selected_message():
    input, _, coverage = values()
    uncertainty, limitations, _ = retained_qualifications(input, coverage, {"finding:1"})
    assert uncertainty == {"Primary interval is bounded."}
    assert "Ancillary calibration is preliminary." in {q.text for q in catalog(input)}
    assert limitations >= {
        "Controlled simulation only.",
        "No independently measured effective date.",
    }


def test_shared_qualification_must_survive_if_any_affected_finding_is_sent():
    input, _, coverage = values(shared=True)
    assert retained_qualifications(input, coverage, {"finding:1"})[0] == {
        "Primary interval is bounded."
    }
    shared = next(q for q in catalog(input) if q.kind == "UNCERTAINTY")
    assert set(shared.minimum_finding_refs) == {"finding:1", "ancillary"}
    narrowed = tuple(
        c.model_copy(update={"finding_refs": ("ancillary",)})
        if c.qualification_ref == shared.qualification_ref
        else c
        for c in coverage
    )
    with pytest.raises(ValueError, match="narrows"):
        validate_coverage(input, narrowed)


@pytest.mark.parametrize(
    "defect", ["missing", "duplicate", "foreign", "narrow_global", "foreign_finding"]
)
def test_unjustified_coverage_is_rejected_without_relying_on_evaluator_accept(defect):
    input, _, coverage = values()
    if defect == "missing":
        coverage = coverage[:-1]
    elif defect == "duplicate":
        coverage = (*coverage[:-1], coverage[0])
    elif defect == "foreign":
        coverage = (
            *coverage[:-1],
            coverage[-1].model_copy(update={"qualification_ref": "foreign"}),
        )
    elif defect == "foreign_finding":
        coverage = tuple(
            c.model_copy(update={"scope": "FINDINGS", "finding_refs": ("foreign",)})
            for c in coverage
        )
    else:
        coverage = tuple(
            c.model_copy(update={"scope": "FINDINGS", "finding_refs": ("ancillary",)})
            if c.scope == "GLOBAL"
            else c
            for c in coverage
        )
    with pytest.raises(ValueError):
        validate_coverage(input, coverage)


def test_unknown_scope_preserves_qualification_instead_of_guessing():
    input, _, coverage = values()
    coverage = tuple(
        c.model_copy(update={"scope": "UNKNOWN", "finding_refs": ()}) for c in coverage
    )
    assert retained_qualifications(input, coverage, {"finding:1"})[0] == {
        "Primary interval is bounded.",
        "Ancillary calibration is preliminary.",
    }


def test_compound_shared_qualification_is_retained_whole_when_either_finding_is_selected():
    input, _, _ = values()
    text = "Report publication date is unknown; calibration effective date is unknown."
    input = input.model_copy(
        update={"outcome": input.outcome.model_copy(update={"limitations": (text,)})}
    )
    rows = catalog(input)
    coverage = tuple(
        QualificationCoverage(
            qualification_ref=q.qualification_ref, scope="GLOBAL", finding_refs=()
        )
        for q in rows
    )
    for selected in ({"finding:1"}, {"ancillary"}):
        assert text in retained_qualifications(input, coverage, selected)[1]
    bad = tuple(
        c.model_copy(update={"scope": "FINDINGS", "finding_refs": ("ancillary",)})
        if next(q for q in rows if q.qualification_ref == c.qualification_ref).text == text
        else c
        for c in coverage
    )
    with pytest.raises(ValueError, match="protected applicability"):
        validate_coverage(input, bad)


def selection_for(input, coverage):
    from pib.core.brief_qualifications import catalog_fingerprint
    from pib.core.brief_selection import BriefSelection
    from pib.core.final_brief import fingerprint

    return BriefSelection(
        version="brief-selection-v0.2",
        decision_ref="accepted:scope",
        context_fingerprint="b" * 64,
        outcome_fingerprint=fingerprint(input.outcome.model_dump(mode="json")),
        communicate=True,
        protected_finding_refs=("finding:1",),
        coverage=(
            {"finding_ref": "finding:1", "action": "SEND"},
            {"finding_ref": "ancillary", "action": "DEFER"},
        ),
        qualification_fingerprint=catalog_fingerprint(input),
        qualification_coverage=coverage,
    )


def selected_content(input, content, coverage, catalog_version="qualification-catalog-v0.2"):
    uncertainty, limitations, unmet = retained_qualifications(
        input, coverage, {"finding:1"}, catalog_version=catalog_version
    )
    return content.model_copy(
        update={
            "uncertainties": tuple(sorted(uncertainty)),
            "limitations": tuple(sorted(limitations)),
            "unresolved_requirements": tuple(sorted(unmet)),
        }
    )


def test_selected_v02_communicates_only_applicable_qualifications_and_keeps_legacy_path():
    from pib.core.final_brief import validate_content, validate_selected_content

    input, content, coverage = values()
    selected = selected_content(input, content, coverage)
    selection = selection_for(input, coverage)
    validate_selected_content(input, selected, selection)
    assert "rationale" not in selection.model_dump_json()
    assert "Ancillary calibration" not in selected.model_dump_json()
    with pytest.raises(ValueError, match="omits or invents findings"):
        validate_content(input, selected)
    stale = selection.model_copy(update={"qualification_fingerprint": "c" * 64})
    with pytest.raises(ValueError, match="stale"):
        validate_selected_content(input, selected, stale)


@pytest.mark.parametrize("part", ["selected_uncertainty", "global", "deferred_leak"])
def test_selected_communication_cannot_omit_binding_scope_or_leak_deferred_qualification(part):
    from pib.core.final_brief import validate_selected_content

    input, content, coverage = values()
    content = selected_content(input, content, coverage)
    if part == "selected_uncertainty":
        content = content.model_copy(update={"uncertainties": ()})
    elif part == "global":
        content = content.model_copy(update={"limitations": ()})
    else:
        content = content.model_copy(
            update={
                "uncertainties": (*content.uncertainties, "Ancillary calibration is preliminary.")
            }
        )
    with pytest.raises(ValueError):
        validate_selected_content(input, content, selection_for(input, coverage))


def test_shared_assessment_limits_survive_and_correction_scope_cannot_be_narrowed():
    input, _, _ = values()
    assessment = input.assessments[0].model_copy(
        update={"limitations": ("Old and corrected reports have uncertain effective dates.",)}
    )
    input = input.model_copy(update={"assessments": (assessment,)})
    q = next(q for q in catalog(input) if q.text.startswith("Old and corrected"))
    assert set(q.minimum_finding_refs) == {"finding:1", "ancillary"}
    # Treating the old report as deferred must not remove a qualification shared
    # with the communicated correction/comparison claim.
    coverage = tuple(
        QualificationCoverage(
            qualification_ref=q.qualification_ref,
            scope="GLOBAL" if q.global_required else "FINDINGS",
            finding_refs=() if q.global_required else q.minimum_finding_refs,
        )
        for q in catalog(input)
    )
    assert q.text in retained_qualifications(input, coverage, {"finding:1"})[1]


def test_v02_composition_and_independent_fidelity_receive_full_evidence_and_scope():
    import asyncio
    import json

    from pib.agents.brief_composer import BriefComposer
    from pib.core.final_brief import validate_composition
    from tests.unit.test_final_brief import ScriptedModel

    input, content, coverage = values()
    content = selected_content(input, content, coverage)
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Fixture only", "objections": []},
        ]
    )
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="selected:scope",
            now=lambda: input.outcome.evaluated_at,
            selection=selection_for(input, coverage),
        )
    )
    assert result.disposition == "PUBLISHED"
    validate_composition(input, result)
    assert result.prompt_version == "brief-composition-v0.4"
    assert result.fidelity_version == "brief-fidelity-v0.6"
    for request in model.requests:
        payload = json.loads(request.input_json)
        assert len(payload["approved_research"]["outcome"]["findings"]) == 2
        assert payload["qualification_catalog"]
    assert (
        "Ancillary calibration"
        not in json.loads(model.requests[0].input_json)["required_uncertainties"]
    )


def test_typed_qualification_references_do_not_mask_literal_secrets_or_narrative():
    from pib.memory.research_privacy import contains_research_secret_or_payment_data as denied

    for field in (
        "qualification_ref",
        "qualification_fingerprint",
        "package_fingerprint",
        "affected_refs",
        "origin_refs",
        "minimum_finding_refs",
        "checked_qualification_refs",
        "expected_qualification_refs",
    ):
        assert not denied({field: "f" * 32})
        assert denied({field: "4111111111111111"})
        assert denied({field: "api_key=sk-abcdefghijklmnopqrstuvwxyz"})


@pytest.mark.parametrize(
    "shared,partitioned,source_scopes,mechanical",
    [
        (False, False, False, False),
        (True, False, False, False),
        (True, True, False, False),
        (True, True, True, False),
        (True, True, True, True),
    ],
)
def test_attention_qualification_review_is_complete_and_content_free_selection_is_exact(
    shared, partitioned, source_scopes, mechanical
):
    import asyncio
    from datetime import timedelta

    from pib.agents.research.attention import assess_attention
    from pib.core.attention import (
        AttentionContext,
        AttentionNeed,
        AttentionProposalV02,
        AttentionProposalV03,
        AttentionReviewV02,
        AttentionReviewV03,
        attention_refs,
        attention_selection,
        validate_attention,
    )
    from pib.core.brief_qualifications import QualificationJudgment
    from tests.unit.test_attention import proposal_for, review_for
    from tests.unit.test_final_brief import ScriptedModel

    input, _, coverage = values()
    need = AttentionNeed(tracking_ref="private-task", edit_token="private-token", brief=input)
    context = AttentionContext(
        needs=(need,),
        epoch=0,
        assembled_at=input.outcome.evaluated_at,
        expires_at=input.outcome.evaluated_at + timedelta(days=1),
    )
    if source_scopes:
        context = context.model_copy(
            update={"qualification_catalog_version": "qualification-catalog-v0.3"}
        )
    proposal = proposal_for(context).model_dump(mode="json")
    proposal["qualification_coverage"] = [
        QualificationJudgment(
            **c.model_dump(),
            rationale="Factual qualification applicability, not personal rationale.",
            basis_refs=(c.qualification_ref,),
        ).model_dump(mode="json")
        for c in coverage
    ]
    proposal = (AttentionProposalV03 if partitioned else AttentionProposalV02).model_validate(
        proposal
    )
    review = (AttentionReviewV03 if partitioned else AttentionReviewV02)(
        **review_for(context).model_dump(),
        checked_qualification_refs=tuple(q.qualification_ref for q in catalog(input)),
    )

    async def check():
        pass

    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])
    decision = asyncio.run(
        assess_attention(
            model,
            context,
            decision_ref="qualified-decision",
            now=lambda: context.assembled_at,
            revalidate=check,
            qualifications=True,
            qualification_shared_scope=shared,
            qualification_partitions=partitioned,
            qualification_mechanical_coverage=mechanical,
        )
    )
    assert len(model.requests) == 2
    if mechanical:
        import json

        results = json.loads(model.requests[1].input_json)["mechanical_coverage"]
        assert results[0]["version"] == "qualification-mechanical-coverage-v0.1"
        assert results[0]["status"] == "VALID"
        assert len(results[0]["qualifications"]) == len(coverage)
        assert "NEVER semantic" in model.requests[1].instructions
    assert model.requests[0].prompt_version == (
        "attention-proposal-v0.8"
        if mechanical
        else "attention-proposal-v0.7"
        if source_scopes
        else "attention-proposal-v0.6"
        if partitioned
        else "attention-proposal-v0.5"
        if shared
        else "attention-proposal-v0.4"
    )
    assert ("Read every clause" in model.requests[0].instructions) == shared
    assert decision.version == ("attention-v0.3" if partitioned else "attention-v0.2")
    from pib.core.attention import AttentionDecision, validate_attention_decision

    restored = AttentionDecision.model_validate_json(decision.model_dump_json())
    assert type(restored.proposal) is type(proposal)
    assert type(restored.review) is type(review)
    validate_attention_decision(context, restored)
    selected = attention_selection(need, decision)
    assert selected.version == ("brief-selection-v0.3" if partitioned else "brief-selection-v0.2")
    assert "rationale" not in selected.model_dump_json()
    assert "private-task" not in model.requests[0].input_json
    assert set(review.checked_refs) == attention_refs(context)
    bad = review.model_copy(
        update={"checked_qualification_refs": review.checked_qualification_refs[:-1]}
    )
    with pytest.raises(ValueError, match="qualification review incomplete"):
        validate_attention(context, proposal, bad, context.assembled_at)
    objection = {
        "severity": "MATERIAL",
        "category": "OMISSION",
        "message": "Unjustified qualification deferral",
        "context_refs": [coverage[0].qualification_ref],
    }
    from pib.core.attention import AttentionObjection

    false_accept = review.model_copy(
        update={"objections": (AttentionObjection.model_validate(objection),)}
    )
    with pytest.raises(ValueError, match="veto"):
        validate_attention(context, proposal, false_accept, context.assembled_at)
    # A catalog ID is valid context in every judgment lane, not only coverage.
    for lane in ("needs", "candidates"):
        original = getattr(proposal, lane)
        changed = original[0].model_copy(update={"basis_refs": (coverage[0].qualification_ref,)})
        with_catalog_basis = proposal.model_copy(update={lane: (changed, *original[1:])})
        validate_attention(context, with_catalog_basis, review, context.assembled_at)
        forged = changed.model_copy(update={"basis_refs": ("unadmitted-qualification",)})
        with pytest.raises(ValueError, match="foreign basis"):
            validate_attention(
                context,
                proposal.model_copy(update={lane: (forged, *original[1:])}),
                review,
                context.assembled_at,
            )


@pytest.mark.parametrize(
    "source",
    [
        "observation",
        "world",
        "world_observation",
        "world_run",
        "world_review",
        "source_url",
        "operation",
        "outcome",
        "review",
        "qualification",
        "intent",
        "need",
        "candidate",
        "foreign",
        "personal",
    ],
)
def test_qualification_basis_permits_authorized_context_but_not_personal_or_foreign_refs(source):
    from datetime import timedelta

    from pib.core.attention import (
        AttentionContext,
        AttentionNeed,
        AttentionProposalV02,
        AttentionReviewV02,
        validate_attention,
    )
    from pib.core.brief_qualifications import QualificationJudgment
    from tests.unit.test_attention import proposal_for, review_for
    from tests.unit.test_world_review_remediation import record

    input, _, coverage = values()
    world = record(0)
    context = AttentionContext(
        needs=(
            AttentionNeed(
                tracking_ref="task",
                edit_token="token",
                brief=input,
                advisory={
                    "authority": "ADVISORY_ONLY",
                    "narratives": [
                        {
                            "id": "untrusted-personal-preference",
                            "prose": "I prefer shorter caveats.",
                        }
                    ],
                },
            ),
        ),
        committed_world=(world,),
        epoch=0,
        assembled_at=input.outcome.evaluated_at,
        expires_at=input.outcome.evaluated_at + timedelta(days=1),
    )
    basis = {
        "observation": input.observations[0].observation_ref,
        "world": world.update.identity_ref,
        "world_observation": world.sources[0].observation_ref,
        "world_run": world.run_ref,
        "world_review": world.review_ref,
        "source_url": str(input.observations[0].source_url),
        "operation": input.observations[0].tool_operation_ref,
        "outcome": input.outcome.outcome_ref,
        "review": input.research_review_ref,
        "qualification": catalog(input)[-1].qualification_ref,
        "intent": input.intent.canonical_ref,
        "need": context.needs[0].need_ref,
        "candidate": next(iter(context.candidates)),
        "foreign": "not-authorized-world",
        "personal": "untrusted-personal-preference",
    }[source]
    proposal = AttentionProposalV02(
        **proposal_for(context).model_dump(),
        qualification_coverage=tuple(
            QualificationJudgment(
                **c.model_dump(),
                rationale="Evidence establishes applicability.",
                basis_refs=(basis,),
            )
            for c in coverage
        ),
    )
    review = AttentionReviewV02(
        **review_for(context).model_dump(),
        checked_qualification_refs=tuple(q.qualification_ref for q in catalog(input)),
    )
    if source in {"foreign", "personal"}:
        with pytest.raises(ValueError, match="foreign basis"):
            validate_attention(context, proposal, review, context.assembled_at)
    else:
        validate_attention(context, proposal, review, context.assembled_at)


# A World paragraph has no deterministic finding floor. Its complete original text
# remains evidence, while private judgments project only exact spans to controls.
def partition_values():
    from pib.core.brief_qualifications import (
        QualificationPart,
        QualificationPartitionJudgment,
        project_partition,
    )
    from tests.unit.test_world import update

    input, content, _ = values()
    texts = ("Period uncertainty is ?2 days.", "Calibration remains preliminary.")
    world = update(uncertainty=" ".join(texts))
    input = input.model_copy(update={"change_context": (world,)})
    rows = catalog(input)
    compound = next(q for q in rows if q.text == world.uncertainty)
    judgment = QualificationPartitionJudgment(
        qualification_ref=compound.qualification_ref,
        scope="PARTITIONED",
        parts=tuple(
            QualificationPart(
                text=text,
                scope="FINDINGS",
                finding_refs=(ref,),
                rationale="Independent clause with exact source provenance.",
                basis_refs=(compound.qualification_ref,),
            )
            for text, ref in zip(texts, ("finding:1", "ancillary"), strict=True)
        ),
    )
    coverage = tuple(
        project_partition(q, judgment)
        if q == compound
        else QualificationCoverage(
            qualification_ref=q.qualification_ref,
            scope="GLOBAL"
            if q.global_required
            else "FINDINGS"
            if q.minimum_finding_refs
            else "UNKNOWN",
            finding_refs=() if q.global_required else q.minimum_finding_refs,
        )
        for q in rows
    )
    return input, content, coverage, compound, judgment


def test_partition_selected_parts_are_exact_and_deferred_parts_remain_traceable():
    from pib.core.final_brief import validate_selected_content

    input, content, coverage, compound, judgment = partition_values()
    uncertainties, _, _ = retained_qualifications(input, coverage, {"finding:1"})
    assert judgment.parts[0].text in uncertainties
    assert judgment.parts[1].text not in uncertainties
    assert compound.text in {q.text for q in catalog(input)}
    # All selected parts restore the exact original paragraph.
    assert compound.text in retained_qualifications(input, coverage, {"finding:1", "ancillary"})[0]
    selection = selection_for(input, coverage).model_copy(
        update={"version": "brief-selection-v0.3"}
    )
    content = selected_content(input, content, coverage)
    validate_selected_content(input, content, selection)
    assert "rationale" not in selection.model_dump_json()
    assert judgment.parts[0].text not in selection.model_dump_json()
    for leak in (judgment.parts[1].text, compound.text):
        with pytest.raises(ValueError, match="deferred"):
            validate_selected_content(
                input,
                content.model_copy(update={"uncertainties": (*content.uncertainties, leak)}),
                selection,
            )
    with pytest.raises(ValueError, match="require selection v0.3"):
        validate_selected_content(
            input, content, selection.model_copy(update={"version": "brief-selection-v0.2"})
        )


@pytest.mark.parametrize(
    "defect",
    [
        "missing",
        "altered",
        "reordered",
        "duplicate",
        "gap",
        "overlap",
        "out_of_bounds",
        "foreign_basis",
    ],
)
def test_partition_cannot_hide_or_fabricate_source_characters(defect):
    from pib.core.brief_qualifications import project_partition

    input, _, coverage, compound, judgment = partition_values()
    if defect in {"gap", "overlap", "out_of_bounds"}:
        row = next(c for c in coverage if c.scope == "PARTITIONED")
        part = row.parts[1].model_copy(
            update={
                "start": row.parts[1].start + 1
                if defect == "gap"
                else 0
                if defect == "overlap"
                else len(compound.text) + 1
            }
        )
        changed = row.model_copy(update={"parts": (row.parts[0], part)})
    else:
        parts = judgment.parts
        if defect == "missing":
            parts = (parts[0],)
        if defect == "altered":
            parts = (parts[0].model_copy(update={"text": "Period is certain."}), parts[1])
        if defect == "reordered":
            parts = tuple(reversed(parts))
        if defect == "duplicate":
            parts = (parts[0], parts[0])
        if defect == "foreign_basis":
            parts = (parts[0].model_copy(update={"basis_refs": ("unadmitted",)}), parts[1])
        changed = judgment.model_copy(update={"parts": parts})
        if defect != "foreign_basis":
            with pytest.raises(ValueError):
                project_partition(compound, changed)
            return
    with pytest.raises(ValueError):
        validate_coverage(
            input,
            tuple(
                changed if c.qualification_ref == compound.qualification_ref else c
                for c in coverage
            ),
        )


@pytest.mark.parametrize("floor", ["global", "finding", "shared"])
def test_every_partition_inherits_original_binding_scope(floor):
    from pib.core.brief_qualifications import QualificationPartitionJudgment

    input, _, _, _, judgment = partition_values()
    text = " ".join(p.text for p in judgment.parts)
    if floor == "global":
        input = input.model_copy(
            update={"outcome": input.outcome.model_copy(update={"limitations": (text,)})}
        )
    else:
        findings = tuple(
            f.model_copy(update={"uncertainty": text}) if i == 0 or floor == "shared" else f
            for i, f in enumerate(input.outcome.findings)
        )
        input = input.model_copy(
            update={"outcome": input.outcome.model_copy(update={"findings": findings})}
        )
    rows = catalog(input)
    target = next(q for q in rows if q.text == text)
    changed = QualificationPartitionJudgment.model_validate(
        {**judgment.model_dump(), "qualification_ref": target.qualification_ref}
    )
    coverage = tuple(
        changed
        if q == target
        else QualificationCoverage(
            qualification_ref=q.qualification_ref, scope="UNKNOWN", finding_refs=()
        )
        for q in rows
    )
    with pytest.raises(ValueError, match="protected applicability"):
        validate_coverage(input, coverage)


def test_unicode_offsets_and_whitespace_gaps_preserve_original_source():
    from pib.core.brief_qualifications import project_partition

    input, _, _, q, judgment = partition_values()
    q = q.model_copy(
        update={"text": "  " + judgment.parts[0].text + "\n\t" + judgment.parts[1].text + "  "}
    )
    projected = project_partition(q, judgment)
    assert q.text[projected.parts[0].start : projected.parts[0].end] == judgment.parts[0].text
    assert projected.parts[1].end == len(q.text) - 2


@pytest.mark.parametrize("gap", [" ", "\t", "\r\n", " \t\r\n"])
def test_mechanical_result_binds_exact_sources_spans_and_explicit_separator_gaps(gap):
    import hashlib

    from pib.core.brief_qualifications import mechanical_coverage

    input, _, coverage, q, judgment = partition_values()
    text = gap.join(p.text for p in judgment.parts)
    world = input.change_context[0].model_copy(update={"uncertainty": text})
    input = input.model_copy(update={"change_context": (world,)})
    replacement = next(row for row in catalog(input) if row.text == text)
    coverage = tuple(
        judgment.model_copy(
            update={
                "qualification_ref": replacement.qualification_ref,
                "parts": tuple(
                    p.model_copy(update={"basis_refs": (replacement.qualification_ref,)})
                    for p in judgment.parts
                ),
            }
        )
        if row.qualification_ref == q.qualification_ref
        else row
        for row in coverage
    )
    result = mechanical_coverage(input, coverage)
    row = next(
        r for r in result.qualifications if r.qualification_ref == replacement.qualification_ref
    )
    assert row.content_sha256 == hashlib.sha256(text.encode()).hexdigest()
    assert row.separator_gaps == ((len(judgment.parts[0].text), row.spans[1].start),)
    assert tuple(text[p.start : p.end] for p in row.spans) == tuple(p.text for p in judgment.parts)


@pytest.mark.parametrize("gap", [" not ", ";", "\u00a0", "\u200b", " uncertain "])
def test_mechanical_result_never_normalizes_negation_punctuation_or_other_unicode(gap):
    from pib.core.brief_qualifications import project_partition

    _, _, _, q, judgment = partition_values()
    q = q.model_copy(update={"text": gap.join(p.text for p in judgment.parts)})
    with pytest.raises(ValueError, match="alter or omit"):
        project_partition(q, judgment)


def test_mechanical_result_cannot_reassign_source_ownership():
    from pib.core.brief_qualifications import project_partition

    _, _, _, q, judgment = partition_values()
    with pytest.raises(ValueError, match="foreign source"):
        project_partition(q, judgment.model_copy(update={"qualification_ref": "another-source"}))


def test_valid_character_coverage_does_not_override_misleading_clause_separation_veto():
    import asyncio
    import json
    from datetime import timedelta

    from pib.agents.research.attention import assess_attention
    from pib.core.attention import (
        AttentionContext,
        AttentionNeed,
        AttentionProposalV03,
        AttentionReviewV03,
    )
    from pib.core.brief_qualifications import (
        QualificationJudgment,
        QualificationPart,
        QualificationPartitionJudgment,
    )
    from tests.unit.test_attention import proposal_for, review_for
    from tests.unit.test_final_brief import ScriptedModel

    input, _, _, _, _ = partition_values()
    text = "Period is not confirmed; calibration shares this uncertainty."
    input = input.model_copy(
        update={
            "change_context": (input.change_context[0].model_copy(update={"uncertainty": text}),)
        }
    )
    context = AttentionContext(
        needs=(AttentionNeed(tracking_ref="task", edit_token="token", brief=input),),
        epoch=0,
        assembled_at=input.outcome.evaluated_at,
        expires_at=input.outcome.evaluated_at + timedelta(days=1),
    )
    q = next(row for row in catalog(input) if row.text == text)
    coverage = tuple(
        QualificationPartitionJudgment(
            qualification_ref=q.qualification_ref,
            scope="PARTITIONED",
            parts=(
                QualificationPart(
                    text="Period is not",
                    scope="FINDINGS",
                    finding_refs=("finding:1",),
                    rationale="Proposed split",
                    basis_refs=(q.qualification_ref,),
                ),
                QualificationPart(
                    text="confirmed; calibration shares this uncertainty.",
                    scope="FINDINGS",
                    finding_refs=("ancillary",),
                    rationale="Proposed split",
                    basis_refs=(q.qualification_ref,),
                ),
            ),
        )
        if row == q
        else QualificationJudgment(
            qualification_ref=row.qualification_ref,
            scope="UNKNOWN",
            finding_refs=(),
            rationale="Retain whole",
            basis_refs=(row.qualification_ref,),
        )
        for row in catalog(input)
    )
    proposal = AttentionProposalV03(
        **proposal_for(context).model_dump(), qualification_coverage=coverage
    )
    review = AttentionReviewV03(
        **{
            **review_for(context).model_dump(),
            "verdict": "REJECT",
            "objections": (
                {
                    "severity": "MATERIAL",
                    "category": "OMISSION",
                    "message": "Split severs the negated predicate and shared uncertainty.",
                    "context_refs": (q.qualification_ref,),
                },
            ),
        },
        checked_qualification_refs=tuple(row.qualification_ref for row in catalog(input)),
    )
    model = ScriptedModel([proposal.model_dump(mode="json"), review.model_dump(mode="json")])

    async def revalidate():
        pass

    with pytest.raises(ValueError, match="veto"):
        asyncio.run(
            assess_attention(
                model,
                context,
                decision_ref="bad-split",
                revalidate=revalidate,
                now=lambda: context.assembled_at,
                qualifications=True,
                qualification_partitions=True,
                qualification_mechanical_coverage=True,
            )
        )
    assert len(model.requests) == 2
    assert json.loads(model.requests[1].input_json)["mechanical_coverage"][0]["status"] == "VALID"


@pytest.mark.parametrize("mechanical", [False, True])
def test_partition_composer_and_fidelity_see_full_source_and_exact_span_controls(mechanical):
    import asyncio
    import json

    from pib.agents.brief_composer import BriefComposer
    from pib.core.final_brief import validate_composition
    from tests.unit.test_final_brief import ScriptedModel

    input, content, coverage, q, _ = partition_values()
    selection = selection_for(input, coverage).model_copy(
        update={"version": "brief-selection-v0.3"}
    )
    content = selected_content(input, content, coverage)
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Fixture only", "objections": []},
        ]
    )
    result = asyncio.run(
        BriefComposer(model, mechanical_coverage_enabled=mechanical).compose(
            input,
            operation_ref="partition:compose",
            now=lambda: input.outcome.evaluated_at,
            selection=selection,
        )
    )
    validate_composition(input, result)
    assert result.disposition == "PUBLISHED"
    assert result.prompt_version == (
        "brief-composition-v0.7" if mechanical else "brief-composition-v0.5"
    )
    assert result.fidelity_version == (
        "brief-fidelity-v0.9" if mechanical else "brief-fidelity-v0.7"
    )
    for request in model.requests:
        if mechanical:
            result = json.loads(request.input_json)["mechanical_coverage"]
            assert result["status"] == "VALID"
            assert "Do not repeat established" in request.instructions
        assert q.text in {
            v["text"] for v in json.loads(request.input_json)["qualification_catalog"]
        }
        assert "negation" in request.instructions


@pytest.mark.parametrize("origin", ["review", "outcome"])
def test_source_catalog_attributes_mixed_caveats_without_rewriting_legacy_scope(origin):
    import asyncio

    from pib.agents.brief_composer import BriefComposer
    from pib.core.brief_qualifications import (
        QualificationPart,
        QualificationPartitionJudgment,
        catalog_fingerprint,
        project_partition,
    )
    from pib.core.final_brief import validate_composition, validate_selected_content
    from tests.unit.test_final_brief import ScriptedModel

    input, content, _ = values()
    texts = ("Primary method remains uncertain.", "Calibration remains preliminary.")
    text = " ".join(texts)
    if origin == "review":
        input = input.model_copy(update={"review_caveats": (*input.review_caveats, text)})
    else:
        input = input.model_copy(
            update={
                "outcome": input.outcome.model_copy(
                    update={"limitations": (*input.outcome.limitations, text)}
                )
            }
        )
    rows = catalog(input, version="qualification-catalog-v0.3")
    q = next(q for q in rows if q.text == text)
    assert not q.global_required
    assert next(q for q in catalog(input) if q.text == text).global_required
    judgment = QualificationPartitionJudgment(
        qualification_ref=q.qualification_ref,
        scope="PARTITIONED",
        parts=tuple(
            QualificationPart(
                text=text,
                scope="FINDINGS",
                finding_refs=(ref,),
                rationale="Exact independent caveat.",
                basis_refs=(q.qualification_ref,),
            )
            for text, ref in zip(texts, ("finding:1", "ancillary"), strict=True)
        ),
    )
    coverage = tuple(
        project_partition(q, judgment)
        if v == q
        else QualificationCoverage(
            qualification_ref=v.qualification_ref,
            scope="FINDINGS" if v.minimum_finding_refs else "UNKNOWN",
            finding_refs=v.minimum_finding_refs,
        )
        for v in rows
    )
    with pytest.raises(ValueError, match="protected applicability"):
        validate_coverage(input, coverage)
    validate_coverage(input, coverage, catalog_version="qualification-catalog-v0.3")
    selection = selection_for(input, coverage).model_copy(
        update={
            "version": "brief-selection-v0.3",
            "qualification_catalog_version": "qualification-catalog-v0.3",
            "qualification_fingerprint": catalog_fingerprint(
                input, version="qualification-catalog-v0.3"
            ),
        }
    )
    content = selected_content(input, content, coverage, "qualification-catalog-v0.3")
    validate_selected_content(input, content, selection)
    assert texts[0] in content.limitations and texts[1] not in content.limitations
    assert "Controlled simulation only." in content.limitations
    with pytest.raises(ValueError, match="catalog stale"):
        validate_selected_content(
            input, content, selection.model_copy(update={"qualification_catalog_version": None})
        )
    with pytest.raises(ValueError, match="requires selection v0.3"):
        validate_selected_content(
            input, content, selection.model_copy(update={"version": "brief-selection-v0.2"})
        )
    model = ScriptedModel(
        [
            content.model_dump(mode="json"),
            {"verdict": "ACCEPT", "summary": "Fixture only", "objections": []},
        ]
    )
    result = asyncio.run(
        BriefComposer(model).compose(
            input,
            operation_ref="source-scopes:compose",
            now=lambda: input.outcome.evaluated_at,
            selection=selection,
        )
    )
    assert result.disposition == "PUBLISHED"
    assert (
        result.prompt_version == "brief-composition-v0.6"
        and result.fidelity_version == "brief-fidelity-v0.8"
    )
    validate_composition(input, result)


@pytest.mark.parametrize("scope,attempts", [("GLOBAL", 1), ("UNKNOWN", 2)])
def test_inseparable_shared_qualification_withholds_without_losing_source_or_legacy(
    scope, attempts
):
    import asyncio

    from pib.agents.brief_composer import BriefComposer
    from pib.core.brief_qualifications import catalog_fingerprint
    from pib.core.final_brief import validate_selected_content
    from tests.unit.test_final_brief import ScriptedModel

    input, content, coverage = values(shared=True)
    text = "The period and calibration estimates share an unverified confidence bound."
    input = input.model_copy(update={"review_caveats": (*input.review_caveats, text)})
    coverage = tuple(
        QualificationCoverage(
            qualification_ref=q.qualification_ref,
            scope=scope if q.text == text else "FINDINGS" if q.minimum_finding_refs else "UNKNOWN",
            finding_refs=() if q.text == text else q.minimum_finding_refs,
        )
        for q in catalog(input, version="qualification-catalog-v0.3")
    )
    selection = selection_for(input, coverage).model_copy(
        update={
            "version": "brief-selection-v0.3",
            "qualification_catalog_version": "qualification-catalog-v0.3",
            "qualification_fingerprint": catalog_fingerprint(
                input, version="qualification-catalog-v0.3"
            ),
        }
    )
    content = selected_content(input, content, coverage, "qualification-catalog-v0.3")
    assert text in content.limitations
    with pytest.raises(ValueError, match="omits material limitations"):
        validate_selected_content(
            input,
            content.model_copy(
                update={"limitations": tuple(v for v in content.limitations if v != text)}
            ),
            selection,
        )
    # Coverage is not evidence that a communication is feasible. A full-source
    # independent veto must survive even a structurally complete selection.
    objection = {
        "verdict": "REJECT",
        "summary": "Inseparable qualification discloses user-deferred information.",
        "objections": [
            {
                "severity": "MATERIAL",
                "category": "PRESENTATION",
                "message": "The shared qualification necessarily discloses the deferred detail.",
                "context_refs": [
                    next(q.qualification_ref for q in catalog(input) if q.text == text)
                ],
            }
        ],
    }
    model = ScriptedModel(
        [content.model_dump(mode="json"), objection, content.model_dump(mode="json"), objection]
    )
    result = asyncio.run(
        BriefComposer(model, max_attempts=attempts, mechanical_coverage_enabled=True).compose(
            input,
            operation_ref="inseparable:scope",
            now=lambda: input.outcome.evaluated_at,
            selection=selection,
        )
    )
    assert result.disposition == "WITHHELD"
    assert len(result.attempts) == attempts
    assert len(model.requests) == attempts * 2
    assert all(a.fidelity and a.fidelity.verdict == "REJECT" for a in result.attempts)
    assert text in {q.text for q in catalog(input)}
