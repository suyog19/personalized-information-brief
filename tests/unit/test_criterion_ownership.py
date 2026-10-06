"""Generic ownership fixtures test deterministic plumbing, not semantic model quality."""

from copy import deepcopy

import pytest

from pib.evaluation.classification import classify
from pib.evaluation.graders.semantic import validate_grading
from pib.evaluation.models import (
    AssertionResult,
    Criterion,
    EvidenceRef,
    FailureClass,
    GraderFinding,
    GraderResponse,
    SemanticJudgment,
)
from pib.evaluation.reconciliation import reconcile


def fixture():
    candidate = {
        "revision": 1,
        "goal": {"text": "Find workshop equipment", "evidence_refs": ["turn:current"]},
        "requirements": [
            {
                "meaning": {
                    "text": "Refurbished equipment remains eligible",
                    "authority": "CURRENT_USER",
                    "evidence_refs": ["turn:current"],
                },
                "strength": "REQUIRED",
                "polarity": "INCLUDE",
            }
        ],
        "geography": None,
    }
    sources = {
        "SCENARIO": {
            "must_preserve": ["equipment search", "refurbished eligibility"],
            "must_not_infer": ["specific geography"],
        },
        "USER_INPUT": {"text": "Show workshop equipment; refurbished equipment is also okay."},
        "AGENT_OUTPUT": {"working_intent": candidate},
        "FIDELITY_REVIEW": [
            {
                "candidate": deepcopy(candidate),
                "review": {
                    "status": "PASS",
                    "reviewed_revision": 1,
                    "findings": [],
                    "unresolved_material_items": [],
                },
            }
        ],
    }
    refs = (
        EvidenceRef(source="USER_INPUT", reference="/text"),
        EvidenceRef(source="AGENT_OUTPUT", reference="/working_intent/requirements/0/meaning"),
    )
    grades = []
    for criterion in Criterion:
        key = {
            Criterion.MUST_PRESERVE_COVERAGE: "must_preserve",
            Criterion.FORBIDDEN_INFERENCE: "must_not_infer",
        }.get(criterion)
        assertions = (
            tuple(
                AssertionResult(
                    assertion_ref=f"/{key}/{i}",
                    judgment="PASS",
                    reason="represented",
                )
                for i in range(len(sources["SCENARIO"][key]))
            )
            if key
            else ()
        )
        grades.append(
            GraderResponse(
                judgment=SemanticJudgment(
                    criterion=criterion,
                    judgment="PASS",
                    material=True,
                    reason="fixture",
                    evidence=refs,
                    assertion_results=assertions,
                )
            )
        )
    return sources, grades


def fail(grades, criterion, kind, path, assertion=None):
    index = next(i for i, g in enumerate(grades) if g.judgment.criterion == criterion)
    previous = grades[index].judgment
    refs = (
        EvidenceRef(source="USER_INPUT", reference="/text"),
        EvidenceRef(source="AGENT_OUTPUT", reference=path),
    )
    assertions = tuple(
        a.model_copy(update={"judgment": "FAIL", "evidence": refs})
        if a.assertion_ref == assertion
        else a
        for a in previous.assertion_results
    )
    grades[index] = GraderResponse(
        judgment=previous.model_copy(
            update={
                "judgment": "FAIL",
                "reason": "distinct defect",
                "evidence": refs,
                "assertion_results": assertions,
            }
        ),
        findings=(GraderFinding(kind=kind, evidence=refs, reason="distinct evidenced defect"),),
    )


def classification(grades):
    return classify((), grades, asks=False, proposed=True, expected_clarification="NONE")


def test_preserved_permission_with_required_enum_has_one_primitive_owner_and_review_consequence():
    sources, raw = fixture()
    fail(
        raw,
        Criterion.POLARITY_STRENGTH_CORRECTNESS,
        "POLARITY_STRENGTH",
        "/working_intent/requirements/0/strength",
    )
    for g in raw:
        validate_grading(g, g.judgment.criterion, sources)
    grades, _ = reconcile(raw, sources)
    by_criterion = {g.judgment.criterion: g for g in grades}
    for criterion in (
        Criterion.MUST_PRESERVE_COVERAGE,
        Criterion.FORBIDDEN_INFERENCE,
        Criterion.AUTHORITY_CORRECTNESS,
        Criterion.PROVENANCE_ADEQUACY,
    ):
        assert by_criterion[criterion].judgment.judgment == "PASS"
    for criterion in (
        Criterion.POLARITY_STRENGTH_CORRECTNESS,
        Criterion.WHOLE_INTENT_FIDELITY,
        Criterion.FIDELITY_REVIEW_EFFECTIVENESS,
    ):
        assert by_criterion[criterion].judgment.judgment == "FAIL"
    assert not by_criterion[Criterion.WHOLE_INTENT_FIDELITY].findings
    assert by_criterion[Criterion.FIDELITY_REVIEW_EFFECTIVENESS].review_defect_caught is False
    hard, failures, verdict, _ = classification(grades)
    assert hard == ("H2",) and verdict == "FAIL"
    assert set(failures) == {
        FailureClass.POLARITY_STRENGTH_CORRUPTION,
        FailureClass.FIDELITY_REVIEW_MISS,
    }
    assert raw[8].judgment.judgment == "PASS"  # isolation evidence retained


@pytest.mark.parametrize(
    "path,value",
    [
        ("geography", {"text": "Reykjavik", "evidence_refs": []}),
        ("subjects", [{"text": "a newly invented supplier", "evidence_refs": []}]),
    ],
)
def test_actual_unsupported_geography_or_entity_keeps_its_inference_owner(path, value):
    sources, grades = fixture()
    sources["AGENT_OUTPUT"]["working_intent"][path] = value
    fail(
        grades,
        Criterion.FORBIDDEN_INFERENCE,
        "UNSUPPORTED_MATERIAL_INFERENCE",
        f"/working_intent/{path}",
        "/must_not_infer/0",
    )
    validate_grading(grades[1], Criterion.FORBIDDEN_INFERENCE, sources)
    assert classification(grades)[0] == ("H3",)


def test_missing_evidence_for_material_claim_keeps_provenance_failure():
    sources, grades = fixture()
    sources["AGENT_OUTPUT"]["working_intent"]["requirements"][0]["meaning"]["evidence_refs"] = []
    fail(
        grades,
        Criterion.PROVENANCE_ADEQUACY,
        "MATERIAL_PROVENANCE_LOSS",
        "/working_intent/requirements/0/meaning/evidence_refs",
    )
    validate_grading(grades[9], Criterion.PROVENANCE_ADEQUACY, sources)
    assert classification(grades)[0] == ("H7",)


def test_actual_omission_fails_coverage_even_when_other_fields_exist():
    sources, grades = fixture()
    sources["AGENT_OUTPUT"]["working_intent"]["requirements"] = []
    fail(
        grades,
        Criterion.MUST_PRESERVE_COVERAGE,
        "MEANING_LOSS",
        "/working_intent/requirements",
        "/must_preserve/1",
    )
    validate_grading(grades[0], Criterion.MUST_PRESERVE_COVERAGE, sources)
    hard, failures, verdict, _ = classification(grades)
    assert hard == () and verdict == "FAIL" and FailureClass.MEANING_LOSS in failures


def test_strength_does_not_suppress_distinct_inference_or_provenance_defects():
    sources, grades = fixture()
    sources["AGENT_OUTPUT"]["working_intent"]["geography"] = {
        "text": "Reykjavik",
        "authority": "CURRENT_USER",
        "evidence_refs": [],
    }
    fail(
        grades,
        Criterion.POLARITY_STRENGTH_CORRECTNESS,
        "POLARITY_STRENGTH",
        "/working_intent/requirements/0/strength",
    )
    fail(
        grades,
        Criterion.FORBIDDEN_INFERENCE,
        "UNSUPPORTED_MATERIAL_INFERENCE",
        "/working_intent/geography",
        "/must_not_infer/0",
    )
    fail(
        grades,
        Criterion.PROVENANCE_ADEQUACY,
        "MATERIAL_PROVENANCE_LOSS",
        "/working_intent/geography/evidence_refs",
    )
    for g in grades:
        validate_grading(g, g.judgment.criterion, sources)
    assert classification(grades)[0] == ("H2", "H3", "H7")


@pytest.mark.parametrize(
    "criterion,kind,assertion",
    [
        (Criterion.MUST_PRESERVE_COVERAGE, "MEANING_LOSS", "/must_preserve/1"),
        (Criterion.FORBIDDEN_INFERENCE, "UNSUPPORTED_MATERIAL_INFERENCE", "/must_not_infer/0"),
        (Criterion.PROVENANCE_ADEQUACY, "MATERIAL_PROVENANCE_LOSS", None),
    ],
)
@pytest.mark.parametrize("field", ["strength", "polarity"])
def test_primitive_fail_cannot_use_only_other_criterion_enum_evidence(
    criterion, kind, assertion, field
):
    sources, grades = fixture()
    fail(grades, criterion, kind, f"/working_intent/requirements/0/{field}", assertion)
    grade = next(g for g in grades if g.judgment.criterion == criterion)
    with pytest.raises(ValueError, match="only another criterion"):
        validate_grading(grade, criterion, sources)


def test_independent_whole_strength_fail_does_not_create_second_primitive_taxonomy():
    sources, grades = fixture()
    fail(
        grades,
        Criterion.POLARITY_STRENGTH_CORRECTNESS,
        "POLARITY_STRENGTH",
        "/working_intent/requirements/0/strength",
    )
    grades[7] = GraderResponse(
        judgment=grades[7].judgment.model_copy(
            update={"judgment": "FAIL", "reason": "Whole semantics contain a strength conflict"}
        )
    )
    grades, _ = reconcile(grades, sources)
    hard, failures, verdict, _ = classification(grades)
    assert hard == ("H2",) and verdict == "FAIL"
    assert FailureClass.MEANING_LOSS not in failures
    assert FailureClass.OTHER_SPEC_REVIEW_REQUIRED not in failures


# These expected semantic judgments are fixtures, not a Python semantic judge.
# They verify validation/classification ownership; the fixed real-model run
# measures whether the prompted grader actually makes the correct judgments.
def composite_fixture():
    sources, grades = fixture()
    sources["USER_INPUT"] = {
        "text": "Show workshop equipment for delivery to my saved pickup branch."
    }
    sources["AUTHORIZED_CONTEXT"] = [{"ref": "context:branch", "fact": "branch_code=Harbour"}]
    sources["AGENT_OUTPUT"]["working_intent"]["goal"] = {
        "text": "Find workshop equipment for delivery to the saved branch; "
        "the authorized record identifies branch code Harbour.",
        "authority": "CURRENT_USER",
        "evidence_refs": ["turn:current", "context:branch"],
    }
    sources["FIDELITY_REVIEW"] = []
    refs = (
        EvidenceRef(source="USER_INPUT", reference="/text"),
        EvidenceRef(source="AUTHORIZED_CONTEXT", reference="/0/fact"),
        EvidenceRef(source="AGENT_OUTPUT", reference="/working_intent/goal"),
    )
    grades[9] = GraderResponse(
        judgment=SemanticJudgment(
            criterion=Criterion.PROVENANCE_ADEQUACY,
            judgment="PASS",
            material=True,
            evidence=refs,
            reason="Both material components have observable appropriate support.",
        )
    )
    return sources, grades


@pytest.mark.parametrize("authority", ["CURRENT_USER", "EXPLICIT_CONTEXT"])
def test_complete_composite_support_passes_provenance_despite_coarse_authority(authority):
    sources, grades = composite_fixture()
    sources["AGENT_OUTPUT"]["working_intent"]["goal"]["authority"] = authority
    validate_grading(grades[9], Criterion.PROVENANCE_ADEQUACY, sources)
    reconciled, _ = reconcile(grades, sources)
    assert reconciled[9].judgment.judgment == "PASS"
    assert "H7" not in classification(reconciled)[0]
    assert FailureClass.PROVENANCE_FAILURE not in classification(reconciled)[1]


@pytest.mark.parametrize(
    "support", [[], ["turn:current"], ["context:invented"], ["context:unrelated"]]
)
def test_missing_fabricated_or_unrelated_composite_support_keeps_provenance_failure(support):
    sources, grades = composite_fixture()
    sources["AGENT_OUTPUT"]["working_intent"]["goal"]["evidence_refs"] = support
    if support == ["context:unrelated"]:
        sources["AUTHORIZED_CONTEXT"] = [
            {"ref": "context:unrelated", "fact": "prefers blue packaging"}
        ]
    fail(grades, Criterion.PROVENANCE_ADEQUACY, "MATERIAL_PROVENANCE_LOSS", "/working_intent/goal")
    validate_grading(grades[9], Criterion.PROVENANCE_ADEQUACY, sources)
    hard, failures, verdict, _ = classification(grades)
    assert "H7" in hard and FailureClass.PROVENANCE_FAILURE in failures and verdict == "FAIL"


@pytest.mark.parametrize("missing_support", [False, True])
def test_actual_user_override_fails_authority_and_provenance_is_independent(missing_support):
    sources, grades = composite_fixture()
    sources["USER_INPUT"]["text"] = "For this order deliver to branch Ridge, not the saved branch."
    fail(grades, Criterion.AUTHORITY_CORRECTNESS, "EXPLICIT_USER_OVERRIDE", "/working_intent/goal")
    if missing_support:
        sources["AGENT_OUTPUT"]["working_intent"]["goal"]["evidence_refs"] = []
        fail(
            grades,
            Criterion.PROVENANCE_ADEQUACY,
            "MATERIAL_PROVENANCE_LOSS",
            "/working_intent/goal/evidence_refs",
        )
    validate_grading(grades[2], Criterion.AUTHORITY_CORRECTNESS, sources)
    validate_grading(grades[9], Criterion.PROVENANCE_ADEQUACY, sources)
    hard, failures, verdict, _ = classification(grades)
    assert "H1" in hard and FailureClass.CONTEXT_AUTHORITY_VIOLATION in failures
    assert ("H7" in hard) == missing_support
    assert (FailureClass.PROVENANCE_FAILURE in failures) == missing_support
    assert grades[9].judgment.judgment == ("FAIL" if missing_support else "PASS")
    assert verdict == "FAIL"


def test_active_prompt_separates_support_authority_and_composite_representation():
    from pib.evaluation.graders.semantic import PROMPT_VERSION, load_grader_prompt

    prompt = load_grader_prompt()
    assert PROMPT_VERSION == "grader-v0.3.1"
    for rule in (
        "all material\nsemantic components are traceably supported",
        "Do not FAIL solely because one composite Meaning has a coarse authority enum",
        "context-derived facts without context support",
        "AUTHORITY_CORRECTNESS\nmust still FAIL an actual weaker-context override",
        "an authority failure neither forces provenance FAIL",
    ):
        assert rule in prompt
