"""Stable review identities, not matching semantic prose or adding model work."""

import json

import pytest

from pib.agents.research.agent import research_input_json, research_investigation_binding
from pib.agents.research.models import ResearchDecision, ResearchInput
from pib.core.errors import PortError
from pib.core.evidence_gap_recovery import material_gap_references
from pib.core.research_review import IndependentResearchReview
from tests.presentation_support import run
from tests.unit.test_evidence_gap_recovery import configured


def test_legacy_paraphrase_reproduces_browser_failure(monkeypatch):
    async def exercise():
        execution, record, sessions, model, tools = await configured(monkeypatch, "search")
        original = model.generate

        async def paraphrase(request, output_type):
            response = await original(request, output_type)
            if (
                json.loads(request.input_json).get("gap_recovery")
                and response.output.get("action") == "search"
            ):
                response.output["gaps"] = ["Compare the missing alternative using another source."]
            return response

        model.generate = paraphrase
        first = await execution.step(record)
        resumed = record.model_copy(update={"working_state": first.working_state})
        final = await execution.step(resumed)
        assert final.result_ref and not tools
        assert final.working_state["gap_recovery_actions"] == 0
        assert "out-of-scope" in final.working_state["history"][-1]["summary"]
        assert model.reviews == 2

    run(exercise())


async def stable_fixture(monkeypatch, mode="search"):
    values = await configured(monkeypatch, mode, capacity="v0.2")
    execution, record, sessions, model, tools = values
    versions = sessions.value.start.versions.model_copy(
        update={
            "capability_versions": {
                **sessions.value.start.versions.capability_versions,
                "research-evidence-gap-recovery": "v0.2",
            }
        }
    )
    sessions.value = sessions.value.model_copy(
        update={"start": sessions.value.start.model_copy(update={"versions": versions})}
    )
    record = record.model_copy(
        update={"snapshot": record.snapshot.model_copy(update={"versions": versions})}
    )
    original = model.generate

    async def select(request, output_type):
        response = await original(request, output_type)
        body = json.loads(request.input_json)
        if body.get("gap_recovery") and response.output.get("action") == "search":
            ref = next(
                r["requirement_ref"]
                for r in body["gap_recovery"]["requirements"]
                if r["requirement_ref"]
            )
            response.output["requirement_refs"] = [ref]
            response.output["gaps"] = ["A differently worded explanation of the comparison."]
        return response

    model.generate = select
    return execution, record, sessions, model, tools


@pytest.mark.parametrize(
    "mode,reason,actions",
    [
        ("search", "ACTION_ALLOWANCE_EXHAUSTED", 3),
        ("duplicate", "DUPLICATE_ACTION", 0),
        ("finish", "MODEL_STOP", 0),
        ("unknown", "INVALID_REQUIREMENT_REFERENCE", 0),
        ("stale", "INVALID_REQUIREMENT_REFERENCE", 0),
        ("established", "INVALID_REQUIREMENT_REFERENCE", 0),
        ("nonmaterial", "INVALID_REQUIREMENT_REFERENCE", 0),
        ("capacity", "ACTION_ALLOWANCE_EXHAUSTED", 0),
    ],
)
def test_versioned_selection_closure_and_serialized_continuation(
    monkeypatch, mode, reason, actions
):
    async def exercise():
        execution, record, sessions, model, tools = await stable_fixture(
            monkeypatch,
            "finish" if mode == "finish" else "duplicate" if mode == "duplicate" else "search",
        )
        original = model.generate

        async def generate(request, output_type):
            response = await original(request, output_type)
            body = json.loads(request.input_json)
            if mode == "nonmaterial" and "sufficiency" in response.output:
                response.output["sufficiency"]["requirements"].append(
                    {
                        "requirement": "An optional peripheral comparison",
                        "material": False,
                        "status": "UNANSWERED",
                        "reported_faithfully": True,
                        "observation_refs": [],
                        "explanation": "Not material to this need.",
                    }
                )
            if body.get("gap_recovery") and response.output.get("action") == "search":
                if mode == "unknown":
                    response.output["requirement_refs"] = ["fabricated:requirement"]
                elif mode == "established":
                    ref = response.output["requirement_refs"][0]
                    response.output["requirement_refs"] = [ref.rsplit(":", 1)[0] + ":0"]
                elif mode == "stale":
                    previous = retained.model_copy(update={"assessment_ref": "previous:review"})
                    response.output["requirement_refs"] = [
                        next(r for r in material_gap_references(previous) if r)
                    ]
                elif mode == "nonmaterial":
                    ref = response.output["requirement_refs"][0]
                    index = len(body["gap_recovery"]["requirements"]) - 1
                    response.output["requirement_refs"] = [ref.rsplit(":", 1)[0] + f":{index}"]
            return response

        model.generate = generate
        if mode == "duplicate":
            record.working_state["investigation_action_keys"] = ["search:same query"]
        first = await execution.step(record)
        baseline = first.working_state["gap_recovery_original"]
        retained = IndependentResearchReview.model_validate(baseline["review"])
        result = first
        for _ in range(5):
            record = record.model_copy(
                update={"working_state": json.loads(json.dumps(result.working_state))}
            )
            if mode == "capacity":
                record = record.model_copy(
                    update={"limits": record.limits.model_copy(update={"max_tool_calls": 0})}
                )
            result = await execution.step(record)
            if result.result_ref:
                break
        assert result.result_ref and len(tools) == actions
        assert result.working_state["gap_recovery_closure"]["reason"] == reason
        assert result.working_state["gap_recovery_actions"] == actions
        assert result.working_state["gap_recovery_used"] is True
        assert model.reviews == (2 if actions else 1)
        if not actions:
            assert sessions.finished.model_dump(mode="json") == baseline
        assert not any(
            "unpaid" in e.summary
            for e in sessions.events
            if e.kind == "research.gap-recovery.completed"
        )
        if mode == "unknown":
            assert result.working_state["gap_recovery_closure"]["unused_actions"] > 0
            assert "exhausted" not in result.working_state["history"][-1]["summary"]
        requests = [
            r
            for r in model.calls
            if r.operation_ref.endswith(":decide") and "gap-recovery-v0.2" in r.prompt_version
        ]
        assert len(requests) == (0 if mode == "capacity" else 1 if not actions else 3)
        assert all(r.output_schema_version == "research-decision-gap-v0.8" for r in requests)

    run(exercise())


@pytest.mark.parametrize(
    "with_gap,expected",
    [
        (False, "48961923d4d13f6ced31c9a314cf93524dffbb6c165da85a04a38db5c4725a54"),
        (True, "c5953c9782b50519a5a74705e07ff57c785293d2f93ed9aa6fcec7fc5cb4ad57"),
    ],
)
def test_legacy_request_fingerprint_from_b4e923f_is_unchanged(with_gap, expected):
    from pib.agents.research.agent import ResearchAgent
    from pib.core.research_sufficiency import SufficiencyReview
    from pib.model.models import ModelResponse, ModelUsage
    from pib.runtime.policy import fingerprint
    from tests.unit.test_research_agent import context
    from tests.unit.test_research_review import proposal_fixture
    from tests.unit.test_research_sufficiency import audit_fixture

    class Recorder:
        async def generate(self, request, output):
            self.request = request
            return ModelResponse(
                output={"action": "finish", "skill": "synthesis", "summary": "Stop honestly"},
                provider="fixture",
                model="fixture",
                usage=ModelUsage(),
            )

    async def exercise():
        _, proposal, sources = proposal_fixture()
        audit = SufficiencyReview.model_validate(audit_fixture(proposal, sources))
        input = context().model_copy(update={"gap_recovery": audit}) if with_gap else context()
        model = Recorder()
        await ResearchAgent(model=model).decide(input, operation_ref="legacy:decision")
        assert fingerprint(model.request.model_dump(mode="json")) == expected

    run(exercise())


def test_references_bind_exact_review_revision_and_position(monkeypatch):
    async def exercise():
        execution, record, _, _, _ = await configured(monkeypatch, "finish")
        first = await execution.step(record)
        review = IndependentResearchReview.model_validate(
            first.working_state["gap_recovery_original"]["review"]
        )
        audit = review.sufficiency
        assert audit
        unmet = audit.requirements[-1]
        review = review.model_copy(
            update={
                "sufficiency": audit.model_copy(
                    update={
                        "requirements": (
                            *audit.requirements,
                            unmet.model_copy(
                                update={"requirement": "Missing comparison of storage durability"}
                            ),
                            unmet.model_copy(
                                update={
                                    "requirement": "Missing comparison of storage latency",
                                    "material": False,
                                }
                            ),
                        )
                    }
                )
            }
        )
        refs = material_gap_references(review)
        assert refs[0] is None and refs[-1] is None
        assert refs[-2] and refs[-3] and refs[-2] != refs[-3]
        assert refs == material_gap_references(
            IndependentResearchReview.model_validate_json(review.model_dump_json())
        )
        assert not set(r for r in refs if r) & set(
            material_gap_references(review.model_copy(update={"assessment_ref": "other:review"}))
        )
        changed = review.model_copy(
            update={
                "sufficiency": review.sufficiency.model_copy(
                    update={"stopping_reason": "Revised judgment"}
                )
            }
        )
        assert not set(r for r in refs if r) & set(material_gap_references(changed))
        assert all(
            r is None
            for r in material_gap_references(
                review.model_copy(update={"publication_disposition": "WITHHELD"})
            )
        )
        from tests.unit.test_research_agent import context

        input = context().model_copy(
            update={"gap_recovery": review.sufficiency, "gap_requirement_refs": refs}
        )
        wire = json.loads(research_input_json(input))
        assert "gap_requirement_refs" not in wire
        assert [r["requirement_ref"] for r in wire["gap_recovery"]["requirements"]] == list(refs)
        for projected, original in zip(
            wire["gap_recovery"]["requirements"], review.sufficiency.requirements, strict=True
        ):
            projected.pop("requirement_ref")
            assert projected == original.model_dump(mode="json")
        assert (
            research_investigation_binding(input)[1]
            != research_investigation_binding(
                input.model_copy(update={"gap_requirement_refs": None})
            )[1]
        )
        with pytest.raises(ValueError, match="align"):
            ResearchInput.model_validate(
                input.model_copy(update={"gap_requirement_refs": refs[:-1]}).model_dump()
            )
        assert "requirement_refs" not in ResearchDecision.model_json_schema()["properties"]

    run(exercise())


@pytest.mark.parametrize("guard", ["new_observation", "prior_judgment"])
def test_zero_action_fallback_cannot_erase_evidence_or_ambiguous_judgment(monkeypatch, guard):
    async def exercise():
        execution, record, sessions, _, _ = await stable_fixture(monkeypatch, "finish")
        first = await execution.step(record)
        if guard == "new_observation":
            sessions.sources = (
                *sessions.sources,
                sessions.sources[0].model_copy(update={"observation_ref": "new:obs"}),
            )
        else:

            async def operation(*args):
                return object()  # Any retained/ambiguous paid judgment is binding.

            from types import SimpleNamespace

            execution.operations = SimpleNamespace(operation=operation)
        with pytest.raises(PortError) as caught:
            await execution.step(record.model_copy(update={"working_state": first.working_state}))
        assert caught.value.error.code.startswith("GAP_BASELINE_")
        assert sessions.finished is None

    run(exercise())


def test_retained_baseline_still_requires_current_source_rights(monkeypatch):
    from unittest.mock import AsyncMock

    from pib.core.errors import ErrorCategory
    from pib.runtime.policy import fail

    async def exercise():
        execution, record, sessions, _, _ = await stable_fixture(monkeypatch, "finish")
        first = await execution.step(record)
        execution.tools.revalidate_evidence = AsyncMock(
            side_effect=fail(ErrorCategory.AUTHORIZATION_DENIED, "CONTROLLED_RIGHTS_REVOKED")
        )
        with pytest.raises(PortError):
            await execution.step(record.model_copy(update={"working_state": first.working_state}))
        assert sessions.finished is None

    run(exercise())


def test_maximum_reference_projection_is_bounded_without_duplicating_requirements(monkeypatch):
    from pib.core.evidence_gap_recovery import GapRecoveryClosure
    from pib.memory.research_privacy import contains_research_secret_or_payment_data
    from tests.unit.test_research_agent import context

    async def exercise():
        execution, record, _, _, _ = await configured(monkeypatch, "finish")
        first = await execution.step(record)
        review = IndependentResearchReview.model_validate(
            first.working_state["gap_recovery_original"]["review"]
        )
        requirement = review.sufficiency.requirements[-1]
        audit = review.sufficiency.model_copy(
            update={
                "requirements": tuple(
                    requirement.model_copy(
                        update={"requirement": f"Unrelated requirement {i}: 37 kPa; ±0.3 kPa"}
                    )
                    for i in range(40)
                )
            }
        )
        review = review.model_copy(update={"sufficiency": audit})
        before = context().model_copy(update={"gap_recovery": audit})
        after = before.model_copy(
            update={
                "gap_requirement_refs": material_gap_references(review),
                "gap_recovery_closure": GapRecoveryClosure(
                    reason="MODEL_STOP", unused_actions=2, tool_actions=1
                ),
            }
        )
        body = json.loads(research_input_json(after))
        assert not contains_research_secret_or_payment_data(body["gap_recovery"])
        delta = len(research_input_json(after).encode()) - len(research_input_json(before).encode())
        print("max_40_requirement_reference_and_closure_bytes=", delta)
        assert 0 < delta <= 4096
        assert research_investigation_binding(after)[1] != research_investigation_binding(before)[1]

    run(exercise())
