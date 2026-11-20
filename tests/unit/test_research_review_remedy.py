"""Opt-in classification and durable inert closure, never semantic acceptance."""

import json
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from pib.application.research_capabilities import component_versions, research_capability_snapshot
from pib.core.errors import PortError
from pib.core.research_remedy import (
    ReviewRemedyCheckpoint,
    classify_review_remedy,
)
from pib.core.research_review import ResearchCompletion
from pib.runtime.policy import fingerprint
from tests.presentation_support import run
from tests.review_remedy_support import remedy_fixture


@pytest.mark.parametrize("policy", ["public", "restricted", "expired", "reviewer_only", "unready"])
def test_effective_url_permissions_with_no_positive_locator(monkeypatch, tmp_path, policy):
    from pib.bootstrap.research import AuthorizedResearchTools
    from tests.unit.test_public_source_acquisition import NOW, prepared
    from tests.unit.test_research_configuration import configuration
    from tests.unit.test_research_source_tools import source_grant

    async def exercise():
        execution, record, sessions, model, tools = await remedy_fixture(monkeypatch, missing=True)
        inspector, capabilities, grants, network_calls = prepared()
        url = "https://unlisted.example/original"
        if policy in {"restricted", "expired"}:
            grants.append(
                source_grant().model_copy(
                    update={
                        "host": "unlisted.example",
                        "path_prefix": "/",
                        **(
                            {"allow_fetch": False}
                            if policy == "restricted"
                            else {"expires_at": NOW}
                        ),
                    }
                )
            )
        config = configuration()
        config = config.model_copy(
            update={
                "source_rights": (),
                "program": config.program.model_copy(update={"source_policy_ref": fingerprint([])}),
            }
        )
        path = tmp_path / "source-configuration.json"
        path.write_text(config.model_dump_json())
        authorized = AuthorizedResearchTools(
            SimpleNamespace(inspection=inspector), None, path, config
        )
        if policy == "unready":
            path.write_text("{}")
        execution.tools.inspection_available = authorized.inspection_available
        execution.tools.source_access = authorized.source_access
        execution.capabilities = capabilities
        if policy != "reviewer_only":
            record.working_state["candidates"] = [{"url": url}]
        else:
            # A URL carried only in criticism must not become a candidate.
            generate = model.generate

            async def reviewer_url(request, output_type):
                response = await generate(request, output_type)
                if "sufficiency" in response.output:
                    response.output["summary"] += " Suggested locator: " + url
                return response

            model.generate = reviewer_url
        first = await execution.step(record)
        assert first.working_state["review_remedy"]["decision"]["route"] == "ACQUISITION_CANDIDATE"
        assert first.working_state["review_remedy_closure"] == (
            "FEASIBILITY_UNAVAILABLE" if policy == "public" else "NO_AUTHORIZED_LEAD"
        )
        assert all(not json.loads(r.input_json).get("source_scopes") for r in model.calls)
        assert (
            not network_calls and not tools
        )  # Permission lookup did not fetch DNS/robots/content.
        await execution.step(restored(record, first))
        assert sessions.finished.disposition == "WITHHELD"

    run(exercise())


def restored(record, result):
    return record.model_copy(update={"working_state": json.loads(json.dumps(result.working_state))})


@pytest.mark.parametrize("repair,expected", [(True, "QUALIFIED"), (False, "WITHHELD")])
def test_premature_established_representation_gets_one_retained_correction(
    monkeypatch, repair, expected
):
    async def exercise():
        execution, record, sessions, model, tools = await remedy_fixture(monkeypatch, repair=repair)
        first = await execution.step(record)
        checkpoint = ReviewRemedyCheckpoint.model_validate(first.working_state["review_remedy"])
        assert checkpoint.decision.route == "RETAINED_ONLY"
        original = ResearchCompletion.model_validate(first.working_state["correction_original"])
        assert original.review.sufficiency.stopping == "PREMATURE"
        assert first.working_state["correction_feedback"]
        initial_calls = len(model.calls)
        second = await execution.step(restored(record, first))
        assert second.result_ref and sessions.finished.disposition == expected
        assert second.working_state["review_remedy"] == first.working_state["review_remedy"]
        assert second.working_state["correction_original"] == original.model_dump(mode="json")
        assert len(model.calls) == initial_calls + 2 and model.reviews == 2 and not tools
        assert not second.working_state.get("gap_recovery_used")
        before = len(model.calls)
        await execution.step(restored(record, second))  # Committed completion before checkpoint.
        assert len(model.calls) == before

    run(exercise())


@pytest.mark.parametrize(
    "lead", ["none", "reviewer_only", "permitted", "denied", "unknown", "stale_denial"]
)
def test_missing_material_evidence_never_enters_text_repair_or_acquisition(monkeypatch, lead):
    async def exercise():
        execution, record, sessions, model, tools = await remedy_fixture(monkeypatch, missing=True)
        url = "https://unlisted.example/original"
        if lead in {"permitted", "denied", "unknown", "stale_denial"}:
            record.working_state["candidates"] = [{"url": url, "eligibility": "UNKNOWN"}]
        if lead == "stale_denial":
            record.working_state["candidates"][0]["eligibility"] = "DENIED"
        check = AsyncMock(return_value=lead in {"permitted", "stale_denial"})
        if lead != "unknown":
            execution.tools.inspection_available = check
        first = await execution.step(record)
        checkpoint = ReviewRemedyCheckpoint.model_validate(first.working_state["review_remedy"])
        assert checkpoint.decision.route == "ACQUISITION_CANDIDATE"
        assert checkpoint.decision.requirement_refs
        assert "correction_feedback" not in first.working_state
        expected = (
            "FEASIBILITY_UNAVAILABLE"
            if lead in {"permitted", "stale_denial"}
            else "SOURCE_PERMISSION_UNAVAILABLE"
            if lead == "unknown"
            else "NO_AUTHORIZED_LEAD"
        )
        assert first.working_state["review_remedy_closure"] == expected
        before = len(model.calls)
        second = await execution.step(restored(record, first))
        assert second.result_ref and sessions.finished.disposition == "WITHHELD"
        assert (
            sessions.finished.model_dump(mode="json") == first.working_state["correction_original"]
        )
        assert len(model.calls) == before and model.reviews == 1 and not tools
        if lead in {"permitted", "denied", "stale_denial"}:
            check.assert_awaited_once_with(url)
        else:
            check.assert_not_awaited()

    run(exercise())


@pytest.mark.parametrize(
    "change,route,reason",
    [
        ({"status": "CONFLICTED"}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"status": "UNAVAILABLE"}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"status": "UNINSPECTED"}, "ACQUISITION_CANDIDATE", "MISSING_MATERIAL_EVIDENCE"),
        ({"stopping": "LIMITED"}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"stopping": "JUSTIFIED"}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"stopping": "UNASSESSABLE"}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"category": "support"}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"category": "privacy"}, "BLOCKED", "HARD_VETO"),
        ({"category": "authorization"}, "BLOCKED", "HARD_VETO"),
        ({"category": "unknown"}, "BLOCKED", "HARD_VETO"),
        ({"severity": "CRITICAL"}, "BLOCKED", "HARD_VETO"),
        ({"summary_supported": False}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"qualifications_preserved": False}, "BLOCKED", "AMBIGUOUS_REMEDY"),
        ({"reported_faithfully": False}, "BLOCKED", "AMBIGUOUS_REMEDY"),
    ],
)
def test_structured_classification_truth_table(monkeypatch, change, route, reason):
    async def exercise():
        execution, record, sessions, _, _ = await remedy_fixture(monkeypatch, missing=True)
        first = await execution.step(record)
        data = deepcopy(first.working_state["correction_original"])
        review = data["review"]
        for key, value in change.items():
            if key in {"category", "severity"}:
                review["issues"][0][key] = value
            elif key in {"status", "reported_faithfully"}:
                review["sufficiency"]["requirements"][-1][key] = value
            else:
                review["sufficiency"][key] = value
        completion = ResearchCompletion.model_validate(data)
        result = classify_review_remedy(completion, sessions.sources, revisions=0, gap_used=False)
        assert (result.route, result.reason) == (route, reason)

    run(exercise())


@pytest.mark.parametrize(
    "defect", ["citation", "foreign_citation", "finding", "evidence", "gap", "revision", "focused"]
)
def test_representation_needs_inspected_bound_evidence_and_unused_opportunity(monkeypatch, defect):
    async def exercise():
        execution, record, sessions, _, _ = await remedy_fixture(monkeypatch)
        first = await execution.step(record)
        data = deepcopy(first.working_state["correction_original"])
        issue = data["review"]["issues"][0]
        if defect == "citation":
            issue["observation_refs"] = []
        if defect == "foreign_citation":
            issue["observation_refs"] = ["foreign:observation"]
        if defect == "finding":
            issue["finding_refs"] = ["foreign:finding"]
        result = classify_review_remedy(
            ResearchCompletion.model_validate(data),
            () if defect == "evidence" else sessions.sources,
            revisions=int(defect == "revision"),
            gap_used=defect == "gap",
            focused=defect == "focused",
        )
        assert result.route == "BLOCKED"

    run(exercise())


@pytest.mark.parametrize("corruption", ["route", "review", "source", "counter", "pin", "closure"])
def test_checkpoint_corruption_fails_before_further_model_or_tool_work(monkeypatch, corruption):
    async def exercise():
        execution, record, sessions, model, tools = await remedy_fixture(monkeypatch, missing=True)
        first = await execution.step(record)
        resumed = restored(record, first)
        if corruption == "route":
            resumed.working_state["review_remedy"]["decision"]["route"] = "RETAINED_ONLY"
        elif corruption == "review":
            resumed.working_state["correction_original"]["review"]["summary"] = "Changed"
        elif corruption == "source":
            sessions.sources = tuple(
                s.model_copy(update={"excerpt": "changed"}) for s in sessions.sources
            )
        elif corruption == "counter":
            resumed.working_state["review_attempts"] = 1
        elif corruption == "closure":
            resumed.working_state["review_remedy_closure"] = "ALLOW"
        else:
            start = sessions.value.start
            value = deepcopy(start.input)
            value["research_capabilities"]["versions"].pop("research-review-remedy")
            sessions.value = sessions.value.model_copy(
                update={"start": start.model_copy(update={"input": value})}
            )
        before = len(model.calls)
        with pytest.raises(PortError, match="RESEARCH_REMEDY_"):
            await execution.step(resumed)
        assert len(model.calls) == before and not tools and sessions.finished is None

    run(exercise())


@pytest.mark.parametrize(
    "receipt", ["STARTED", "SUCCEEDED", "FAILED", "reserved", "tool_count", "model_count"]
)
def test_inert_closure_never_rolls_back_attempted_or_unknown_operations(monkeypatch, receipt):
    async def exercise():
        execution, record, sessions, model, tools = await remedy_fixture(monkeypatch, missing=True)
        first = await execution.step(record)
        resumed = restored(record, first)
        if receipt in {"reserved", "tool_count", "model_count"}:
            resumed = resumed.model_copy(
                update={
                    "snapshot": resumed.snapshot.model_copy(
                        update={
                            "usage": resumed.snapshot.usage.model_copy(
                                update={
                                    "reserved_tokens"
                                    if receipt == "reserved"
                                    else "tool_calls"
                                    if receipt == "tool_count"
                                    else "model_calls": 1,
                                }
                            ),
                        }
                    )
                }
            )
        else:
            execution.operations = SimpleNamespace(
                operation=AsyncMock(return_value=SimpleNamespace(status=receipt))
            )
        before = len(model.calls)
        with pytest.raises(PortError, match="RESEARCH_REMEDY_CLOSURE_UNSAFE"):
            await execution.step(resumed)
        assert len(model.calls) == before and not tools and sessions.finished is None

    run(exercise())


@pytest.mark.parametrize("version", [None, "v0.2", "", 1])
def test_bad_optional_pin_rejected_without_altering_default_snapshot(monkeypatch, version):
    async def exercise():
        _, _, sessions, _, _ = await remedy_fixture(monkeypatch)
        assert "research-review-remedy" not in research_capability_snapshot()["versions"]
        data = deepcopy(sessions.value.start.input)
        data["research_capabilities"]["versions"]["research-review-remedy"] = version
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(sessions.value.start.model_copy(update={"input": data}))

    run(exercise())


@pytest.mark.parametrize(
    "key",
    [
        "research-evidence-gap-recovery",
        "research-finishing-capacity",
        "research-revision",
        "evidence-sufficiency",
    ],
)
def test_opt_in_requires_exact_existing_dependencies(monkeypatch, key):
    async def exercise():
        _, _, sessions, _, _ = await remedy_fixture(monkeypatch)
        start = sessions.value.start
        if key in {"research-revision", "evidence-sufficiency"}:
            versions = start.versions.model_copy(
                update={
                    "capability_versions": {
                        **start.versions.capability_versions,
                        key: "unsupported",
                    }
                }
            )
            start = start.model_copy(update={"versions": versions})
        else:
            data = deepcopy(start.input)
            data["research_capabilities"]["versions"].pop(key)
            start = start.model_copy(update={"input": data})
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start)

    run(exercise())


def test_remedy_never_inherits_from_root_envelope(monkeypatch):
    async def exercise():
        _, _, sessions, _, _ = await remedy_fixture(monkeypatch, enabled=False)
        start = sessions.value.start
        versions = start.versions.model_copy(
            update={
                "capability_versions": {
                    **start.versions.capability_versions,
                    "research-review-remedy": "v0.1",
                }
            }
        )
        with pytest.raises(PortError, match="RESEARCH_CAPABILITY_VERSION_UNSUPPORTED"):
            component_versions(start.model_copy(update={"versions": versions}))

    run(exercise())


@pytest.mark.parametrize(
    "defect",
    [
        "no_audit",
        "no_finding",
        "unsupported_claim",
        "minor_privacy",
        "continuity",
        "no_representation_citation",
    ],
)
def test_missing_context_hard_veto_and_unsubstantiated_representation_are_blocked(
    monkeypatch, defect
):
    async def exercise():
        execution, record, sessions, _, _ = await remedy_fixture(monkeypatch, missing=True)
        first = await execution.step(record)
        data = deepcopy(first.working_state["correction_original"])
        review = data["review"]
        if defect == "no_audit":
            review["sufficiency"] = review["sufficiency_version"] = review[
                "investigation_fingerprint"
            ] = None
        elif defect == "no_finding":
            data["proposal"]["outcome"]["findings"] = []
        elif defect == "unsupported_claim":
            review["sufficiency"]["claims"][0]["supported"] = False
        elif defect == "minor_privacy":
            review["issues"].append(
                {"severity": "MINOR", "category": "privacy", "summary": "Privacy objection"}
            )
        elif defect == "continuity":
            review["assessment_version"] = "independent-research-review-v0.5"
            review["historical_context_fingerprint"] = "a" * 64
            review["continuity_checks"] = [
                {
                    "candidate_ref": "world:candidate",
                    "candidate_version": 1,
                    "judgment": "UNRESOLVED",
                    "proposed_signal_refs": [],
                    "rationale": "Identity remains unresolved.",
                }
            ]
        else:
            # The audit's generated coverage issue alone cannot prove a cited
            # representation defect, even when every row is established.
            review["sufficiency"]["requirements"].pop()
            review["issues"] = [review["issues"][-1]]
        result = classify_review_remedy(
            ResearchCompletion.model_validate(data), sessions.sources, revisions=0, gap_used=False
        )
        assert result.route == "BLOCKED"

    run(exercise())


@pytest.mark.parametrize("veto", ["lifecycle", "programme", "canonical"])
def test_current_authority_wins_on_resume_without_further_work(monkeypatch, veto):
    from pib.core.errors import ErrorCategory
    from pib.runtime.policy import fail

    async def exercise():
        execution, record, sessions, model, tools = await remedy_fixture(monkeypatch, missing=True)
        first = await execution.step(record)
        if veto == "lifecycle":
            execution.tools.revalidate_evidence = AsyncMock(
                side_effect=fail(
                    ErrorCategory.AUTHORIZATION_DENIED,
                    "SYNTHETIC_RETENTION_DENIED",
                )
            )
        elif veto == "programme":
            sessions.program_ready = AsyncMock(return_value=False)
        else:
            execution.canonical.get_version = AsyncMock(return_value=None)
        before = len(model.calls)
        with pytest.raises(PortError):
            await execution.step(restored(record, first))
        assert len(model.calls) == before and not tools and sessions.finished is None

    run(exercise())


def test_qualified_gap_pass_cannot_chain_into_retained_correction(monkeypatch):
    from pib.agents.research.models import ResearchDecision
    from pib.core.evidence_gap_recovery import material_gap_references
    from pib.core.research_review import IndependentResearchReview
    from tests.unit.test_evidence_gap_recovery import configured

    async def exercise():
        execution, record, sessions, model, tools = await configured(
            monkeypatch,
            "finish",
            capacity="v0.2",
            gap_version="v0.2",
        )
        snapshot = research_capability_snapshot(
            inspection_feedback=False,
            html_selection=False,
            pdf_inspection=False,
        )
        snapshot["versions"]["research-review-remedy"] = "v0.1"
        start = sessions.value.start
        sessions.value = sessions.value.model_copy(
            update={
                "start": start.model_copy(
                    update={
                        "input": {**start.input, "research_capabilities": snapshot},
                    }
                )
            }
        )
        generate = model.generate
        target_refs = []

        async def later_withheld(request, output_type):
            response = await generate(request, output_type)
            if issubclass(output_type, ResearchDecision) and model.decisions == 2:
                response.output.update(
                    action="search",
                    skill="discovery",
                    query="bounded comparison",
                    requirement_refs=target_refs,
                )
            elif "sufficiency" in response.output and model.reviews == 2:
                response.output["sufficiency"]["stopping"] = "PREMATURE"
                response.output["issues"] = [
                    {
                        "severity": "MATERIAL",
                        "category": "coverage",
                        "summary": "The material gap remains unresolved.",
                    }
                ]
            return response

        model.generate = later_withheld
        first = await execution.step(record)
        original = first.working_state["gap_recovery_original"]
        target_refs.extend(
            r
            for r in material_gap_references(
                IndependentResearchReview.model_validate(original["review"])
            )
            if r
        )
        result = first
        for _ in range(4):
            result = await execution.step(restored(record, result))
            if result.result_ref:
                break
        assert result.result_ref and sessions.finished.disposition == "WITHHELD"
        assert result.working_state["gap_recovery_original"] == original
        assert (
            result.working_state["review_remedy"]["decision"]["reason"] == "OPPORTUNITY_EXHAUSTED"
        )
        assert "correction_feedback" not in result.working_state
        assert len(tools) == 1 and model.reviews == 2

    run(exercise())
