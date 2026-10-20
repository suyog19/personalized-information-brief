"""Optional shared consumer lifecycle through an unpaid scripted ModelPort."""

import asyncio
import hashlib
import json

import pytest
from pydantic import BaseModel

from pib.core.types import Contract
from pib.model.models import ModelRequest, ModelResponse, ModelUsage
from pib.runtime.records import OperationKind, OperationStatus, RuntimeOperationRecord
from pib.specialization.catalog import (
    SkillApproval,
    SkillRef,
    SpecializationCatalog,
    TrustedSpecialization,
)
from pib.specialization.consumption import SkillSelection, SpecializationSession
from pib.specialization.domains import AI_ML_RESEARCH, domain_skill_catalog, domain_skill_ids


class Output(Contract):
    value: str


class ScriptedGateway:
    """Stores the same model-operation receipt shape; not PostgreSQL integration evidence."""

    def __init__(self):
        self.calls = []
        self.records = {}
        self.selection_refs = None
        self.selection_hook = None

    async def generate(self, request: ModelRequest, output_type: type[BaseModel]) -> ModelResponse:
        self.calls.append((request, output_type))
        if output_type is SkillSelection:
            offered = request.specialization["catalog"]["definitions"]
            if self.selection_refs is None:
                data = offered[0]
                reference = TrustedSpecialization.model_validate(data).reference
                refs = [reference.model_dump(mode="json")]
            else:
                refs = [ref.model_dump(mode="json") for ref in self.selection_refs]
            output = {"references": refs, "rationale": "Scripted optional-domain choice."}
            if self.selection_hook:
                self.selection_hook()
        else:
            output = {"value": "done"}
        response = ModelResponse(
            output=output, provider="scripted", model="no-live-model", usage=ModelUsage()
        )
        if output_type is SkillSelection:
            self.records[request.operation_ref] = RuntimeOperationRecord(
                agent_run_id="run:scripted",
                operation_ref=request.operation_ref,
                kind=OperationKind.MODEL,
                request_fingerprint=hashlib.sha256(request.model_dump_json().encode()).hexdigest(),
                status=OperationStatus.SUCCEEDED,
                request_snapshot=request.model_dump(mode="json"),
                result={"output": output},
                attribution={"specialization": request.specialization},
            )
        return response

    async def load(self, operation_ref):
        return self.records.get(operation_ref)


async def authorized():
    return None


def request(operation="task:1"):
    return ModelRequest(
        operation_ref=operation,
        instructions="Original admitted generic task instructions.",
        input_json=json.dumps({"accepted_need": "AI/ML research evidence"}),
        prompt_version="generic-v0.1",
        output_schema_version="output-v0.1",
        max_output_tokens=4000,
    )


def session(catalog, grants, gateway=None, revision="v0.1"):
    return SpecializationSession(
        catalog,
        grants,
        context_ref="admitted:context",
        revision_ref=revision,
        check=authorized,
        load_record=gateway.load if gateway else None,
    )


def test_empty_coverage_adds_no_selection_operation_and_no_negative_cache():
    async def scenario():
        catalog = SpecializationCatalog()
        gateway = ScriptedGateway()
        admitted = session(catalog, ())
        model = admitted.model(gateway, "understand-world", "investigation")
        original = request()
        assert (await model.generate(original, Output)).output == {"value": "done"}
        assert gateway.calls == [(original, Output)]
        assert admitted.bindings == ()
        # Later trusted registration and grant admission need no new consumer route.
        catalog.register(
            AI_ML_RESEARCH,
            SkillApproval(
                reference=AI_ML_RESEARCH.reference,
                approved_by="scripted-test",
                independent_evaluation_refs=("scripted-control-only",),
            ),
        )
        admitted.granted_skill_ids = (AI_ML_RESEARCH.skill_id,)
        await model.generate(request("task:2"), Output)
        assert len(gateway.calls) == 2  # Still inactive, still generic.
        catalog.activate(AI_ML_RESEARCH.reference)
        await model.generate(request("task:3"), Output)
        assert [kind for _, kind in gateway.calls] == [Output, Output, SkillSelection, Output]
        assert AI_ML_RESEARCH.instructions in gateway.calls[-1][0].instructions

    asyncio.run(scenario())


def test_partial_scopes_stay_generic_while_evaluator_receives_only_its_criteria():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        grants = domain_skill_ids("understand-world", "investigation", purpose="actor")
        admitted = session(catalog, grants)
        generic = request("generic:need")
        await admitted.model(gateway, "understand-need", "intent-formation").generate(
            generic, Output
        )
        assert gateway.calls == [(generic, Output)]
        evaluation_ids = domain_skill_ids(
            "understand-world", "research-evaluation", purpose="evaluator"
        )
        admitted.granted_skill_ids = (*grants, *evaluation_ids)
        model = admitted.model(gateway, "understand-world", "research-evaluation", evaluator=True)
        await model.generate(request("review:1"), Output)
        material = gateway.calls[-1][0]
        assert "Independently" in material.instructions
        assert AI_ML_RESEARCH.instructions not in material.instructions
        assert material.specialization["evaluator"] is True
        with pytest.raises(ValueError, match="evaluator"):
            admitted.model(gateway, "understand-world", "research-evaluation")

    asyncio.run(scenario())


def test_rollout_pins_history_and_explicit_revision_can_select_current_version():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        admitted = session(catalog, (AI_ML_RESEARCH.skill_id,))
        model = admitted.model(gateway, "understand-world", "investigation")
        await model.generate(request(), Output)
        original = admitted.bindings[0]
        original_json = original.model_dump_json()
        replacement = TrustedSpecialization.model_validate(
            {**AI_ML_RESEARCH.model_dump(), "version": "v0.4"}
        )
        catalog.register(
            replacement,
            SkillApproval(
                reference=replacement.reference,
                approved_by="scripted",
                independent_evaluation_refs=("scripted-not-live-semantic-evidence",),
            ),
        )
        catalog.activate(replacement.reference)
        await model.generate(request("task:2"), Output)
        assert admitted.bindings[0].model_dump_json() == original_json
        assert gateway.calls[-1][0].specialization["selected"][0]["version"] == "v0.3"
        assert len([kind for _, kind in gateway.calls if kind is SkillSelection]) == 1
        revised = admitted.revise("v0.2")
        await revised.model(gateway, "understand-world", "investigation").generate(
            request("task:3"), Output
        )
        assert revised.bindings[0].references == (replacement.reference,)
        assert original.references == (AI_ML_RESEARCH.reference,)
        with pytest.raises(ValueError, match="distinct"):
            admitted.revise("v0.1")

    asyncio.run(scenario())


@pytest.mark.parametrize("failure", ["unknown", "unauthorized", "changed", "revoked"])
def test_invalid_or_revoked_selection_never_falls_back_to_generic(failure):
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        admitted = session(catalog, (AI_ML_RESEARCH.skill_id,))
        if failure == "unknown":
            gateway.selection_refs = (
                SkillRef(skill_id="unknown-skill", version="v0.3", digest="0" * 64),
            )
        elif failure == "unauthorized":
            other = catalog.snapshot(
                domain_skill_ids("understand-need", "intent-formation", purpose="actor"),
                responsibility="understand-need",
                task_scope="intent-formation",
            ).definitions[0]
            gateway.selection_refs = (other.reference,)
        elif failure == "changed":
            gateway.selection_refs = (
                SkillRef(
                    skill_id=AI_ML_RESEARCH.skill_id,
                    version="v0.3",
                    digest="0" * 64,
                ),
            )
        else:
            gateway.selection_hook = lambda: catalog.deactivate(AI_ML_RESEARCH.skill_id)
        with pytest.raises(ValueError):
            await admitted.model(gateway, "understand-world", "investigation").generate(
                request(), Output
            )
        assert [kind for _, kind in gateway.calls] == [SkillSelection]
        assert admitted.bindings == ()

    asyncio.run(scenario())


def test_previously_selected_revocation_and_changed_admission_block_future_task():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        admitted = session(catalog, (AI_ML_RESEARCH.skill_id,))
        model = admitted.model(gateway, "understand-world", "investigation")
        await model.generate(request(), Output)
        admitted.granted_skill_ids = ()
        with pytest.raises(ValueError, match="grant changed"):
            await model.generate(request("task:2"), Output)
        admitted.granted_skill_ids = (AI_ML_RESEARCH.skill_id,)
        catalog.deactivate(AI_ML_RESEARCH.skill_id)
        with pytest.raises(ValueError, match="disabled"):
            await model.generate(request("task:3"), Output)
        assert len(gateway.calls) == 2

    asyncio.run(scenario())


def test_durable_selection_restore_reuses_exact_pin_without_another_selection():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        first = session(catalog, (AI_ML_RESEARCH.skill_id,), gateway)
        await first.model(gateway, "understand-world", "investigation").generate(request(), Output)
        snapshot = first.bindings[0].model_dump_json()
        replacement = TrustedSpecialization.model_validate(
            {**AI_ML_RESEARCH.model_dump(), "version": "v0.4"}
        )
        catalog.register(
            replacement,
            SkillApproval(
                reference=replacement.reference,
                approved_by="scripted",
                independent_evaluation_refs=("scripted",),
            ),
        )
        catalog.activate(replacement.reference)
        restored = session(catalog, (AI_ML_RESEARCH.skill_id,), gateway)
        await restored.model(gateway, "understand-world", "investigation").generate(
            request("task:2"), Output
        )
        assert restored.bindings[0].model_dump_json() == snapshot
        assert len([kind for _, kind in gateway.calls if kind is SkillSelection]) == 1
        assert gateway.calls[-1][0].specialization["selected"][0]["version"] == "v0.3"

    asyncio.run(scenario())


@pytest.mark.parametrize(
    "fault",
    [
        "failed",
        "started",
        "wrong-operation",
        "wrong-kind",
        "wrong-phase",
        "missing-output",
        "wrong-context",
    ],
)
def test_bad_durable_receipts_fail_closed_without_reselection(fault):
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        first = session(catalog, (AI_ML_RESEARCH.skill_id,), gateway)
        await first.model(gateway, "understand-world", "investigation").generate(request(), Output)
        key, record = next(iter(gateway.records.items()))
        data = record.model_dump()
        if fault in {"failed", "started"}:
            data["status"] = "FAILED" if fault == "failed" else "STARTED"
        elif fault == "wrong-operation":
            data["operation_ref"] = "other:operation"
        elif fault == "wrong-kind":
            data["kind"] = "TOOL"
        elif fault == "missing-output":
            data["result"] = {"not-output": {}}
        elif fault == "wrong-phase":
            data["attribution"]["specialization"]["phase"] = "application"
        else:
            data["attribution"]["specialization"]["context_ref"] = "another:context"
        gateway.records[key] = RuntimeOperationRecord.model_validate(data)
        restored = session(catalog, (AI_ML_RESEARCH.skill_id,), gateway)
        with pytest.raises(ValueError):
            await restored.model(gateway, "understand-world", "investigation").generate(
                request("task:2"), Output
            )
        assert len(gateway.calls) == 2
        assert restored.bindings == ()

    asyncio.run(scenario())


def test_composed_scopes_bypass_selector_wrapping_and_keep_prior_domains_metadata_only():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        world_ids = domain_skill_ids("understand-world", "world-interpretation", purpose="actor")
        change_ids = domain_skill_ids(
            "recognize-meaningful-change", "change-interpretation", purpose="actor"
        )
        admitted = session(catalog, (*world_ids, *change_ids))
        inner = admitted.model(gateway, "understand-world", "world-interpretation")
        outer = admitted.model(inner, "recognize-meaningful-change", "change-interpretation")
        await outer.generate(request(), Output)
        # One separately attributable selector per scope and exactly one material task.
        assert [kind for _, kind in gateway.calls] == [SkillSelection, SkillSelection, Output]
        first, second, material = (call[0] for call in gateway.calls)
        assert len(admitted.bindings) == 2
        assert first.operation_ref != second.operation_ref
        continuity = json.loads(second.input_json)["prior_specialization_context"]
        assert continuity[0]["task_scope"] == "change-interpretation"
        assert continuity[0]["domains"] == ["ai-ml"]
        assert "instructions" not in continuity[0]
        assert "guidance" not in continuity[0]
        assert set(continuity[0]) == {"responsibility", "task_scope", "domains", "selected"}
        first_selected = admitted.bindings[0]
        guidance = first_selected.catalog.definitions[0].instructions
        assert guidance not in second.instructions
        assert guidance not in second.input_json
        assert guidance in material.instructions
        assert material.specialization["task_scope"] == "world-interpretation"
        assert (
            material.specialization["upstream_scopes"][0]["task_scope"] == "change-interpretation"
        )

    asyncio.run(scenario())


def test_explicit_none_choice_is_attributed_without_adding_instruction_content():
    async def scenario():
        catalog = domain_skill_catalog()
        gateway = ScriptedGateway()
        gateway.selection_refs = ()
        admitted = session(catalog, (AI_ML_RESEARCH.skill_id,), gateway)
        model = admitted.model(gateway, "understand-world", "investigation")
        original = request()
        await model.generate(original, Output)
        await model.generate(request("task:2"), Output)
        assert [kind for _, kind in gateway.calls] == [SkillSelection, Output, Output]
        assert admitted.bindings[0].references == ()
        assert gateway.calls[-1][0].instructions == original.instructions
        assert gateway.calls[-1][0].specialization["selected"] == []

    asyncio.run(scenario())


def test_admitted_catalog_pins_original_version_before_first_selection_after_rollout():
    async def scenario():
        catalog = domain_skill_catalog()
        pinned = catalog.snapshot(
            (AI_ML_RESEARCH.skill_id,),
            responsibility="understand-world",
            task_scope="investigation",
        )
        pinned_json = pinned.model_dump_json()
        replacement = TrustedSpecialization.model_validate(
            {**AI_ML_RESEARCH.model_dump(), "version": "v0.4"}
        )
        catalog.register(
            replacement,
            SkillApproval(
                reference=replacement.reference,
                approved_by="scripted",
                independent_evaluation_refs=("scripted-control-only",),
            ),
        )
        catalog.activate(replacement.reference)
        gateway = ScriptedGateway()
        admitted = SpecializationSession(
            catalog,
            (AI_ML_RESEARCH.skill_id,),
            context_ref="admitted:context",
            check=authorized,
            admitted_catalogs=(pinned,),
        )
        await admitted.model(gateway, "understand-world", "investigation").generate(
            request(), Output
        )
        assert admitted.bindings[0].references == (AI_ML_RESEARCH.reference,)
        assert gateway.calls[0][0].specialization["catalog"] == pinned.model_dump(mode="json")
        assert gateway.calls[-1][0].specialization["selected"][0]["version"] == "v0.3"
        assert pinned.model_dump_json() == pinned_json
        with pytest.raises(ValueError, match="silently change"):
            admitted.admit_catalog(
                catalog.snapshot(
                    (AI_ML_RESEARCH.skill_id,),
                    responsibility="understand-world",
                    task_scope="investigation",
                )
            )

    asyncio.run(scenario())


def test_initial_admitted_catalog_requires_grants_and_unique_unchanged_scope():
    catalog = domain_skill_catalog()
    pinned = catalog.snapshot(
        (AI_ML_RESEARCH.skill_id,), responsibility="understand-world", task_scope="investigation"
    )
    with pytest.raises(ValueError, match="exceeds current grants"):
        SpecializationSession(
            catalog,
            (),
            context_ref="admitted:context",
            check=authorized,
            admitted_catalogs=(pinned,),
        )
    replacement = TrustedSpecialization.model_validate(
        {**AI_ML_RESEARCH.model_dump(), "version": "v0.4"}
    )
    catalog.register(
        replacement,
        SkillApproval(
            reference=replacement.reference,
            approved_by="scripted",
            independent_evaluation_refs=("scripted",),
        ),
    )
    catalog.activate(replacement.reference)
    different = catalog.snapshot(
        (AI_ML_RESEARCH.skill_id,), responsibility="understand-world", task_scope="investigation"
    )
    with pytest.raises(ValueError, match="silently change"):
        SpecializationSession(
            catalog,
            (AI_ML_RESEARCH.skill_id,),
            context_ref="admitted:context",
            check=authorized,
            admitted_catalogs=(pinned, different),
        )


def test_restored_selector_receipt_cannot_override_an_exact_admitted_scope_pin():
    async def scenario():
        catalog = domain_skill_catalog()
        pinned = catalog.snapshot(
            (AI_ML_RESEARCH.skill_id,),
            responsibility="understand-world",
            task_scope="investigation",
        )
        replacement = TrustedSpecialization.model_validate(
            {**AI_ML_RESEARCH.model_dump(), "version": "v0.4"}
        )
        catalog.register(
            replacement,
            SkillApproval(
                reference=replacement.reference,
                approved_by="scripted",
                independent_evaluation_refs=("scripted",),
            ),
        )
        catalog.activate(replacement.reference)
        gateway = ScriptedGateway()
        first = session(catalog, (AI_ML_RESEARCH.skill_id,), gateway)
        await first.model(gateway, "understand-world", "investigation").generate(request(), Output)
        assert first.bindings[0].references == (replacement.reference,)
        restored = SpecializationSession(
            catalog,
            (AI_ML_RESEARCH.skill_id,),
            context_ref="admitted:context",
            check=authorized,
            admitted_catalogs=(pinned,),
            load_record=gateway.load,
        )
        with pytest.raises(ValueError, match="admitted"):
            await restored.model(gateway, "understand-world", "investigation").generate(
                request("task:2"), Output
            )
        assert len(gateway.calls) == 2

    asyncio.run(scenario())


def test_durable_replay_unselected_revocation_keeps_selected_pin_and_history():
    async def scenario():
        catalog = domain_skill_catalog()
        grants = domain_skill_ids("understand-world", "investigation", purpose="actor")
        pinned = catalog.snapshot(
            grants, responsibility="understand-world", task_scope="investigation"
        )
        gateway = ScriptedGateway()
        original = SpecializationSession(
            catalog,
            grants,
            context_ref="admitted:context",
            check=authorized,
            load_record=gateway.load,
            admitted_catalogs=(pinned,),
        )
        await original.model(gateway, "understand-world", "investigation").generate(
            request(), Output
        )
        binding_json = original.bindings[0].model_dump_json()
        selected = original.bindings[0].references[0]
        unselected = next(item for item in grants if item != selected.skill_id)
        record_key = original.bindings[0].selection_operation_ref
        receipt_json = gateway.records[record_key].model_dump_json()
        catalog.deactivate(unselected)
        restored = SpecializationSession(
            catalog,
            grants,
            context_ref="admitted:context",
            check=authorized,
            load_record=gateway.load,
            admitted_catalogs=(pinned,),
        )
        await restored.model(gateway, "understand-world", "investigation").generate(
            request("task:2"), Output
        )
        assert restored.bindings[0].model_dump_json() == binding_json
        assert gateway.records[record_key].model_dump_json() == receipt_json
        assert restored.bindings[0].references == (selected,)
        assert len([kind for _, kind in gateway.calls if kind is SkillSelection]) == 1

    asyncio.run(scenario())


def test_explicit_empty_legacy_admission_stays_generic_until_controlled_revision():
    async def scenario():
        catalog = domain_skill_catalog()
        catalog.deactivate(AI_ML_RESEARCH.skill_id)
        pinned = catalog.snapshot(
            (AI_ML_RESEARCH.skill_id,),
            responsibility="understand-world",
            task_scope="investigation",
        )
        assert pinned.definitions == ()
        retained = pinned.model_dump_json()
        gateway = ScriptedGateway()
        original = SpecializationSession(
            catalog,
            (AI_ML_RESEARCH.skill_id,),
            context_ref="admitted:legacy-run",
            check=authorized,
            admitted_catalogs=(pinned,),
        )
        model = original.model(gateway, "understand-world", "investigation")
        await model.generate(request(), Output)
        catalog.activate(AI_ML_RESEARCH.reference)
        # Explicit run admission is distinct from an optional discovery miss: do not
        # change that run's granted version set merely because active config changes.
        await model.generate(request("task:2"), Output)
        assert [kind for _, kind in gateway.calls] == [Output, Output]
        revised = original.revise("explicit-new-admission")
        await revised.model(gateway, "understand-world", "investigation").generate(
            request("task:3"), Output
        )
        assert [kind for _, kind in gateway.calls] == [Output, Output, SkillSelection, Output]
        assert revised.bindings[0].references == (AI_ML_RESEARCH.reference,)
        assert original.bindings == ()
        assert pinned.model_dump_json() == retained

    asyncio.run(scenario())
