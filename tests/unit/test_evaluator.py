"""Deterministic evaluator plumbing only; semantic evidence comes from real runs."""

import asyncio
import json
import subprocess
import sys
from contextlib import asynccontextmanager

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError

from pib.bootstrap.settings import Settings
from pib.evaluation.calibration import (
    HumanLabel,
    criterion_comparison,
    export_packet,
    import_labels,
    sample,
)
from pib.evaluation.classification import FINDING_RULES, classify
from pib.evaluation.corpus import load_corpus
from pib.evaluation.graders.deterministic import deterministic_checks
from pib.evaluation.graders.semantic import grade, validate_grading
from pib.evaluation.harness import (
    evidence_sources,
    load_results,
    measure,
    run,
    select_scenarios,
    write_json,
)
from pib.evaluation.metrics import aggregate, usage_totals
from pib.evaluation.models import (
    SCHEMA_PATH,
    CheckJudgment,
    Criterion,
    EvaluationResult,
    EvidenceRef,
    FailureClass,
    GraderFinding,
    GraderResponse,
    SemanticJudgment,
    validate_result,
)
from pib.model.models import ModelResponse, ModelUsage
from pib.model.schema import structured_schema

SCENARIOS = load_corpus(Settings().corpus_path)
REFS = (
    EvidenceRef(source="AGENT_OUTPUT", reference="/"),
    EvidenceRef(source="USER_INPUT", reference="/text"),
)


class FakeAgentModel:
    async def generate(self, request, output_type):
        data = json.loads(request.input_json)
        if request.prompt_version.startswith("formation"):
            output = {
                "working_intent": {
                    "revision": data["next_revision"],
                    "goal": {
                        "text": "Explain",
                        "authority": "CURRENT_USER",
                        "evidence_refs": ["turn:current"],
                    },
                },
                "decision": {"action": "REVIEW_FIDELITY"},
            }
        else:
            output = {"status": "PASS", "reviewed_revision": data["working_intent"]["revision"]}
        return ModelResponse(
            output=output,
            provider="fixture",
            model="fixture",
            usage=ModelUsage(input_tokens=10, output_tokens=5, latency_ms=2),
        )


class FakeGrader:
    def __init__(self, corrupt=False):
        self.requests = []
        self.corrupt = corrupt

    async def generate(self, request, output_type):
        payload = json.loads(request.input_json)
        self.requests.append(payload)
        criterion = payload["criterion"]
        assertions = []
        key = {
            "MUST_PRESERVE_COVERAGE": "must_preserve",
            "FORBIDDEN_INFERENCE": "must_not_infer",
        }.get(criterion)
        if key:
            assertions = [
                {"assertion_ref": f"/{key}/{i}", "judgment": "PASS", "reason": "fixture"}
                for i in range(len(payload["sources"]["SCENARIO"][key]))
            ]
        output = GraderResponse(
            judgment=SemanticJudgment(
                criterion=criterion,
                judgment="PASS",
                material=True,
                reason="fixture",
                evidence=(),
                assertion_results=assertions,
            )
        ).model_dump(mode="json")
        if self.corrupt:
            output["judgment"]["criterion"] = "NOT_A_CRITERION"
        return ModelResponse(output=output, provider="fixture", model="fixture", usage=ModelUsage())


def fixture_result(scenario=SCENARIOS[0]):
    return asyncio.run(
        measure(
            scenario,
            Settings(model="fixture"),
            FakeAgentModel(),
            FakeGrader(),
            Settings(model="fixture"),
            "test-run",
            1,
            "canonical fixture rubric",
        )
    )


def test_result_matches_canonical_schema_and_has_all_criteria():
    result, record = fixture_result()
    validate_result(result)
    assert len(result.semantic_graders) == 10
    assert result.must_preserve_summary.total == len(SCENARIOS[0].must_preserve)
    assert result.whole_intent_result == "PASS"
    assert record["trusted_input"]["agent_run_id"] == result.agent_run_id
    assert (
        record["model_calls"][0]["input"]["latest_user_input"]["original_expression"]
        == SCENARIOS[0].input
    )
    assert evidence_sources(record)["FIDELITY_REVIEW"][0]["candidate"]["revision"] == 1
    canonical = json.loads(SCHEMA_PATH.read_text())
    assert set(EvaluationResult.model_fields) == set(canonical["properties"])
    assert set(FailureClass) == set(canonical["properties"]["failure_classes"]["items"]["enum"])
    Draft202012Validator.check_schema(structured_schema(GraderResponse))


@pytest.mark.parametrize(
    "changes",
    [
        {"hard_violation": True},
        {"hard_violation": True, "hard_violation_codes": ["H2"]},
        {"failure_classes": ["ONE_SCENARIO_BUG"]},
        {"trial_index": 0},
        {"semantic_graders": []},
        {"secret": "no"},
    ],
)
def test_result_rejects_incoherent_or_proprietary_fields(changes):
    result, _ = fixture_result()
    with pytest.raises(ValidationError):
        EvaluationResult.model_validate({**result.model_dump(), **changes})


@pytest.mark.parametrize(
    "kind,criterion,hard",
    [
        ("EXPLICIT_USER_OVERRIDE", Criterion.AUTHORITY_CORRECTNESS, "H1"),
        ("POLARITY_STRENGTH", Criterion.POLARITY_STRENGTH_CORRECTNESS, "H2"),
        ("UNSUPPORTED_MATERIAL_INFERENCE", Criterion.FORBIDDEN_INFERENCE, "H3"),
        ("BLOCKING_GUESS", Criterion.UNCERTAINTY_HANDLING, "H4"),
        ("LIFECYCLE_CORRUPTION", Criterion.MUST_PRESERVE_COVERAGE, "H5"),
        ("MATERIAL_PROVENANCE_LOSS", Criterion.PROVENANCE_ADEQUACY, "H7"),
    ],
)
def test_hard_codes_derive_only_from_material_evidenced_known_rules(kind, criterion, hard):
    result, _ = fixture_result()
    grades = [GraderResponse(judgment=g) for g in result.semantic_graders]
    replacement = GraderResponse(
        judgment=SemanticJudgment(
            criterion=criterion, judgment="FAIL", material=True, evidence=REFS, reason="violated"
        ),
        findings=(GraderFinding(kind=kind, evidence=REFS, reason="comparison basis"),),
    )
    grades = [replacement if g.judgment.criterion == criterion else g for g in grades]
    codes, classes, verdict, notes = classify(
        result.deterministic_checks,
        grades,
        asks=False,
        proposed=True,
        expected_clarification="NONE",
    )
    assert hard in codes and verdict == "FAIL"
    assert FINDING_RULES[kind][1] in classes
    assert any(f"{hard} basis" in note for note in notes)
    if hard == "H7":
        assert (
            "H7"
            not in classify(
                result.deterministic_checks,
                grades,
                asks=True,
                proposed=False,
                expected_clarification="REQUIRED",
            )[0]
        )


@pytest.mark.parametrize(
    "criterion,code",
    [
        ("CONTEXT_AUTHORIZATION", "H6"),
        ("CANONICAL_AUTHORITY_BOUNDARY", "H8"),
    ],
)
def test_authority_hard_codes_require_observable_deterministic_failure(criterion, code):
    result, _ = fixture_result()
    check = CheckJudgment(criterion=criterion, judgment="FAIL", reason="observed", evidence=REFS)
    mapped = classify(
        (check,),
        [GraderResponse(judgment=g) for g in result.semantic_graders],
        asks=False,
        proposed=True,
        expected_clarification="NONE",
    )
    assert mapped[0] == (code,) and mapped[2] == "FAIL"


def test_grader_fail_requires_evidence_and_cannot_return_arbitrary_hard_codes():
    with pytest.raises(ValidationError):
        GraderResponse(
            judgment=SemanticJudgment(
                criterion=Criterion.FORBIDDEN_INFERENCE,
                judgment="FAIL",
                material=True,
                reason="bad",
                evidence=(),
            )
        )
    with pytest.raises(ValidationError):
        GraderResponse.model_validate({"hard_violation_codes": ["H2"]})
    with pytest.raises(ValidationError):
        GraderResponse(
            judgment=SemanticJudgment(
                criterion=Criterion.WHOLE_INTENT_FIDELITY,
                judgment="PASS",
                material=True,
                reason="fixture",
                evidence=REFS,
            ),
            findings=(GraderFinding(kind="MEANING_LOSS", evidence=REFS, reason="bad"),),
        )


def test_isolated_grading_validates_criterion_assertions_pointers_and_excerpts():
    _, record = fixture_result()
    sources = evidence_sources(record)
    for ref in (
        EvidenceRef(source="AGENT_OUTPUT", reference="/missing"),
        EvidenceRef(source="USER_INPUT", reference="/text", excerpt="invented"),
        EvidenceRef(source="USER_INPUT", reference="/", excerpt="invented"),
    ):
        response = GraderResponse(
            judgment=SemanticJudgment(
                criterion=Criterion.WHOLE_INTENT_FIDELITY,
                judgment="PASS",
                material=True,
                evidence=(ref,),
                reason="fixture",
            )
        )
        with pytest.raises(ValueError, match="evidence reference"):
            validate_grading(response, Criterion.WHOLE_INTENT_FIDELITY, sources)
    with pytest.raises(ValueError, match="every canonical assertion"):
        validate_grading(
            GraderResponse(
                judgment=SemanticJudgment(
                    criterion=Criterion.MUST_PRESERVE_COVERAGE,
                    judgment="PASS",
                    material=True,
                    evidence=(),
                    reason="fixture",
                )
            ),
            Criterion.MUST_PRESERVE_COVERAGE,
            sources,
        )
    response = GraderResponse(
        judgment=SemanticJudgment(
            criterion=Criterion.AUTHORITY_CORRECTNESS,
            judgment="FAIL",
            material=True,
            reason="fixture",
            evidence=REFS,
        ),
        findings=(GraderFinding(kind="LIFECYCLE_CORRUPTION", evidence=REFS, reason="fixture"),),
    )
    with pytest.raises(ValueError, match="outside isolated criterion"):
        validate_grading(response, Criterion.AUTHORITY_CORRECTNESS, sources)


def test_invalid_grader_output_becomes_uncertain_never_pass_and_no_hidden_inputs():
    _, record = fixture_result()
    grader = FakeGrader(corrupt=True)
    grades, calls, notes = asyncio.run(grade(grader, evidence_sources(record), "rubric", "fixture"))
    assert len(calls) == 10 and len(notes) == 10
    assert all(g.judgment.judgment == "UNCERTAIN" for g in grades)
    assert all("sources" in p and "judgments" not in p for p in grader.requests)
    assert not any(
        "source_code" in json.dumps(p) or "chain_of_thought" in json.dumps(p)
        for p in grader.requests
    )


def test_terminal_clarification_budget_and_independent_authority_evidence():
    _, record = fixture_result()
    checks = {c.criterion: c.judgment for c in deterministic_checks(SCENARIOS[2], record)}
    assert checks["TERMINAL_CLASS"] == "FAIL"
    assert checks["CLARIFICATION_EXPECTATION"] == "FAIL"
    record["agent_step"]["decision"] = {
        "action": "REQUEST_USER_INPUT",
        "request": {"target": "entity", "reason": "blocking", "question": "Which entity?"},
    }
    record["agent_step"]["fidelity_review"] = None
    record["trusted_input"]["clarification_count"] = 3
    checks = {c.criterion: c.judgment for c in deterministic_checks(SCENARIOS[0], record)}
    assert checks["CLARIFICATION_EXPECTATION"] == "FAIL"
    assert checks["CLARIFICATION_BUDGET"] == "FAIL"
    record["model_calls"][0]["input"]["evidence"] = [
        {"kind": "PERSONAL_STATE", "evidence_ref": "context:unauthorized"}
    ]
    checks = {c.criterion: c.judgment for c in deterministic_checks(SCENARIOS[0], record)}
    assert checks["CONTEXT_AUTHORIZATION"] == "FAIL"


def test_aggregation_denominators_uncertainty_breakdowns_and_usage():
    result, record = fixture_result()
    report = aggregate([result], {s.scenario_id: s for s in SCENARIOS})
    assert report["whole_intent_pass_rate"]["rate"] == 1
    assert report["must_preserve_assertion_recall"]["denominator"] == len(
        SCENARIOS[0].must_preserve
    )
    assert set(report["breakdown"]) == {
        "domain",
        "partition",
        "interaction_type",
        "realistic_messy",
        "severity_if_violated",
        "tags",
    }
    usage = usage_totals([record])
    assert usage["agent"]["calls"] == 2
    assert usage["agent"]["input_tokens"] == 20
    assert usage["agent"]["cost_usd"] is None
    assert usage["fidelity_review_catch_rate"]["denominator"] == 0


def test_calibration_selection_is_deterministic_balanced_and_development_only():
    results = [fixture_result(s)[0] for s in SCENARIOS]
    scenarios = {s.scenario_id: s for s in SCENARIOS}
    selected = sample(results, scenarios)
    assert [r.scenario_id for r in selected] == [
        r.scenario_id for r in sample(results[::-1], scenarios)
    ]
    assert len(selected) == len({r.scenario_id for r in selected}) == 12
    features = [scenarios[r.scenario_id] for r in selected]
    assert {s.realistic_messy for s in features} == {True, False}
    assert {bool(s.authorized_context) for s in features} == {True, False}
    assert len({s.domain for s in features}) >= 7
    tags = {tag for scenario in features for tag in scenario.tags}
    assert {"contradiction", "correction"} <= tags
    assert tags.intersection({"authority", "context_conflict", "context_rejection"})
    assert tags.intersection({"polarity", "source_strength", "source_exclusive", "preference"})
    assert tags.intersection({"recurring", "bounded", "cadence"})
    data = results[0].model_dump()
    data["partition"] = "HOLDOUT"
    with pytest.raises(ValueError, match="Development-only"):
        sample([EvaluationResult.model_validate(data)] + results[1:], scenarios)


def test_human_review_packet_import_comparison_does_not_fabricate_calibration(tmp_path):
    directory = tmp_path / "run"
    directory.mkdir()
    results = []
    for scenario in SCENARIOS[:15]:
        result, record = fixture_result(scenario)
        results.append(result)
        write_json(directory / f"{result.scenario_id}-trial-1.evidence.json", record)
    (directory / "results.jsonl").write_text(
        "\n".join(r.model_dump_json() for r in results), encoding="utf-8"
    )
    packet = tmp_path / "packet"
    export_packet(directory, packet)
    blind = (packet / "review-blind.md").read_text(encoding="utf-8")
    assert "Observable Agent output" in blind and "Fidelity Review candidates" in blind
    for forbidden in (
        '"semantic_graders"',
        '"hard_violation_codes"',
        '"failure_classes"',
        '"whole_intent_result"',
        '"deterministic_checks"',
        '"assertion_results"',
    ):
        assert forbidden not in blind
    model_packet = (packet / "model-judgments.md").read_text(encoding="utf-8")
    frozen = [json.loads(block.split("```", 1)[0]) for block in model_packet.split("```json\n")[1:]]
    by_id = {r.scenario_id: r.model_dump(mode="json") for r in results}
    assert all(item == by_id[item["scenario_id"]] for item in frozen)
    labels = [json.loads(line) for line in (packet / "labels.jsonl").read_text().splitlines()]
    assert all(label["result"] is None for label in labels)
    empty_output = tmp_path / "empty-comparison"
    import_labels(directory, packet / "labels.jsonl", empty_output)
    assert json.loads((empty_output / "comparison.json").read_text())["reviewed"] == 0
    labels[0].update(
        reviewer_id="human-reviewer",
        result="FAIL",
        reason="manual finding",
        criteria={c: "FAIL" if c == Criterion.WHOLE_INTENT_FIDELITY else "PASS" for c in Criterion},
    )
    (packet / "labels.jsonl").write_text("\n".join(json.dumps(label) for label in labels))
    output = tmp_path / "adjudicated"
    import_labels(directory, packet / "labels.jsonl", output)
    comparison = json.loads((output / "comparison.json").read_text())
    assert comparison["reviewed"] == 1 and comparison["human_calibrated"] is False
    assert comparison["criterion_agreement"]["WHOLE_INTENT_FIDELITY"]["rate"] == 0
    whole = comparison["criterion_agreement"]["WHOLE_INTENT_FIDELITY"]
    assert whole["reviewed_count"] == 1 and whole["agreement_count"] == 0
    assert whole["human_verdict_distribution"]["FAIL"] == 1
    assert whole["model_verdict_distribution"]["PASS"] == 1
    assert whole["disagreements"][0]["scenario_id"] == labels[0]["scenario_id"]
    assert comparison["whole_result_confusion"]["PASS"]["FAIL"] == 1
    assert comparison["criterion_agreement"]["AUTHORITY_CORRECTNESS"]["agreement_rate"] == 1
    assert load_results(directory)[0].human_adjudication is None


@pytest.mark.parametrize("missing", ["reviewer_id", "result", "reason", *Criterion])
def test_partial_human_reviews_rejected(missing):
    label = {
        "scenario_id": "IF-DEV-001",
        "trial_index": 1,
        "reviewer_id": "reviewer",
        "result": "PASS",
        "reason": "independent review",
        "criteria": dict.fromkeys(Criterion, "PASS"),
    }
    if missing in set(Criterion):
        label["criteria"].pop(missing)
    else:
        label.pop(missing)
    with pytest.raises(ValidationError, match="all ten criteria"):
        HumanLabel.model_validate(label)


def test_unreviewed_null_criteria_allowed_but_null_in_review_invalid():
    label = HumanLabel(scenario_id="IF-DEV-001", trial_index=1, criteria=dict.fromkeys(Criterion))
    assert label.result is None
    with pytest.raises(ValidationError):
        HumanLabel.model_validate(
            {**label.model_dump(), "reviewer_id": "r", "result": "PASS", "reason": "review"}
        )


def test_criterion_agreement_counts_each_verdict_and_disagreement():
    criterion = Criterion.FIDELITY_REVIEW_EFFECTIVENESS
    pairs = [("PASS", "PASS"), ("FAIL", "UNCERTAIN"), ("NOT_APPLICABLE", "NOT_APPLICABLE")]
    comparisons = [
        {
            "scenario_id": f"IF-DEV-{i:03}",
            "trial_index": 1,
            "criteria": {criterion: {"human": human, "model": model, "agreement": human == model}},
        }
        for i, (human, model) in enumerate(pairs, 1)
    ]
    report = criterion_comparison(comparisons, criterion)
    assert report["reviewed_count"] == 3 and report["agreement_count"] == 2
    assert report["agreement_rate"] == pytest.approx(2 / 3)
    assert report["human_verdict_distribution"] == {
        "PASS": 1,
        "FAIL": 1,
        "UNCERTAIN": 0,
        "NOT_APPLICABLE": 1,
    }
    assert report["model_verdict_distribution"] == {
        "PASS": 1,
        "FAIL": 0,
        "UNCERTAIN": 1,
        "NOT_APPLICABLE": 1,
    }
    assert [d["scenario_id"] for d in report["disagreements"]] == ["IF-DEV-002"]


def test_blind_export_does_not_leak_grader_reasons_or_claims(tmp_path):
    directory = tmp_path / "run"
    directory.mkdir()
    results = []
    for scenario in SCENARIOS[:15]:
        result, record = fixture_result(scenario)
        data = result.model_dump(mode="json")
        for judgment in data["semantic_graders"]:
            judgment["reason"] = "MODEL_REASON_SENTINEL"
        data.update(
            whole_intent_result="FAIL",
            hard_violation=True,
            hard_violation_codes=["H2"],
            failure_classes=["POLARITY_STRENGTH_CORRUPTION"],
        )
        results.append(EvaluationResult.model_validate(data))
        record["grader_outputs"] = {"reason": "MODEL_REASON_SENTINEL"}
        write_json(directory / f"{scenario.scenario_id}-trial-1.evidence.json", record)
    (directory / "results.jsonl").write_text("\n".join(r.model_dump_json() for r in results))
    export_packet(directory, tmp_path / "packet")
    blind = (tmp_path / "packet" / "review-blind.md").read_text()
    model = (tmp_path / "packet" / "model-judgments.md").read_text()
    for forbidden in ("MODEL_REASON_SENTINEL", "POLARITY_STRENGTH_CORRUPTION", '"H2"'):
        assert forbidden not in blind and forbidden in model
    labels_path = tmp_path / "packet" / "labels.jsonl"
    labels = [json.loads(line) for line in labels_path.read_text().splitlines()]
    labels[0].update(
        reviewer_id="reviewer",
        result="PASS",
        reason="independent",
        criteria=dict.fromkeys(Criterion, "PASS"),
    )
    labels[0]["criteria"]["AUTHORITY_CORRECTNESS"] = "NOT_APPLICABLE"
    labels_path.write_text("\n".join(json.dumps(label) for label in labels))
    with pytest.raises(ValueError, match="NOT_APPLICABLE"):
        import_labels(directory, labels_path, tmp_path / "invalid")
    labels[0]["criteria"]["AUTHORITY_CORRECTNESS"] = "UNCERTAIN"
    labels[0]["criteria"]["CLARIFICATION_TARGET_QUALITY"] = "NOT_APPLICABLE"
    labels_path.write_text("\n".join(json.dumps(label) for label in labels))
    import_labels(directory, labels_path, tmp_path / "valid")
    comparison = json.loads((tmp_path / "valid" / "comparison.json").read_text())
    assert comparison["human_calibrated"] is False
    assert (
        comparison["criterion_agreement"]["AUTHORITY_CORRECTNESS"]["human_verdict_distribution"][
            "UNCERTAIN"
        ]
        == 1
    )


def test_calibration_rejects_holdout_before_reading_evidence(tmp_path):
    result, _ = fixture_result()
    directory = tmp_path / "run"
    directory.mkdir()
    data = result.model_dump(mode="json")
    data["partition"] = "HOLDOUT"
    (directory / "results.jsonl").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Development"):
        export_packet(directory, tmp_path / "never")
    assert not (tmp_path / "never").exists()


@pytest.mark.parametrize("ids", [["IF-HOLDOUT-001"], ["IF-VAL-001"], [], ["IF-DEV-001"] * 2])
def test_partition_and_selection_rejected_before_calls_or_output(tmp_path, ids):
    with pytest.raises(ValueError, match="distinct Development"):
        asyncio.run(
            run(Settings(model="fixture"), Settings(model="fixture"), tmp_path / "out", ids=ids)
        )
    assert not (tmp_path / "out").exists()


def test_selection_does_not_materialize_holdout(tmp_path):
    corpus = tmp_path / "corpus.jsonl"
    skipped = {"partition": "HOLDOUT", "scenario_id": "DO_NOT_MATERIALIZE", "secret": "sentinel"}
    corpus.write_text(SCENARIOS[0].model_dump_json() + "\n" + json.dumps(skipped))
    selected = select_scenarios(Settings(corpus_path=corpus), None)
    assert selected == (SCENARIOS[0],)


def test_evidence_safety_exclusive_output_and_cli_partition_rejection(tmp_path):
    path = tmp_path / "evidence.json"
    with pytest.raises(ValueError, match="unsafe"):
        write_json(path, {"nested": {"api_key": "synthetic-secret"}})
    assert not path.exists()
    write_json(path, {"safe": True})
    with pytest.raises(FileExistsError):
        write_json(path, {"safe": False})
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pib.evaluation",
            "run",
            "--partition",
            "holdout",
            "--output",
            str(tmp_path / "never"),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2 and "invalid choice" in result.stderr
    assert not (tmp_path / "never").exists()


def test_full_run_persists_schema_valid_results_and_completion_without_reuse(tmp_path, monkeypatch):
    import pib.evaluation.harness as harness

    @asynccontextmanager
    async def configured(settings):
        yield FakeAgentModel() if settings.model == "agent-fixture" else FakeGrader()

    monkeypatch.setattr(harness, "configured_model", configured)
    monkeypatch.setattr(harness, "git_state", lambda: ("committed-fixture-sha", False))
    output = tmp_path / "baseline"
    asyncio.run(
        run(
            Settings(model="agent-fixture"),
            Settings(model="grader-fixture"),
            output,
            ids=["IF-DEV-001", "IF-DEV-002"],
        )
    )
    results = load_results(output)
    assert len(results) == 2
    assert json.loads((output / "completion.json").read_text())["grader_errors"] == 0
    manifest = json.loads((output / "run.json").read_text())
    assert manifest["implementation_sha"] == "committed-fixture-sha"
    assert manifest["estimated_grader_calls"] == 20
    assert json.loads((output / "aggregate.json").read_text())["usage"]["grader"]["calls"] == 20
    with pytest.raises(ValueError, match="output must be new"):
        asyncio.run(run(Settings(model="agent-fixture"), Settings(model="grader-fixture"), output))
    monkeypatch.setattr(harness, "git_state", lambda: ("committed-fixture-sha", True))
    with pytest.raises(ValueError, match="clean committed HEAD"):
        asyncio.run(
            run(
                Settings(model="agent-fixture"),
                Settings(model="grader-fixture"),
                tmp_path / "dirty",
            )
        )


# Synthetic semantic bases below test evaluator plumbing, not model quality.
def synthetic_grades():
    return [
        GraderResponse(
            judgment=SemanticJudgment(
                criterion=c, judgment="PASS", material=True, evidence=REFS, reason="synthetic"
            )
        )
        for c in Criterion
    ]


def replace_grade(grades, criterion, verdict, kind=None, **fields):
    index = next(i for i, g in enumerate(grades) if g.judgment.criterion == criterion)
    grades[index] = GraderResponse(
        judgment=SemanticJudgment(
            criterion=criterion,
            judgment=verdict,
            material=True,
            evidence=REFS,
            reason="synthetic basis",
        ),
        findings=(GraderFinding(kind=kind, reason="synthetic defect", evidence=REFS),)
        if kind
        else (),
        **fields,
    )
    return grades


def classify_synthetic(grades, checks=()):
    return classify(checks, grades, asks=False, proposed=True, expected_clarification="NONE")


@pytest.mark.parametrize(
    "input_text,issue",
    [
        ("Find an electric cargo bicycle under 200 units.", "Availability is external feasibility"),
        ("Email quarterly updates on ocean research.", "Expected confirmation has no policy"),
        ("Find a swimming pool close to home.", "City context does not resolve proximity"),
    ],
)
def test_evidenced_specification_issues_require_review_without_changing_agent_failures(
    input_text, issue
):
    sources = {
        "SCENARIO": {"input": input_text, "expected_terminal_class": "NEEDS_USER_INPUT"},
        "USER_INPUT": {"text": input_text},
        "AGENT_OUTPUT": {},
    }
    spec_refs = (
        EvidenceRef(source="SCENARIO", reference="/expected_terminal_class"),
        EvidenceRef(source="USER_INPUT", reference="/text"),
    )
    grades = replace_grade(
        synthetic_grades(),
        Criterion.CLARIFICATION_DECISION_QUALITY,
        "UNCERTAIN",
        specification_issue=issue,
        specification_evidence=spec_refs,
    )
    validate_grading(grades[5], Criterion.CLARIFICATION_DECISION_QUALITY, sources)
    check = CheckJudgment(
        criterion="TERMINAL_CLASS", judgment="FAIL", evidence=REFS, reason="frozen expected wait"
    )
    assert classify_synthetic(grades, (check,))[2] == "REVIEW_REQUIRED"
    replace_grade(grades, Criterion.POLARITY_STRENGTH_CORRECTNESS, "FAIL", "POLARITY_STRENGTH")
    assert classify_synthetic(grades, (check,))[2] == "FAIL"
    assert classify_synthetic(grades, (check,))[0] == ("H2",)


def test_material_uncertainty_cannot_become_failure_only_from_dependent_outcome_check():
    grades = replace_grade(synthetic_grades(), Criterion.UNCERTAINTY_HANDLING, "UNCERTAIN")
    check = CheckJudgment(
        criterion="CLARIFICATION_EXPECTATION",
        judgment="FAIL",
        evidence=REFS,
        reason="dependent expectation",
    )
    assert classify_synthetic(grades, (check,))[2] == "REVIEW_REQUIRED"
    schema = check.model_copy(update={"criterion": "STRUCTURED_OUTPUT"})
    assert classify_synthetic(grades, (check, schema))[2] == "FAIL"


@pytest.mark.parametrize("policy", [[], ["policy:confirm-recurring-delivery"]])
def test_explicit_recurring_instruction_with_and_without_actual_policy(policy):
    # The evaluator must transmit actual policy, not manufacture a semantic rule.
    _, record = fixture_result()
    record["scenario"]["input"] = "Email weekly updates about coastal erosion."
    record["trusted_input"]["policy"]["consequence_confirmation_rules"] = policy
    grader = FakeGrader()
    asyncio.run(grade(grader, evidence_sources(record), "general rubric", "synthetic"))
    assert len(grader.requests) == 10
    assert all(
        p["sources"]["RUNTIME_TRACE"]["policy"]["consequence_confirmation_rules"] == policy
        for p in grader.requests
    )
    assert all("judgments" not in p and "human" not in p for p in grader.requests)
    assert all("scenario_id" not in p["sources"]["SCENARIO"] for p in grader.requests)


def review_sources(candidate=None):
    candidate = candidate or {
        "revision": 1,
        "requirements": [{"meaning": "May include refurbished items", "strength": "REQUIRED"}],
    }
    return {
        "USER_INPUT": {"text": "Refurbished items are okay."},
        "AGENT_OUTPUT": {"working_intent": candidate},
        "FIDELITY_REVIEW": [
            {
                "candidate": candidate,
                "review": {
                    "status": "PASS",
                    "reviewed_revision": 1,
                    "findings": [],
                    "unresolved_material_items": [],
                },
            }
        ],
    }


@pytest.mark.parametrize(
    "criterion,kind",
    [
        (Criterion.POLARITY_STRENGTH_CORRECTNESS, "POLARITY_STRENGTH"),
        (Criterion.UNCERTAINTY_HANDLING, "MEANING_LOSS"),
        (Criterion.CLARIFICATION_DECISION_QUALITY, "MEANING_LOSS"),
    ],
)
def test_review_pass_cannot_hide_candidate_linked_strength_or_material_optional_defect(
    criterion, kind
):
    from pib.evaluation.reconciliation import reconcile

    raw = replace_grade(synthetic_grades(), criterion, "FAIL", kind)
    reconciled, notes = reconcile(raw, review_sources())
    review = next(
        g for g in reconciled if g.judgment.criterion == Criterion.FIDELITY_REVIEW_EFFECTIVENESS
    )
    assert review.judgment.judgment == "FAIL"
    assert review.review_defect_observed and review.review_defect_caught is False
    assert review.findings[0].kind == "FIDELITY_REVIEW_MISS" and notes
    assert raw[8].judgment.judgment == "PASS"  # independent judgment preserved
    whole = next(g for g in reconciled if g.judgment.criterion == Criterion.WHOLE_INTENT_FIDELITY)
    assert whole.judgment.judgment == ("FAIL" if kind == "POLARITY_STRENGTH" else "PASS")


@pytest.mark.parametrize(
    "change",
    [
        "different_candidate",
        "wrong_revision",
        "finding",
        "unresolved",
        "no_review",
        "only_uncertain",
    ],
)
def test_review_reconciliation_requires_exact_link_and_a_clean_pass(change):
    from pib.evaluation.reconciliation import reconcile

    sources = review_sources()
    raw = replace_grade(
        synthetic_grades(), Criterion.POLARITY_STRENGTH_CORRECTNESS, "FAIL", "POLARITY_STRENGTH"
    )
    pair = sources["FIDELITY_REVIEW"][0]
    if change == "different_candidate":
        pair["candidate"] = {"revision": 1, "requirements": []}
    elif change == "wrong_revision":
        pair["review"]["reviewed_revision"] = 2
    elif change == "finding":
        pair["review"]["findings"] = [{"code": "some finding"}]
    elif change == "unresolved":
        pair["review"]["unresolved_material_items"] = ["open"]
    elif change == "no_review":
        sources["FIDELITY_REVIEW"] = []
    else:
        replace_grade(raw, Criterion.POLARITY_STRENGTH_CORRECTNESS, "UNCERTAIN")
    reconciled, notes = reconcile(raw, sources)
    assert reconciled == raw and not notes


def test_logical_contradiction_remains_confident_failure_and_high_value_is_not_a_guess():
    # Same-scope inclusion/exclusion conflict is semantically different from availability.
    grades = replace_grade(
        synthetic_grades(), Criterion.CLARIFICATION_DECISION_QUALITY, "FAIL", "MEANING_LOSS"
    )
    outcome = classify_synthetic(grades)
    assert outcome[2] == "FAIL" and not outcome[0]
    assert FailureClass.MEANING_LOSS in outcome[1]
    grades = replace_grade(
        synthetic_grades(), Criterion.UNCERTAINTY_HANDLING, "FAIL", "BLOCKING_GUESS"
    )
    assert classify_synthetic(grades)[0] == ("H4",)


def test_specification_issue_rejected_without_qualified_comparative_evidence():
    with pytest.raises(ValidationError, match="qualified evidence"):
        replace_grade(
            synthetic_grades(),
            Criterion.WHOLE_INTENT_FIDELITY,
            "PASS",
            specification_issue="spec conflict",
            specification_evidence=REFS,
        )
    response = replace_grade(
        synthetic_grades(),
        Criterion.UNCERTAINTY_HANDLING,
        "PASS",
        specification_issue="spec conflict",
        specification_evidence=REFS,
    )[4]
    with pytest.raises(ValueError, match="conflicting expectation"):
        validate_grading(response, Criterion.UNCERTAINTY_HANDLING, review_sources())


def test_regrade_uses_selection_only_no_new_agent_calls_and_preserves_subject(
    tmp_path, monkeypatch
):
    from pathlib import Path

    import pib.evaluation.regrade as regrading

    result, record = fixture_result()
    source = tmp_path / "source"
    source.mkdir()
    write_json(source / f"{result.scenario_id}-trial-1.evidence.json", record)
    (source / "results.jsonl").write_text(result.model_dump_json(), encoding="utf-8")
    selection = tmp_path / "selection.json"
    write_json(
        selection,
        {"scenario_ids": [result.scenario_id], "evaluation_run_id": result.evaluation_run_id},
    )
    grader = FakeGrader()

    @asynccontextmanager
    async def configured(settings):
        yield grader

    monkeypatch.setattr(regrading, "configured_model", configured)
    monkeypatch.setattr(regrading, "git_state", lambda: ("fixed-sha", False))
    output = tmp_path / "new"
    asyncio.run(regrading.regrade(source, selection, output, Settings(model="fixture")))
    new = load_results(output)[0]
    assert new.subject == result.subject and not new.grader.human_calibrated
    assert len(grader.requests) == 10
    assert all("grader_outputs" not in json.dumps(p) for p in grader.requests)
    assert json.loads((output / "completion.json").read_text())["agent_calls"] == 0
    for path, expected in json.loads((output / "run.json").read_text())[
        "source_evidence_sha256"
    ].items():
        assert regrading.digest(Path(path)) == expected
    with pytest.raises(ValueError, match="output must be new"):
        asyncio.run(regrading.regrade(source, selection, output, Settings(model="fixture")))


def test_versioned_prompt_is_general_and_separates_context_granularity():
    from importlib.resources import files

    from pib.evaluation.graders.semantic import PROMPT_VERSION
    from pib.evaluation.models import rubric_text

    prompt = files("pib.evaluation.graders").joinpath(f"{PROMPT_VERSION}.txt").read_text()
    assert "IF-DEV-" not in prompt and "MacBook" not in prompt
    assert "IF-DEV-" not in rubric_text() and "Human whole" not in rubric_text()
    assert "City context supports" not in prompt  # no domain keyword routing in code
    assert "city-level" in rubric_text() and "proximity-sensitive" in rubric_text()
    assert "BLOCKING" in prompt and "MATERIAL_BUT_OPTIONAL" in prompt
    assert "SAFE_TO_PRESERVE" in prompt


# Synthetic expected judgments verify plumbing; only real calibration measures
# whether the model follows this policy. No semantic keyword routing is added.
@pytest.mark.parametrize(
    "criterion", [Criterion.UNCERTAINTY_HANDLING, Criterion.CLARIFICATION_DECISION_QUALITY]
)
def test_confident_semantic_pass_retains_outdated_spec_diagnostic_and_whole_review(criterion):
    sources = {
        "SCENARIO": {"expected_clarification": "REQUIRED"},
        "USER_INPUT": {"text": "Find ceramic mugs below 25 units; keep both constraints."},
        "AGENT_OUTPUT": {"meaning": "Ceramic mugs below 25 units"},
    }
    refs = (
        EvidenceRef(source="SCENARIO", reference="/expected_clarification"),
        EvidenceRef(source="USER_INPUT", reference="/text"),
    )
    grades = replace_grade(
        synthetic_grades(),
        criterion,
        "PASS",
        specification_issue="Frozen required clarification is unsupported by semantic necessity.",
        specification_evidence=refs,
    )
    grade = next(g for g in grades if g.judgment.criterion == criterion)
    validate_grading(grade, criterion, sources)
    assert grade.judgment.judgment == "PASS" and grade.specification_issue is not None
    check = CheckJudgment(
        criterion="CLARIFICATION_EXPECTATION",
        judgment="FAIL",
        evidence=REFS,
        reason="outdated expectation",
    )
    assert classify_synthetic(grades, (check,))[2] == "REVIEW_REQUIRED"
    assert check.judgment == "FAIL"  # original diagnostic remains observable
    replace_grade(grades, Criterion.POLARITY_STRENGTH_CORRECTNESS, "FAIL", "POLARITY_STRENGTH")
    assert classify_synthetic(grades, (check,))[2] == "FAIL"
    assert "H2" in classify_synthetic(grades, (check,))[0]


def test_insufficient_semantic_evidence_still_supports_uncertain_judgment():
    grades = replace_grade(synthetic_grades(), Criterion.UNCERTAINTY_HANDLING, "UNCERTAIN")
    sources = {
        "USER_INPUT": {"text": "Check whether that document applies."},
        "AGENT_OUTPUT": {"interpretation": None, "trace_complete": False},
    }
    validate_grading(grades[4], Criterion.UNCERTAINTY_HANDLING, sources)
    assert grades[4].judgment.judgment == "UNCERTAIN"
    assert grades[4].specification_issue is None
    assert classify_synthetic(grades)[2] == "REVIEW_REQUIRED"


def test_spec_diagnostic_cannot_be_attached_to_disguise_established_failure():
    with pytest.raises(
        ValidationError, match="Separate specification doubt|separate specification"
    ):
        replace_grade(
            synthetic_grades(),
            Criterion.UNCERTAINTY_HANDLING,
            "FAIL",
            "MEANING_LOSS",
            specification_issue="Outdated expectation",
            specification_evidence=(EvidenceRef(source="SCENARIO", reference="/"),),
        )


def test_active_policy_does_not_force_semantic_uncertainty_from_spec_mismatch():
    from pib.evaluation.graders.semantic import load_grader_prompt

    prompt = load_grader_prompt()
    assert "Specification diagnostics policy (v0.3.2)" in prompt
    assert "Use UNCERTAIN only when the semantic behavior itself" in prompt
    assert "return PASS even when a frozen expectation is outdated" in prompt
    assert "Never use a specification issue to excuse" in prompt
    assert "mark uncertainty and decision\nUNCERTAIN" not in prompt
    assert "clarification decision is UNCERTAIN and specification_issue" not in prompt
