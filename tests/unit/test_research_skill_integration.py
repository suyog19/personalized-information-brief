"""Skill decisions and execution fences; scripted judgments are not semantic evidence."""

import json
from datetime import timedelta

import pytest

from pib.agents.research.agent import (
    ResearchAgent,
    ResearchReviewer,
    research_investigation_binding,
)
from pib.agents.research.models import ResearchDecision
from pib.agents.research.specializations import (
    AI_ML_RESEARCH,
    CRICKET_NEWS,
    SkillApproval,
    default_specialization_catalog,
)
from pib.bootstrap.research_execution import research_versions
from pib.core.errors import PortError
from pib.core.research_review import validate_publication_review
from pib.specialization import SpecializationCatalog as SharedSpecializationCatalog
from pib.specialization.consumption import SkillSelection, SpecializationSession
from tests.presentation_support import run
from tests.unit.test_portfolio_investigation import scripted_execution
from tests.unit.test_research_agent import Model, context
from tests.unit.test_research_dialogue_execution import fixture, runtime_record
from tests.unit.test_research_historical_review import historical
from tests.unit.test_research_review import proposal_fixture
from tests.unit.test_research_source_tools import NOW
from tests.unit.test_research_sufficiency import audit_fixture


async def authorized():
    return None


def selecting(wire, references):
    original = wire.generate

    async def generate(request, output_type):
        response = await original(request, output_type)
        if output_type is SkillSelection:
            return response.model_copy(
                update={
                    "output": {
                        "references": [r.model_dump() for r in references],
                        "rationale": "Applicable scripted task expertise",
                    }
                }
            )
        return response

    wire.generate = generate
    return wire


@pytest.mark.parametrize(
    "references",
    [
        (),
        (AI_ML_RESEARCH.reference,),
        (CRICKET_NEWS.reference,),
        (AI_ML_RESEARCH.reference, CRICKET_NEWS.reference),
    ],
)
def test_selected_guidance_precedes_provider_choice(references):
    catalog = default_specialization_catalog().snapshot(("ai-ml-research", "cricket-news"))
    value = context().model_copy(update={"specialization_catalog": catalog})
    wire = Model(
        {
            "action": "search",
            "skill": "discovery",
            "summary": "Locate permitted originals",
            "query": "original publication methods and match scorecard",
            "specializations": [r.model_dump() for r in references],
        }
    )
    selecting(wire, references)
    session = SpecializationSession(
        default_specialization_catalog(),
        ("ai-ml-research", "cricket-news"),
        context_ref="provider-choice",
        check=authorized,
    )
    choice = run(
        ResearchAgent(model=wire, specialization=session).decide(
            value, operation_ref="skills:provider"
        )
    )
    assert choice.specializations == references
    assert len(wire.calls) == 2
    assert wire.calls[0][1] is SkillSelection
    for definition in catalog.definitions:
        assert (definition.instructions in wire.calls[1][0].instructions) == (
            definition.reference in references
        )
    payload = json.loads(wire.calls[1][0].input_json)
    assert payload["specialization_catalog"] == list(catalog.catalog_entries())
    assert all("instructions" not in e for e in payload["specialization_catalog"])


def test_selected_guidance_and_exact_snapshot_reach_independent_review():
    intent, proposal, sources = proposal_fixture()
    snapshot = default_specialization_catalog().snapshot(("ai-ml-research",))
    value = context().model_copy(
        update={
            "intent": intent,
            "run_ref": proposal.outcome.run_ref,
            "observations": sources,
            "observed_at": proposal.outcome.evaluated_at,
            "specialization_catalog": snapshot,
            "selected_specializations": (AI_ML_RESEARCH.reference,),
        }
    )
    wire = Model(
        {
            "verdict": "ACCEPT",
            "summary": "Scripted control",
            "sufficiency": audit_fixture(proposal, sources),
        }
    )
    review = run(
        ResearchReviewer(model=wire, sufficiency_review=True).review(
            intent,
            proposal,
            sources,
            operation_ref="skills:review",
            assessed_at=proposal.outcome.evaluated_at,
            investigation=value,
        )
    )
    payload = json.loads(wire.calls[0][0].input_json)
    assert payload["investigation"]["specialization_catalog"] == list(snapshot.catalog_entries())
    assert all(
        "instructions" not in item for item in payload["investigation"]["specialization_catalog"]
    )
    assert payload["investigation"]["selected_specializations"] == [
        AI_ML_RESEARCH.reference.model_dump()
    ]
    assert AI_ML_RESEARCH.instructions not in wire.calls[0][0].instructions
    assert review.investigation_fingerprint
    assert review.publication_disposition == "SUPPORTED"
    changed = value.model_copy(update={"selected_specializations": ()})
    with pytest.raises(ValueError, match="investigation context is stale"):
        validate_publication_review(
            intent,
            proposal,
            sources,
            review,
            investigation_fingerprint=research_investigation_binding(changed)[1],
        )


def test_research_rejects_other_responsibility_catalog_before_model_call():
    shared = SharedSpecializationCatalog()
    definition = AI_ML_RESEARCH.model_copy(
        update={
            "skill_id": "ai-need-interpretation",
            "responsibility": "understand-need",
            "task_scope": ("interpretation",),
            "compatible_with": (),
        }
    )
    shared.register(
        definition,
        SkillApproval(
            reference=definition.reference,
            approved_by="scripted-platform-review",
            independent_evaluation_refs=("scripted:shared-scope-contract",),
        ),
    )
    shared.activate(definition.reference)
    snapshot = shared.snapshot(
        (definition.skill_id,),
        responsibility="understand-need",
        task_scope="interpretation",
    )
    value = context().model_copy(update={"specialization_catalog": snapshot})
    wire = Model({"action": "finish", "skill": "synthesis", "summary": "Must not execute"})
    with pytest.raises(ValueError, match="understand-world investigation"):
        run(ResearchAgent(model=wire).decide(value, operation_ref="scope:denied"))
    assert not wire.calls


def admitted(monkeypatch):
    execution, launch, history, authorization, model, sessions, sources = fixture(monkeypatch)
    approved = launch.program.model_copy(update={"specialization_skill_ids": ("ai-ml-research",)})
    versions = research_versions(approved)
    launch = launch.model_copy(
        update={
            "program": approved,
            "start": launch.start.model_copy(
                update={"versions": versions, "agent_definition": versions.agent_definition}
            ),
        }
    )
    sessions.value = launch
    selecting(model, (AI_ML_RESEARCH.reference,))
    return execution, launch, model, sessions, sources


@pytest.mark.parametrize("revocation", ["disabled", "deprecated", "grant", "tampered"])
def test_pinned_skill_revocation_stops_before_any_model_dispatch(monkeypatch, revocation):
    async def exercise():
        execution, launch, model, sessions, sources = admitted(monkeypatch)
        record = await runtime_record(execution, launch, sources)
        working = dict(record.working_state)
        working["selected_specializations"] = [AI_ML_RESEARCH.reference.model_dump()]
        if revocation == "disabled":
            execution.specialization_catalog.deactivate("ai-ml-research")
        elif revocation == "deprecated":
            execution.specialization_catalog.deprecate(AI_ML_RESEARCH.reference)
        elif revocation == "grant":
            sessions.value = launch.model_copy(
                update={
                    "program": launch.program.model_copy(update={"specialization_skill_ids": ()})
                }
            )
        else:
            working["specialization_catalog_fingerprint"] = "0" * 64
        with pytest.raises((PortError, ValueError)):
            await execution.step(record.model_copy(update={"working_state": working}))
        assert not model.calls
        assert sessions.finished is None

    run(exercise())


def test_rollout_and_rollback_preserve_run_catalog_and_selected_version(monkeypatch):
    async def exercise():
        execution, launch, model, _, sources = admitted(monkeypatch)
        record = await runtime_record(execution, launch, sources)
        retained = json.dumps(record.working_state, sort_keys=True)
        new = AI_ML_RESEARCH.model_copy(
            update={
                "version": "v0.4",
                "instructions": AI_ML_RESEARCH.instructions + " Preserve exact experimental setup.",
            }
        )
        execution.specialization_catalog.register(
            new,
            SkillApproval(
                reference=new.reference,
                approved_by="scripted-test-reviewer",
                independent_evaluation_refs=("scripted:rollout-control",),
            ),
        )
        execution.specialization_catalog.activate(new.reference)
        # A permitted inspection-free finish still consumes the original catalog.
        original = model.generate
        observed_catalogs = []

        async def generate(request, output_type):
            response = await original(request, output_type)
            if isinstance(output_type, type) and issubclass(output_type, ResearchDecision):
                payload = json.loads(request.input_json)
                observed_catalogs.append(payload["specialization_catalog"][0]["reference"])
                # Avoid synthesis; a selected bounded knowledge action is not admitted here.
                raise RuntimeError("observed pinned catalog")
            return response

        model.generate = generate
        with pytest.raises(PortError, match="MODEL_EXECUTION_INTERRUPTED") as interrupted:
            await execution.step(record)
        assert observed_catalogs == [AI_ML_RESEARCH.reference.model_dump()]
        assert interrupted.value.error.model_execution is not None
        assert interrupted.value.error.model_execution.phase == "DISPATCH"
        execution.specialization_catalog.rollback(AI_ML_RESEARCH.reference)
        assert json.dumps(record.working_state, sort_keys=True) == retained
        assert execution.specialization_catalog.snapshot(("ai-ml-research",)).definitions == (
            AI_ML_RESEARCH,
        )

    run(exercise())


def test_program_revoked_during_model_call_cannot_continue_or_publish(monkeypatch):
    async def exercise():
        execution, launch, model, sessions, sources = admitted(monkeypatch)
        record = await runtime_record(execution, launch, sources)
        ready = True

        async def program_ready(approved):
            return ready

        def revoke():
            nonlocal ready
            ready = False

        sessions.program_ready = program_ready
        model.after_call = revoke
        with pytest.raises(PortError, match="RESEARCH_PROGRAM_UNAVAILABLE"):
            await execution.step(record)
        assert len(model.calls) == 1
        assert sessions.finished is None
        assert not any(e.kind == "research.decision" for e in sessions.events)

    run(exercise())


@pytest.mark.parametrize("stale", [False, True])
def test_selected_skill_reuses_history_locator_with_fresh_original_inspection(monkeypatch, stale):
    async def exercise():
        previous = historical()
        attribution = previous.source_attribution[0].model_dump(mode="json")
        attribution["source_url"] = "https://source.example/doc"
        if stale:
            attribution["observed_at"] = (NOW - timedelta(days=365)).isoformat()
        previous = type(previous).model_validate(
            {
                **previous.model_dump(mode="json"),
                "source_attribution": [attribution],
            }
        )
        execution, launch, sessions, _, calls, inspections = scripted_execution(
            monkeypatch, (previous,)
        )
        approved = launch.program.model_copy(
            update={"specialization_skill_ids": ("ai-ml-research",)}
        )
        versions = research_versions(approved)
        launch = launch.model_copy(
            update={
                "program": approved,
                "start": launch.start.model_copy(
                    update={"versions": versions, "agent_definition": versions.agent_definition}
                ),
            }
        )
        sessions.value = launch
        record = await runtime_record(execution, launch, ())
        execution.model = Model(
            {
                "action": "inspect",
                "skill": "inspection",
                "summary": "Reinspect original research measurement",
                "url": "https://source.example/doc",
                "specializations": [AI_ML_RESEARCH.reference.model_dump()],
            }
        )
        selecting(execution.model, (AI_ML_RESEARCH.reference,))
        result = await execution.step(record)
        payload = json.loads(execution.model.calls[1][0].input_json)
        assert payload["observations"] == []
        assert payload["historical_source_leads"][0]["eligibility"] == "UNKNOWN"
        assert calls == [] and len(inspections) == 1
        assert result.working_state["selected_specializations"] == [
            AI_ML_RESEARCH.reference.model_dump()
        ]
        assert result.working_state["history"][-1]["specializations"] == [
            AI_ML_RESEARCH.reference.model_dump()
        ]
        assert sessions.sources[0].retrieved_at == NOW
        assert sessions.sources[0].observation_ref not in previous.evidence_refs

    run(exercise())
